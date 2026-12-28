[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Party mode: the jukebox

<p align="center"><img src="../media/party-real.gif" alt="Party mode on a real bar display: the jukebox, with guests' requests joining the queue" width="960"></p>
<p align="center"><em>On a real display: guests' requests join the queue and the next song drops onto the 45.
Full video: <a href="../media/party-real.mp4">party-real.mp4</a></em></p>

When Music Assistant's **Party plugin** is running a party, MASS turns into a jukebox by itself: the guests' QR code on
the coin plate, the song playing on a spinning 45, and what's coming next on title strips. There is no tab for it.

## When it shows
- MASS shows it while the plugin's **Enable Guest Access via QR Code** is switched on (Music Assistant 2.8 or newer:
  Settings > Plugins > Add a plugin > Party). Switch it off in Music Assistant and MASS goes back to the shelf within half
  a minute (that also ends every guest's session). Without the plugin, MASS never shows it.

## What it shows
- **The coin plate:** the guests' QR code, with the plugin's party name and QR text.
- **The record:** the song playing on a 45 that spins, with a label in colours from its artwork, and a tonearm that moves in
  as the song plays. A new song brings on the record changer: the arm lifts, the record slides away and the next drops on.
- **Title strips:** the next six songs. Songs guests asked for say **Requested**; songs they pushed up say **Boosted**, in
  the plugin's badge colours.
- **The party's player:** the plugin's **Party Player** (or the one playing, when set to Auto), which may be another player
  than the display's own; the bottom strip names it.

## Locked while it runs
No section tabs, no settings gear, no player list, no Room page, and nothing times out back to a shelf. Guests pick songs
on their phones; Music Assistant enforces the plugin's limits on adding, boosting and skipping. The display only shows the
party: it doesn't play, skip or change anything itself.

## Who can join
Whoever scans the QR code gets guest access to Music Assistant (search, add, boost). Without Music Assistant's remote access
or an external address, the link only works on your own network, and the coin plate says "on the Wi-Fi". That is Music
Assistant's rule, not MASS's.

## Turning it off for this display
Untick **Show the jukebox during a party** on the phone setup page (Display, under Party mode). This is also the way out if Music Assistant
can't be reached to switch guest access off.

`?demo&party` shows a pretend party with the demo library.

---
<p align="center"><img src="../media/party.gif" alt="Party mode with MASS's demo library: a short animation" width="960"></p>

*The animation above is MASS's demo library (made-up albums, shows and stations). Full-size video:
[party.mp4](../media/party.mp4) · still: [party.jpg](../media/party.jpg). They are made by `tools/record_docs.py`.*
