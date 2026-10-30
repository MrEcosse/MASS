# MASS architecture review and proposed structure

Status: 30 Oct 2026. The restructure and the cassettes (playlists) are done; the setup screen, more skins and the Pi
installer are not.

## Where it is now

The single-file prototype has been split into the layers below (core, sections, views, skins), with no
change to how it looks. Done so far:
- One record of what the player is doing (`core/player.js`), so playback survives switching tabs.
- Albums, playlists, podcasts, audiobooks and radio all load from Music Assistant, and are in use against a real
  server.
- Playlists are cassettes in an 80s tape deck: home-made (handwritten) or shop-bought (printed) by where they come
  from, the case in the service's colour, turning reels and tape that winds through the playlist, a mechanical
  counter, simulated VU meters, a play LED, and a shuffle key that shows the shuffled order.
- Views: shelf, deck and dial. Skins: cd, newsstand, magazine, paperback, cassette, valve-radio.
- The display carries on when its player is offline, and serves its own fonts (no internet requests).

## Decisions so far
- Public project: others will install it, so setup must be simple and documented.
- The display controls one player at a time, but it can be any Music Assistant player.
- Audio output is the user's choice of DAC and quality, with either a fixed output (into an amp) or a
  variable one (speakers on the display). This matters for the Sendspin option and for which volume
  control MASS shows.

## Roadmap items it has to carry

1. ~~Playlists as cassettes, played in a cassette deck with turning reels and a mechanical counter.~~ Done (30 Oct 2026).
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
- **Deck** (new): a playlist opens into a cassette deck. Reel sizes and the counter are computed from position in the playlist (elapsed vs total), so they stay correct after a seek or a skip. With shuffle on, or for Music Assistant's own system playlists, the reels follow the place in the play queue instead.
- **Where a playlist comes from** (`core/sources.js`): a playlist you made (editable, in Music Assistant or on a service) is a home-made tape with a handwritten label; one a service put together is shop-bought, with a printed label. The case is the service's colour. Music Assistant's system playlists (random tracks, infinite mix...) are recognised by their builtin ids and show no track list, because the list Music Assistant gives isn't what plays.
- **An offline player** doesn't stop MASS: the library loads, the status line shows the player offline, and playback comes back when Music Assistant reports the player available again.

### 4. Skins (how it looks)
A skin is a folder of CSS plus optional artwork, applied to a view through named parts and CSS variables (`--cabinet`, `.knob`, `.preset-key`, `.dial-window`, `.spine`...). Skins change appearance only, never behaviour. So "60s car radio" is the dial view with chrome push-buttons, and "80s hi-fi" can skin both the dial (tuner) and the deck. Chosen per section in settings.

## Setup screen and settings

