# MASS architecture review and proposed structure

Status: proposal, 29 Oct 2026. Nothing below is built yet.

## Where the prototype is today

- One file, `index.html`, about 1,360 lines, holding all HTML, CSS and JavaScript.
- Global state assumes a single shelf: `S` (open album, playing album, track, time), `albums` (whatever shelf is showing), `R` (radio).
- Sections were added by swapping the `albums` array (albums, podcasts, audiobooks) or by a separate module (radio). That is why switching tab stops playback: "what's playing" is stored as an index into the shelf on screen.
- The look of each section (CD, magazine, paperback, valve radio) is mixed into the same CSS and JS as the behaviour.
- Backend interface is album-shaped (`playAlbum`, `tracks`). Radio, podcasts and audiobooks are mock-only.
- Settings are a hand-edited `config.js` (server, token, player).

Verdict: good for finding the look and feel, not a good base for the roadmap. Restructure before adding cassettes, skins or settings.

## Roadmap items it has to carry

1. Playlists as cassettes, played in a cassette deck with turning reels and a mechanical counter.
2. Skins per section (e.g. 60s car radio, 1980s hi-fi).
3. A setup screen: Music Assistant server, target player, player grouping, other preferences.
4. Optionally run a Sendspin player on the same Pi.
5. Turning a new Pi 5 into a MASS display with as little technical skill as possible.

## Proposed structure

Four layers, each replaceable without touching the others.

### 1. Core: connection and one source of truth
- `MAClient`: the single websocket connection, auth, reconnect, command/response, events. The demo backend implements the same interface (keep it: it is what makes testing without a server possible).
- A media model for every kind of item: `{id, kind: album|playlist|podcast|audiobook|radio, title, subtitle, image, children: tracks|episodes|chapters}`.
- A player store: what the target player (or group) is playing, position, volume, queue, driven only by Music Assistant events. Views read from it; nothing else holds playback state.
- Result: the playing item can belong to any section, the now-playing button works across tabs, and switching tab no longer stops playback.

### 2. Sections (what you browse)
A small registry. Each section declares its data source, sort/grouping, which view it uses, and its default skin.

| Section    | Data from Music Assistant | View   | Default skin |
|------------|---------------------------|--------|--------------|
| Albums     | library albums            | shelf  | CD case      |
| Playlists  | library playlists         | shelf → deck | cassette |
| Podcasts   | library podcasts          | shelf  | magazine     |
| Audiobooks | library audiobooks        | shelf  | paperback    |
| Radio      | library radio stations    | dial   | valve radio  |

Adding a section is mostly configuration. Sections can be switched on/off in settings.

### 3. Views (how you interact)
Only three interaction models are needed:
- **Shelf**: spines that open in place to a cover and a list (exists).
- **Dial**: tuning scale, needle, presets, knobs (exists).
- **Deck** (new): a playlist opens into a cassette deck. Reel sizes and the counter are computed from position in the playlist (elapsed vs total), so they stay correct after a seek or a skip.

### 4. Skins (how it looks)
A skin is a folder of CSS plus optional artwork, applied to a view through named parts and CSS variables (`--cabinet`, `.knob`, `.preset-key`, `.dial-window`, `.spine`...). Skins change appearance only, never behaviour. So "60s car radio" is the dial view with chrome push-buttons, and "80s hi-fi" can skin both the dial (tuner) and the deck. Chosen per section in settings.

## Setup screen and settings

- Open it from the bottom strip (a small gear, or long-press on the status text) so it can't be hit by accident.
- Contents: Music Assistant server, target player, grouping, sections on/off, skin per section, radio preset keys, browse timeout, screen sleep schedule.
- Typing a URL and a token on a 2560x720 touch bar is painful. Instead, the Pi shows a QR code that opens a setup page on a phone (`http://mass.local:8000/setup`), protected by a short pairing code shown on the display.
- Grouping: Music Assistant has temporary sync groups (join/unjoin compatible players while playing), permanent sync groups and universal groups (set up in MA). MASS should list existing groups as targets and offer join/unjoin of compatible players. Exact API command names to be checked against the server source when built.
- Settings are stored by a small local server on the Pi (a `settings.json`), not only in the browser, so they survive a kiosk profile reset and replace `config.js`. The token is held there rather than in a file served to the page.

## Sendspin player on the same Pi

- Feasible. The official `sendspin` package (v9.1.0, 27 Oct 2026) has ARM64 Linux wheels, a daemon mode with a systemd installer, and needs Music Assistant 2.10.7 or newer. A Python audio daemon is light next to Chromium in kiosk mode; the Pi 5 should handle both, to be confirmed on the hardware.
- Catch: the Pi 5 has no analogue audio jack. Audio has to go over HDMI (only useful if the bar display has speakers), a USB DAC, or an I2S DAC HAT.
- Benefit: if Sendspin is installed, MASS can default to "this display" as its player, which simplifies setup.

## Making a new Pi into a MASS display

Two stages:

1. **Installer script (first).** User flashes Raspberry Pi OS with Raspberry Pi Imager (which already sets Wi-Fi, hostname and user), then runs one command. It installs the MASS files and local server as a service, sets up the Chromium kiosk to start at boot, sets the 2560x720 display mode and screen blanking, and optionally installs Sendspin. On first boot the display shows the QR-code setup.
2. **Ready-made image (later).** Build with `rpi-image-gen`, publish through a custom Raspberry Pi Imager repository (users point Imager at our repository URL, Imager's Wi-Fi/hostname options work if the image uses cloud-init), and possibly apply for listing in Imager's community section.
3. **Updates:** an "update available" notice in settings, pulling tagged releases from GitHub.

## Proposed folder layout (no build step: plain ES modules)

```
mass/
  index.html
  core/      ma-client.js  demo-backend.js  store.js  model.js
  sections/  albums.js  playlists.js  podcasts.js  audiobooks.js  radio.js
  views/     shelf.js  dial.js  deck.js
  skins/     cd/  magazine/  paperback/  valve-radio/  cassette/  (later: car-radio-60s/  hifi-80s/)
  setup/     setup.html  setup.js
  server/    mass_server.py      (serves files, settings API, pairing)
  pi/        install.sh  kiosk/  image/   (rpi-image-gen config later)
  tests/     mock_ma.py  e2e/
```

## Suggested order

1. Put the project in a GitHub repository (the installer needs one anyway).
2. Restructure into the layers above without changing the look; the existing Playwright tests check nothing regresses.
3. Local server, settings screen and player picker (needed for real use).
4. Wire real Music Assistant data for radio, podcasts, audiobooks and playlists (verify each API call against the server source).
5. Playlists and the cassette deck.
6. Skins.
7. Pi installer with optional Sendspin; ready-made image later.

## Open questions
- Does the bar display have speakers, or will audio go to a USB DAC / HAT?
- Should MASS control only "its" player, or any player in the house?
- Public project (GitHub, others install it) or personal?
