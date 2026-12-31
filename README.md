# MASS: Music Assistant Shelf Selector

<p align="center"><img src="assets/mass-logo-readme.png" alt="MASS logo" width="533"></p>

<p align="center">
  <a href="https://github.com/MrEcosse/MASS/releases/latest"><img src="https://img.shields.io/github/v/release/MrEcosse/MASS?label=release&color=c27a12" alt="Latest release"></a>
  <a href="https://github.com/MrEcosse/MASS/actions/workflows/version-check.yml"><img src="https://img.shields.io/github/actions/workflow/status/MrEcosse/MASS/version-check.yml?branch=dev&label=checks" alt="Checks on dev"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/MrEcosse/MASS?color=2f6f4f" alt="Licence: AGPL-3.0"></a>
  <a href="https://music-assistant.io"><img src="https://img.shields.io/badge/Music%20Assistant-2.10%2B-1d4e89" alt="For Music Assistant 2.10 and later"></a>
  <a href="#setting-up-the-display"><img src="https://img.shields.io/badge/runs%20on-Pi%205%20%7C%20mini%20PC-8a3b5c" alt="Runs on a Raspberry Pi 5 or a mini PC"></a>
  <a href="docs/guide/translating.md"><img src="https://img.shields.io/badge/languages-6-4b6b8a" alt="In 6 languages"></a>
  <a href="https://github.com/MrEcosse/MASS/discussions"><img src="https://img.shields.io/github/discussions/MrEcosse/MASS?label=community&color=6b5b95" alt="Community discussions"></a>
  <a href="https://buymeacoffee.com/MrEcosse"><img src="https://img.shields.io/badge/buy%20me%20a%20coffee-support%20MASS-FFDD00?logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"></a>
</p>

