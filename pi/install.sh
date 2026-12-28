#!/bin/bash
# Makes a Raspberry Pi into a MASS display: everything after flashing Raspberry Pi OS (64-bit, with the desktop).
# Or a PC (an old Intel NUC, say) with Debian 13 installed without a desktop: it then also installs a small desktop
# (labwc, as on the Pi) and Chromium, and logs in by itself (greetd). See docs/guide/pc-setup.md.
#   pi/install.sh              set it up (asks for your password once, for the parts that change the system)
#   pi/install.sh --dry-run    say what it would do, and change nothing
#   pi/install.sh --remove     take MASS's start-up and touch-screen rule out again
#   pi/install.sh --user-only  only the parts that need no password (start-up, black desktop)
#   pi/install.sh --player     also make this Pi a Music Assistant player (Sendspin) without asking; --no-player: don't ask
#   pi/install.sh --player=HDMI     a player out of that sound card (its name in aplay -l: HDMI, PCH, a USB one…)
#   pi/install.sh --remove-player   stop this Pi being a player again
#   pi/install.sh --auto-updates    keep MASS, Raspberry Pi OS and the player up to date by themselves, overnight, without
#                                   asking; --no-auto-updates: updates only when you tap them (the phone page changes it)
# Run it as the user the desktop logs in as (not with sudo). It is safe to run again, say after changing the screen.
#
# What it does:
#   the desktop logs in by itself, and Raspberry Pi OS's own screen blanking is off (raspi-config, no menus);
#   on a PC: labwc, Chromium, wlopm and greetd installed, and greetd starts labwc logged in as you
#   ddcutil, so screen sleep can turn the backlight down, with the i2c-dev module loaded at every start
#   the user is in the input and i2c groups (screen sleep reads the touch screen, and talks to the screen over HDMI)
#   a touch screen that also pretends to be a mouse: its mouse half is ignored, so the browser gets real touch
#   MASS's server starts at boot (a user service), Chromium opens it full screen, and the desktop is plain black
#   and, if you say yes (or give --player): this Pi plays music too, as a Sendspin player in Music Assistant, out of
#   a sound card (a DAC HAT or USB) if it has one, else the screen's HDMI sound
#   updates from the display and phone: a small helper that installs Raspberry Pi OS's and the player's updates (run as
#   root by its own services, which MASS may start but not change), and, if you say yes, all of it done overnight
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"   # so systemctl --user works over SSH too
UNIT="$HOME/.config/systemd/user/mass.service"
AUTO="$HOME/.config/autostart/mass-kiosk.desktop"
LW="$HOME/.config/labwc/autostart"        # written by an earlier version of this script; taken out again (see below)
MARK="# MASS kiosk: no desktop"
DESK="$HOME/.config/pcmanfm/default"      # the desktop pcmanfm draws, one file per screen: made plain black
DMARK="# MASS: black desktop"
RULE="${MASS_RULE:-/etc/udev/rules.d/90-mass-touch.rules}"     # (the tests point these elsewhere)
MODS="${MASS_MODS:-/etc/modules-load.d/mass-i2c-dev.conf}"
SMARK="# Written by MASS's pi/install.sh"
# the music player (Sendspin): the same user, folders and service as Sendspin's own installer
SS_USER=sendspin
SS_HOME="${MASS_SS_HOME:-/home/sendspin}"
SS_UNIT="${MASS_SS_UNIT:-/etc/systemd/system/sendspin.service}"
ALSA_CONF="${MASS_ALSA_CONF:-/etc/alsa/conf.d/60-mass-player.conf}"
CARDS="${MASS_CARDS:-/proc/asound/cards}"
DRM="${MASS_DRM:-/sys/class/drm}"
PLAYER_FILE="${MASS_PLAYER_FILE:-$DIR/pi-player.txt}"         # the player's name, so the phone page can point it out
# updates of Raspberry Pi OS and the player, from MASS: a helper only root can change, its services, and the one rule
# that lets MASS start them
HELPER_DIR="${MASS_HELPER_DIR:-/usr/local/lib/mass}"
SYS_UNITS="${MASS_UNIT_DIR:-/etc/systemd/system}"
SUDOERS="${MASS_SUDOERS:-/etc/sudoers.d/mass-system}"
SETTINGS_FILE="${MASS_SETTINGS_FILE:-$DIR/settings.json}"
# a PC rather than a Pi: no raspi-config (MASS_MACHINE=pc or pi says which, for the tests)
GREETD="${MASS_GREETD:-/etc/greetd/config.toml}"
PCMARK="# MASS kiosk (PC): labwc starts MASS full screen"
if [ -n "$MASS_MACHINE" ]; then MACHINE="$MASS_MACHINE"; elif command -v raspi-config >/dev/null; then MACHINE=pi; else MACHINE=pc; fi
if [ $MACHINE = pi ]; then THIS=Pi; OSNAME="Raspberry Pi OS"; else THIS=PC; OSNAME="$( . /etc/os-release 2>/dev/null; echo "${NAME%% *}")"; OSNAME="${OSNAME:-the system}"; fi

