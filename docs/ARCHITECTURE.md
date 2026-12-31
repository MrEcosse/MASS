# MASS architecture review and proposed structure

Status: 3 Nov 2026. The restructure, the cassettes (playlists), the settings (phone setup and display), volume
(mute, and IR amps through Home Assistant) and starting at boot on a Pi (`pi/install.sh`, in daily use on a Pi 5) are done;
grouping, more skins and a ready-made Pi image are not.

## Where it is now

The single-file prototype has been split into the layers below (core, sections, views, skins), with no
change to how it looks. Done so far:
- One record of what the player is doing (`core/player.js`), so playback survives switching tabs.
- Albums, playlists, podcasts, audiobooks and radio all load from Music Assistant, and are in use against a real
  server.
- Playlists are cassettes in an 80s tape deck: home-made (handwritten) or shop-bought (printed) by where they come
  from, in designs that vary per tape (`core/tapes.js`), turning reels and tape that winds through the playlist, a mechanical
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
3. ~~A setup screen: Music Assistant server, target player, other preferences.~~ Done (30 Oct 2026); grouping later.
4. ~~Optionally run a Sendspin player on the same Pi.~~ Done (4 Dec 2026): `pi/install.sh --player`.
5. Turning a new Pi 5 into a MASS display with as little technical skill as possible. The installer (`pi/install.sh`, 3 Dec 2026) does everything after flashing: Desktop Autologin and screen blanking off (raspi-config nonint), ddcutil + i2c-dev, the input and i2c groups, a udev rule ignoring the mouse half of touch screens that also present a mouse (found by a USB vendor:product with both ID_INPUT_TOUCHSCREEN and ID_INPUT_MOUSE), the user service, Chromium full screen and the black desktop; --dry-run, --user-only, --remove; tested by tests/test_install.py.
6. Other screens, such as an old tablet on the wall, served by MASS's server running as a Home Assistant add-on
   (see Other screens: Serving MASS from Home Assistant).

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
- **Where a playlist comes from** (`core/sources.js`): a playlist you made (editable, in Music Assistant or on a service) is a home-made tape with a handwritten label; one a service put together is shop-bought, with a printed label.
- **Each tape's design** (`core/tapes.js`, `tapeOf`), from the playlist's seed, so it never changes, and used for its
  spine, its cassette (`cassetteSVG`) and its inlay card alike:
  - *shop-bought*: printed in the cover's colours (look.js's palette from the artwork, cached like the CD spines'; a
    seeded palette without one), in one of three layouts (band, stripes, two-tone), or with a real single-image cover
    `slice` (the cover on the cassette and the inlay, a slice of it on the spine). The service is a round label with its
    initial, plus a made-up catalogue number.
  - *home-made* (and any playlist whose cover is a mosaic: `mosaic.scdn.co` or a collage): one of four blank-tape card
    designs (white, chrome, colour, silver) printed in the service's colour, no brand names; the title in a pen (biro,
    marker, felt-tip, pencil; a felt-tip in a mosaic's strongest colour sometimes); a real single-image cover cut out
    and stuck on. The shell (clear, black, cream, smoked) goes with the design.
  - *Music Assistant's own*: one house style in its blue.
  - Covers on the rack load as spines come into view (an IntersectionObserver); a newly found palette redraws that
    spine. The demo library marks which tapes have a generated cover or a mosaic (`demoArt`).
- (Shuffle used to spill the tape out of the deck; taken out, 5 Dec 2026.) Music Assistant's system playlists (random tracks, infinite mix...) are recognised by their builtin ids and show no track list, because the list Music Assistant gives isn't what plays.
- **An offline player** doesn't stop MASS: the library loads, the status line shows the player offline, and playback comes back when Music Assistant reports the player available again.

### 4. Skins (how it looks)
A skin is a folder of CSS plus optional artwork, applied to a view through named parts and CSS variables (`--cabinet`, `.knob`, `.preset-key`, `.dial-window`, `.spine`...). Skins change appearance only, never behaviour. So "60s car radio" is the dial view with chrome push-buttons, and "80s hi-fi" can skin both the dial (tuner) and the deck. Chosen per section in settings.

## Setup screen and settings

Built (30 Oct 2026), in two parts:

- **On a phone (QR code), for anything that needs typing or is set once:** the Music Assistant address and token
  (pasted: MASS never handles a password), which Music Assistant players this display may control, which one is
  "This device", sections on/off, the browse time, and an optional PIN for the display's settings. The page
  (`setup/index.html`) is served by `serve.py` to the network, and its API only answers with the one-time code from the
  QR code (30 minutes from last use; a new code replaces the old one). It is never sent the token back.
  A menu across the top jumps to each card. Everything to do with Home Assistant is optional, so it has pages of its
  own inside the same file: the main settings end with a one-line *Home Assistant set up* summary card; `#ha` holds the
  connection and a summary card each for `#volume` (IR amp volume) and `#room` (the Room page). A section shows only on
  the page named by its `data-page` (none: the main settings), and `UP` says which page each goes back up to; a page
  opened from its parent records that on its history entry, so the back link and the phone's Back agree. Everything
  stays in the one document, so choices not saved yet survive going back and forth. WHARP will be another page under
  `#ha`; a room using WHARP won't need IR amp volume, as WHARP handles the amp.
- **On the display (hold the gear), by touch:** which of the allowed players to control (switches live), sections
  on/off, browse time, clearing radio keys, the QR code again, and About. Locked by the PIN when one is set.
- **First start:** with no Music Assistant connection, the display shows the QR code full screen and carries on by
  itself once the phone has saved one.
- **Storage:** `serve.py` keeps `settings.json` next to itself (mode 0600, gitignored) and serves it only to the
  display (`/api/settings`). The display reports its players and connection back (`/api/report`) so the phone page can
  list them. It checks `/api/rev` every few seconds and follows changes made on the phone (a new connection reloads).
- **Upgrading:** a `config.js` from before, and radio keys kept in the browser, are moved into `settings.json` the first
  time. Started without `serve.py`, MASS still runs from `config.js`, with settings read-only.

### Speed on a Pi (3 Nov 2026)
Measured with the CPU slowed 4-6x in Chromium (a Pi 5 is slower than a PC). Jumping from A to S froze the screen for 3 to
4 seconds. Causes and fixes:
- **Gliding past every spine on the way** drew hundreds of spines in one animation. A long jump now goes straight to
  1500px short of the destination and glides the rest (`GLIDE` in `views/shelf.js`).
- **Fitting the text of a hundred spines at once** forced a layout per measurement. Now each spine is measured once, in a hidden
  one-spine shelf (measuring in place re-laid out the whole shelf each time), with a binary search for the size, a few
  milliseconds a frame, spines on screen first and the rest in the background from 4 seconds after start.
- **Colours from artwork** are kept in `localStorage` (`mass.pal.1`, keyed by the artwork's provider and path), applied
  before the first draw, and the rest of the library is worked out two at a time in the background.
- Result at 4x slower: worst frame about 0.3 s (was several seconds) and spines are already finished when you arrive. Still to do: measure on the real Pi.

### Volume (done 2 Nov 2026)
- **Through Music Assistant** (the default): volume and mute are Music Assistant's (`players/cmd/volume_set`,
  `players/cmd/volume_mute`, and `volume_level` / `volume_muted` from player events). An amp Home Assistant controls
  as a `media_player` (or `number` / `switch`) is linked to the player in Music Assistant's own player settings (its
  Home Assistant plugin), not in MASS, so MASS doesn't have to maintain or troubleshoot that link.
- **IR amp** (per player, chosen on the phone): volume up, volume down and a mute toggle, as Home Assistant scripts or
  buttons. `serve.py` holds the Home Assistant address and token and calls only those entities (`/api/amp`, display
  only); the browser never has the token. A script is called directly, so Home Assistant answers when it has finished;
  `core/amp.js` keeps one call in flight, saves up at most three presses, sends them one a call (or all at once as
  `steps` for a script that repeats itself), and forgets unsent ones on letting go. No level or mute state is shown.
- **Controls:** CD shelf: speaker = mute; with an IR amp, − / + with hold-to-ramp. Deck: "Level" = mute; with an IR
  amp the slider is a spring-loaded lever (rate by distance from the middle). Radio: tap the volume knob = mute (the
  dial dims); with an IR amp the knob turns endlessly, one step per 15°, and the dial flickers per step.

