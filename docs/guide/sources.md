[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# The Sources page: a WHARP remote

<p align="center"><img src="../media/sources-tv.jpg" alt="The Sources page: a clock, the source roller over push buttons, a brass control plate for the TV, and scenes" width="960"></p>

With [WHARP](https://github.com/MrEcosse/wharp) running the room's AV system, the display can be another remote for it,
in the Room page's brass-on-a-wall look. From left to right:

- **A clock** (the room's name on its face), or the room's **thermostat** to read. Tap the thermostat to set it on the Room page.
- **The source.** A roller window shows what is on (OFF when nothing is), over a push button for each of the room's
  activities. Press one and the drum spins round, slows, runs a little past and settles on it.
- **The controls**, on one brass plate. Volume and mute come first and biggest (hold − or + to keep going). Under them
  are the controls for the activity's layout, then its extra buttons. Without extra buttons the plate stays the same
  size and the controls get the room (a bigger D-pad). With nothing on, the plate says to choose a source.
- **Scenes and scripts**: the Room page's own, if it has any.

| Layout | Under volume and mute |
|---|---|
| **Smart TV** | Channel up and down, a D-pad with OK, and Menu, Home, Back and Guide |
| **Streaming box** | Previous, rewind, play/pause, fast forward, next, and return (`back`) |
| **Disc player** | The same, with stop and eject. (Disc players don't report the track or time, so there's no counter.) |
| **Volume only** | Nothing more: a plate such as "On the turntable", for a source with nothing to control, like vinyl |
| **Music Assistant** | Chooses the activity, then goes back to the shelves (on the activity's player), where the music is chosen |

<p align="center"><img src="../media/sources-fire.jpg" alt="The Sources page with Fire TV on: transport keys and the apps" width="960"></p>

## How it works

**MASS is purely a WHARP remote.** It never talks to the TV, the amp or anything else in the AV system:
- **Choosing a source** sets the room's **Activity Selector**, the dropdown helper that is WHARP's single source of truth.
  WHARP's Start and Off Activity blueprints switch everything over, exactly as for a press on the physical remote.
- **Every control** is a WHARP key name (`volume_up`, `mute`, `ok`, `channel_up`, `play_pause`…) pressed through the
  room's **WHARP - Send Key** script. The Router handles it like a key from the physical remote, so the activity's Device
  Mapper decides what it does.
- When the physical remote or a dashboard changes the activity, the page follows within a couple of seconds, and the
  display follows it even when the page is closed (it asks every 15 seconds): a source of its own brings its controls up,
  and Music goes back to the shelves.

**While a source of its own is on** (the TV, a streaming box, a CD, vinyl), the display stays on its controls, and the
shelves' tabs (Albums, Podcasts and so on) are hidden. Choose the Music Assistant source to see the shelves again.

**Music and its player.** Each Music Assistant activity plays on one player (chosen on the phone). Choosing the activity
puts the display on that player. Playing on that player from the shelves, with the activity not on (everything Off, say),
starts the activity first, so WHARP switches the amp on and to its input. MASS never switches off a source of its own to
play music: with the TV on, it says so instead. Stopping the music doesn't switch the activity off. A player that isn't
linked to an activity (a kitchen speaker, say) just plays.

The display can only press the page's own keys and its extra buttons' keys, and only through the script you chose.
MASS's server keeps the Home Assistant token, as for the Room page. A non-admin Home Assistant user can run the script and
set the selector, so the display's token doesn't need administrator rights.

**The mute lamp** flashes when you press MUTE, to show it was sent, then goes out. It doesn't stay lit: WHARP can't tell
MASS whether the amp is muted, and many amps unmute on volume up or from their own remote, so a lamp that stayed on would
often be wrong.

## Setting it up (on the phone)

First, in Home Assistant: a **WHARP - Send Key** script for the room, with that room's Router's Software remote name as
its **Default remote name** (see WHARP's [software remote](https://github.com/MrEcosse/wharp/blob/main/docs/software-remote.md) page).

Then on the phone setup page, open **Home Assistant set up**, connect Home Assistant, and tap **Set up** beside **WHARP remote**:
- **Activity Selector** and **Send Key script.** Ones with WHARP in their names come first, and are chosen for you if
  there are any. MASS lists the activities it finds; the Off option isn't a button of its own on the phone, but it is
  on the display (with an ivory cap).
- **On the left of the Sources page:** Clock or Thermostat (the Room page's heating).
- **The activities.** MASS guesses each one's layout from its name (TV is a Smart TV, Fire TV a streaming box, CD a disc
  player, Vinyl volume only, Music Music Assistant); change any that are wrong.
- **Extra buttons**, such as Netflix, HDMI 2 or Live TV. Type a label and tap **Add**. MASS gives it a spare WHARP key,
  `f12` first, then `f11` and so on. Tap the key to choose another: `red` to match the red button on your remote, say,
  or any key name your Device Mapper already uses. Then, in that activity's **Device Mapper**, map the key to what the
  button should do; the phone says which keys to map. (`activity_1` to `activity_8` are kept for the Router.)
- **Plays on**, for a Music Assistant activity: the player it plays on (from the players this display may use; with just
  one, it's that one). This display's own player is suggested.
- **Save WHARP remote.** A remote icon appears in the display's strip.

<p align="center"><img src="../media/phone-wharp.jpg" alt="The WHARP remote page on the phone" width="320"></p>

**The shelves' volume.** With a WHARP remote set up, the **Amp volume** page offers **WHARP remote** for a player: its
volume and mute keys on the shelves then press WHARP's `volume_up`, `volume_down` and `mute`, so the amp WHARP looks after
is the one they turn. The IR amp choice isn't needed in that room, since WHARP already handles the amp.

**Using it.** The remote icon opens it; the icon, a section tab or five minutes without a touch close it (but not while
a source of its own is on).

**With the Room page too,** there is one button in the strip for both. It opens Sources; **swipe left** for the Room page
and **right** to come back (or tap the dots at the bottom). The button on the Room page brings Sources back.