DRY=0; MODE=all; PLAYER=ask; AUTOUP=ask; SOUND=""
for a in "$@"; do case "$a" in
  --auto-updates) AUTOUP=yes ;; --no-auto-updates) AUTOUP=no ;;
  --dry-run) DRY=1 ;; --remove) MODE=remove ;; --user-only) MODE=user ;;
  --player) PLAYER=yes ;; --no-player) PLAYER=no ;; --remove-player) MODE=remove-player ;;
  --player=*) PLAYER=yes; SOUND="${a#--player=}" ;;
  -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  *) echo "Unknown option: $a (see pi/install.sh --help)" >&2; exit 1 ;;
esac; done

DONE=()                                   # what was done, for the summary at the end
say()  { printf '  %s\n' "$*"; }
did()  { DONE+=("$*"); say "$*"; }
# a command that changes the system: run with sudo, or only shown in a dry run
root() { if [ $DRY = 1 ]; then say "would run: sudo $*"; else sudo "$@"; fi; }
# writing a file as root
root_write() { if [ $DRY = 1 ]; then say "would write $1:"; sed 's/^/      /'; else sudo tee "$1" > /dev/null; fi; }

if [ "$(id -u)" = 0 ]; then echo "Run this as the user the desktop logs in as, not with sudo: it asks for the password itself." >&2; exit 1; fi

# Raspberry Pi OS starts labwc with -m, which runs every autostart file it finds, so a user one adds to the system
# one rather than replacing it (and would start Chromium twice): take out the one an earlier version wrote
undo_labwc() { if grep -qF "$MARK" "$LW" 2>/dev/null; then rm -f "$LW"; [ -f "$LW.before-mass" ] && mv "$LW.before-mass" "$LW"; fi; true; }

