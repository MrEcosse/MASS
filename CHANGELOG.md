# Changes in MASS

Each version of MASS, newest first. A release's notes on GitHub are its section here, and the display and the phone
setup page show them when it is available.

## Next (not released yet)

- The Pi can play the music itself: with a sound card (a DAC HAT or USB), the installer offers to make it a Music
  Assistant player (Sendspin), and the phone page points it out to choose as This device. `pi/install.sh --player`
  any time, `--remove-player` to stop.

## 0.5.1 (4 Dec 2026)

A small release to try out updating MASS from the display.

- About: a tidier Updates panel, with plainer messages when GitHub can't be reached.

## 0.5.0 (3 Dec 2026)

The first release: a preview before MASS 1.0, in use every day on a Raspberry Pi 5 with a 2560x720 bar touch display.

- **Sections:** albums as CD spines on a shelf, playlists as cassettes in an 80s tape deck, podcasts as magazines,
  audiobooks as paperbacks, and radio stations on a valve radio's dial.
- **Party mode:** a jukebox while Music Assistant's Party plugin runs a party.
- **The Room page** (optional, with Home Assistant): heating, lights and switches, scenes and scripts, curtains and
  blinds, as brass fittings on a wall.
- **Set up from a phone** with a QR code: Music Assistant, players, volume (and IR amps through Home Assistant), the Room
  page, sections, screen sleep, a PIN.
- **Touch:** A–Z on the shelves and the tape rack, flicks that glide on, long lists dragged with a finger.
- **Screen sleep:** black with the backlight turned down over HDMI; a touch wakes it.
- **The Pi installer** (`pi/install.sh`): everything after flashing Raspberry Pi OS, including real touch for touch
  screens that also pretend to be a mouse.
- **Updates:** MASS can tell when a newer release is out, update itself on a tap, and go back.
