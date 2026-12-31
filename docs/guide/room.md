[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# The Room page: heating, lights and windows

<p align="center"><img src="../media/room-real.gif" alt="The Room page on a real display: heating, lights, scenes and blinds from Home Assistant" width="960"></p>
<p align="center"><em>On a real display: heating, lights, scenes and blinds from Home Assistant. Full video: <a href="../media/room-real.mp4">room-real.mp4</a></em></p>

With Home Assistant set up (on the phone page, under **Home Assistant set up**), the display can also be a wall plate for the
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

**Setting it up (on the phone only).** On the phone setup page, tap **Set up** beside **Home Assistant set up**, connect
Home Assistant, then tap **Set up** beside **Room page**:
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

**What MASS may do in Home Assistant** is in [Privacy and security](privacy.md): only the entities you ticked, and only the
actions that suit them.

---
<p align="center"><img src="../media/room.gif" alt="The Room page on MASS: a short animation" width="960"></p>

*The animation above uses a pretend Home Assistant (a living room). Full-size video: [room.mp4](../media/room.mp4) · still:
[room.jpg](../media/room.jpg). They are made by `tools/record_docs.py`.*