### Keeping up with the library (done 4 Nov 2026)
- MASS reads the library at start, then again on Music Assistant's `music_sync_completed` event (5 s later), on
  `media_item_added` / `media_item_deleted` for the kinds it shows (20 s later, batched), every hour (`?rescan=`), and
  on **Scan for new items** (Settings > Sections, or the phone page through `settings.scanAt`). It reads only Music
  Assistant's own database (`*/library_items`), so it never makes Music Assistant ask the services.
- Bulk syncs don't send per-item events (Music Assistant suppresses them), hence listening for the sync's end.
- A section only changes when something in it did (key, title, artist, episode count, artwork). Items MASS already has
  keep their colours, track lists and genres; a podcast with new episodes forgets its episode list. The active section
  waits while it is being browsed or was touched in the last 15 s (`?idle=`); the shelf keeps its place, and a playing
  item stays open. Sections that gain or lose all their items gain or lose their tab.

### The Room page (done 8 Nov 2026)
- **What:** the room's heating, lights and switches, scenes and scripts, and curtains and blinds, from Home Assistant, as
  a wall plate (`views/room.js`, `skins/wallplate/`). Heating left (a brass thermostat; an OFF…HEAT plate under it),
  switch plates and push buttons in the middle, windows right; empty parts aren't shown and the rest share the width.
- **Essentials, not everything:** limits per part (`ROOM_MAX`: heating 1, switches 10, scenes 8, covers 4), so the controls stay
  big; the phone greys out more once a part is full, and the README says to keep it to what you reach for from the display.
  Scenes go in a column of up to 5 (two for more), sized to clear the skirting board.
- **Set up on the phone only** (`settings.room`: `title`, `climate`, `switches`, `scenes`, `covers`; `names` (shorter names for chosen entities), `area` (the phone's area filter), `inverted` (covers whose motor runs
  the other way: `views/room.js` flips their state and position on the way in, and open/close and positions on the way out); `serve.py` refuses `room` from
  the display). The phone gets the choices from `GET /api/setup/ha?room=1`, with each entity's area and the areas in use.
- **Areas:** HA's REST API doesn't give areas, and its template API needs an admin user, so `serve.py` has a minimal
  websocket client (`ha_ws`) for `config/area_registry/list`, `config/device_registry/list` and
  `config/entity_registry/list` (none needs admin). An entity's area is its own, else its device's. If that fails the
  phone just has no area choice.
- **Through serve.py** (the HA token never reaches the browser): `GET /api/room/state` (the chosen entities, with a
  short list of attributes) and `POST /api/room/act {entity, service, data}`, both loopback-only. `ROOM_SERVICES` is the
  allow-list: climate `set_temperature`/`set_hvac_mode`; light `toggle`/`turn_on` (`brightness_pct`)/`turn_off`;
  switch, input_boolean, fan `toggle`; scene, script `turn_on`; cover `open_cover`/`close_cover`/`stop_cover`/
  `set_cover_position`. Data is checked and clamped.
- **Display:** opened from the switch icon beside the gear (body `data-room=on`; hidden in party mode). Polls every 2 s
  while open, shows a change at once and lets Home Assistant's next state confirm it; closes after 5 minutes idle.
- Later: an amp (power, input) on the same page; a choice of other wall finishes.