# Touch screens that also pretend to be a mouse: a USB device with a touch-screen interface and a mouse interface.
# Prints "vendor:product name" for each. (An ordinary mouse has no touch-screen interface, so it is never listed.)
touch_mice() {
  local ev props key
  declare -A touch mouse name
  for ev in ${MASS_INPUT:-/dev/input/event*}; do   # (the tests point MASS_INPUT elsewhere)
    [ -e "$ev" ] || continue
    props="$(udevadm info --query=property --name="$ev" 2>/dev/null)" || continue
    grep -q '^ID_BUS=usb$' <<<"$props" || continue
    key="$(sed -n 's/^ID_VENDOR_ID=//p' <<<"$props"):$(sed -n 's/^ID_MODEL_ID=//p' <<<"$props")"
    [ "$key" = ":" ] && continue
    grep -q '^ID_INPUT_TOUCHSCREEN=1$' <<<"$props" && touch[$key]=1
    grep -q '^ID_INPUT_MOUSE=1$' <<<"$props" && mouse[$key]=1
    name[$key]="$(sed -n 's/^NAME="\{0,1\}\([^"]*\)"\{0,1\}$/\1/p' <<<"$props" | head -1)"
  done
  for key in "${!touch[@]}"; do [ -n "${mouse[$key]}" ] && echo "$key ${name[$key]:-touch screen}"; done
  true
}

remove() {
  echo "Taking MASS's start-up out:"
  if [ $DRY = 1 ]; then say "would stop the server, and remove $UNIT and $AUTO"
  else
    systemctl --user disable --now mass.service 2>/dev/null || true
    rm -f "$UNIT" "$AUTO"; undo_labwc
    if grep -qF "$PCMARK" "$LW" 2>/dev/null; then rm -f "$LW"; [ -f "$LW.before-mass" ] && mv "$LW.before-mass" "$LW"; fi
    for f in "$DESK"/desktop-items-0.conf "$DESK"/desktop-items-1.conf; do
      if grep -qF "$DMARK" "$f" 2>/dev/null; then rm -f "$f"; [ -f "$f.before-mass" ] && mv "$f.before-mass" "$f"; fi
    done
    systemctl --user daemon-reload 2>/dev/null || true
    say "MASS no longer starts at boot, and the desktop is back as it was."
  fi
  if grep -qF "$SMARK" "$RULE" 2>/dev/null; then root rm -f "$RULE"; say "the touch-screen rule is gone (restart to have the mouse half back)"; fi
  if grep -qF "$SMARK" "$MODS" 2>/dev/null; then root rm -f "$MODS"; fi
  if [ $MACHINE = pc ]; then
    if grep -qF "$SMARK" "$GREETD" 2>/dev/null; then
      root rm -f "$GREETD"; [ -f "$GREETD.before-mass" ] && root mv "$GREETD.before-mass" "$GREETD"
      say "greetd no longer logs you in by itself (it asks for your name and password at the screen)"
    fi
    say "Left as they are: labwc, Chromium, greetd, ddcutil and your groups (sudo apt remove them if you like)."
  else
    say "Left as they are: Desktop Autologin, screen blanking, ddcutil and your groups (change them in raspi-config if you like)."
  fi
  if [ -f "$SYS_UNITS/mass-system@.service" ]; then
    root systemctl disable --now mass-system-auto.timer 2>/dev/null || true
    root rm -f "$SYS_UNITS/mass-system@.service" "$SYS_UNITS/mass-system-auto.timer" "$SUDOERS" "$HELPER_DIR/mass-system"
    root systemctl daemon-reload || true
    say "the overnight updates and MASS's way to update the system are gone"
  fi
  [ -f "$SS_UNIT" ] && say "This $THIS is still a music player: pi/install.sh --remove-player stops that too."
  true
}

# is a package installed? (dpkg knows; else, for a library, whether the system can find it). greetd and ldconfig live in
# /usr/sbin, which isn't on a Debian user's PATH, so asking for the command isn't enough there
have_pkg() {
  dpkg-query -W -f='${Status}' "$1" 2>/dev/null | grep -q 'ok installed' && return 0
  [ -n "$2" ] && { ldconfig -p 2>/dev/null || /sbin/ldconfig -p 2>/dev/null; } | grep -q "$2"
}

# a PC: the small desktop the Pi has (labwc), Chromium, and logging in by itself (greetd starts labwc as you). labwc
# has no screen blanking of its own, so there is nothing to turn off: MASS's screen sleep does it.
pc_desktop() {
  local need=() p
  for p in labwc chromium wlopm wlr-randr greetd curl aplay; do
    case $p in chromium) command -v chromium >/dev/null || command -v chromium-browser >/dev/null || need+=(chromium);;
      aplay) command -v aplay >/dev/null || need+=(alsa-utils);;   # ALSA's sound tools (aplay, alsamixer): not in a minimal Debian
      greetd) have_pkg greetd || need+=(greetd);; *) command -v $p >/dev/null || need+=($p);; esac
  done
  if [ ${#need[@]} -gt 0 ]; then
    root apt-get update -qq
    root apt-get install -y --no-install-recommends "${need[@]}" && did "installed ${need[*]} (the desktop MASS runs in)"
  fi
  local cfg="$SMARK: labwc starts, logged in as $USER, at every boot (pi/install.sh --remove puts the old one back)
[terminal]
vt = 7

[initial_session]
command = \"labwc\"
user = \"$USER\"

[default_session]
command = \"agreety --cmd labwc\"
user = \"_greetd\""
  if [ "$(sudo -n cat "$GREETD" 2>/dev/null)" != "$cfg" ]; then
    if [ -f "$GREETD" ] && ! sudo -n grep -qF "$SMARK" "$GREETD" 2>/dev/null; then root cp "$GREETD" "$GREETD.before-mass"; fi
    root mkdir -p "$(dirname "$GREETD")"
    printf '%s\n' "$cfg" | root_write "$GREETD"
    root systemctl enable greetd >/dev/null 2>&1 || true
    root systemctl set-default graphical.target >/dev/null 2>&1 || true
    did "the desktop (labwc) logs in by itself at every boot"
    REBOOT=1
  else say "the desktop: already logs in by itself"; fi
}

system_setup() {
  echo "Setting up the $THIS (your password may be asked for once):"
  [ $DRY = 1 ] || sudo -v || { echo "This needs your password (sudo). Run again, or use --user-only." >&2; exit 1; }

  if [ $MACHINE = pc ]; then pc_desktop
  # the desktop logs in by itself, and Raspberry Pi OS's own screen blanking is off (MASS has its own screen sleep)
  elif command -v raspi-config >/dev/null; then
    root raspi-config nonint do_boot_behaviour B4 && did "the desktop logs in by itself"
    root raspi-config nonint do_blanking 1 && did "Raspberry Pi OS's screen blanking is off (MASS has its own screen sleep)"
  else
    say "raspi-config isn't here (not Raspberry Pi OS?): set the desktop to log in by itself, and screen blanking off, yourself"
  fi

  # ddcutil: screen sleep turns the backlight down over HDMI with it; it needs the i2c-dev module at every start
  if ! command -v ddcutil >/dev/null; then
    root apt-get install -y ddcutil && did "installed ddcutil (for screen sleep's dimmed backlight)"
  fi
  if [ ! -e "$MODS" ] && ! grep -qs '^i2c[-_]dev' /etc/modules /etc/modules-load.d/*.conf /usr/lib/modules-load.d/*.conf 2>/dev/null; then
    printf '%s\ni2c-dev\n' "$SMARK (for ddcutil: MASS's screen sleep)" | root_write "$MODS"
    root modprobe i2c-dev && did "the i2c-dev module loads at every start"
  fi

  # groups: input (screen sleep reads the touch screen to wake it) and i2c (ddcutil without sudo)
  local g added=0
  for g in input i2c; do
    getent group "$g" >/dev/null || continue
    if ! id -nG "$USER" | tr ' ' '\n' | grep -qx "$g"; then root usermod -aG "$g" "$USER" && did "added you to the $g group"; added=1; fi
  done
  [ $added = 1 ] && REBOOT=1

  # a touch screen that also pretends to be a mouse: ignore its mouse half, so the browser gets real touch
  local pairs; pairs="$(touch_mice)"
  if [ -n "$pairs" ]; then
    local rules="$SMARK: touch screens that also pretend to be a mouse; their mouse half is ignored, so the browser
# gets real touch. Remove this file (and restart) to undo; pi/install.sh --remove does it too."
    local line vid pid
    while read -r line; do
      vid="${line%%:*}"; pid="${line#*:}"; pid="${pid%% *}"
      rules+=$'\n'"ACTION==\"add|change\", KERNEL==\"event*\", ATTRS{idVendor}==\"$vid\", ATTRS{idProduct}==\"$pid\", ENV{ID_INPUT_MOUSE}==\"1\", ENV{LIBINPUT_IGNORE_DEVICE}=\"1\""
    done <<<"$pairs"
    if [ "$(cat "$RULE" 2>/dev/null)" != "$rules" ]; then
      printf '%s\n' "$rules" | root_write "$RULE"
      root udevadm control --reload || true
      while read -r line; do did "touch screen ${line#* } (${line%% *}): its mouse half is ignored, for real touch"; done <<<"$pairs"
      REBOOT=1
    else say "touch screen: already set up for real touch"; fi
  else
    say "touch screen: none found that also pretends to be a mouse (nothing to do)"
  fi
}

user_setup() {
  echo "Setting up MASS to start at boot:"
  case "$DIR" in *" "*) echo "The folder MASS is in has a space in its path ($DIR): move it somewhere without one." >&2; exit 1;; esac
  if [ $DRY = 1 ]; then say "would install the server as a user service ($UNIT), Chromium full screen ($AUTO), and a black desktop"; return; fi
  mkdir -p "$(dirname "$UNIT")" "$(dirname "$AUTO")"
  sed "s|@MASS_DIR@|$DIR|g" "$DIR/pi/mass.service" > "$UNIT"
  chmod +x "$DIR/pi/mass-kiosk.sh"
  if [ $MACHINE = pc ]; then
    # plain labwc runs only ~/.config/labwc/autostart (there is no desktop to run the others): Chromium from there.
    # labwc draws nothing behind it, so the background is black already.
    mkdir -p "$(dirname "$LW")"
    if [ -f "$LW" ] && ! grep -qF "$PCMARK" "$LW"; then cp "$LW" "$LW.before-mass"; fi
    printf '%s\n' "$PCMARK (pi/install.sh --remove takes it out)" "$DIR/pi/mass-kiosk.sh >/dev/null 2>&1 &" > "$LW"
    loginctl --no-ask-password enable-linger "$USER" 2>/dev/null || root loginctl enable-linger "$USER" 2>/dev/null || true
    systemctl --user daemon-reload
    systemctl --user enable mass.service >/dev/null 2>&1
    systemctl --user restart mass.service
    did "MASS's server runs now and at every boot; Chromium opens it full screen when the desktop starts"
    return
  fi
  sed "s|@MASS_DIR@|$DIR|g" "$DIR/pi/mass-kiosk.desktop" > "$AUTO"
  undo_labwc
  mkdir -p "$DESK"
  for f in "$DESK"/desktop-items-0.conf "$DESK"/desktop-items-1.conf; do
    if [ -f "$f" ] && ! grep -qF "$DMARK" "$f"; then cp "$f" "$f.before-mass"; fi
    printf '%s\n' "$DMARK (pi/install.sh --remove brings the old one back)" "[*]" "wallpaper_mode=color" "desktop_bg=#000000" \
      "desktop_fg=#000000" "desktop_shadow=#000000" "show_documents=0" "show_trash=0" "show_mounts=0" > "$f"
  done
  loginctl --no-ask-password enable-linger "$USER" 2>/dev/null || true     # the server then starts at boot, before anyone is logged in
  systemctl --user daemon-reload
  systemctl --user enable mass.service >/dev/null 2>&1
  systemctl --user restart mass.service
  did "MASS's server runs now and at every boot; Chromium opens it full screen when the desktop starts; the desktop is black"
}

# ---- this Pi as a music player (Sendspin) ----

# the sound outputs, one "id description" a line, from the kernel's list of sound cards
sound_cards() { sed -n 's/^ *[0-9][0-9]* \[\([^] ]*\) *\]: \(.*\)$/\1 \2/p' "$CARDS" 2>/dev/null; true; }

# which output to play from: prints "alsa-device|description". A sound card that isn't HDMI (a DAC HAT, USB) first;
# else the HDMI port the screen is on (its speakers, if it has any). Nothing if there is no sound at all. On a PC, its
# own sound card (a NUC's headphone socket, "PCH") comes before HDMI too.
# the ALSA device for one card, by its name
card_device() {
  local id="$1" desc="$2" name="${2#* - }"
  case "$id" in vc4hdmi*|HDMI*|NVidia*) echo "hdmi:CARD=$id,DEV=0|$id (HDMI sound: the screen's speakers)"; return;; esac
  if [ "$name" = "$id" ]; then echo "hw:CARD=$id,DEV=0|$id"; else echo "hw:CARD=$id,DEV=0|$id ($name)"; fi
}

pick_output() {
  local id desc hdmi="" want="$SOUND"
  # the card asked for (--player=NAME), else the one the player already uses, if it's still there
  [ -z "$want" ] && want="$(sed -n 's/.*CARD=\([^,"]*\).*/\1/p' "$ALSA_CONF" 2>/dev/null | head -1)"
  if [ -n "$want" ]; then
    while read -r id desc; do [ "$id" = "$want" ] && { card_device "$id" "$desc"; return; }; done <<<"$(sound_cards)"
    if [ -n "$SOUND" ]; then
      echo "There's no sound card called $SOUND. These are: $(sound_cards | cut -d' ' -f1 | tr '\n' ' ')" >&2; exit 1
    fi
  fi
  while read -r id desc; do
    [ -n "$id" ] || continue
    case "$id" in vc4hdmi*|HDMI*|NVidia*) [ -z "$hdmi" ] && hdmi="$id"; continue;; esac   # (HDMI, NVidia: a PC's)
    local name="${desc#* - }"
    if [ "$name" = "$id" ]; then echo "hw:CARD=$id,DEV=0|$id"; else echo "hw:CARD=$id,DEV=0|$id ($name)"; fi; return
  done <<<"$(sound_cards)"
  [ -n "$hdmi" ] || return 0
  # vc4hdmi0 is HDMI-A-1 (the port by the power socket), vc4hdmi1 HDMI-A-2: take the one the screen is on
  if [ "${hdmi#vc4hdmi}" != "$hdmi" ] && grep -qs '^connected' "$DRM"/card*-HDMI-A-2/status && ! grep -qs '^connected' "$DRM"/card*-HDMI-A-1/status; then hdmi=vc4hdmi1; fi
  echo "hdmi:CARD=$hdmi,DEV=0|the screen's HDMI sound ($hdmi)"
}

