# Changes in MASS

Each version of MASS, newest first. A release's notes on GitHub are its section here, and the display and the phone
setup page show them when it is available.

## 1.2.1 (2 Jan 2027)

A fix for the display crashing ("Aw, Snap!") when Music Assistant is away for more than a minute or so, and a
fix for the Sources page's Music activity. Recommended for everyone.

**Fixed: the display crashing ("Aw, Snap!", error code 9) after Music Assistant went away**
- When Music Assistant (or the machine it runs on) restarted or went offline, every failed try to reconnect started
  another round of tries, so a few minutes' outage meant thousands of connection attempts, filled the browser's memory
  and crashed the page. It now keeps to one round of tries, a few seconds apart, and picks up when Music Assistant is
  back. This goes back to the first releases; a new test (`e2e_outage`) checks it.

**Sources page**
- A Music activity with no player chosen (WHARP set up before 1.2.0 asked) goes with the display's own player, as the
  phone suggests, so playing from the shelves with everything off starts it, and the room's other remotes follow.
- The phone's *Plays on* says to choose the player the activity's amp or speaker plays (a soundbar, say).

**What's new**
- After an update that skips a version (1.1 straight to 1.2.1, say), the card shows what the versions in between
  brought, not only the newest one's (a fix release like this has none of its own, so it would have shown nothing).

## 1.2.0 (31 Dec 2026)

MASS becomes a remote for the whole room: with [WHARP](https://github.com/MrEcosse/wharp), the new Sources page
controls the TV, streaming box, CD and vinyl from the same display, in the Room page's brass. Also: a clock (and the
weather) on the sleeping screen, the display in six languages, a Help tab with QR codes for the community and for
reporting a problem, and a "What's new" card after each update from now on.

