# MASS: Music Assistant Shelf Selector

<p align="center"><picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/mass-logo-wide.svg">
  <img src="assets/mass-logo-wide-light.svg" alt="MASS logo">
</picture></p>

A front end for [Music Assistant](https://music-assistant.io) on a 2560x720 bar touch display, built for a
Raspberry Pi 5. Your library is shown as things on a shelf: albums as CD spines, playlists as cassettes played in an 80s tape deck, podcasts as magazines on a newsstand rack,
audiobooks as paperbacks, and radio stations on the dial of a valve radio.

MASS is digital produce from Beyond the Veg.

**The shelf is the point.** MASS shows what you already have: the albums, playlists, podcasts, audiobooks and radio stations
saved in your Music Assistant library, laid out so they are easy to browse and pick from, like a shelf at home. It is not
a tool for searching, discovering or saving music. Your music service's own app, or Music Assistant itself, does those
better. Add something to your library there and it appears on the shelf. Some things arrive by themselves, such as new
episodes of a podcast you subscribe to.

> Status (3 Nov 2026): early, but in daily use on a Raspberry Pi 5. Albums, playlists (the cassette deck), podcasts,
> audiobooks and radio all work with a real Music Assistant server. Settings are set up from a phone (QR code) and on the
> display, and `pi/install.sh` starts MASS full screen at boot. There is no ready-made Pi image yet.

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
- **Start-up:** the Beyond the Veg animation plays first, then MASS connects and loads
  the library behind the finished logo (with a line saying what it is doing) and fades into the shelf. Tap to skip it.
- A browsed item that isn't played goes back after 30 seconds without a touch. This timing can be varied in settings.
- **New in your library?** MASS picks it up by itself, with no keyboard or refresh needed. It looks again whenever Music
  Assistant finishes a sync or says something was added or removed, and every hour in case it missed that. A section
  someone is using is only changed once the display has been left alone, and the shelf stays where it was. Settings >
  Sections, and the phone setup page, have **Scan for new items** to look at once.
- **Player switched off?** The shelves still load. The status line (bottom right) shows the player as offline, and it comes
  back by itself when Music Assistant sees the player again.

## How MASS works with Music Assistant
MASS is a front end and nothing more. It has no music of its own, plays no audio and talks to no music service. Everything goes
through your Music Assistant server: the library it shows is Music Assistant's library, playing something asks Music Assistant
to play it, and the player, queue, shuffle and volume are Music Assistant's. The one exception is an IR-controlled amp, which
MASS can press buttons on through Home Assistant (see [Volume, mute and amplifiers](#volume-mute-and-amplifiers)).

So MASS can only do what Music Assistant does:
- If something can't be played in Music Assistant (a service not linked, an expired login, a track not available in your
  country), it can't be played from MASS either.
- If Music Assistant, a music service or your network is slow, or audio drops out, the same happens in MASS. A slow
  service makes lists slow to open, and audio problems between Music Assistant and a speaker never pass through MASS. Look
  at Music Assistant first. If its own interface has the same problem, it isn't MASS.
- Album details, artwork, audio quality and podcast episodes come from Music Assistant, which gets them from the
  services. If they are wrong or missing in Music Assistant, they are wrong or missing in MASS.
- When Music Assistant is out of reach, MASS says so in the bottom strip and reconnects by itself when it's back.
- When something on the display goes unexpectedly (an album put away, a track it couldn't place), MASS notes what Music
  Assistant told it in `diag.log`, next to `settings.json` (on the Pi, `tail -30 ~/mass/diag.log`). It stays on the Pi.

## Setting up Music Assistant for the first time: be patient with the first sync
If you are setting up Music Assistant to try MASS, the first sync of a streaming service can take a while. The shelves fill
up as Music Assistant imports your library from each service, and with a large library on some services that takes hours.
It does get there: once the first sync is done, later syncs only fetch what changed and are quick. MASS picks up
new items by itself as Music Assistant finishes each sync, so the shelves fill up on the display as it goes.

Why: every service limits how fast an app may ask it for things, and Music Assistant keeps to those limits (it is built not
to hammer the services). How fast it may ask differs a lot from service to service. From Music Assistant's own code
(October 2026; the pace can change in later versions):

| Service | How fast Music Assistant may ask | What to expect at the first sync |
|---|---|---|
| **Spotify** | One request every 2 seconds, and that allowance is **shared by everyone** using Music Assistant's own Spotify app. Spotify can also make it wait longer when the shared allowance runs out. | **Slow.** A large library can take many hours: around a day for one of about 900 albums. Be patient, it will finish. To speed it up, use your own (free) Spotify Client ID: you then have an allowance of your own, up to one request a second (see [below](#your-own-spotify-client-id)). |
| **Apple Music** | Up to 4 requests a second, with an allowance shared by Music Assistant users; short waits now and then. | Usually fine. Occasional pauses of a few seconds. |
| **Tidal** | Up to 4 requests a second (tested by Music Assistant's developers without hitting the limit). | Fine. |
| **Qobuz** | Up to 2 requests a second. | Fine; a large library takes a little longer. |
| **Deezer** | About one request a second for some calls. | Fine. |
| **YouTube Music, SoundCloud** | Not paced by Music Assistant. Both are reached without an official app, so the service can block now and then. | Usually quick. |
| **Pandora** | Up to 4 requests a second. It brings stations rather than a library of albums. | Little to sync. |
| **Your own files, Plex, Jellyfin, Subsonic** | Your own server: no limit. | As fast as your server. |

### Your own Spotify Client ID
This speeds up how fast Music Assistant can read your Spotify library, whether Spotify plays through Soloist or librespot.
It is not a setting you can find later under the Spotify provider's settings (not even the advanced ones): Music Assistant
offers it only once, at the very end of adding Spotify, as an unticked box, **Use my own Spotify developer key (advanced,
optional)**, under "Spotify has been added to Music Assistant". It is easy to press Finish without noticing it.

If you didn't tick it then, add it by **reconfiguring** the Spotify provider in Music Assistant: that goes through the
Spotify steps again, and at the end you tick the box and follow the steps it shows (create an app on the
[Spotify Developer Dashboard](https://developer.spotify.com/dashboard), add the redirect address it gives you, and paste
the app's Client ID). Authorise it with the same Spotify account you signed in with. See also
[Music Assistant's Spotify page](https://www.music-assistant.io/music-providers/spotify/).

<!-- To do (Simon): the exact place of Reconfigure in Music Assistant, what it asks again, and how long a sync takes with a Client ID. -->

**Import album tracks makes the first sync longer, and everything after it faster.** By default, when Music Assistant adds
an album from a streaming service to your library, it imports only the album, not its tracks. Every time that album is
opened or played, Music Assistant then has to ask the service for the track list, and on a slow service such as Spotify
that means waiting: in MASS the album opens with "Getting the tracks…" and is slow to start. To avoid this, open the
service's provider settings in Music Assistant and, under **Sync/import options**, tick **Import album tracks**. The tracks
are then imported along with the albums (one more request per album at the first sync, which on Spotify adds to the wait),
and from then on albums open straight away and start playing without waiting on the service.

While the first sync runs, MASS works with what is already there, and albums that are not fully imported yet may be slow to
open. That is Music Assistant waiting on the service, not MASS.

## Try it on a PC
MASS is a set of plain files with no build step, but browsers only run its modules over http, so serve the folder
with the small server that comes with it:

```
python3 serve.py
```

(`python3 -m http.server 8000 --bind 127.0.0.1` works too, but the browser may then keep old copies of MASS's files
after an update, so you see a mix of new and old until you clear its cache. `serve.py` makes it check for newer files.)

Then open `http://localhost:8000/?demo` for the demo library, or follow the steps below and open
`http://localhost:8000/` for your own Music Assistant.

## Connect to Music Assistant
1. Start MASS with `python3 serve.py` and open `http://localhost:8000/`. The first time, it shows a QR code.
2. On your phone (on the same Wi-Fi), scan it. A setup page opens.
3. In Music Assistant, open your profile and create a long-lived token. Copy it, and paste it into the setup page
   with Music Assistant's address (e.g. `http://homeassistant.local:8095`). Save, and the display starts by itself.
4. On the same page, tick the players this display may control, choose which one is "This device" (the display's own
   player, if it has one), turn sections on or off, and set a PIN for the settings if you like.

To switch player, **tap the player's name** at the bottom right: it lists the players this display may use.
**Hold the gear** beside it to open the settings: choose the player, turn sections
on or off, set how long a browsed item stays out, clear radio keys, or show the QR code again (it works for 30 minutes).
The settings are kept on the display in `settings.json`, next to `serve.py`.

Forgotten the PIN? Run `python3 serve.py --reset-pin` on the display.


## Volume, mute and amplifiers
Each screen has a volume control: a slider on the CD shelf, the Level slider on the cassette deck and the volume knob on
the radio. Mute is the speaker beside the CD slider, the word **Level** on the deck, or a **tap** (without turning) on the
radio's volume knob. These go to Music Assistant, which shows when a player is muted.

**An amp that Home Assistant controls as a media player** (or a `number`, `switch` and so on): link it to the player
in Music Assistant, not in MASS. Music Assistant's Home Assistant plugin can hand a player's volume, mute and power to
Home Assistant entities, in the player's settings in Music Assistant. MASS's controls then drive the amp, and so does
everything else that uses Music Assistant.

**An amp that only answers to infrared** (volume up, volume down and a mute toggle, usually as Home Assistant scripts):
MASS can press those itself. On the phone setup page, under **Volume**, choose **IR amp** for the player, add a Home
Assistant address and token, and choose the up, down and mute scripts (or buttons). Then:
- the CD shelf shows **−** and **+** (press and hold to keep going, quicker the longer you hold) and a mute toggle;
- the deck's Level slider becomes a lever that springs back to the middle: push it left or right, further for quicker;
- the radio's knob turns endlessly, a step for every notch (15°); a tap is mute; the dial flickers with each step.

There is no level or mute state to show, because the amp can't say what it is set to. Only one press goes to Home
Assistant at a time and letting go forgets any not yet sent, so the volume stops when you let go. If your scripts can
repeat themselves, tick **send them a `steps` count**, and MASS sends `steps: n` in one call instead of n calls.
In Music Assistant, set the player's own volume to fixed, so there is only one volume control.

## The Room page: heating, lights and windows
With Home Assistant set up (on the phone page, under **Home Assistant**), the display can also be a wall plate for the
room it is in: the heating, a few lights, a scene or two and the curtains, in brass, on a painted wall.

**Keep it to the essentials.** The Room page is for the handful of things you reach for from where the display is: the
main lights, the heating, a favourite scene, the curtains. It isn't meant to put everything in the room on the screen;
Home Assistant's own app and dashboards are the place for that. A few big, clear controls look and work better than a
wall of small ones, so each part has a limit:

| Part | What it takes | Up to | On the wall |
|---|---|---|---|
| **Heating** | a `climate` entity | 1 | A thermostat. Turn the brass ring to set the temperature (it is sent when you let go); the curved OFF…HEAT plate under the dial switches the heating off and on. The flame shows while it is heating. |
| **Lights and switches** | `light`, `switch`, `input_boolean`, `fan` | 10 | Switch plates. A light that dims gets a knob: turn it for the brightness, tap it for on and off. |
| **Scenes and scripts** | `scene`, `script` | 8 | Push buttons. A script lights up while it runs. |
| **Curtains and blinds** | `cover` | 4 | Windows. Ones that can be set to a position are dragged open and shut; others get ▲ ■ ▼ buttons. |

Leave a part empty and it isn't shown; the rest share the wall, heating on the left, windows on the right.

**Setting it up (on the phone only).** On the phone setup page, under **Room page**:
- **Room name** (say "Living Room"): shown on the skirting board, and left off the front of names, so "Living Room
  Lamps" says "Lamps".
- **Area** narrows the lists to what Home Assistant has in one area (an entity's own area, or its device's). It starts on
  the area named like the room. What you have ticked always stays in the lists. **Find** narrows them by name.
- Tick what goes on the page; ticked ones show in the order you ticked them. Each ticked one gets a box for a **shorter
  name** on the display, for anything still too long.
- A curtain or blind whose motor runs the other way, so Home Assistant says open when it is closed, can be ticked
  **Reversed**: the page turns its state and position round, and ▲ and dragging open send the opposite. Better still,
  reverse it where it comes from if you can (many integrations and covers have an invert or reverse-direction option),
  so Home Assistant's own app agrees.
- **Save room.** The display picks it up within a few seconds. Nothing about the Room page is set up on the display.

**Using it.** The switch icon beside the gear opens it; that icon, a section tab, or five minutes without a touch close
it (back to the music). While it is open it follows changes made elsewhere (at the wall switch, in the Home Assistant
app) every couple of seconds. It isn't shown during a party.

**What MASS may do in Home Assistant** is in *Privacy and security* below: only the entities you ticked, and only the
actions that suit them.

## Party mode: the jukebox
If Music Assistant has its **Party plugin** (Music Assistant 2.8 or newer: Settings > Plugins > Add a plugin > Party), MASS
shows a party as a jukebox while one is running. There is no tab for it: it comes up by itself.

- **When it shows:** while the plugin's **Enable Guest Access via QR Code** is switched on. Switch it off in Music Assistant
  and MASS goes back to the shelf within half a minute (that also ends every guest's session). Without the plugin, MASS
  never shows it.
- **What it shows:** the guests' QR code on the coin plate (with the plugin's party name and QR text), the song playing
  on a 45 that spins, with a label in colours from its artwork and a tonearm that moves in as the song plays, and the next
  six songs on title strips. Songs guests asked for say **Requested**; songs they pushed up say **Boosted**, in the
  plugin's badge colours. A new song brings on the record changer: the arm lifts, the record slides away and the next
  one drops on.
- **Locked while it runs:** no section tabs, no settings gear, no player list, and nothing times out back to a shelf.
  Guests pick songs on their phones; Music Assistant enforces the plugin's limits on adding, boosting and skipping.
  The display only shows the party: it doesn't play, skip or change anything itself.
- **The party's player:** the plugin's **Party Player** (or the one playing, when set to Auto), which may be another
  player than the display's own; the bottom strip names it.
- **Who can join:** whoever scans the QR code gets guest access to Music Assistant (search, add, boost). Without Music
  Assistant's remote access or an external address, the link only works on your own network, and the coin plate says
  "on the Wi-Fi". That is Music Assistant's rule, not MASS's.
- **Turning it off for this display:** untick **Show the jukebox during a party** on the phone setup page (Display). This
  is also the way out if Music Assistant can't be reached to switch guest access off.

`?demo&party` shows a pretend party with the demo library.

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
- **Home Assistant only for an IR amp or the Room page, and only if you set them up.** Otherwise MASS doesn't connect
  to Home Assistant. With an IR amp (see *Volume, mute and amplifiers*), `serve.py` on the display calls the volume up,
  volume down and mute scripts you chose, through Home Assistant's REST API. With the Room page, it reads the states of
  the entities you chose for it and calls only the services that suit them (set a temperature or heating mode, toggle
  or dim a light, run a scene or script, open, close or position a cover), and nothing else. For the phone's lists it
  also reads Home Assistant's area, device and entity lists (which area each entity is in), over Home Assistant's
  websocket API; that needs no administrator rights.
- **Not your music services.** MASS never sees your Spotify (or other) login. Music Assistant holds those, and MASS only
  asks Music Assistant for your library.

**What it does with Music Assistant**
It reads your library (albums, playlists, podcasts, audiobooks, radio stations, genres) and the state of the one player it
controls. It sends only playback commands to that player: play, pause, skip, seek, stop, shuffle, volume and mute. It doesn't
add, edit or delete anything in your library, and it doesn't change any Music Assistant settings.

**Your token**
- MASS signs in with a long-lived Music Assistant token that you create in your Music Assistant profile. You can
  revoke it there at any time, and MASS stops working until you give it a new one.
- The token can do whatever the user it belongs to can do. If your Music Assistant has user roles, consider making a
  separate user for the display with the **User** role (not Administrator) and creating the token as that user.
- You paste the token on your phone, into the setup page; it goes to the display and is kept there in `settings.json`,
  readable only by the user MASS runs as (and listed in `.gitignore`, so it isn't committed). The phone page is never
  sent the token back, only whether one is saved. Anyone who can read the display's files can read it.
- **What the network can reach:** `serve.py` answers other devices on your network only for the phone setup page, and
  that page's settings only with the one-time code from the QR code on the display (it works for 30 minutes after its
  last use, a new code replaces the old one, and repeated wrong codes are slowed down). Everything else, MASS itself
  and the settings with the token, is only served to the display. To keep it off the network entirely, start it with
  `python3 serve.py --local-only` (then there is no phone setup).
- The phone setup page is plain `http://`, so the token crosses your Wi-Fi unencrypted once, when you paste it. That
  is the same as signing in to Music Assistant's own web app over `http://`.
- **PIN:** an optional PIN (set on the phone) locks the display's settings. It is stored only as a salted hash.
- Use the display's browser only for MASS: other web pages opened in that browser could reach MASS's settings on
  the display.
- If Music Assistant is at an `http://` address, the connection (including the token when MASS signs in) isn't
  encrypted on your network. This is the same as using Music Assistant's own web app over `http://`. Use an `https://`
  address if Music Assistant offers one and the network isn't one you trust.

**The Home Assistant token (IR amps and the Room page only)**
- A Home Assistant token can't be limited: it can do anything its user can. Make a separate Home Assistant user for the
  display (not an administrator), create the long-lived token as that user (profile, Security), and revoke it there
  when you stop using it. **Remove token** on the phone page deletes it from the display.
- It is kept in `settings.json` like the Music Assistant token, and used only by `serve.py`. It is never sent to the
  display's browser or to the phone. The display asks `serve.py` for "up", "down" or "mute", and `serve.py` runs
  only the entities chosen for that player (scripts or buttons). For the Room page, the display asks `serve.py` for the
  chosen entities' states and to run one service on one of them; `serve.py` refuses any other entity, any service not
  on its list for that kind of entity, and any data it doesn't expect. Only the display itself can ask; the phone page
  can try the amp with its one-time code. Only the phone can choose what is on the Room page.

**What it keeps on the display**
`settings.json`: the Music Assistant address and token, the Home Assistant address and token (if you set up an IR amp
or the Room page) and which entities to use, which players it may use, your choices from the settings, the
radio preset keys and the PIN's hash. Nothing is sent anywhere else.

## Setup on the Pi
Use Raspberry Pi OS with the desktop (64-bit), set to log in to the desktop automatically (`sudo raspi-config`, System
Options, Boot / Auto Login, Desktop Autologin).
1. Copy the folder to the Pi, e.g. `~/mass` (`git clone` keeps it easy to update).
2. Try it by hand: `python3 ~/mass/serve.py`, and in another terminal
   `chromium --password-store=basic http://127.0.0.1:8000` (`chromium-browser` on older Raspberry Pi OS). The first
   time, scan the QR code with your phone (see [Connect to Music Assistant](#connect-to-music-assistant)).
   `--password-store=basic` stops Chromium asking for a keyring password, which MASS doesn't need.
3. Start it at every boot: stop the server you started by hand (Ctrl+C), then run `~/mass/pi/install.sh` as the user the
   desktop logs in as (not with sudo). It runs the server as a user service (restarted if it stops; log with
   `journalctl --user -u mass`) and opens Chromium full screen when the desktop starts. Restart to see it.
   It also makes the desktop plain black with no icons, so you see black rather than the wallpaper before MASS appears.
   `pi/install.sh --remove` takes it out again. (that brings the normal desktop back too) After a `git pull`, restart the server with
   `systemctl --user restart mass` and refresh the browser (F5).

**The first minute or two.** A few seconds after MASS starts it works through the whole library quietly in the
background: it picks each album's colours from its artwork (kept in the browser, so later starts skip this) and fits
every spine's text. Until it has finished, jumping to a distant letter can show a spine in its plain colours for a moment.
The Pi stays usable meanwhile.

On an ordinary 16:9 screen MASS still works: the 2560x720 layout is scaled to the screen's width, with black above and
below. A mouse works in place of touch (drag the shelf, hold the gear and radio keys with the button down).

If the panel doesn't come up as 2560x720, set the mode in Raspberry Pi OS display settings, or add
`video=HDMI-A-1:2560x720@60` to `/boot/firmware/cmdline.txt`.

## URL options
`?demo` demo library · `?speed=10` faster demo playback · `?browse=5` seconds before a browsed item goes back (default 30) ·
`?section=podcasts` start on a section (`albums`, `playlists`, `podcasts`, `audiobooks`, `radio`) · `?open=12` open item 12 of it ·
`?tune=3` tune station 3 (with `?section=radio`) · `?party` a pretend party (with `?demo`) · `?partyCheck=5` seconds between checks for a party (default 30) · `?rescan=600` seconds between library checks (default 3600).

## How the code is organised
See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the reasoning and the roadmap, including later plans for other screens (an old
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
| `assets/` | The start-up animation (`startup.svg`) and the MASS logo (`mass-logo.svg`, and `mass-logo-wide.svg` for headers), each also in a version for light backgrounds (`-light.svg`: dark lettering) |
| `fonts/` | The typefaces, served with MASS (from Fontsource, SIL Open Font License) |
| `pi/` | Start at boot on a Raspberry Pi: `install.sh`, the server's service file and the full-screen Chromium script |
| `tests/` | A mock Music Assistant server, a pretend Home Assistant, and end-to-end tests |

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

## Tested / not tested
Tested in desktop Chromium against the mock server, which follows the message shapes of the Music Assistant
client and server (login, paged summary listings, album tracks, podcast episodes, audiobook chapters and resume,
radio stream titles, queue events, playback started elsewhere, shuffle, an offline player, a slow streaming
service). Albums, playlists, podcasts, audiobooks and radio are in use against a real server being served to a Pi5 (3 Nov 2026).
Not yet tested: a touch panel.
