# Changes in MASS

Each version of MASS, newest first. A release's notes on GitHub are its section here, and the display and the phone
setup page show them when it is available.

## Next (not released yet)

- Every section's guide (albums, playlists, podcasts, audiobooks, radio and the Room page) opens with footage of MASS on a real bar display.
- The README's *What it does* opens with real footage of each music section, and its pictures are photos of a real display.
- The pictures in the phone setup guide show the new layout: the menu, and Home Assistant set up on pages of its own.
- Ready for Music Assistant 2.11 (its changes checked against everything MASS asks of it), and still works with 2.10.
- The phone page says which Music Assistant account MASS signed in as, and Music Assistant's version. From Music
  Assistant 2.11 a member's own playlists and music accounts are theirs unless shared: the phone page and the guides say
  what that means for the display's token.
- Forms for reporting a problem or suggesting an idea on GitHub.
- The Party mode guide opens with footage of the jukebox on a real bar display.
- The phone page has a menu across the top to jump to each part. Everything to do with Home Assistant (the connection, IR amp volume and the Room page) is optional, so it has moved to its own **Home Assistant set up** pages; the main settings show one line about it, and the Players part says how volume is done. The jukebox tick box has a **Party mode** heading of its own.
- If Home Assistant refuses the token, the phone page's Room page settings now say so instead of "Checking Home Assistant…".
- A developer option to follow the dev branch: on the display's About, tap the big MASS logo seven times, then confirm past a warning that dev is experimental. **Back to the releases** returns to the latest release. Switching has the same care as an update, and goes back by itself if the display doesn't come back.
- Messages shown while the display's settings are open (such as an update error) are no longer hidden behind them.

- A display following the `dev` branch (for testing) says so under *About*, shows what's new on `dev`, and updates from
  it with a tap (**Update from dev**, with **Go back**), rather than to the releases. Releases are now made from `dev`
  into `main`, which holds only released versions.

## 0.5.5 (5 Dec 2026)

- Playlists: every tape has its own look, the same on its spine, its cassette and its inlay card. Shop-bought tapes are
  printed in their cover's colours, with the cover itself when there is a real one; home-made tapes are blank tapes in
  four designs in the service's colour, handwritten in different pens, with a playlist's own picture stuck on; Music
  Assistant's own playlists share one design.
- Shuffle no longer spills the tape out of the deck.
- A release whose version number inside isn't its own (like 0.5.3) is refused by the display, saying why, instead of
  updating and then going back by itself. GitHub also checks the version number on every change and release.

## 0.5.4 (5 Dec 2026)

- The same as 0.5.3, with its version number set: 0.5.3 still called itself 0.5.2, so it kept offering itself as an
  update. Update to 0.5.4 rather than 0.5.3.

## 0.5.3 (5 Dec 2026)

- Updates for the whole Pi, from the display and the phone: Raspberry Pi OS's updates and the music player (Sendspin),
  each with its own button, and **Restart the Pi** when an update needs it (a dot on the gear says so).
- Updating by itself, overnight: MASS, Raspberry Pi OS and the player each have a switch on the phone page, and the
  installer asks once. The Pi never restarts by itself.
- Run `~/mass/pi/install.sh` again on a Pi set up before this, to add it.

## 0.5.2 (4 Dec 2026)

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