### The Sources page: a WHARP remote (built 23 Dec 2026)
- **What:** the display as a [WHARP](https://github.com/MrEcosse/wharp) remote for the room's AV system
  (`views/sources.js`, in `skins/wallplate/`): clock or thermostat · roller window over a push button per activity ·
  one control plate (volume and mute, then a layout: Smart TV, Streaming box, Disc player, Volume only, Music) · the
  Room page's scenes. A second skin is planned.
- **How:** MASS only sets the Activity Selector (`input_select.select_option`) and presses WHARP key names through the
  room's WHARP - Send Key script (`script.<name>` with `{key}`); serve.py allows only `WHARP_KEYS` and the activities'
  extra-button keys. A non-admin token can do both, and can read the selector's options, so the sources are automatic;
  it can't read which Device Mapper is behind an activity, so each activity's layout is chosen on the phone (guessed from
  its name) and extra buttons are labels on spare keys (`f12` down) that the user maps in the Device Mapper.
- **Volume:** a player's volume mode can be `wharp` (`core/amp.js` treats it like an IR amp: presses, no level), and the
  server presses `volume_up`, `volume_down` and `mute` through the script.
- **Not known:** the amp's mute state (so the mute lamp only flashes when pressed; it stayed lit at first, which was wrong once volume up unmuted the amp) and what a disc player is playing.

### Party mode (done 3 Nov 2026)
- **Source:** Music Assistant's Party plugin (`music_assistant/providers/party`). `party/url` gives the guests' join link
  (None while guest access is off), `party/player` the party's queue, `party/config` its name, QR text, badge colours and
  mode. Queue items carry `extra_attributes.party_guest` / `party_boosted`. An unknown command means no plugin.
- **On / off:** `core/party.js` asks every 30 s (`?partyCheck=`). On = guest access on (and the display's `party` setting,
  on by default). The party's queue is followed through its own queue events (`backend.watchParty`), so the display's own
  player isn't changed.
- **Lock:** while on, `body[data-party=on]` hides the tabs, letters, now-playing button and gear; the player button,
  browse timeout, follow-what-plays and keys do nothing. The phone page's "Show the jukebox during a party" is the
  escape when Music Assistant can't be reached.
- **Jukebox** (`views/jukebox.js`, `skins/jukebox/`): every moving part is its own layer and only moves or fades (record,
  arm, rays, bubbles, tube colours, glow, glint). The label colours come from the artwork (the spines' palette code and
  cache). The record changer runs on a song change; title strips are keyed by queue item id and slide to their places.
- Later: karaoke lyrics (the plugin's Karaoke Mode), silent-disco mode details, the jukebox's look for other screen sizes.

Still to do here:
- **Grouping** (left for later, 30 Oct 2026): only some players can be grouped with others. Music Assistant has
  temporary sync groups, permanent sync groups and universal groups; MASS should list existing groups and offer
  join/unjoin of compatible players, with the exact API checked against the server source when built.
- **Skin per section**, once there are alternatives to choose from; best chosen on the display, where you see it.
- **Screen sleep** (done 2 Dec 2026): `core/sleep.js`. After `settings.sleep.minutes` without a touch (never during a
  party; not while playing if `awakePlaying`), a black `#sleep` layer fades in over everything and, with `power`, the
  display asks `serve.py` (`POST /api/screen`, loopback only) to run `wlopm --off '*'`; the server finds the desktop's
  Wayland socket in `XDG_RUNTIME_DIR` itself, as it runs as a user service outside the desktop. The first touch is
  swallowed and only wakes it (`wlopm --on`); music starting also wakes it. `?sleep=<seconds>` for trying it out.
  With the output powered off, labwc gives a touch to no window (found on the Pi, 3 Dec 2026: only a key woke it), so
  `serve.py`'s `Waker` reads `/dev/input/event*` itself while the screen is off (read only, no grab; the user is in the
  `input` group) and on the first key, touch or mouse event switches the screen on and answers the page's long poll
  (`GET /api/screen/wait`). If no input device can be read, the screen isn't switched off at all (black only).
- **But** (3 Dec 2026, the RTK bar display): its touch controller disappears when the screen goes into power save, and
  didn't come back until the Pi was restarted. So the default (`settings.sleep.mode`) is now **dim**: black, with the
  backlight turned right down over DDC/CI (`ddcutil --bus N setvcp 10 0`, the bus found once with `detect --brief`; the
  level before is kept in `backlight.txt` and put back on waking). The picture carries on, so touch stays alive and the
  page itself hears the waking touch. `black` and `off` (wlopm, as above) are the other modes; `off` warns on the phone.
- Later: a sleep *schedule* (night hours), and a settings backup/restore on the phone page.
- **Touch sizes** (2 Dec 2026, first real touch screen): the A–Z letters are as tall as the section tabs (44 px, 30 px
  type), the Room page's switch icon is a 64x44 lozenge, and the icon buttons reach a little further than they look.

## Sendspin player on the same Pi

Built and run on the real Pi (4 Dec 2026), as an option of `pi/install.sh` (`--player`, or yes to its question; `--remove-player`).
- **The player:** the official Python `sendspin` daemon, set up as Sendspin's own systemd installer does (same `sendspin`
  user in the `audio` group, lingering; `uv tool install --python 3.13 sendspin`; the same `sendspin.service`), but
  without its questions, which read `/dev/tty` and so can't be answered by another script. Sendspin's own upgrade
  instructions therefore still apply.
