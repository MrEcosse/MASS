[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# For developers: the code, the tests and the URL options

MASS is plain files: HTML, CSS and JavaScript modules with no build step and no framework, and a small Python server,
`serve.py`, that uses only Python's standard library. Edit a file, refresh the browser, and you see the change.

## How the code is organised
See [docs/ARCHITECTURE.md](../ARCHITECTURE.md) for the reasoning and the roadmap, including later plans for other screens (an old
tablet on the wall, served by MASS running as a Home Assistant add-on).

| Folder | What's in it |
|---|---|
| `serve.py` | MASS's server: hands its files to the browser, keeps the settings (`settings.json`), serves the phone setup page |
| `setup/` | The phone setup page |
| `vendor/` | The QR code generator (qrcode-generator, MIT licence) |
| `core/` | `app.js` (start-up, section switch, bottom strip), `player.js` (the one record of what the player is doing, and the playback actions), `amp.js` (volume and mute, through Music Assistant or an IR amp), `party.js` (Music Assistant's Party plugin), `backend-ma.js` (Music Assistant websocket), `backend-demo.js` + `demo-data.js` (the demo library), `config.js`, `bus.js`, `util.js` |
| `sections/` | The list of sections: what each shows, which view and skin it uses, how it's sorted |
| `views/` | How you interact: `shelf.js` (spines that open), `deck.js` (cassette deck) and `dial.js` (tuning dial), `jukebox.js` (party mode), `room.js` (the Room page), plus `look.js` (generated colours and spine styles) |
| `skins/` | How each view looks: `cd`, `newsstand` (podcasts), `paperback`, `valve-radio`, `jukebox`, `wallplate` (the Room page), and `magazine` (the earlier podcast spines, kept as an alternative): a stylesheet and, for shelf skins, generated covers |
| `styles/` | The stage, bottom strip and messages |
| `assets/` | The start-up animation (`startup.svg`) and the MASS logo (`mass-logo.svg`, and `mass-logo-wide.svg` for headers), each also in a version for light backgrounds (`-light.svg`: dark lettering); `mass-logo-readme.png`, the logo on a dark plate for the README (a PNG, as the GitHub app shows no SVGs) |
| `fonts/` | The typefaces, served with MASS (from Fontsource, SIL Open Font License) |
| `pi/` | Start at boot on a Raspberry Pi: `install.sh`, the server's service file and the full-screen Chromium script |
| `tests/` | A mock Music Assistant server, a pretend Home Assistant, and end-to-end tests |
| `tools/` | `record_docs.py`: makes the animations and stills in `docs/media/` for the guide pages in `docs/guide/` |

## URL options
For trying things out and for the tests, MASS takes some options after `?` in its address (join several with `&`, as in
`http://localhost:8000/?demo&section=radio`):

`?demo` demo library · `?speed=10` faster demo playback · `?browse=5` seconds before a browsed item goes back (default 30) ·
`?section=podcasts` start on a section (`albums`, `playlists`, `podcasts`, `audiobooks`, `radio`) · `?open=12` open item 12 of it ·
`?tune=3` tune station 3 (with `?section=radio`) · `?party` a pretend party (with `?demo`) · `?partyCheck=5` seconds between checks for a party (default 30) · `?rescan=600` seconds between library checks (default 3600).

## Tests
Needs Python with `aiohttp` and `playwright`:

```
python3 tests/mock_ma.py 8097 &
python3 tests/e2e_albums.py 8097      # browsing, playing, the now-playing button, the browse timeout, remote playback
python3 tests/e2e_sections.py 8097    # radio, podcasts, audiobooks, switching sections
python3 tests/e2e_live.py 8097        # now-playing and time come only from the server
python3 tests/e2e_playlists.py 8097   # the cassette deck
python3 tests/e2e_warmup.py 8097      # the background colours and text fitting, the kept colours, long jumps along the shelf
python3 tests/e2e_volume.py 8097      # mute, and an IR amp (starts serve.py and a pretend Home Assistant, tests/mock_ha.py)
python3 tests/e2e_library.py 8097    # new library items show up by themselves, and Scan for new items
python3 tests/e2e_pause.py 8097      # a paused album stays out (even after Music Assistant stops it), a tapped track starts at once
python3 tests/e2e_room.py 8097       # the Room page (starts serve.py and a pretend Home Assistant)
python3 tests/e2e_radio_art.py 8097  # a radio stream's artwork for the song playing
python3 tests/e2e_sleep.py 8097      # screen sleep and waking (starts serve.py, with a pretend wlopm)
python3 tests/e2e_drag.py 8097       # long lists dragged up and down, by touch and by a touch screen that arrives as a mouse
python3 tests/test_install.py         # pi/install.sh in a pretend Pi (stand-ins for sudo, raspi-config, udevadm...)
python3 tests/test_system.py          # pi/mass-system (Raspberry Pi OS and player updates) with stand-ins for apt-get and systemctl
python3 tests/test_update.py          # MASS's own updates with real git: update, go back, a broken release, going back by itself
python3 tests/test_release.py         # tools/release.sh with real git: dev into main, the tag, the release notes
# party mode (a mock with the Party plugin): python3 tests/mock_ma.py 8095 party &  then  python3 tests/e2e_party.py 8095
python3 tests/test_serve.py           # serve.py: what the display and other devices on the network may do
# the settings, first-run phone setup and PIN (a mock with more players):
# python3 tests/mock_ma.py 8096 players &  then  python3 tests/e2e_settings.py 8096
# the player switched off at start (a separate mock):
# python3 tests/mock_ma.py 8099 offline &  then  python3 tests/e2e_offline.py 8099
# sections with nothing in them are hidden (start a mock with empty sections first):
# python3 tests/mock_ma.py 8098 audiobooks podcasts &  then  python3 tests/e2e_empty.py 8098
```

Restart the mock between runs (it keeps its playback state).

## The documentation's animations
`tools/record_docs.py` records the animations and stills in `docs/media/` from MASS itself, in the demo library (and with
`serve.py` and the pretend Home Assistant for the Room page). Run it again after the look of a section changes:
`python3 tools/record_docs.py` for all of them, or name some, such as `python3 tools/record_docs.py radio room`. It needs
`playwright` and `ffmpeg`. The pictures of the settings in [the phone setup page](phone-setup.md) come from
`python3 tools/shoot_settings.py`.

## Branches, releases and updates

**Two branches.** `main` only ever holds released code: it's what new installs (`git clone`), `git pull` and the GitHub
page get. Work goes to **`dev`**: pull requests are made against `dev`, and a test display can follow it (below). A
release brings `dev` into `main`.

A release is a git tag `vX.Y.Z` on `main`, with a GitHub release whose notes are the version's section of `CHANGELOG.md`.
Through the work, what changed goes under `## Next (not released yet)` at the top of `CHANGELOG.md`, on `dev`.

**With one command**, on `dev`, with everything committed: `tools/release.sh 1.0.1`. It names the *Next* section
`## 1.0.1 (today's date)`, sets `core/version.js`, checks both (`tools/check_version.py`) and that MASS starts
(`serve.py --selftest`), commits on `dev`, merges `dev` into `main`, tags `v1.0.1`, creates the GitHub release (`gh`),
and brings `dev` level with `main` again. (It needs the GitHub CLI, signed in, and the right to push to `main`.)

**Or on the GitHub website**, by hand:
1. Switch to the **`dev`** branch (the branch menu above the files). In `CHANGELOG.md`, rename `## Next (not released
   yet)` to `## 1.0.1 (date)`; in `core/version.js`, set the same number: `export const VERSION = '1.0.1';` (three
   numbers, no `v`). Commit both to `dev`.
2. *Pull requests* › *New pull request*: base **`main`**, compare **`dev`**. Merge it.
3. *Releases* › *Draft a new release*: tag `v1.0.1` (the same number with a `v`), target **`main`**, title `MASS 1.0.1`,
   the changelog section as the notes, label *None* (not a pre-release), and *Set as the latest release*.

The version number in step 1 is the easy one to miss: a release whose `core/version.js` still has the old number calls
itself the old version. Three things catch it:
- **GitHub checks** each change to `main` and `dev`, each pull request and each release
  (`.github/workflows/version-check.yml`, running `tools/check_version.py`): `core/version.js` has to match the newest
  version in `CHANGELOG.md` (a *Next* section above it is fine), and a release's tag. A failure shows as a red cross,
  and GitHub emails you. `python3 tools/check_version.py v1.0.1` checks the same before you make the release.
- **Displays refuse it**: before updating, MASS reads the release's own `core/version.js`, and if it isn't the
  release's number, it stays where it is and says why, rather than updating and then going back by itself.
- If one slips out anyway, release the next number with it set, rather than moving the tag.

**A test display on `dev`:** on the display, *About*, tap the big logo seven times and choose **Follow dev** (see
[Updating MASS](updates.md#trying-the-latest-work-dev)); or by hand, `cd ~/mass && git fetch origin && git switch dev &&
systemctl --user restart mass`. Either way, from then on, *About* (and the phone page's *Updates*) says *Following dev*, and **Check now** shows how many new changes
there are on `dev`, by their titles, with a dot on the gear. **Update from dev** brings it up to date, as `git pull`
would, with the same care as a release update: the new code has to start first, the display has to come back on it (or
MASS goes back by itself), and **Go back to before the update** undoes it. A copy with changes made on the Pi itself, or
commits of its own, is left alone (update it with `git pull`). It never updates itself overnight, and doesn't offer the
releases, which would take it back to the last one. Back to the releases: **Back to the releases** on *About*, or
`git switch main && git pull && systemctl --user restart mass`. (Switching from *About* is `Updater.follow` in
`updates.py`: it fetches the branch, checks it out as a local branch tracking GitHub's, and goes back to the branch it
was on if the display doesn't come back.)

How a display updates is in `updates.py`: it asks `https://api.github.com/repos/MrEcosse/MASS/releases/latest`, compares
the tag with `core/version.js`, and on *Update* does `git fetch --tags` and moves its branch to the tag, runs the new
version once with `--selftest`, then restarts in place (`os.execv`). The display reloads when `/api/rev` names another
version; until the display reports in on the new version, `update.json` says *pending*, and after
`MASS_UPDATE_CONFIRM` seconds (150) MASS goes back by itself.
