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

if [ "$1" = "--remove" ]; then
  systemctl --user disable --now mass.service 2>/dev/null || true
  rm -f "$UNIT" "$AUTO"; systemctl --user daemon-reload 2>/dev/null || true
  echo "MASS no longer starts at boot."; exit 0
fi
case "$DIR" in *" "*) echo "The folder MASS is in has a space in its path ($DIR): move it somewhere without one." >&2; exit 1;; esac

mkdir -p "$(dirname "$UNIT")" "$(dirname "$AUTO")"
sed "s|@MASS_DIR@|$DIR|g" "$DIR/pi/mass.service" > "$UNIT"
sed "s|@MASS_DIR@|$DIR|g" "$DIR/pi/mass-kiosk.desktop" > "$AUTO"
chmod +x "$DIR/pi/mass-kiosk.sh"
loginctl enable-linger "$USER" 2>/dev/null || true     # the server then starts at boot, before anyone is logged in
systemctl --user daemon-reload
systemctl --user enable --now mass.service
echo "Done. The server is running now, and at every boot; Chromium opens MASS full screen when the desktop starts."
echo "To see it now without restarting: $DIR/pi/mass-kiosk.sh      Server log: journalctl --user -u mass -f"