**The Sources page: a WHARP remote** ([guide](docs/guide/sources.md))
- With [WHARP](https://github.com/MrEcosse/wharp) running the room's AV system, the display can be another remote for it,
  in the Room page's wall-plate look: a clock (or the thermostat), a roller window over a button per activity, one brass
  plate of controls (volume and mute first, then a Smart TV, streaming box, disc player or volume-only layout, then the
  activity's extra buttons), and the Room page's scenes. Choosing a source spins the roller.
- MASS is purely a WHARP remote: it sets the Activity Selector and presses WHARP keys through the room's Send Key script.
- Set up on the phone, under Home Assistant set up → WHARP remote. Each activity's layout is guessed from its name;
  extra buttons get spare keys (`f12` downwards) to map in the activity's Device Mapper.
- A player's volume on the shelves can go through WHARP too (Amp volume → WHARP remote).
- **A source of its own stays up:** with the TV (or a streaming box, CD, vinyl) on, the display stays on its controls and
  the shelves' tabs are hidden; choose Music to get them back. It follows a source chosen elsewhere too.
- **Music and its player:** each Music activity plays on a chosen player (phone: *Plays on*). Choosing it puts the display
  on that player; playing on that player from the shelves starts the activity first, so the amp comes on (never over the
  TV: it says so instead).
- **One button with the Room page:** with both set up, the strip has one button; swipe (or tap the dots) between them. A
  page's contents slide in over its wall, so the shelves never show through.
- The controls plate is one height with or without extra buttons (then the D-pad is bigger), and the D-pad is centred.

**The sleeping screen** ([phone setup](docs/guide/phone-setup.md))
- It can show the time, or the time and the weather, instead of black: a MASS (brass), analog or digital clock, and a
  Home Assistant weather entity's temperature, sky and today's high and low. Dim, and moved a little each minute.
  The MASS clock hangs on the Room page's green wall (without its skirting board), in its brass and type.

**Translations** ([guide](docs/guide/translating.md))
- The display can be translated: every phrase goes through `t()` (`core/i18n.js`), and a translation is one file,
  `lang/<code>.json`, pairing each English phrase with its translation. Anything not translated stays English.
- Choose the language on the phone page (Display › Language on the display), once there is a translation.
- `tools/lang.py` starts, checks and updates a translation; `lang/template.json` lists every phrase (394 so far), and
  the GitHub check keeps it up to date. The phone setup page comes next.
- **Swedish** (`lang/sv.json`), by Daniel Nylander (yeager): translated in #130 and reviewed throughout in #142.
- **German, Spanish, French and Italian** as AI drafts (`lang/de.json`, `es.json`, `fr.json`, `it.json`): starting points
  for people who speak them to correct. The phone lists them as *(draft)*; a file with `"_draft": true` is shown that way.
- Labels that weren't translatable yet now are: on the tape deck (Rec · Off · Play, Power, Tape counter, Tape and its
  fine print), the radio's Tuning knob and Live, the jukebox's headings, the Room page's "drag the curtains", and the
  covers' Audio edition, New, Eps and Unabridged.

**What's new**
- After MASS updates itself to a new version, the display shows what changed, once: a few lines and a QR code for the
  community, put away with a tap. Not on a new install, not over a party, and nothing fetched or tracked: the words
  come with the update (`core/whatsnew.js`), and the display remembers the version it has shown.

**Help and versions**
- Settings has a **Help** tab with three QR codes for the phone: the MASS community (GitHub Discussions), the known
  problems, and **Report a problem**. That one opens a page on the phone (over the home network, like the phone setup,
  with a read-only code of its own) with the display's details to copy, and a button for the bug report form, filled in
  where GitHub allows (the GitHub app doesn't). The details: what MASS, computer (model, processor, memory, disk,
  temperature), system, browser and screen it is, and which parts are used. Nothing that identifies the home (no names,
  addresses, players, accounts or tokens), and the tab shows what it shares.
- On a display that follows dev, About says which build: *1.2.0 · dev 31 Dec, 12:40 (2508de0)*.

**Screens**
- The Corsair Xeneon Edge, another 14.5-inch 2560x720 touch screen, is reported working by people using MASS. The Pi
  setup guide now says how it differs from the LESOWN (full-size HDMI, USB-C DP-Alt Mode, no speakers) and which cables
  it needs.

**Updates from dev**
- After **Update from dev** (or following dev), the display now reloads on the new code by itself. It used to reload
  only when the version number changed, which an update from a branch usually doesn't do, so it carried on with the
  old page until restarted. The server tells the display which commit it is on (`build`), and an update from a branch
  only counts as working once the display has come back on the new code.

**Tests**
- `tools/run_tests.py` runs every test with the pretend Music Assistant set up the way each one needs, and catches a
  failed check even where a test exits with 0.

## 1.1.1 (28 Dec 2026)

**Start-up, on a PC most of all**
- MASS waits for the network to reach other computers (an IPv4 address) before it opens, not just for any address: a
  router's IPv6 address often comes first, and MASS could then sit on its logo for minutes. The music player waits the
  same way (run `~/mass/pi/install.sh` once after updating, answering *Keep playing music*, to get it).
- Connecting to Music Assistant gives up after 15 seconds without an answer, and tries again, instead of waiting as
  long as the browser would.

## 1.1.0 (28 Dec 2026)

**MASS on a small PC** ([guide](docs/guide/pc-setup.md))
- MASS now runs on a PC as well as a Raspberry Pi: an old Intel NUC, say, which draws the animations more smoothly.
  Install Debian 13 without a desktop, then run the same installer (`pi/install.sh`). On a PC it also installs the small
  desktop the Pi uses (labwc), Chromium and wlopm, and logs in by itself at boot (greetd). Everything else is as on a Pi:
  screen sleep, real touch, the music player (out of the PC's own sound, a USB DAC or HDMI) and updates.
- The update screens on the display and the phone name the system and the computer: "Debian" and "Restart the PC" on a
  PC, as before on a Pi.
- New guide pages: **[Choosing a PC](docs/guide/pc-setup.md#choosing-a-pc)** (what to look for second-hand, models to
  search for, and a prompt to ask an AI assistant about a listing), and
  **[Using the PC for other things too](docs/guide/pc-other-uses.md)** (what can share it, Home Assistant's options,
  and what can make the display or the music stutter).

**The music player**
- It waits for the network before it starts, so Music Assistant always finds it after a restart (on a PC it could
  start too early and stay hidden). Already a player? After updating, run `~/mass/pi/install.sh` once (answer *Keep
  playing music*) to get this.
- `pi/install.sh --player=HDMI` (or any card from `aplay -l`) chooses which sound card it plays from, such as the
  screen's own speakers; the choice is kept when the installer runs again.

**Start-up**
- MASS opens once the network is up, so it no longer says the shelf isn't available for a moment at every start.

## 1.0.0 (18 Dec 2026)

MASS 1.0, the first full release: everything in the 0.5 previews, and the changes below.

**Music Assistant 2.11**
- Ready for Music Assistant 2.11 (its changes checked against everything MASS asks of it), and still works with 2.10.
- The phone page says which Music Assistant account MASS signed in as, and Music Assistant's version. From Music
  Assistant 2.11 a member's own playlists and music accounts are theirs unless shared: the phone page and the guides say
  what that means for the display's token.

**The phone setup page**
- A menu across the top jumps to each part.
- Everything to do with Home Assistant (the connection, IR amp volume and the Room page) is optional, so it has moved to
  its own **Home Assistant set up** pages. The main settings show one line about it, and the Players part says how volume
  is done.
- The jukebox tick box has a **Party mode** heading of its own.

**Updates and the dev branch**
- Releases are made from `dev` into `main`, which holds only released versions.
- A developer option to follow `dev`, for trying new work early: on the display's About, tap the big MASS logo seven
  times, then confirm past a warning that dev is experimental. **Back to the releases** returns to the latest release.
  Switching takes the same care as an update, and goes back by itself if the display doesn't come back.
- A display following `dev` says so under *About*, shows what's new there, and updates from it with a tap (**Update from
  dev**, with **Go back**).

**Fixes**
- If Home Assistant refuses the token, the Room page settings on the phone now say so instead of "Checking Home Assistant…".
- Messages shown while the display's settings are open (such as an update error) are no longer hidden behind them.

**Docs**
- The README opens *What it does* with real footage of each music section, and its pictures are photos of a real display.
- Every section's guide, and Party mode's, opens with footage of MASS on a real bar display.
- The pictures in the phone setup guide show the new layout.
- Forms for reporting a problem or suggesting an idea on GitHub.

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