- Open it from the bottom strip (a small gear, or long-press on the status text) so it can't be hit by accident.
- Contents: Music Assistant server, target player, grouping, sections on/off, skin per section, radio preset keys, browse timeout, screen sleep schedule.
- **Volume:** choose *variable* (MASS's volume controls drive the Music Assistant player) or *fixed* (the player
  outputs at a fixed level). With fixed output, optionally pick a Home Assistant entity (an amp's `media_player`)
  and MASS's volume controls drive that instead.
- **Home Assistant connection:** MASS talks to Home Assistant directly (decided 29 Oct 2026), because Music
  Assistant is unlikely to know about an external amp. Settings hold the Home Assistant URL and a long-lived token
  (separate from the Music Assistant one), list the `media_player` entities to pick the amp from, and MASS sets
  its volume (and mute) through Home Assistant's websocket API. To check when built: that a browser page served
  from the Pi can open Home Assistant's websocket with a token, as other wall-panel dashboards do.
- **This device:** when Sendspin is installed on the Pi, its player is tied to MASS by the name the installer gives it
  (stored in the settings), and the player list shows it as "This device" rather than its raw name.
- **Radio preset keys:** pick up to seven stations for the keys; every station stays on the dial (for now `radio_presets`
  in `config.js`).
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

## Other screens (roadmap, not scheduled)

### Wider bar displays: 3840x1100 (14")
- **Feasible on a Pi 5, to be confirmed on hardware.** The Pi 5 drives two 4K60 outputs. 3840x1100 is half the pixels of
  4K (4.2 against 8.3 million), and at 60 Hz needs a pixel clock of about 280 MHz, well inside HDMI 2.0. The risk is the
  panel's own timings: bar panels often use unusual modes that may need a custom mode line, as 2560x720 sometimes does.
- **No layout change needed.** The shape is almost the same as 2560x720 (3.49:1 against 3.56:1). The neat way to run it is
  to have Chromium scale by 1.5 (`--force-device-scale-factor=1.5`): the page then sees a 2560x733 screen, the layout is
  unchanged, and text and artwork are drawn at full resolution instead of being enlarged.
- **What to watch:** about 2.3 times the pixels to draw. The things that could struggle are animations over large areas:
  a spine swinging open, the glow behind an open item, the cassette deck's reels and meters, and large shadows and
  gradient masks. Test on the hardware with Chromium's GPU acceleration on. A Sendspin player alongside adds little.
- Artwork: ask Music Assistant's image proxy for the next size up (1024 instead of 600 for an open cover).

### Android tablets
- **The same project, not a new one.** MASS is a web page, so it already opens in a tablet's browser, but today it
  would show the 2560x720 stage letterboxed in a third of the screen. What a tablet needs is a second **layout** of the
  same parts: the shelf (or rack, or dial) across the top and a large now-playing panel below (big cover, controls, track
  list). In portrait the shelf might show fewer spines, larger. The core (player store, Music Assistant backend, sections,
  skins) doesn't change; the work is in `app.js` (choosing a layout by screen shape) and the views (the open item drawn in
  the bottom panel instead of inside the shelf).
- **Serving it:** a tablet has no MASS server of its own. MASS would be served to it from somewhere on the network:
  the Pi's local server, or a Home Assistant add-on. That means `config.js` can't hold the token (it would be readable
  by anyone on the network): each device enters or pairs its own token in the settings page, kept on that device. This
  ties in with the settings work above.
- **Running it full screen:** "Add to Home screen" in Chrome, or a kiosk browser app (such as Fully Kiosk Browser,
  which many Home Assistant wall panels use). A proper installable app (PWA) needs `https`, which a plain local address
  doesn't have.
- **Player:** on a tablet "this device" would usually be another player (the tablet itself isn't a Music Assistant
  player unless it runs a Sendspin client), so the player picker matters more there.

## Folder layout (no build step: plain ES modules)

```
index.html
config.example.js
core/      app.js  player.js  backend-ma.js  backend-demo.js  demo-data.js  config.js  bus.js  util.js  sources.js
sections/  index.js                       (the list of sections)
views/     shelf.js  shelf.css  deck.js  dial.js  look.js
skins/     cd/  newsstand/  magazine/  paperback/  cassette/  valve-radio/   (later: car-radio-60s/  hifi-80s/)
styles/    base.css
fonts/     the typefaces, served with MASS (Fontsource, SIL Open Font License)
tests/     mock_ma.py  e2e_albums.py  e2e_sections.py
planned:   setup/   server/mass_server.py   pi/install.sh
```

## Suggested order

1. ~~Put the project in a GitHub repository.~~ Done.
2. ~~Restructure into the layers above without changing the look.~~ Done, with radio, podcasts and audiobooks wired to Music Assistant.
3. Local server, settings screen and player picker (needed for real use).
4. ~~Try radio, podcasts and audiobooks on a real server; add playlists.~~ Done.
5. ~~Playlists and the cassette deck.~~ Done.
6. Skins.
7. Pi installer with optional Sendspin; ready-made image later.
8. Later, not scheduled: wider 3840x1100 bar displays; a tablet layout (see Other screens).

## Open questions
- (None open at the moment.)