- **The output:** the installer picks a sound card from `/proc/asound/cards`: one that isn't `vc4hdmi*` (a DAC HAT, USB)
  first, else the HDMI port the screen is on (`/sys/class/drm/card*-HDMI-A-n/status`). It writes an ALSA `plug` output
  `mass_player` in `/etc/alsa/conf.d/60-mass-player.conf` (`hw:CARD=<id>,DEV=0`, or `hdmi:CARD=vc4hdmi0,DEV=0`), and
  sets `audio_device: mass_player` in Sendspin's `settings-daemon.json` (other keys kept). Found on the real Pi: left to
  its default, Sendspin opens the Pi 5's HDMI audio, which only takes IEC958 frames (*Sample format not supported*); the
  plug output converts to whatever the card takes.
- **Volume:** the `sendspin` user has no PipeWire session, so Sendspin uses its own software volume (`player_volume`),
  which Music Assistant, and so MASS, sets. The card's own mixer (*Digital* on PCM512x boards) is set once, by hand.
- **Telling MASS:** the installer writes the player's name to `pi-player.txt` (gitignored); `serve.py` passes it to the
  phone page (`piPlayer`), which marks that player "this Pi" and suggests choosing it as This device until it is.
- Tested hardware: Waveshare PCM5122 Audio Board (A) on a Pi 5 (an ID EEPROM loads the `iqaudio-dacplus` overlay
  itself; the card is `IQaudIODAC`). Cooling: on the official case the HAT covers part of the fan; MASS and one stream
  are a light load, but the docs say how to check (`vcgencmd measure_temp`, `get_throttled`).
- Later: a choice of fixed level for an amp (the card's mixer at 0 dB, Sendspin's volume fixed), and asking the
  Sendspin player's id rather than matching by name.

### Branches (6 Dec 2026)
- `main` holds only released code (new installs, `git pull`); work and pull requests go to `dev`. `tools/release.sh
  X.Y.Z` releases from `dev`: names the changelog's *Next* section, sets `core/version.js`, merges into `main`, tags,
  creates the GitHub release, and brings `dev` level again (`tests/test_release.py`). A copy on any branch but `main`
  (`Updater.branch()`) doesn't offer or do release updates (About: *Following dev*). Instead Check now fetches the branch
  (`fetch_branch`: changes behind, their titles, whether the copy has its own changes or commits) and **Update from dev**
  (`pull`, action `pull`) fast-forwards to it through the same path as an update: selftest, restart, the display must
  come back (or it goes back by itself), and Go back. A dirty or diverged copy is left to `git pull`.

### Updates for the whole Pi (built 5 Dec 2026)
- **MASS** (`updates.Updater`, as before) can also update itself overnight (`settings.updates.auto.mass`): once a night
  between 03:00 and 05:00, with a fresh check, by the same tried-first-and-goes-back path as a tap. The night it tried
  is kept in `update.night`, as an update (or going back) restarts the server. The music carries on: it plays on the
  player, not the display.
