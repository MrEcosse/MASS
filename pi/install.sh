#!/bin/bash
# Start MASS at boot on a Raspberry Pi: its server as a user service, and Chromium full screen when the desktop starts.
#   pi/install.sh            install (and start the server now)
#   pi/install.sh --remove   take it out again
# Run it as the user the desktop logs in as (not with sudo). The folder MASS is in must not have spaces in its path.
set -e
DIR="$(cd "$(dirname "$0")/.." && pwd)"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"   # so systemctl --user works over SSH too
UNIT="$HOME/.config/systemd/user/mass.service"
AUTO="$HOME/.config/autostart/mass-kiosk.desktop"
LW="$HOME/.config/labwc/autostart"        # written by an earlier version of this script; taken out again (see below)
MARK="# MASS kiosk: no desktop"
# the desktop pcmanfm draws, one file per screen: made plain black with no icons, so only black shows before Chromium
DESK="$HOME/.config/pcmanfm/default"
DMARK="# MASS: black desktop"

# Raspberry Pi OS starts labwc with -m, which runs every autostart file it finds, so a user one adds to the system
# one rather than replacing it (and would start Chromium twice): take out the one an earlier version wrote
undo_labwc() { if grep -qF "$MARK" "$LW" 2>/dev/null; then rm -f "$LW"; [ -f "$LW.before-mass" ] && mv "$LW.before-mass" "$LW"; fi; true; }

if [ "$1" = "--remove" ]; then
  systemctl --user disable --now mass.service 2>/dev/null || true
  rm -f "$UNIT" "$AUTO"
  undo_labwc
  for f in "$DESK"/desktop-items-0.conf "$DESK"/desktop-items-1.conf; do
    if grep -qF "$DMARK" "$f" 2>/dev/null; then rm -f "$f"; [ -f "$f.before-mass" ] && mv "$f.before-mass" "$f"; fi
  done
  systemctl --user daemon-reload 2>/dev/null || true
  echo "MASS no longer starts at boot."; exit 0
fi
case "$DIR" in *" "*) echo "The folder MASS is in has a space in its path ($DIR): move it somewhere without one." >&2; exit 1;; esac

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
systemctl --user enable --now mass.service
echo "Done. The server is running now, and at every boot; Chromium opens MASS full screen when the desktop starts."
echo "To see it now without restarting: $DIR/pi/mass-kiosk.sh      Server log: journalctl --user -u mass -f"
