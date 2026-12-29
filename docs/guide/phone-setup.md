[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# The settings: the phone setup page

MASS is set up from a phone, not on the display. A wall display has no keyboard, and long things such as tokens and
addresses are far easier to paste on a phone. The display itself only has a few quick settings, under the gear.

**Contents:** [Opening the page](#opening-the-page) · [Music Assistant](#music-assistant) · [Players](#players) ·
[Display](#display) · [New in your library](#new-in-your-library) · [Updates](#updates) ·
[PIN for the settings](#pin-for-the-settings) · [Home Assistant set up](#home-assistant-set-up) (optional: [Connection](#connection) ·
[Amp volume](#amp-volume) · [Room page](#room-page)) · [The settings on the display](#the-settings-on-the-display) ·
[Where the settings are kept](#where-the-settings-are-kept)

Each part of the page has its own **Save** button, which saves only that part. "Saved" appears beside it, and the
display follows within a few seconds: there is no need to restart anything.

## Opening the page

The first time MASS starts, the display shows a QR code. After that, open it from the display: **hold the gear** (bottom
right) and choose **Phone setup**.

<p align="center"><img src="../media/display-phone-setup.jpg" alt="The display settings: Phone setup, with the QR code" width="960"></p>

1. Join the phone to the **same Wi-Fi** as the display.
2. Scan the QR code with the phone's camera and open the link.

The link holds a one-time code. It works for **30 minutes** after it was last used, a new code replaces the old one, and
it only works on your own network. If it has run out, the page says so: show the code on the display again and scan it.

<p align="center"><img src="../media/phone-expired.jpg" alt="The phone page when the link has run out: Scan the code again" width="360"></p>

<p align="center"><img src="../media/phone-menu.jpg" alt="The top of the phone page: the MASS logo, Setup, and the menu: Music Assistant, Players, Display, Party, Library, Updates, PIN, Home Assistant" width="360"></p>

**Finding your way.** A menu across the top of the page jumps to each part: *Music Assistant*, *Players*, *Display*,
*Party*, *Library*, *Updates*, *PIN* and *Home Assistant*, on two rows on a phone. It stays in view as you scroll. Everything to do with Home
Assistant is optional, so it has pages of its own: tap **Set up** beside **Home Assistant set up** at the bottom. On
those pages, the link at the top (or the phone's Back) goes back up a level.

## Music Assistant

<p align="center"><img src="../media/phone-ma.jpg" alt="The Music Assistant part: address, token, Save and connect" width="360"></p>

How the display reaches your Music Assistant.

- **Address:** the address you open Music Assistant at in a browser, **with its port**. For example:
  - `http://homeassistant.local:8095` — the Home Assistant add-on (8095 is Music Assistant's port, not Home
    Assistant's 8123);
  - `http://192.168.1.10:8095` — the same, by its IP address (more dependable if `.local` names don't work on your
    network);
  - `https://music.example.com` — if you reach Music Assistant through your own secure address.
- **Token:** a long-lived token from Music Assistant: open your profile in Music Assistant and create one, then paste it
  here. Once saved, the box says *Saved (paste a new one to change it)*: the token is never shown again, on the phone or
  anywhere else. Leave the box empty to keep the saved one.
- **Save and connect.** The line underneath says how it went: which Music Assistant account MASS signed in as, how many
  players there are, and Music Assistant's version, such as *Connected as Simon · 3 players in Music Assistant 2.11.0*.

> **Which account?** The display shows the music of the account its token belongs to. From **Music Assistant 2.11**, a
> household member's own playlists, and music accounts added as theirs (their own Spotify, say), are **theirs unless
> shared**: other accounts, administrators included, don't see them. So either:
> - create the token **as the person whose music the display is for**; or
> - give the display a Music Assistant user of its own (with the **User** role), create the token as that user, and in
>   Music Assistant **share** the playlists and music accounts it should show with that user.
>
> Music that was there before upgrading to 2.11 stays shared with the whole home. If a playlist or a music account is
> missing on the display, this is usually why. You can revoke the token in Music Assistant at any time; MASS then stops
> until you give it a new one.

## Players

<p align="center"><img src="../media/phone-players.jpg" alt="The Players part: Garden, Kitchen and Living Room ticked, Living Room is This device, and how volume is done" width="360"></p>

Which of Music Assistant's players (speakers) this display may control.

- **Tick** each player the display may use. Only ticked players appear in the display's player list (tap the player's
  name at the bottom right of the display to switch).
- **This device** marks the player that is the display's own, such as a speaker or amp connected to the Pi. It is then
  listed first on the display, as *This device*. Choose **None** if the display has no player of its own.
- Each player shows its kind and whether it is *offline* or *in use* right now.

**Example:** a display in the living room, with a Sendspin player on the Pi itself, that should also be able to play in
the kitchen and the garden: tick all three, and choose *This device* for Living Room (as in the picture).

Under the list, a line says how **volume** is done: through Music Assistant, unless you have set a player up with an
[IR amp](#amp-volume).

## Display

<p align="center"><img src="../media/phone-display.jpg" alt="The Display part: sections, browse time, screen sleep, and Party mode with the jukebox" width="360"></p>

- **Sections:** untick a section to hide its tab, say Audiobooks if you have none. (A section with nothing in it is
  hidden by itself anyway.)
- **A browsed item goes back after:** how long an album, tape or book you only browsed stays out before it goes back
  by itself (15 seconds to 5 minutes; 30 seconds to start with). Something that is playing stays out.
- **The screen sleeps after:** *Never* to start with, or 2 minutes to an hour without a touch. The screen fades to
  black; a touch wakes it, and that first touch only wakes it (nothing underneath is pressed). It never sleeps during a
  party.
  - **Stay awake while music is playing** (ticked to start with): it only sleeps when nothing is playing, and wakes by
    itself when music starts, say from your phone.
  - **While it sleeps:**
    - **Black, with the backlight turned down** (to start with): the picture goes black and MASS turns the screen's
      backlight right down over HDMI, so there is little glow. The screen stays on, so a touch wakes it at once and the
      touch screen is never lost. This needs `ddcutil` on the Pi (`pi/install.sh` puts it there) and a screen that allows
      it (check with `ddcutil detect`: it should name the screen); otherwise it is just black. How dark the backlight goes
      depends on the screen.
    - **Black:** only the picture goes black.
    - **Switched off:** the screen's power goes off (with `wlopm`), which saves the most. While it is off, MASS listens to
      the input devices itself, so a key or a mouse click switches it back on (the user MASS runs as needs to be in the
      `input` group, as Raspberry Pi OS's first user is). **But some screens switch their touch screen off with their
      power**, as the first bar display MASS was tried on does: then a touch can't wake it, and touch may not come back
      until the Pi is restarted. Try it before relying on it.
  - **On the sleeping screen** (not when it is switched off): *Nothing* (black, to start with), *The time*, or *The time
    and the weather*. Choose the **clock**: *MASS* (the brass one from the Sources page), *Analog* or *Digital* (both
    plain). The **weather** is a Home Assistant weather entity (Met.no's `weather.forecast_home`, which Home Assistant
    sets up, say): the temperature, the sky, and today's high and low. It needs Home Assistant set up. The clock is kept
    dim and moves a little every minute, so nothing burns into the screen.

    Leave Raspberry Pi OS's own *Screen Blanking* (in `raspi-config`, Display Options) off, so the two don't fight.
- **Party mode: Show the jukebox during a party:** while Music Assistant's Party plugin runs a party, the display shows the
  [jukebox](party.md) and nothing else. Untick it to keep this display out of parties. It is also the way out if Music
  Assistant can't be reached to end the party.

## New in your library

<p align="center"><img src="../media/phone-library.jpg" alt="New in your library: Scan for new items now" width="360"></p>

The display finds new albums, playlists, shows, books and stations by itself whenever Music Assistant finishes a sync,
and every hour. Added something just now? **Scan for new items now** asks it to look straight away.

## Updates

<p align="center"><img src="../media/phone-updates.jpg" alt="Updates: check once a day, a newer version with what's new, Update and Check now" width="360"></p>

- **Check for updates once a day** (off to start with): MASS's server asks GitHub for MASS's latest release, sending
  nothing about you or your music. A newer version then shows here, with what's new, and as a dot on the display's gear.
- **Update to …** moves MASS to the new version and restarts it; the display starts again by itself. MASS starts the new
  version once on its own first, and if that fails it stays as it is. If the display doesn't come back on the new
  version within a couple of minutes, MASS goes back to the one before by itself. Your settings are kept.
- **Go back to …** appears after an update: back to the version before.
- **Check now** looks straight away.

The same is on the display: hold the gear, *About*. Updating needs MASS to have been installed with `git` (as the
installer does); a copy from a ZIP is updated by hand. More in **[Updating MASS](updates.md)**.

## PIN for the settings

<p align="center"><img src="../media/phone-pin.jpg" alt="The PIN part: New PIN, Set PIN, Remove PIN" width="360"></p>

An optional PIN, 4 to 8 digits, that locks the settings **on the display** (the gear), so that a visitor can't change the
player or the sections. The phone page doesn't need it: it has the QR code's one-time code instead.

- **Set PIN** sets or changes it; **Remove PIN** takes it off.
- It is kept only as a salted hash, never as the PIN itself.
- **Forgotten it?** On the display's computer, run `python3 serve.py --reset-pin`.

With a PIN set, holding the gear on the display asks for it first:

<p align="center"><img src="../media/display-pin.jpg" alt="The display asking for the PIN" width="960"></p>

## Home Assistant set up

This set up is **optional**. You only need it for a [Room page](room.md) (heating, lights, scenes and blinds on the
display) or to control an **IR amp's** volume. Without it, MASS never talks to Home Assistant.

<p align="center"><img src="../media/phone-ha-link.jpg" alt="Home Assistant set up on the main settings: Connected · IR amp for Living Room · Room page: Living Room, and Set up" width="360"></p>

On the main settings it is one line, at the bottom, saying what is set up, such as *Connected · IR amp for Living Room ·
Room page: Living Room*. Tap **Set up** beside it. Its page starts by saying it is optional, then has the connection,
then a line each for amp volume and the Room page, each with a **Set up** of its own:

<p align="center"><img src="../media/phone-ha-intro.jpg" alt="The Home Assistant set up page: this set up is optional" width="360"><br>
<img src="../media/phone-ha-parts.jpg" alt="Further down: Amp volume (Living Room: IR amp) and Room page (Living Room: heating, 2 lights or switches, 1 scene, 1 curtain or blind), each with Set up" width="360"></p>

### Connection

<p align="center"><img src="../media/phone-ha.jpg" alt="Connection: address, token, Save and check, Remove token" width="360"></p>

The address and token. The other two parts need it.

- **Address:** your Home Assistant, for example `http://homeassistant.local:8123`.
- **Long-lived access token:** in Home Assistant, signed in as the user the display should use: your profile,
  **Security**, **Long-lived access tokens**, **Create token**. Paste it here.
- **Save and check** saves it and checks that Home Assistant answers, such as *Connected · 5 scripts and buttons*.
- **Remove token** deletes it from the display.

> **Make a separate Home Assistant user for the display**, not an administrator, and create the token as that user. A
> Home Assistant token can't be limited to a few things, so this keeps what it could do small. MASS itself only uses the
> scripts and entities you choose on this page. The token stays on the display: it is never sent to the display's
> browser or back to the phone. See [Privacy and security](privacy.md).

### Amp volume

<p align="center"><img src="../media/phone-volume.jpg" alt="The Amp volume page: Living Room set to IR amp with its three scripts" width="360"></p>

How each player's volume and mute are done. There is a line for each ticked player. The Home Assistant set up page shows
one line about it, such as *Living Room: IR amp. Other players through Music Assistant*; tap **Set up** beside it.

- **Music Assistant** (the usual choice): the display's volume and mute go to Music Assistant. That includes an amp you
  have linked to the player *in Music Assistant*: its Home Assistant plugin can hand a player's volume, mute and power to
  Home Assistant entities.
- **IR amp:** for an amp that only answers to an infrared remote. MASS presses your Home Assistant scripts (or buttons)
  for it instead:
  - **Volume up** and **Volume down**: for example `script.amp_volume_up` and `script.amp_volume_down`. Start typing
    and the box suggests the scripts and buttons Home Assistant has.
  - **Mute toggle** (optional): for example `script.amp_mute`.
  - **My volume scripts repeat themselves: send them a `steps` count** — tick this if your scripts take a `steps`
    variable, so that turning the volume up by five sends one call with `steps: 5` instead of five calls.
  - **Try −, Try +, Try mute** press them once from the phone, to check.

  This needs the [connection](#connection) to Home Assistant. In Music Assistant, set the player's own volume to fixed,
  so there is only one volume control. More in [Volume, mute and amplifiers](../../README.md#volume-mute-and-amplifiers).

### Room page

<p align="center"><img src="../media/phone-room.jpg" alt="The Room page settings: Living Room, with the heating, two lights, a scene and the bay curtains ticked" width="360"></p>

What goes on the [Room page](room.md): the heating, lights and switches, scenes and scripts, and curtains and blinds of
the room the display is in. Leave everything unticked and there is no Room page.

The Home Assistant set up page shows one line about it, such as *Living Room: heating, 2 lights or switches, 1 scene*,
or *Off*; tap **Set up** beside it. It needs the [connection](#connection) to Home Assistant.

- **Room name:** shown on the page, and taken off the front of names: with *Living Room*, "Living Room Lamps" shows as
  "Lamps".
- **Area:** shows only what Home Assistant has in one of its areas. It starts on the area with the same name as the room.
- **Find:** type part of a name to narrow the lists further.
- **The four lists:** tick what goes on the page, up to one thermostat, 10 lights and switches, 8 scenes and scripts, and
  4 curtains and blinds. Ticked ones always stay in the lists, and show on the display in the order you ticked them.
- **Name on the display:** each ticked one gets a box for a shorter name. In the picture, *Living Room Ceiling* will show
  as **Big light**; the others keep Home Assistant's names, shortened by the room name (the grey text in the box shows
  what the display will say).
- **Reversed** (curtains and blinds): tick it if Home Assistant says *open* when the curtain or blind is closed.

**Keep it to the essentials:** the few things you reach for from where the display is. Home Assistant's own app is the
place for the rest.

## The settings on the display

**Hold the gear** at the bottom right for a moment (a short tap only says *Hold the gear*), and enter the PIN if one is set.

<p align="center"><img src="../media/display-settings.jpg" alt="The display settings: Player, Sections, Radio keys, Phone setup, About" width="960"></p>

- **Player:** which of the ticked players the display controls. Music that is playing carries on on the old player.
- **Sections:** the sections in the bottom strip, how long a browsed item stays out, and **Scan for new items**.
- **Radio keys:** the radio's preset keys, with a button to clear each. (To save a station on a key, tune to it on the
  radio and hold the key down.)
- **Phone setup:** the QR code for this page.
- **About:** the version and how the display is connected.

## Where the settings are kept

Everything is saved on the display, in `settings.json` beside `serve.py`, readable only by the user MASS runs as. Nothing
is kept on the phone or sent anywhere else. To start again from scratch, stop MASS, delete `settings.json`, and start it
again: the display shows the QR code as on the first day.