ask() {   # ask "question" default(Y|N): yes or no, from the keyboard; the default if there's no keyboard
  local q="$1" d="$2" ans
  if [ ! -t 0 ]; then [ "$d" = Y ]; return; fi
  if [ "$d" = Y ]; then read -r -p "  $q [Y/n] " ans; [[ ! "$ans" =~ ^[nN] ]]
  else read -r -p "  $q [y/N] " ans; [[ "$ans" =~ ^[yY] ]]; fi
}

ss() { root -u "$SS_USER" "$@"; }   # a command as the player's own user

player_setup() {
  [ $PLAYER = no ] && return 0
  echo "Music on this $THIS:"
  local out dev label had=0
  out="$(pick_output)"
  if [ -z "$out" ]; then say "no sound output found (fit a DAC HAT or plug in a USB one, then run again with --player)"; return 0; fi
  dev="${out%%|*}"; label="${out#*|}"
  [ -f "$SS_UNIT" ] && had=1
  if [ $PLAYER = ask ]; then
    if [ ! -t 0 ] && [ $had = 0 ]; then say "to play music through this $THIS too, run: pi/install.sh --player"; return 0; fi
    local def=Y; case "$dev" in hdmi:*) [ $had = 0 ] && def=N;; esac
    if [ $had = 1 ]; then ask "Keep playing music through this $THIS, out of $label?" Y || { say "left as it is (pi/install.sh --remove-player stops it)"; return 0; }
    else ask "Play music through this $THIS as well, out of $label? (a Music Assistant player)" $def || { say "not now (pi/install.sh --player any time)"; return 0; }; fi
  fi

  # the name in Music Assistant: the one it has, else asked, else "MASS <host>"
  local cfg="$SS_HOME/.config/sendspin/settings-daemon.json" name old
  old="$(sudo -n cat "$cfg" 2>/dev/null | python3 -c 'import json,sys