- **Raspberry Pi OS and the player** are updated by `pi/mass-system`, a Python helper the installer copies to
  `/usr/local/lib/mass/mass-system` (root-owned, so MASS can't change it) and runs as root through
  `mass-system@<job>.service` (check, upgrade, sendspin, reboot, auto). A sudoers rule (`/etc/sudoers.d/mass-system`,
  checked with `visudo -c`) lets MASS's user run exactly `systemctl start --no-block mass-system@{check,upgrade,sendspin,reboot}.service`,
  and nothing else. The jobs run outside MASS, so they survive MASS (or Chromium) restarting under an OS update.
- What the helper finds and does goes in `/var/lib/mass/system.json` (0644): `os` (count and package names, from
  `apt-get -s full-upgrade` after `apt-get update`), `sendspin` (installed, from `uv tool list` as the sendspin user;
  latest, from PyPI's JSON), `reboot` (`/run/reboot-required`, or a newer kernel of the running kind in `/lib/modules`),
  `running` (job and pid; a dead pid isn't running), `last` (the result). `updates.System` reads it, and
  `/api/update` / `/api/setup/update` take `os-upgrade`, `player-update`, `reboot`, `system-check` (Check now starts a
  system check too). `/api/rev` has `restart`, which also lights the gear's dot.
- Upgrades use `apt-get -y -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold full-upgrade`, and
  finish a cut-off one first (`dpkg --configure -a`) if apt says so. One job at a time (a lock file); `auto` waits for it.
- **Overnight** (`mass-system-auto.timer`, 03:30 with up to 45 min random delay, `Persistent=true`): the auto job reads
  MASS's `settings.json` (its path is in the service) and does nothing if updates are off; otherwise it checks, and
  installs the OS's updates if `auto.os`, and the player's if `auto.sendspin`. It never restarts the Pi.
- The installer asks once ("Keep MASS, Raspberry Pi OS and the music player up to date by themselves, overnight?"),
  setting all three with `serve.py --auto-updates on|off`; `--auto-updates` / `--no-auto-updates` answer for it. The
  helper has a `VERSION`; an older installed one than the repo's shows "run the installer again" on the phone.
- Tests: `tests/test_system.py` (the helper, with stand-in apt-get, runuser and systemctl; and `updates.System`),
  `tests/test_update.py` (MASS overnight, with the clock moved), `tests/test_install.py` (the helper, units, rule, question).

## Making a new Pi into a MASS display

Two stages:

1. **Installer script (first).** User flashes Raspberry Pi OS with Raspberry Pi Imager (which already sets Wi-Fi, hostname and user), then runs one command. It installs the MASS files and local server as a service, sets up the Chromium kiosk to start at boot, sets the 2560x720 display mode and screen blanking, and optionally installs Sendspin. On first boot the display shows the QR-code setup.
2. **Ready-made image (later).** Build with `rpi-image-gen`, publish through a custom Raspberry Pi Imager repository (users point Imager at our repository URL, Imager's Wi-Fi/hostname options work if the image uses cloud-init), and possibly apply for listing in Imager's community section.
3. **Updates (agreed 3 Nov 2026; built 3 Dec 2026 in `updates.py`, as below, for git installs: the version is `core/version.js`, releases are made with `tools/release.sh`; checking is off by default; the first release is 0.5.0, a public preview, with 1.0.0 the launch).** Needs the repo public with proper GitHub releases.
   - *Check:* `serve.py` asks GitHub for the latest release about once a day, behind a "Check for updates" setting (it is the
     one thing besides Music Assistant MASS would talk to, so the README says so). A newer one shows a dot on the gear and
     "MASS 0.6 is available" with what changed. Nothing else happens on its own.
   - *Update on a tap* (behind the PIN if set; also on the phone setup page): download the release over HTTPS, check its
     checksum (signed releases later), unpack beside the running one (`releases/0.6`), switch a `current` link, restart the
     service; the display reloads through `/api/rev`. Offer "after this track" or "now".
   - *Safety:* if the new version doesn't answer within a minute or so, switch back by itself; keep the previous version for
     a "Go back" button; `settings.json` lives outside the code folders so an update never touches it. A `git clone` install
     uses the same button, fetching the release tag.
   - *The image itself:* a cut-down Raspberry Pi OS with Chromium in a minimal kiosk compositor (`cage` or a stripped labwc,
     so there is no desktop at all), MASS in `/opt/mass`, auto-login, display mode and blanking set, Sendspin optional,
     automatic security updates on. Built in a GitHub Action as a `.img.xz` per release.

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
- **Serving it:** a tablet can't run MASS's server (an iPad not at all; an Android tablet only through something like
  Termux, which is no way to ask people to set it up). It is served from somewhere else: see the next section.
- **Running it full screen:** "Add to Home screen" in Chrome, or a kiosk browser app (such as Fully Kiosk Browser,
  which many Home Assistant wall panels use). A proper installable app (PWA) needs `https`, which a plain local address
  doesn't have.
- **Player:** on a tablet "this device" would usually be another player (the tablet itself isn't a Music Assistant
  player unless it runs a Sendspin client), so the player picker matters more there.

### Serving MASS from Home Assistant (an add-on; roadmap, not scheduled; discussed 6 Nov 2026)
For screens that can't run the server (tablets), `serve.py` would run as a Home Assistant add-on, beside Music Assistant
(often an add-on itself). It is standard-library Python, so it fits an add-on container as it is. What changes:
- **Displays on other machines.** Today the display's private settings go only to a browser on the same machine
  (loopback). A tablet isn't: each display pairs once, by a code shown on it and confirmed on the phone setup page (as
  phone setup works now), and gets its own display key, revocable from the phone page. Loopback stays trusted, so a Pi
  with its own server works exactly as now.
- **Settings per display.** A kitchen tablet and a lounge Pi want different players and sections: `settings.json`
  gains a `displays` map (display id -> its own player, sections, browse time, radio keys, party setting), with the
  shared parts (Music Assistant server and token, Home Assistant, amps) kept once.
- **The Music Assistant token stays in the add-on.** The browser talks to Music Assistant through the add-on (a
  websocket and image pass-through) instead of directly with the token, so a token never reaches a tablet. This also
  avoids mixed-content and cross-origin problems.
- **No Home Assistant token for IR amps.** An add-on can call Home Assistant with the Supervisor's own token
  (`homeassistant_api: true`), so users needn't create one.
- **Where the pages open.** The phone setup page can sit in Home Assistant's sidebar (ingress). The display page uses
  the add-on's own port on the network, as ingress needs a Home Assistant login that a wall tablet shouldn't have.
- **Not every Home Assistant has add-ons** (only OS and Supervised installs): the same server would also be published
  as a plain Docker container.
- **On the tablet:** the tablet layout (above); a kiosk browser app (Fully Kiosk or similar) to stay full screen, awake
  and start at boot; older tablets' browsers are slow, so the warm-up work matters more.

**Bearing on the Pi set-up:** none now; the Pi keeps its own server, and nothing it does changes. To keep the door open:
`serve.py` stays standard-library and free of Pi-only assumptions; new settings are added so they can later move into
a per-display entry; the display only ever talks to its own server's `api/` (never to files or paths outside it). Later,
a Pi could also be just a screen for the add-on (no server of its own: a simpler Pi image), as an option.

## Folder layout (no build step: plain ES modules)

```
index.html
serve.py   MASS's server: files, settings.json, the phone setup page and its API
config.example.js                         (only for running without serve.py)
core/      app.js  player.js  amp.js  party.js  backend-ma.js  backend-demo.js  demo-data.js  config.js  settings.js  bus.js  util.js  sources.js  version.js
sections/  index.js                       (the list of sections)
views/     shelf.js  shelf.css  deck.js  dial.js  jukebox.js  room.js  look.js  settings.js
skins/     cd/  newsstand/  magazine/  paperback/  cassette/  valve-radio/  jukebox/  wallplate/  (later: car-radio-60s/  hifi-80s/)
styles/    base.css  settings.css
setup/     index.html                     (the phone setup page)
fonts/     the typefaces, served with MASS (Fontsource, SIL Open Font License)
vendor/    qrcode.js                      (QR codes; qrcode-generator, MIT)
tests/     mock_ma.py  mock_ha.py  test_serve.py  e2e_volume.py  e2e_albums.py  e2e_sections.py  e2e_live.py  e2e_playlists.py  e2e_empty.py  e2e_offline.py  e2e_settings.py  e2e_party.py  e2e_library.py  e2e_pause.py  e2e_radio_art.py  e2e_room.py
docs/      ARCHITECTURE.md  guide/ (a page per section, the Room page, party mode, setup and updating)  media/ (their animations and stills)
tools/     record_docs.py                 (makes docs/media from the demo library: mp4 2560x720, gif 960 wide, jpg still)
planned:   pi/install.sh
```

## Suggested order

1. ~~Put the project in a GitHub repository.~~ Done.
2. ~~Restructure into the layers above without changing the look.~~ Done, with radio, podcasts and audiobooks wired to Music Assistant.
3. ~~Local server, settings screen and player picker (needed for real use).~~ Done (30 Oct 2026); amp volume done (2 Nov 2026); grouping to follow.
4. ~~Try radio, podcasts and audiobooks on a real server; add playlists.~~ Done.
5. ~~Playlists and the cassette deck.~~ Done.
6. Skins.
7. ~~Start at boot on the Pi (`pi/install.sh`: a user service for the server, Chromium full screen on login).~~ Done (3 Nov 2026). Optional Sendspin player done (4 Dec 2026). Still to do: ready-made image later.
8. Later, not scheduled: wider 3840x1100 bar displays; a tablet layout, served from a Home Assistant add-on (see Other screens).

## Open questions
- (None open at the moment.)
