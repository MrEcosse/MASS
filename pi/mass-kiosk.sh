#!/bin/bash
# Opens MASS full screen in Chromium, once MASS's server answers (it starts at the same time as the desktop).
#   MASS_URL=http://127.0.0.1:8000/ pi/mass-kiosk.sh      another address, if serve.py uses another port
URL="${MASS_URL:-http://127.0.0.1:8000/}"
for _ in $(seq 60); do curl -fs -o /dev/null "$URL" && break; sleep 1; done
# and once the network can reach other computers (an IPv4 route: up to 60 s more), so MASS doesn't start by saying Music
# Assistant is out of reach. A PC's Debian brings a cable up after the desktop has started, and a router's IPv6 address
# often comes first, before the IPv4 one that reaches Music Assistant
for _ in $(seq 60); do ip -4 route show default 2>/dev/null | grep -q . && break; sleep 1; done
BROWSER="$(command -v chromium || command -v chromium-browser)"
# --password-store=basic: no keyring password to type at every boot (MASS keeps nothing in the browser's passwords)
# the two crash flags: no "Restore pages?" bubble after the power was pulled
# --ozone-platform-hint=auto: draw with Wayland when the desktop is Wayland (labwc), as on a PC's plain Chromium
exec "$BROWSER" --kiosk --ozone-platform-hint=auto --noerrdialogs --disable-infobars --no-first-run --password-store=basic \
  --disable-session-crashed-bubble --hide-crash-restore-bubble "$URL"