try: print(json.load(sys.stdin).get("name",""))
except Exception: pass' 2>/dev/null)" || true
  name="${old:-MASS $(hostname -s 2>/dev/null || echo display)}"
  if [ -z "$old" ] && [ -t 0 ] && [ $DRY = 0 ]; then read -r -p "  Its name in Music Assistant [$name]: " ans; name="${ans:-$name}"; fi

  # what Sendspin needs, and its own user (in the audio group; lingering, as Sendspin's installer does)
  local need=()
  have_pkg libportaudio2 libportaudio.so || need+=(libportaudio2)
  have_pkg libopenblas0 libopenblas.so || need+=(libopenblas0)
  if [ ${#need[@]} -gt 0 ]; then root apt-get install -y "${need[@]}" && did "installed ${need[*]} (for the player)"; fi
  if ! id -u "$SS_USER" >/dev/null 2>&1; then
    root useradd -r -m -d "$SS_HOME" -s /bin/bash -c "Sendspin player (MASS)" "$SS_USER" && did "a '$SS_USER' user for the player (it can play sound, and nothing else of yours)"
  fi
  root usermod -aG audio "$SS_USER"
  root loginctl enable-linger "$SS_USER" || true

  # Sendspin itself, with uv (as Sendspin's own installer does); if it's there already, it's left as it is
  local bin="$SS_HOME/.local/bin/sendspin"
  if [ $DRY = 1 ]; then say "would install Sendspin for the '$SS_USER' user (uv tool install sendspin), unless it's there already"
  elif sudo -u "$SS_USER" bash -lc 'uv tool list' 2>/dev/null | grep -q '^sendspin '; then
    say "Sendspin: already installed (to update it: sudo -u $SS_USER bash -lc 'uv tool upgrade sendspin')"
  else
    sudo -u "$SS_USER" bash -lc 'command -v uv' >/dev/null 2>&1 || [ -x "$SS_HOME/.local/bin/uv" ] || \
      sudo -u "$SS_USER" bash -c 'cd ~ && curl -LsSf https://astral.sh/uv/install.sh | sh' >/dev/null
    sudo -u "$SS_USER" bash -lc 'cd ~ && uv tool install --python 3.13 sendspin' && did "installed Sendspin, the player"
  fi
  if [ $DRY = 0 ]; then local b; b="$(sudo -u "$SS_USER" bash -lc 'uv tool dir --bin' 2>/dev/null)" && [ -n "$b" ] && bin="$b/sendspin"; fi

  # an output called mass_player that goes to the chosen card, converting whatever format the card can't take
  local alsa="$SMARK: the music player's output (pi/install.sh --remove-player takes it out)
pcm.mass_player {
  type plug
  slave.pcm \"$dev\"
}"
  if [ "$(cat "$ALSA_CONF" 2>/dev/null)" != "$alsa" ]; then
    root mkdir -p "$(dirname "$ALSA_CONF")"
    printf '%s\n' "$alsa" | root_write "$ALSA_CONF"
  fi
  # an /etc/asound.conf made by hand for this before (the docs' first version): only that, so it can go
  local old_conf="${MASS_OLD_ASOUND:-/etc/asound.conf}"
  if [ -f "$old_conf" ] && [ "$(tr -d ' \n' 2>/dev/null < "$old_conf")" = 'pcm.sendspin{typeplugslave.pcm"hw:CARD=IQaudIODAC,DEV=0"}' ]; then
    root rm -f "$old_conf" && did "took out $old_conf (the hand-made output: the player uses mass_player now)"
  fi

  # Sendspin's settings: the name, and that output (anything else in them is kept)
  local json
  json="$( (sudo -n cat "$cfg" 2>/dev/null || true) | NAME="$name" python3 -c 'import json,os,sys
try: d=json.load(sys.stdin)
except Exception: d={}
d["name"]=os.environ["NAME"]; d["audio_device"]="mass_player"
print(json.dumps(d, indent=2))')"
  ss mkdir -p "$(dirname "$cfg")"
  if [ $DRY = 1 ]; then say "would write $cfg:"; sed 's/^/      /' <<<"$json"; else printf '%s\n' "$json" | sudo -u "$SS_USER" tee "$cfg" >/dev/null; fi

  # the service, as Sendspin's installer writes it: starts at boot, before anyone logs in
  local uid; uid="$(id -u "$SS_USER" 2>/dev/null || echo 999)"
  local unit="$SMARK (the same as Sendspin's own installer writes)
[Unit]
Description=Sendspin Multi-Room Audio Client
After=network-online.target sound.target user@$uid.service
Wants=network-online.target user@$uid.service

[Service]
Type=simple
User=$SS_USER
Environment=XDG_RUNTIME_DIR=/run/user/$uid
# wait (up to a minute) for the network to reach other computers (an IPv4 route): Debian doesn't wait for a cable plugged in
# by "allow-hotplug", and a player started before then advertises itself without an address, so Music Assistant never finds it
ExecStartPre=/bin/sh -c 'i=0; until ip -4 route show default | grep -q . || [ \$\$i -ge 60 ]; do sleep 1; i=\$\$((i+1)); done'
ExecStart=/usr/bin/env $bin daemon
SyslogIdentifier=sendspin
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
SupplementaryGroups=audio

[Install]
WantedBy=multi-user.target"
  if [ "$(cat "$SS_UNIT" 2>/dev/null)" != "$unit" ]; then printf '%s\n' "$unit" | root_write "$SS_UNIT"; root systemctl daemon-reload; fi
  root systemctl enable sendspin.service >/dev/null 2>&1 || true
  root systemctl restart sendspin.service
  [ $DRY = 1 ] || printf '%s\n' "$name" > "$PLAYER_FILE"
  did "this $THIS plays music as \"$name\" in Music Assistant, out of $label; it starts at every boot"
  PLAYER_NEW="$name"
}

remove_player() {
  echo "Stopping this $THIS being a music player:"
  root systemctl disable --now sendspin.service 2>/dev/null || true
  [ -f "$SS_UNIT" ] && root rm -f "$SS_UNIT" && root systemctl daemon-reload
  grep -qsF "$SMARK" "$ALSA_CONF" && root rm -f "$ALSA_CONF"
  [ $DRY = 1 ] || rm -f "$PLAYER_FILE"
  say "Sendspin no longer starts, so the player goes from Music Assistant (remove it there if it's still listed)."
  say "Left as they are: the '$SS_USER' user and Sendspin's files (sudo userdel -r $SS_USER takes them away)."
}

# ---- updates from MASS: Raspberry Pi OS and the player, by a tap or overnight ----
updates_setup() {
  echo "Updates:"
  # the helper, where only root can change it (MASS starts its services, but can't change what they do)
  if ! cmp -s "$DIR/pi/mass-system" "$HELPER_DIR/mass-system" 2>/dev/null; then
    root mkdir -p "$HELPER_DIR"
    root install -m 0755 "$DIR/pi/mass-system" "$HELPER_DIR/mass-system"
  fi
  local svc="$SMARK: $OSNAME's and the music player's updates, which MASS can start (pi/install.sh --remove takes it out)
[Unit]
Description=MASS: %i ($OSNAME and player updates)
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
Environment=MASS_SETTINGS=$SETTINGS_FILE
ExecStart=$HELPER_DIR/mass-system %i
Nice=10
IOSchedulingClass=idle
TimeoutStartSec=3h"
  local tmr="$SMARK: every night, look for updates, and install the ones MASS's settings say to install by itself
[Unit]
Description=MASS: overnight updates

[Timer]
OnCalendar=*-*-* 03:30
RandomizedDelaySec=45min
Persistent=true
Unit=mass-system@auto.service

[Install]
WantedBy=timers.target"
  local changed=0
  if [ "$(cat "$SYS_UNITS/mass-system@.service" 2>/dev/null)" != "$svc" ]; then printf '%s\n' "$svc" | root_write "$SYS_UNITS/mass-system@.service"; changed=1; fi
  if [ "$(cat "$SYS_UNITS/mass-system-auto.timer" 2>/dev/null)" != "$tmr" ]; then printf '%s\n' "$tmr" | root_write "$SYS_UNITS/mass-system-auto.timer"; changed=1; fi
  # the one thing MASS may do as root: start these jobs (it can't change them, or run anything else)
  local j list=""
  for j in check upgrade sendspin reboot; do list+="${list:+, }/usr/bin/systemctl start --no-block mass-system@$j.service"; done
  local rule="$SMARK: lets MASS's server start its update jobs (mass-system@.service), and nothing else
$USER ALL=(root) NOPASSWD: $list"
  if [ "$(sudo -n cat "$SUDOERS" 2>/dev/null)" != "$rule" ]; then
    if [ $DRY = 1 ]; then printf '%s\n' "$rule" | root_write "$SUDOERS"
    else
      local tmp; tmp="$(mktemp)"; printf '%s\n' "$rule" > "$tmp"
      if sudo visudo -cqf "$tmp"; then root install -m 0440 "$tmp" "$SUDOERS"; changed=1
      else say "couldn't add the rule for MASS's updates (visudo didn't accept it): updates of the system won't work from MASS"; fi
      rm -f "$tmp"
    fi
  fi
  [ $changed = 1 ] && root systemctl daemon-reload
  root systemctl enable --now mass-system-auto.timer >/dev/null 2>&1 || true
  [ $changed = 1 ] && did "MASS can update $OSNAME and the music player, from the display and the phone page"

  # by themselves, overnight? Asked once; after that it's on the phone page
  local cur; cur="$(python3 -c 'import json,sys
try: a=(json.load(open(sys.argv[1])).get("updates") or {}).get("auto")
except Exception: a=None
print("" if a is None else ("on" if any(a.values()) else "off"))' "$SETTINGS_FILE" 2>/dev/null)" || cur=""
  local want=""
  case $AUTOUP in
    yes) want=on ;; no) want=off ;;
    ask)
      if [ -n "$cur" ]; then say "updating by itself overnight: $cur (change it on the phone page, under Updates)"
      elif [ -t 0 ]; then
        if ask "Keep MASS, $OSNAME and the music player up to date by themselves, overnight?" Y; then want=on; else want=off; fi
      else say "to have updates installed by themselves overnight: pi/install.sh --auto-updates (or on the phone page)"; fi ;;
  esac
  if [ -n "$want" ]; then
    if [ $DRY = 1 ]; then say "would set updates by themselves overnight: $want"
    else
      python3 "$DIR/serve.py" --settings "$SETTINGS_FILE" --auto-updates "$want" >/dev/null
      systemctl --user restart mass.service 2>/dev/null || true
      if [ $want = on ]; then did "updates install by themselves overnight (MASS, $OSNAME and the player); a restart, when one is needed, is left to you"
      else did "updates only when you tap them (the phone page and the display's About say when there are some)"; fi
    fi
  fi
}

