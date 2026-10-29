# MASS: Music Assistant Shelf Selector

A 2560x720 album shelf for a Raspberry Pi with a bar touch display, driven by Music Assistant.
Tap an album on the shelf and it swings open to the cover and track list. Tapping only browses; music starts when you press
play or tap a track. Whatever Music Assistant is playing on the chosen player opens on the shelf by itself
(playing from your phone works too), and a button along the bottom jumps back to the playing album while you browse.
A browsed album that isn't played goes back after 30 seconds without a touch: to the playing album, or back onto
the shelf if nothing is playing. "Stop & shelve" on the playing album stops the music; "Shelve" on a browsed album doesn't.

## Podcasts and audiobooks
Each has its own tab on the same shelf. Podcasts look like glossy magazines (a coloured masthead block, a numbered issue at the foot,
and a magazine-style cover built from the latest episode titles). Audiobooks look like paperbacks (accent bands top and bottom,
creased edges, a framed cover). Tap one to open it: podcasts list their episodes newest first, audiobooks list their chapters in order,
and the list scrolls for more. Switching between Albums, Podcasts, Audiobooks and Radio stops whatever was playing.
The shows and books are **mock data** for now; Music Assistant podcasts and audiobooks are not wired up yet.
Test with `?podcasts` / `?pod=3` and `?audiobooks` / `?book=3`.

## Radio (valve radio mode)
The Albums / Radio switch is at the bottom left. Radio is styled as a valve radio: a glowing tuning scale with the stations
printed on it, a tuning knob (drag it), a volume knob (drag it), and piano-key presets along the bottom with an Off key.
Press a key and the needle swings to that station. Or drag the dial and rest on a station: it snaps, then tunes in after
about a second. Tuning a station stops any album that was playing. The stations are **mock data** for now and the dial is
demo-only; Music Assistant radio stations are not wired up yet.
Test with `?radio` (start on the radio) and `?tune=3`.

## Files
- `index.html`        the whole app (no build step)
- `config.example.js` copy to `config.js` and fill in (older `config.js` files using `SPINE_CONFIG` still work). Without `config.js` the shelf runs a demo library.

## Setup on the Pi
1. In Music Assistant (add-on web UI), open your profile and create a long-lived token.
2. Copy the folder to the Pi, e.g. `~/mass`, then `cp config.example.js config.js` and edit:
   `server` (the Home Assistant host, port 8095), `token`, and optionally `player_id`.
3. Serve it locally (bound to localhost so the token isn't exposed on your network):
   `python3 -m http.server 8000 --bind 127.0.0.1 --directory ~/mass`
4. Open it full screen:
   `chromium-browser --kiosk --noerrdialogs --disable-infobars http://localhost:8000`
   (the binary may be called `chromium` on newer Raspberry Pi OS).
5. Run steps 3 and 4 at boot (a systemd service for the server, and an autostart entry for Chromium).

## Display
If the panel doesn't come up as 2560x720, set the mode in Raspberry Pi OS display settings,
or add a custom `video=HDMI-A-1:2560x720@60` entry to `/boot/firmware/cmdline.txt`.

## Test options (add to the URL)
`?demo` force the demo library, `?speed=10` faster demo playback, `?open=12` open an album on load,
`?browse=5` seconds before a browsed album goes back (default 30).

## Tested / not tested
Tested in a desktop browser against a mock server that follows the Music Assistant client's
command and message shapes (login, paged library, album tracks, queue events, play/pause/next/seek/volume,
playback started from elsewhere). Not yet tested against a real server, a Pi, or a touch panel.
