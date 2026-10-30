# MASS: Music Assistant Shelf Selector

A front end for [Music Assistant](https://music-assistant.io) on a 2560x720 bar touch display, built for a
Raspberry Pi 5. Your library is shown as things on a shelf: albums as CD spines, playlists as cassettes played in an 80s tape deck, podcasts as magazines on a newsstand rack,
audiobooks as paperbacks, and radio stations on the dial of a valve radio.

> Status (30 Oct 2026): early, but in daily use. Albums, playlists (the cassette deck), podcasts, audiobooks and
> radio all work with a real Music Assistant server. There is no setup screen yet (settings go in `config.js`), and
> no Pi installer.

## What it does
- **Album spines** end in a colour bar for each source the album is on (light blue Music Assistant, green Spotify, grey
  local files…) and the audio quality of the best copy, such as FLAC 24/96 or OGG 320.
- **Albums, Podcasts, Audiobooks:** tap a spine and it swings open to the cover and its list (tracks,
  episodes newest first, or chapters). Tapping only browses; music starts from the play button, the cover,
  or a row. Podcast skip buttons go back 15 s / forward 30 s; audiobook skip buttons move between chapters,
  and an audiobook resumes where you left it.
- **Playlists:** cassette cases in a rack beside a silver 80s tape deck. Playlists you made are home-made tapes with
  handwritten labels; ones from a music service are shop-bought, with printed labels and a printed inlay card. The colour of
  the case says which service it's from (light blue for Music Assistant, green for Spotify, and so on). Music Assistant's own
  random and mix playlists show only what's playing now, not a track list, since they pick tracks as they go. Tap a case and the cassette goes into the
  deck, with its handwritten label, and the inlay card beside the deck lists the tracks; nothing plays until you press
  Play (or tap a track). The mechanical counter shows minutes and seconds of the current track, the hubs turn and the
  tape moves from one reel to the other through the playlist, and the VU meters move while it plays (simulated: MASS
  doesn't receive the audio). The red LED is lit while it plays. Shuffle (impossible on a real cassette, so the tape spills
  out when you press it) turns Music Assistant's shuffle on and off. While shuffled, the inlay card (and an album's track list) shows the tracks in the
  order they will actually play. Eject stops the tape and puts it back on the rack.