# the screen's mode: only said if it isn't the bar display's 2560x720
check_screen() {
  command -v wlr-randr >/dev/null || return 0
  local sock; sock="$(ls "$XDG_RUNTIME_DIR" 2>/dev/null | grep -m1 '^wayland-[0-9]*$')" || return 0
  local cur; cur="$(WAYLAND_DISPLAY="$sock" wlr-randr 2>/dev/null | grep -m1 'current' | awk '{print $1}')"
  [ -n "$cur" ] && [ "${cur%%x*}x${cur#*x}" != "2560x720" ] && \
    say "note: the screen is at $cur. A 2560x720 bar display should be at 2560x720: see 'The picture isn't 2560 x 720' in docs/guide/$( [ $MACHINE = pc ] && echo pc || echo pi )-setup.md."
  true
}

REBOOT=0; PLAYER_NEW=""
if [ $MODE = remove ]; then remove; exit 0; fi
if [ $MODE = remove-player ]; then remove_player; exit 0; fi
[ $MODE = all ] && system_setup
user_setup
[ $MODE = all ] && player_setup
[ $MODE = all ] && updates_setup
check_screen
echo
if [ $DRY = 1 ]; then echo "That was a dry run: nothing was changed."; exit 0; fi
echo "Done. Next: restart the $THIS, then scan the QR code on the display with your phone."
[ -n "$PLAYER_NEW" ] && echo "On the phone page, under Players, choose \"This device\" beside \"$PLAYER_NEW\"."
[ $REBOOT = 1 ] && echo "(A restart is needed for the group and touch-screen changes.)"
if [ -t 0 ]; then
  read -r -p "Restart now? [Y/n] " ans
  case "$ans" in [nN]*) echo "Restart later with: sudo reboot";; *) sudo reboot;; esac
fi