A front end for [Music Assistant](https://music-assistant.io) on a 2560x720 bar touch display, run by a
Raspberry Pi 5 or a small PC (an old Intel NUC, say). Your library is shown as things on a shelf: albums as CD spines, playlists as cassettes played in an 80s tape deck, podcasts as magazines on a newsstand rack,
audiobooks as paperbacks, and radio stations on the dial of a valve radio.

MASS is digital produce from Beyond the Veg. It is an independent project, **not affiliated with or endorsed by Music
Assistant or Home Assistant**, and not an official Music Assistant add-on ([more](#not-affiliated)).

**The shelf is the point.** MASS shows what you already have: the albums, playlists, podcasts, audiobooks and radio stations
saved in your Music Assistant library, laid out so they are easy to browse and pick from, like a shelf at home. It is not
a tool for searching, discovering or saving music. Your music service's own app, or Music Assistant itself, does those
better. Add something to your library there and it appears on the shelf. Some things arrive by themselves, such as new
episodes of a podcast you subscribe to.

> **MASS 1.0, released 18 December 2026.** In daily use on a Raspberry Pi 5 with a 14.5-inch 2560x720 bar touch display,
> and now on a small PC too (an Intel NUC, from 1.1.0).
> Albums, playlists (the cassette deck), podcasts, audiobooks, radio, party mode and the Room page all work with a real
> Music Assistant (and Home Assistant) server, and with **Music Assistant 2.10 and 2.11**. `pi/install.sh` sets up a
> fresh Pi or PC in two lines: full screen at boot, real touch, screen sleep, and optionally the display as a music
> player. Settings are made from a phone (scan the QR code), and MASS keeps itself, the system and the player
> [up to date](docs/guide/updates.md), by a tap or overnight. Still to come: a ready-made Pi image
> ([what's new in each version](CHANGELOG.md)).

## Contents
**Using MASS**
- [What it does](#what-it-does), with a page for each section: [Albums](docs/guide/albums.md) ·
  [Playlists](docs/guide/playlists.md) · [Podcasts](docs/guide/podcasts.md) · [Audiobooks](docs/guide/audiobooks.md) ·
  [Radio](docs/guide/radio.md) · [Party mode](docs/guide/party.md) · [The Room page](docs/guide/room.md) ·
  [The Sources page](docs/guide/sources.md)
- [How MASS works with Music Assistant](#how-mass-works-with-music-assistant)
- [Volume, mute and amplifiers](#volume-mute-and-amplifiers)

**Getting started**
- [Try MASS on a PC](docs/guide/try-on-a-pc.md), step by step
- [Setting up Music Assistant for the first time](docs/guide/first-sync.md): the first sync, and a faster Spotify
- [Connect to Music Assistant](#connect-to-music-assistant)
- [The settings: the phone setup page](docs/guide/phone-setup.md), every option with pictures and examples
- [Setting up the display](#setting-up-the-display): [on a Raspberry Pi](docs/guide/pi-setup.md) or
  [on a small PC](docs/guide/pc-setup.md) (an old Intel NUC), step by step; and [using the PC for other things too](docs/guide/pc-other-uses.md)
- [Updating MASS](docs/guide/updates.md): checking for new versions, updating on a tap, and going back

**Good to know**
- [Privacy and security](docs/guide/privacy.md)
- [Tested / not tested](#tested--not-tested)
- [For developers](docs/guide/developers.md): the code, the URL options and the tests
- [Licence and contributing](#licence-and-contributing)
- [The MASS community](https://github.com/MrEcosse/MASS/discussions): questions, ideas, and your setups

## What it does
<p align="center"><img src="docs/media/sections-real.gif" alt="MASS on a real bar display: albums, playlists, podcasts, audiobooks and radio, a few seconds of each" width="960"></p>
<p align="center"><em>MASS on a real bar display, with a real library: albums, playlists, podcasts, audiobooks and radio.
Full video: <a href="docs/media/sections-real.mp4">sections-real.mp4</a></em></p>

> The pictures below, and each section's guide, start with footage of MASS on a real display. Further down each guide,
> the animations use MASS's demo library: made-up artists, albums, podcasts, books and stations, with covers MASS draws
> itself. Connected to your Music Assistant, MASS shows your own library with the real covers and station logos.

Each part of your library has its own section, chosen from the tabs in the bottom strip. Each has a page with footage
and a short animation of how it works. To try them yourself, see **[Try MASS on a PC](docs/guide/try-on-a-pc.md)**.

| | Section | |
|---|---|---|
| <img src="docs/media/albums-photo.jpg" width="240" alt=""> | **[Albums](docs/guide/albums.md)** | CD spines on a shelf. Tap one and it swings out to its cover and tracks; the spine's colour bar says which services it is on and the audio quality. |
| <img src="docs/media/playlists-photo.jpg" width="240" alt=""> | **[Playlists](docs/guide/playlists.md)** | Cassettes in a rack beside a silver 80s tape deck: home-made tapes for your own playlists (handwritten, on blank tapes in the service's colour), shop-bought for a service's (printed, with their covers). The tape goes in, the reels turn, the VU meters move. |
| <img src="docs/media/podcasts-photo.jpg" width="240" alt=""> | **[Podcasts](docs/guide/podcasts.md)** | Magazines on a newsstand rack, episodes newest first; back 15 s, forward 30 s. |
| <img src="docs/media/audiobooks-photo.jpg" width="240" alt=""> | **[Audiobooks](docs/guide/audiobooks.md)** | Paperbacks that open to their chapters and carry on where you left off. |
| <img src="docs/media/radio-photo.jpg" width="240" alt=""> | **[Radio](docs/guide/radio.md)** | A valve radio: turn the dial to a station on the glowing scale, or press a preset key. |

Two more pages aren't tabs:

| | | |
|---|---|---|
| <img src="docs/media/party-real.jpg" width="240" alt=""> | **[Party mode](docs/guide/party.md)** | When Music Assistant's Party plugin runs a party, MASS becomes a jukebox by itself: the guests' QR code, the song on a spinning 45, and what's next on title strips. |
| <img src="docs/media/room-photo.jpg" width="240" alt=""> | **[The Room page](docs/guide/room.md)** | Optional, with Home Assistant: the room's heating, main lights, a scene or two and the curtains, as brass fittings on a wall. Opens from the switch icon beside the gear; set up on the phone. |
| <img src="docs/media/sources-tv.jpg" width="240" alt=""> | **[The Sources page](docs/guide/sources.md)** | Optional, with [WHARP](https://github.com/MrEcosse/wharp): a remote for the room's TV and AV, in the same brass. Choose a source on a spinning roller, then volume, mute and the source's controls. Every key goes through WHARP. |

And everywhere:
- **One player, any section:** whatever the player is doing is shown wherever it came from. Switching tabs doesn't stop
  playback, and the button in the bottom strip jumps back to what's playing. Something started from your phone shows up
  by itself, unless you're in the middle of browsing.
- **Start-up:** the Beyond the Veg animation plays first, then MASS connects and loads the library behind the finished
  logo (with a line saying what it is doing) and fades into the shelf. Tap to skip it.
- A browsed item that isn't played goes back after 30 seconds without a touch. This timing can be varied in settings.
- **New in your library?** MASS picks it up by itself, with no keyboard or refresh needed. It looks again whenever Music
  Assistant finishes a sync or says something was added or removed, and every hour in case it missed that. A section
  someone is using is only changed once the display has been left alone, and the shelf stays where it was. Settings >
  Sections, and the phone setup page, have **Scan for new items** to look at once.
- **Screen sleep** (optional, on the phone page): after a while without a touch the screen goes black, with its
  backlight turned down where the screen allows it; a touch wakes it. It can stay awake while music plays, and wakes when music starts.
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
- Setting up Music Assistant to try MASS? Its first sync of a streaming service can take hours (Spotify most of all), and
  the shelves fill up as it goes. See **[Setting up Music Assistant for the first time](docs/guide/first-sync.md)**, with
  two settings that make a big difference: your own Spotify Client ID, and Import album tracks.
- When something on the display goes unexpectedly (an album put away, a track it couldn't place), MASS notes what Music
  Assistant told it in `diag.log`, next to `settings.json` (on the display, `tail -30 ~/mass/diag.log`). It stays on the display.

## Try it on a PC
Nothing to set up: MASS runs on any Windows, Mac or Linux computer with Python, in Chrome or Edge, to try it out. **[Try MASS on a PC](docs/guide/try-on-a-pc.md)**
takes you through it step by step: the demo library first (no Music Assistant needed), then your own Music Assistant.

In short, for those who know their way around: `python3 serve.py` in the MASS folder, then
`http://localhost:8000/?demo` for the demo, or `http://localhost:8000/` to set up your own.

## Connect to Music Assistant
1. Start MASS with `python3 serve.py` and open `http://localhost:8000/`. The first time, it shows a QR code.
2. On your phone (on the same Wi-Fi), scan it. A setup page opens.
3. In Music Assistant, open your profile and create a long-lived token. Copy it, and paste it into the setup page
   with Music Assistant's address (e.g. `http://homeassistant.local:8095`). Save, and the display starts by itself.
4. On the same page, tick the players this display may control, choose which one is "This device" (the display's own
   player, if it has one), turn sections on or off, and set a PIN for the settings if you like.

Every part of the phone page is explained, with pictures and examples, in
**[The settings: the phone setup page](docs/guide/phone-setup.md)**.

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
MASS can press those itself. On the phone setup page, open **Home Assistant set up**, add a Home Assistant address and
token, then under **Amp volume** choose **IR amp** for the player and the up, down and mute scripts (or buttons). Then:
- the CD shelf shows **−** and **+** (press and hold to keep going, quicker the longer you hold) and a mute toggle;
- the deck's Level slider becomes a lever that springs back to the middle: push it left or right, further for quicker;
- the radio's knob turns endlessly, a step for every notch (15°); a tap is mute; the dial flickers with each step.

There is no level or mute state to show, because the amp can't say what it is set to. Only one press goes to Home
Assistant at a time and letting go forgets any not yet sent, so the volume stops when you let go. If your scripts can
repeat themselves, tick **send them a `steps` count**, and MASS sends `steps: n` in one call instead of n calls.
In Music Assistant, set the player's own volume to fixed, so there is only one volume control.

## Setting up the display
MASS runs a 2560x720 bar touch display, starting full screen whenever it is switched on
([the display we use](docs/guide/pi-setup.md#the-display-we-use): a 14.5-inch LESOWN, sold by many sellers). The
computer behind it can be either of these, and they end up the same: logging in by itself, screen sleep, real touch for
touch screens that also pretend to be a mouse, MASS full screen, and, if you like, playing the music itself as a Music
Assistant player.

| | **A Raspberry Pi 5** | **A small PC** (an old NUC or ex-office "tiny" PC) |
|---|---|---|
| **Good for** | The least power (3 to 4 W) and the smallest box | Smoother animations; room for other jobs (6 to 10 W) |
| **System** | Raspberry Pi OS (64-bit, with the desktop) | Debian 13, installed without a desktop |
| **Picture and touch** | HDMI and USB | HDMI or DisplayPort, and USB |
| **Music from it** | A DAC HAT, a USB DAC or the screen's HDMI | Its headphone socket, a USB DAC or HDMI |
| **Step by step** | **[Setting up a Raspberry Pi display](docs/guide/pi-setup.md)** | **[Setting up a PC display](docs/guide/pc-setup.md)** |

Either way, once the system is installed it's the same two lines (the installer works out which it is on, and on a PC
brings the small desktop and Chromium itself):

```
git clone https://github.com/MrEcosse/MASS.git ~/mass
~/mass/pi/install.sh
```

It offers to restart; then scan the QR code with your phone. To update: turn on *Check for updates* on the phone page,
and update on a tap when a new version is out, with a way back if you'd rather not keep it. The system (Raspberry Pi OS
or Debian) and the music player are updated from there too, and all of it can happen by itself overnight.
**[Updating MASS](docs/guide/updates.md)** has the details, and how to update by hand.

## Privacy and security
MASS has no accounts, no analytics and no tracking, and talks only to your own Music Assistant (and Home Assistant, if you
set up an IR amp or the Room page). What it connects to, what it does with your tokens and what the network can reach
are on their own page: **[Privacy and security](docs/guide/privacy.md)**.

## For developers
How the code is organised, the URL options and the tests are on their own page: **[For developers](docs/guide/developers.md)**.
The reasoning and the roadmap are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Tested / not tested
Tested in desktop Chromium against the mock server, which follows the message shapes of the Music Assistant
client and server (login, paged summary listings, album tracks, podcast episodes, audiobook chapters and resume,
radio stream titles, queue events, playback started elsewhere, shuffle, an offline player, a slow streaming
service). Albums, playlists, podcasts, audiobooks, radio and the Room page are in daily use against a real Music Assistant
and Home Assistant, on a Pi 5 (Dec 2026).
[Trying MASS on a PC](docs/guide/try-on-a-pc.md) has been tested on Windows and Linux. On the Pi, the 2560x720 bar
display's touch screen works, with real touch once `pi/install.sh` has switched off its mouse half (Dec 2026).
`pi/install.sh` has been run on the real Pi (Dec 2026), and is tested in a pretend Pi too (`tests/test_install.py`).
Screen sleep (dimmed, woken by touch) works on the bar display. Updating from one release to the next, and going back, has
been tried on the real Pi (0.5.0 to 0.5.1, Dec 2026), and is tested with real git too (`tests/test_update.py`).
The Pi playing music itself, through Sendspin and a Waveshare PCM5122 DAC HAT, works on the real Pi, set up by the
installer's `--player` option (Dec 2026), which is also tested in the pretend Pi. It plays smoothly, without the
stutter an ESP32 Sendspin player had on the same network.
A PC display: an Intel NUC5i3 (5th-generation Core i3, 4 GB) with Debian 13, set up by `pi/install.sh`, plays music
from its headphone socket and runs MASS more smoothly than the Pi, and the bar display's touch screen works straight away (Dec 2026).
The installer's PC set-up is tested in a pretend PC too (`tests/test_install.py`).
Reported working by people using MASS: the **Corsair Xeneon Edge**, another 14.5-inch 2560x720 touch screen (Dec 2026);
see [the display we use](docs/guide/pi-setup.md#also-reported-working-the-corsair-xeneon-edge) for how it differs.
Not yet tested: a Mac.

## Licence and contributing
MASS is free software: you can use it, change it and share it under the
**[GNU Affero General Public License 3.0](LICENSE)** (or, at your option, any later version).
Copyright (C) 2026 Beyond the Veg (MrEcosse).

In short: use it at home, adapt it and pass it on as you like. If you share a changed version, or let other people use a
changed version over a network, you must make your source code available to them under the same licence. That keeps
MASS, and anything built from it, open.

**Questions, ideas and setups** are welcome in the [MASS discussions](https://github.com/MrEcosse/MASS/discussions)
(the community). On the display, hold the gear, then **Help**: QR codes for the discussions, the issues, and a
problem report with the display's details filled in.

**Enjoying MASS?** It's free, and always will be. If you'd like to say thanks, you can [buy me a coffee](https://buymeacoffee.com/MrEcosse).

**Contributions are welcome**: problems as [issues](https://github.com/MrEcosse/MASS/issues), and changes as
pull requests against the **`dev`** branch (`main` holds only released versions;
[more](docs/guide/developers.md#branches-releases-and-updates)). By sending a pull request you agree that your contribution is licensed under the same licence as MASS.

**Not covered by the licence:** the MASS name and logo, and the Beyond the Veg name. A changed version you share should
have a name and logo of its own, so people can tell it apart from MASS.

**Included from others, under their own licences** (all of which allow this):
- The typefaces in `fonts/`, under the SIL Open Font License 1.1 (a copy is in each font's folder).
- `vendor/qrcode.js`, qrcode-generator by Kazuhiko Arase, under the MIT licence (in the file's header).

MASS talks to Music Assistant and Home Assistant through their APIs, and contains none of their code.

### Not affiliated
MASS is an independent project by Beyond the Veg. It is **not affiliated with, endorsed by or supported by** the Music
Assistant project, Home Assistant, the Open Home Foundation, or Sendspin, and it is not an official Music Assistant or
Home Assistant add-on. The name says what it works with: it is a *selector* for *Music Assistant*. Please bring
questions and problems with MASS [here](https://github.com/MrEcosse/MASS/issues), not to the Music Assistant or Home
Assistant teams.

Music Assistant, Home Assistant, Sendspin, Raspberry Pi, and the names of music services (such as Spotify) and of any
hardware mentioned are trademarks of their owners, used here only to say what MASS works with.