- **Radio:** a valve radio. Every station is printed along a glowing tuning scale. Drag the dial (or the tuning
  knob) and rest on a station to tune in, tap a station's name, or press one of seven preset keys. To save a station on a key, tune to it and hold the key down for a moment;
  empty keys are blank. Saved keys are kept in the browser on this display (they'll move to the settings page). The plate shows the station's logo and what it says is
  on now; a green magic-eye tuning indicator closes as the needle comes onto a station. Off stops it.
- **One player, any section:** whatever the player is doing is shown wherever it came from. Switching tabs
  doesn't stop playback, and the button in the bottom strip jumps back to what's playing. Something started
  from your phone shows up by itself, unless you're in the middle of browsing.
- A browsed item that isn't played goes back after 30 seconds without a touch.
- **Player switched off?** The shelves still load. The status line (bottom right) shows the player as offline, and it comes
  back by itself when Music Assistant sees the player again.

## Try it on a PC
MASS is a set of plain files with no build step, but browsers only run its modules over http, so serve the folder
with the small server that comes with it:

```
python3 serve.py
```

(`python3 -m http.server 8000 --bind 127.0.0.1` works too, but the browser may then keep old copies of MASS's files
after an update, so you see a mix of new and old until you clear its cache. `serve.py` makes it check for newer files.)

Then open `http://localhost:8000/?demo` for the demo library, or create `config.js` (below) and open
`http://localhost:8000/` for your own Music Assistant.

## Connect to Music Assistant
1. In Music Assistant, open your profile and create a long-lived token.
2. `cp config.example.js config.js` and fill in `server` (e.g. `http://homeassistant.local:8095`), `token`,
   and optionally `player_id` (otherwise the player that's playing, or the first available one, is used).
   `config.js` is ignored by git, so your token isn't committed.

### Recommended: import album tracks from streaming services
By default, when Music Assistant adds an album from a streaming service such as Spotify to your library, it imports only
the album, not its tracks. Every time that album is opened or played, Music Assistant then has to ask the service for
the track list. Services limit how often Music Assistant may ask, and when the limit is reached Music Assistant waits
(up to a couple of minutes at a time) before trying again. In MASS the album opens with "Getting the tracks…" and is slow
to start; in Music Assistant's own screens it keeps loading.

To avoid this, in Music Assistant open **Settings → Providers**, open the streaming service (e.g. Spotify), and set
**Import album tracks** so the tracks are imported along with the album. The tracks are then in your library, the album
opens straight away, and it starts playing without waiting on the service.

## Privacy and security
MASS is a web page that runs in a browser on your display. Its only server is `serve.py`, which hands MASS's own files
to the browser on the same computer. It has no accounts, no analytics and no tracking, and it doesn't phone home.

**What it connects to**
- **Your Music Assistant server, and nothing else of yours.** It talks to Music Assistant over Music Assistant's
  official websocket API (the one its own web app and Home Assistant integration use), at the address in `config.js`.
  Cover art and station logos come through Music Assistant's own image proxy, so the browser doesn't fetch them from
  the internet.
- **Nothing on the internet.** The typefaces are part of MASS (the `fonts` folder), so the page makes no requests to
  Google Fonts or anywhere else, and it works on a display with no internet access.
- **Not Home Assistant.** MASS doesn't connect to Home Assistant. A planned option to control an amplifier through
  Home Assistant would need its own Home Assistant address and token. It will be off unless you set it up, and this
  section will say what it uses.
- **Not your music services.** MASS never sees your Spotify (or other) login. Music Assistant holds those, and MASS only
  asks Music Assistant for your library.

**What it does with Music Assistant**
It reads your library (albums, playlists, podcasts, audiobooks, radio stations, genres) and the state of the one player it
controls. It sends only playback commands to that player: play, pause, skip, seek, stop, shuffle and volume. It doesn't
add, edit or delete anything in your library, and it doesn't change any Music Assistant settings.

**Your token**
- MASS signs in with a long-lived Music Assistant token that you create in your Music Assistant profile. You can
  revoke it there at any time, and MASS stops working until you give it a new one.
- The token can do whatever the user it belongs to can do. If your Music Assistant has user roles, consider making a
  separate user for the display with the **User** role (not Administrator) and creating the token as that user.
- The token is stored in plain text in `config.js` on the display. `config.js` is listed in `.gitignore`, so it isn't
  committed, but anyone who can read the display's files can read it.
- Serve MASS bound to `127.0.0.1` (as in the setup steps) so only the display itself can load `config.js`. Use the
  display's browser only for MASS: other web pages opened in that browser could load `config.js` from it.
- If Music Assistant is at an `http://` address, the connection (including the token when MASS signs in) isn't
  encrypted on your network. This is the same as using Music Assistant's own web app over `http://`. Use an `https://`
  address if Music Assistant offers one and the network isn't one you trust.

**What it keeps on the display**
Only your radio preset keys, in the browser's local storage on that display. Nothing is sent anywhere. Those will move to
the settings page when it exists.

## Setup on the Pi (manual for now; an installer is planned)
1. Copy the folder to the Pi, e.g. `~/mass`, and create `config.js` as above.
2. Serve it locally, bound to localhost so the token isn't exposed on your network:
   `python3 ~/mass/serve.py`
3. Open it full screen: `chromium --kiosk --noerrdialogs --disable-infobars http://localhost:8000`
   (`chromium-browser` on older Raspberry Pi OS).
4. Run steps 2 and 3 at boot (a systemd service for the server, an autostart entry for Chromium).

If the panel doesn't come up as 2560x720, set the mode in Raspberry Pi OS display settings, or add
`video=HDMI-A-1:2560x720@60` to `/boot/firmware/cmdline.txt`.

## URL options
`?demo` demo library · `?speed=10` faster demo playback · `?browse=5` seconds before a browsed item goes back (default 30) ·
`?section=podcasts` start on a section (`albums`, `playlists`, `podcasts`, `audiobooks`, `radio`) · `?open=12` open item 12 of it ·
`?tune=3` tune station 3 (with `?section=radio`).

## How the code is organised
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the reasoning and the roadmap.

| Folder | What's in it |
|---|---|
| `serve.py` | The small local server that hands MASS's files to the browser (and makes it check for newer ones) |
| `core/` | `app.js` (start-up, section switch, bottom strip), `player.js` (the one record of what the player is doing, and the playback actions), `backend-ma.js` (Music Assistant websocket), `backend-demo.js` + `demo-data.js` (the demo library), `config.js`, `bus.js`, `util.js` |
| `sections/` | The list of sections: what each shows, which view and skin it uses, how it's sorted |
| `views/` | How you interact: `shelf.js` (spines that open), `deck.js` (cassette deck) and `dial.js` (tuning dial), plus `look.js` (generated colours and spine styles) |
| `skins/` | How each view looks: `cd`, `newsstand` (podcasts), `paperback`, `valve-radio`, and `magazine` (the earlier podcast spines, kept as an alternative): a stylesheet and, for shelf skins, generated covers |
| `styles/` | The stage, bottom strip and messages |
| `fonts/` | The typefaces, served with MASS (from Fontsource, SIL Open Font License) |
| `tests/` | A mock Music Assistant server and end-to-end tests |

## Tests
Needs Python with `aiohttp` and `playwright`:

```
python3 tests/mock_ma.py 8097 &
python3 tests/e2e_albums.py 8097      # browsing, playing, the now-playing button, the browse timeout, remote playback
python3 tests/e2e_sections.py 8097    # radio, podcasts, audiobooks, switching sections
python3 tests/e2e_live.py 8097        # now-playing and time come only from the server
python3 tests/e2e_playlists.py 8097   # the cassette deck
# the player switched off at start (a separate mock):
# python3 tests/mock_ma.py 8099 offline &  then  python3 tests/e2e_offline.py 8099
# sections with nothing in them are hidden (start a mock with empty sections first):
# python3 tests/mock_ma.py 8098 audiobooks podcasts &  then  python3 tests/e2e_empty.py 8098
```

Restart the mock between runs (it keeps its playback state).

## Tested / not tested
Tested in desktop Chromium against the mock server, which follows the message shapes of the Music Assistant
client and server (login, paged summary listings, album tracks, podcast episodes, audiobook chapters and resume,
radio stream titles, queue events, playback started elsewhere, shuffle, an offline player, a slow streaming
service). Albums, playlists, podcasts, audiobooks and radio are in use against a real server (30 Oct 2026).
Not yet tested: a Pi; a touch panel.
