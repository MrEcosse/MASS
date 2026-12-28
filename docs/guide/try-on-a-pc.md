[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Try MASS on a PC

You don't need a Raspberry Pi or a bar display to try MASS. Any computer will do: Windows, a Mac or Linux. This page takes
you through it step by step:

- **[Part 1: the demo](#part-1-the-demo)** — MASS with a made-up library. About 10 minutes, no Music Assistant needed.
- **[Part 2: your own Music Assistant](#part-2-your-own-music-assistant)** — your own albums, playlists, podcasts,
  audiobooks and radio, played on your own speakers. About 10 more minutes.

<p align="center"><img src="../media/albums.jpg" alt="MASS in a browser: the CD shelf with an album open" width="960"></p>

> **Good to know before you start**
> - MASS runs in a web browser. **Chrome, Edge or Chromium** work best; it is built and tested in Chromium.
> - MASS is made for a long, thin screen (2560 x 720). On an ordinary screen it fits itself to the width of the window,
>   with black above and below. That's expected.
> - A mouse works in place of touch: click to tap, drag to swipe, and hold the button down where MASS says *hold*.
> - MASS plays no sound itself. It is a remote control for Music Assistant: music plays on Music Assistant's players
>   (your speakers), not on the computer, unless the computer is one of those players.
> - These steps have been tested on **Windows** and **Linux** (and MASS runs on a Raspberry Pi). A Mac should work the
>   same way, but hasn't been tried yet; if something on these steps doesn't work, please open an issue.

---

## Part 1: the demo

### Step 1: Install Python (if you don't have it)

MASS comes with a small server written in Python. It needs **Python 3.9 or newer** and nothing else: no other packages.

**Check whether you have it.** Open a terminal (see Step 3 for how) and type:

| Windows | Mac and Linux |
|---|---|
| `py --version` | `python3 --version` |

If it answers with `Python 3.9` or higher (say `Python 3.12.4`), go on to Step 2. If it says the command isn't found, or
shows an older version, install Python:

- **Windows:** download it from [python.org/downloads](https://www.python.org/downloads/) and run the installer. On its
  first screen, tick **Add python.exe to PATH**, then click **Install Now**. (Or install *Python 3* from the Microsoft
  Store.) Close and reopen any terminal afterwards.
- **Mac:** download it from [python.org/downloads](https://www.python.org/downloads/) and run the installer. (If you use
  Homebrew: `brew install python`.)
- **Linux:** it is almost certainly there already. If not, install the `python3` package (on Debian and Ubuntu:
  `sudo apt install python3`).

### Step 2: Download MASS

1. Go to MASS on GitHub: **[github.com/MrEcosse/MASS](https://github.com/MrEcosse/MASS)**.
2. Click the green **Code** button, then **Download ZIP**.
3. Find the ZIP in your Downloads folder and unzip it:
   - **Windows:** right-click it, **Extract All…**, **Extract**.
   - **Mac:** double-click it.
   - **Linux:** right-click, **Extract Here** (or `unzip MASS-main.zip`).

You now have a folder called **`MASS-main`**. Inside it are `serve.py`, `index.html` and some folders. Move it somewhere
easy to find if you like, such as your Documents folder.

> Comfortable with git? `git clone https://github.com/MrEcosse/MASS.git` does the same, and `git pull` updates it later.

### Step 3: Open a terminal in the MASS folder

The terminal needs to be "in" the MASS folder, so that it can find `serve.py`.

- **Windows:** open the `MASS-main` folder in File Explorer (the one with `serve.py` in it). Click in the address bar at
  the top, type `cmd` in place of the path, and press **Enter**. A black Command Prompt window opens, already in the
  folder.
- **Mac:** open **Terminal** (Applications › Utilities, or search for it with Spotlight). Type `cd ` (with a space after
  it), drag the `MASS-main` folder from Finder onto the Terminal window, and press **Return**.
- **Linux:** open the folder in your file manager, right-click an empty part of it and choose **Open in Terminal**.

To check: type `dir` (Windows) or `ls` (Mac, Linux) and press Enter. You should see `serve.py` in the list.

### Step 4: Start MASS

Type this and press Enter:

| Windows | Mac and Linux |
|---|---|
| `py serve.py` | `python3 serve.py` |

It answers with something like:

```
MASS: http://localhost:8000/  (Ctrl+C to stop)
      phone setup is reachable at http://192.168.1.20:8000/setup with the code the display shows
```

MASS is now running. **Leave this window open**: closing it stops MASS.

> **Windows or Mac asks about the firewall?** Choose **Allow** (on Windows, for *Private networks*). That lets your phone
> reach the setup page in Part 2. The demo works either way.

### Step 5: Open the demo

Open Chrome or Edge and go to:

**[http://localhost:8000/?demo](http://localhost:8000/?demo)**

The Beyond the Veg animation plays, and then the shelf of the demo library appears: made-up artists and albums with
generated covers. Press **F11** (on a Mac: **Ctrl+Cmd+F**) for full screen, which makes it closest to a real display.

### Step 6: Have a look around

- **Tabs** along the bottom: Albums, Playlists, Podcasts, Audiobooks and Radio. See each one's page for what it does
  ([Albums](albums.md), [Playlists](playlists.md), [Podcasts](podcasts.md), [Audiobooks](audiobooks.md),
  [Radio](radio.md)).
- **Drag** the shelf sideways, or click a **letter** to jump along it. **Click** a spine to take it out, and the play
  button to "play" it. In the demo nothing makes a sound, but everything moves as it would.
- `http://localhost:8000/?demo&party` shows [Party mode](party.md), the jukebox, with a pretend party.

### Step 7: Stop MASS

Click in the terminal window and press **Ctrl+C**, or just close the window. To start it again, repeat Steps 3 and 4.

---

## Part 2: your own Music Assistant

### What you need

- A **Music Assistant** server you can open in a browser (for example the Home Assistant add-on, at
  `http://homeassistant.local:8095`). If you have only just set it up, give its first library sync time to finish:
  see [be patient with the first sync](first-sync.md).
- A **phone** on the **same Wi-Fi** as the computer. You set MASS up from the phone, so that you can paste the token
  there, and so that a display on the wall never needs a keyboard.
- MASS **running** on the computer (Part 1, Steps 3 and 4).

### Step 1: Open MASS without the demo

In the browser, go to **[http://localhost:8000/](http://localhost:8000/)** (the same address, without `?demo`).

The first time, MASS shows a QR code and **Set up MASS**:

<p align="center"><img src="../media/setup-qr.jpg" alt="MASS's first screen: a QR code and Set up MASS" width="960"></p>

### Step 2: Scan the QR code with your phone

1. Make sure the phone is on the **same Wi-Fi** as the computer (not a guest network, and not on mobile data).
2. Open the phone's **camera**, point it at the QR code, and tap the link that appears.

The **MASS setup page** opens on the phone.

<p align="center"><img src="../media/setup-phone.png" alt="The MASS setup page on a phone: Music Assistant address and token" width="300"></p>

> **The page doesn't open on the phone?** The QR code holds the computer's address, such as
> `http://192.168.1.20:8000/setup?k=…`. If it times out:
> - check that the phone really is on the same Wi-Fi as the computer;
> - allow MASS through the computer's firewall: on Windows, *Windows Security › Firewall & network protection ›
>   Allow an app through firewall*, and tick **Python** for *Private*; on a Mac, *System Settings › Network › Firewall ›
>   Options*, and allow incoming connections for **Python**;
> - on Windows, make sure your Wi-Fi is set to a **Private** network, not Public (*Settings › Network & internet ›
>   Wi-Fi › your network*).

### Step 3: Make a token in Music Assistant

MASS signs in to Music Assistant with a **long-lived token**, a long password-like code that you can take back at any time.

1. Open Music Assistant in a browser (on the phone or the computer).
2. Open **your profile** and create a **long-lived token**. Give it a name you will recognise, such as *MASS display*.
3. **Copy** the token.

> Tip: create the token as the person whose music MASS should show. From Music Assistant 2.11 a member's own playlists
> and music accounts are theirs unless shared ([more](phone-setup.md#music-assistant)). See also
> [Privacy and security](privacy.md).

### Step 4: Fill in the setup page

On the phone's setup page, under **Music Assistant**:

1. **Address:** the address you open Music Assistant at, **with its port**, for example `http://homeassistant.local:8095`
   or `http://192.168.1.10:8095`. (Not the Home Assistant address on port 8123.)
2. **Token:** paste the token.
3. Tap **Save and connect**.

On the computer, MASS connects and loads your library by itself; the first time takes a little while for a big library.

### Step 5: Choose the player

Still on the phone's setup page:

1. Under **Players**, tick the players (speakers) this display may control. If the computer itself is one of Music
   Assistant's players, choose **This device** for it.
2. Tap **Save players**.
3. MASS controls one player at a time. To choose which, click the player's name at the bottom right of MASS: it lists
   the players you ticked.

Now take an album out and press play: it plays on that player.

### Step 6: Everything else (optional)

The same phone page (every part of it is explained in [The settings: the phone setup page](phone-setup.md)) also has the sections to show, how long a browsed album stays out, a PIN to lock the settings, an IR
amp, Home Assistant and the [Room page](room.md). On the computer, **hold the gear** (bottom right, beside the player) for
the display's own settings, or to show the QR code again: a code works for 30 minutes.

Your settings are kept in `settings.json` in the MASS folder, so next time Steps 3 and 4 of Part 1 and the address
[http://localhost:8000/](http://localhost:8000/) are all you need.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| `'py' is not recognized` or `python3: command not found` | Python isn't installed, or wasn't added to PATH: see Part 1, Step 1. On Windows, also try `python serve.py`. |
| `can't open file 'serve.py'` | The terminal isn't in the MASS folder: see Part 1, Step 3. |
| `Address already in use` (on Windows: `Only one usage of each socket address`) | Something else is using port 8000. Start MASS on another port, such as `py serve.py 8080` / `python3 serve.py 8080`, and use `http://localhost:8080/`. |
| A blank page, or the browser shows a list of files | Use the address `http://localhost:8000/`, and don't double-click `index.html`: MASS has to come from `serve.py`. |
| The phone can't open the setup page | See the box under Part 2, Step 2 (same Wi-Fi, firewall, Private network). |
| **Can't reach Music Assistant** | Check the address and port (Music Assistant's, usually `:8095`) by opening it in the computer's browser. Hold the gear and show the QR code to fix the address or token. |
| **Music Assistant refused the token** | Make a new token (Part 2, Step 3) and paste it again. |
| The shelf is empty, or has only a few albums | Music Assistant may still be syncing your library: give it time, then use **Scan for new items** on the phone page. |
| The QR code has expired | Hold the gear on the computer and choose to show the QR code again. |
| You want to start the setup from scratch | Stop MASS, delete `settings.json` from the MASS folder, and start it again. |
| Forgotten the PIN | Stop MASS and run `py serve.py --reset-pin` / `python3 serve.py --reset-pin`, then start it again. |

## Next: a real display

Liked it? [Setting up a Raspberry Pi display](pi-setup.md) has the setup for a Raspberry Pi 5 with a 2560x720 bar display,
which starts MASS full screen at boot.
