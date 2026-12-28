[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Privacy and security

MASS is a web page that runs in a browser on your display. Its only server is `serve.py`, which hands MASS's own files
to the browser on the same computer. It has no accounts, no analytics and no tracking, and it doesn't phone home (unless you turn on *Check for updates*:
see below).

**What it connects to**
- **Your Music Assistant server, and nothing else of yours.** It talks to Music Assistant over Music Assistant's
  official websocket API (the one its own web app and Home Assistant integration use), at the address in `config.js`.
  Cover art and station logos come through Music Assistant's own image proxy, so the browser doesn't fetch them from
  the internet.
- **Nothing on the internet**, apart from updates if you turn them on. The typefaces are part of MASS (the `fonts`
  folder), so the page makes no requests to Google Fonts or anywhere else, and it works on a display with no internet
  access.
- **GitHub, only with *Check for updates* on** (off to start with; on the phone page under *Updates*). Then `serve.py`
  asks GitHub's API for MASS's latest release about once a day: a plain request for the release list, with nothing about
  you or your music in it (GitHub sees the request come from your internet address, as for any web page). Updating,
  only when you choose to (or overnight, if you turn that on), fetches the new version from GitHub with `git`.
- **Raspberry Pi OS's servers and PyPI, only on a Pi set up by MASS's installer, and only with *Check for updates* (or
  updating by itself) on.** Then the Pi's own update helper looks for Raspberry Pi OS's updates, as `sudo apt update`
  does (the same Debian and Raspberry Pi servers the Pi always uses), and, if the Pi is a music player, asks PyPI (the
  Python package index) for Sendspin's latest version number. Again nothing about you or your music is sent.
- **Administrator rights, only for those updates.** MASS's server runs as you, not as the Pi's administrator. The
  installer lets it *start* four fixed jobs as administrator (look for updates, install them, update the player,
  restart the Pi), done by a helper only the administrator can change, and nothing else
  ([how](updates.md#raspberry-pi-os-and-the-music-player)).
- **Home Assistant only for an IR amp or the Room page, and only if you set them up.** Otherwise MASS doesn't connect
  to Home Assistant. With an IR amp (see [Volume, mute and amplifiers](../../README.md#volume-mute-and-amplifiers)), `serve.py` on the display calls the volume up,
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
- The token can do whatever the user it belongs to can do, and MASS sees the music that user can see. If your Music
  Assistant has user roles, consider a user for the display with the **User** role (not Administrator), and share with
  it what it should show; from Music Assistant 2.11 members' own playlists and music accounts are theirs unless shared
  ([more](phone-setup.md#music-assistant)).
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
