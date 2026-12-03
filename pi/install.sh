#!/bin/bash
# Makes a Raspberry Pi into a MASS display: everything after flashing Raspberry Pi OS (64-bit, with the desktop).
#   pi/install.sh              set it up (asks for your password once, for the parts that change the system)
#   pi/install.sh --dry-run    say what it would do, and change nothing
#   pi/install.sh --remove     take MASS's start-up and touch-screen rule out again
#   pi/install.sh --user-only  only the parts that need no password (start-up, black desktop)
# Run it as the user the desktop logs in as (not with sudo). It is safe to run again, say after changing the screen.
#
# What it does:
#   the desktop logs in by itself, and Raspberry Pi OS's own screen blanking is off (raspi-config, no menus)
#   ddcutil, so screen sleep can turn the backlight down, with the i2c-dev module loaded at every start
#   the user is in the input and i2c groups (screen sleep reads the touch screen, and talks to the screen over HDMI)
#   a touch screen that also pretends to be a mouse: its mouse half is ignored, so the browser gets real touch
#   MASS's server starts at boot (a user service), Chromium opens it full screen, and the desktop is plain black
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

DRY=0; MODE=all
for a in "$@"; do case "$a" in
  --dry-run) DRY=1 ;; --remove) MODE=remove ;; --user-only) MODE=user ;;
  -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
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
    for f in "$DESK"/desktop-items-0.conf "$DESK"/desktop-items-1.conf; do
      if grep -qF "$DMARK" "$f" 2>/dev/null; then rm -f "$f"; [ -f "$f.before-mass" ] && mv "$f.before-mass" "$f"; fi
    done
    systemctl --user daemon-reload 2>/dev/null || true
    say "MASS no longer starts at boot, and the desktop is back as it was."
  fi
  if grep -qF "$SMARK" "$RULE" 2>/dev/null; then root rm -f "$RULE"; say "the touch-screen rule is gone (restart to have the mouse half back)"; fi
  if grep -qF "$SMARK" "$MODS" 2>/dev/null; then root rm -f "$MODS"; fi
  say "Left as they are: Desktop Autologin, screen blanking, ddcutil and your groups (change them in raspi-config if you like)."
}

system_setup() {
  echo "Setting up the Pi (your password may be asked for once):"
  [ $DRY = 1 ] || sudo -v || { echo "This needs your password (sudo). Run again, or use --user-only." >&2; exit 1; }

  # the desktop logs in by itself, and Raspberry Pi OS's own screen blanking is off (MASS has its own screen sleep)
  if command -v raspi-config >/dev/null; then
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
  sed "s|@MASS_DIR@|$DIR|g" "$DIR/pi/mass-kiosk.desktop" > "$AUTO"
  chmod +x "$DIR/pi/mass-kiosk.sh"
  undo_labwc
  mkdir -p "$DESK"
  for f in "$DESK"/desktop-items-0.conf "$DESK"/desktop-items-1.conf; do
    if [ -f "$f" ] && ! grep -qF "$DMARK" "$f"; then cp "$f" "$f.before-mass"; fi
    printf '%s\n' "$DMARK (pi/install.sh --remove brings the old one back)" "[*]" "wallpaper_mode=color" "desktop_bg=#000000" \
      "desktop_fg=#000000" "desktop_shadow=#000000" "show_documents=0" "show_trash=0" "show_mounts=0" > "$f"
  done
  loginctl enable-linger "$USER" 2>/dev/null || true     # the server then starts at boot, before anyone is logged in
  systemctl --user daemon-reload
  systemctl --user enable mass.service >/dev/null 2>&1
  systemctl --user restart mass.service
  did "MASS's server runs now and at every boot; Chromium opens it full screen when the desktop starts; the desktop is black"
}

# the screen's mode: only said if it isn't the bar display's 2560x720
check_screen() {
  command -v wlr-randr >/dev/null || return 0
  local sock; sock="$(ls "$XDG_RUNTIME_DIR" 2>/dev/null | grep -m1 '^wayland-[0-9]*$')" || return 0
  local cur; cur="$(WAYLAND_DISPLAY="$sock" wlr-randr 2>/dev/null | grep -m1 'current' | awk '{print $1}')"
  [ -n "$cur" ] && [ "${cur%%x*}x${cur#*x}" != "2560x720" ] && \
    say "note: the screen is at $cur. A 2560x720 bar display should be at 2560x720: see 'The picture isn't 2560 x 720' in docs/guide/pi-setup.md."
  true
}

REBOOT=0
if [ $MODE = remove ]; then remove; exit 0; fi
[ $MODE = all ] && system_setup
user_setup
check_screen
echo
if [ $DRY = 1 ]; then echo "That was a dry run: nothing was changed."; exit 0; fi
echo "Done. Next: restart the Pi, then scan the QR code on the display with your phone."
[ $REBOOT = 1 ] && echo "(A restart is needed for the group and touch-screen changes.)"
if [ -t 0 ]; then
  read -r -p "Restart now? [Y/n] " ans
  case "$ans" in [nN]*) echo "Restart later with: sudo reboot";; *) sudo reboot;; esac
fi
