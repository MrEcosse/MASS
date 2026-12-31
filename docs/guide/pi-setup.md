[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · Pi setup · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Setting up a Raspberry Pi display

Rather use a small PC, such as an old Intel NUC? It's smoother, for a few more watts: see
[Setting up a PC display](pc-setup.md). Everything after the install is the same.

This page takes you from a new Raspberry Pi to MASS starting full screen on a bar display every time it is switched on.
Apart from waiting for downloads, it is a few minutes' work: flash a card, type two lines, scan a QR code.

**Contents:** [What you need](#what-you-need) · [The display we use](#the-display-we-use) · [1. Raspberry Pi OS](#1-put-raspberry-pi-os-on-the-card) ·
[2. Connect it up](#2-connect-the-screen) · [3. First start](#3-first-start) · [4. Install MASS](#4-install-mass) ·
[5. Set up from your phone](#5-set-it-up-from-your-phone) · [Music from the Pi itself](#music-from-the-pi-itself) · [Updating](#updating-mass) ·
[What the installer does](#what-the-installer-does) · [If something goes wrong](#if-something-goes-wrong)

---

## What you need

- **A Raspberry Pi 5** and its official **27 W USB-C power supply** (a weaker supply can make the Pi slow down or the
  USB touch screen drop out, more so when the screen draws its power from the Pi, as ours does).
- **A microSD card**, 32 GB or more.
- **A bar display**, 2560 x 720, with a touch screen. MASS is built and tested on a 14.5-inch 2560 x 720 bar display
  with a USB touch screen: see [The display we use](#the-display-we-use). Any screen works for trying it (MASS fits
  itself to the width), but touch makes it what it is.
- **Cables for the screen:**
  - **Picture:** the Pi 5 has **micro-HDMI** sockets, so you need a cable from micro-HDMI to whatever the screen has
    (often **mini-HDMI** on bar displays, or full-size HDMI).
  - **Touch:** a **USB data cable** from the screen's touch (or USB-C) socket to one of the Pi's USB sockets. Some
    screens also take their power this way, as [ours](#the-display-we-use) does.

  > A screen that shows its picture over a single USB-C cable from a laptop won't do that from a Pi 5: the Pi's USB-C
  > socket only takes power. Use HDMI for the picture and USB for touch.
- For setting up: a **phone** on the same Wi-Fi, and for the first start a **USB keyboard** (and mouse, if you like).
  Afterwards you can do everything over the network from another computer (SSH), or with the keyboard.
- **Music Assistant** running somewhere on your network. If it is new, give its first sync time: see
  [Setting up Music Assistant for the first time](first-sync.md).
- **Optional: a sound card**, if the Pi should play the music itself (see [Music from the Pi itself](#music-from-the-pi-itself)).
  The Pi 5 has no headphone socket, so this means a DAC HAT on the Pi's pins, or a USB DAC.

## The display we use

MASS is built on a **14.5-inch, 2560 x 720 "stretched bar" touch monitor**, branded **LESOWN** on ours. Its label gives
the model as **P145GHT**, made by **Hengrui (Shenzhen) Technology Co., Ltd**. Many sellers stock it, and the same screen
turns up under other brand names too: search for *P145GHT*, *LESOWN 14.5 inch 2560x720* or *14.5 inch 2560x720 bar
touch monitor*, and compare the pictures with this description.

- **Screen:** 14.5 inches, 2560 x 720, 60 Hz, about 400 cd/m², a capacitive **touch** screen, and about 37 cm across.
- **Connectors on a block on the back**, not along the edge of the screen, which keeps the edges clean for a shelf or a
  frame: **mini-HDMI**, a **full-featured USB-C** (picture, touch and power, from a laptop), and a **USB-C for power**.
  On the side: an **audio output**, the **on-screen menu** buttons and **on/off**. It also has small speakers.
- **In the box** (usually): a mini-HDMI to HDMI cable, a USB-C to USB-C cable, a USB-A to USB-C cable and a stand that
  comes off. For the Pi you also need a **micro-HDMI to mini-HDMI** cable (see [Connect the screen](#2-connect-the-screen));
  for a PC, a cable from its socket to mini-HDMI (a NUC5: mini-HDMI to mini-HDMI, see [Setting up a PC display](pc-setup.md#what-you-need)).

How ours is connected to the Pi 5 (three cables):
1. The Pi's own **27 W power supply** into the Pi.
2. The **USB-A to USB-C cable from the box**, from one of the Pi's USB sockets to the screen's **USB-C power** socket.
   This one cable powers the screen *and* carries its touch.
3. A **micro-HDMI to mini-HDMI** cable for the picture, from the Pi's HDMI 0 socket to the screen's mini-HDMI.

What we found with it:
- Touch works straight away on the Pi. (On a Windows laptop, the single full-featured USB-C cable gave the picture and
  the speakers, but no touch.)
- Its touch controller shows up as a touch screen *and* a mouse. The installer spots that and sets up real touch (smooth
  scrolling, no cursor): see [what the installer does](#what-the-installer-does).
- MASS can **dim** it over the HDMI cable (DDC/CI) when it sleeps, which is the default. Switching the screen right off
  (*Off* on the phone page) isn't recommended for this one: its touch controller disappears in power-saving and only
  comes back when the Pi is restarted.

### Also reported working: the Corsair Xeneon Edge

People using MASS have reported it working on the **Corsair Xeneon Edge** (CC-9011306-WW and its colour versions), a
better-known 14.5-inch, 2560 x 720 touch screen at about **£220** (Dec 2026). We haven't tried one ourselves, so here's
what's different on paper:

- **Full-size HDMI** (HDMI 2.0) instead of mini-HDMI: a Pi needs a **micro-HDMI to HDMI** cable, and a PC with a
  full-size HDMI socket uses an ordinary HDMI cable.
- **USB-C with DisplayPort (DP-Alt Mode):** one cable for picture, touch and power, from a PC with a USB-C port that
  carries a picture (Thunderbolt or USB4). A Pi's USB-C is only for its own power, so on a Pi use HDMI.
- **Touch and power over USB:** with HDMI for the picture, a **USB-C to USB-A** cable from the Pi or PC's USB socket to
  the screen carries its touch and powers it, as with the LESOWN. Corsair's iCUE software isn't needed: on HDMI or
  USB-C it's an ordinary touch monitor.
- **No speakers,** so `--player=HDMI` has nothing to play through: use the Pi or PC's own sound, a DAC or a USB DAC.
- **A magnetic stand and back,** and a ¼-20 thread for mounting, rather than VESA.

Whether MASS can dim it over HDMI when it sleeps, and whether its touch also shows up as a mouse, we don't know yet:
the installer handles either way. If you use one, we'd love to hear how it goes (an issue on GitHub is ideal).

**Building your own frame?** The same panel is also sold bare, as the screen with its driver board (and a touch
controller board), with no case: handy for a custom frame or shelf, perhaps with the Pi inside it too. We haven't tried
one yet. Check that it's 2560 x 720 with a USB touch controller, and has an HDMI input.

## 1. Put Raspberry Pi OS on the card

On another computer:

1. Install **Raspberry Pi Imager** from [raspberrypi.com/software](https://www.raspberrypi.com/software/) and open it.
2. **Device:** Raspberry Pi 5. **Operating system:** *Raspberry Pi OS (64-bit)*, the one **with the desktop**.
   **Storage:** your microSD card.
3. When it offers to **customise the settings**, say yes and fill in:
   - a **hostname**, such as `mass` (you can then reach it as `mass.local`);
   - a **username and password**. Choose something you will remember, and **write the password down**: you need it
     for any command that starts with `sudo`, and it is easy to forget in the weeks after;
   - your **Wi-Fi** name and password, and your country;
   - under *Services*: **Enable SSH**, with password authentication, so you can reach the Pi from another computer.
4. **Write** the card, and put it in the Pi.

## 2. Connect the screen

1. The **picture cable** from the screen to the Pi's micro-HDMI socket next to the USB-C power socket (**HDMI 0**).
2. The **touch cable** from the screen to one of the Pi's USB sockets. (On [our screen](#the-display-we-use) that's the
   USB cable from the box, into the screen's USB-C power socket: it powers the screen and carries the touch.)
3. A keyboard, for now.
4. Power last.

## 3. First start

The first start takes a few minutes; then the desktop appears. Open a **Terminal** (the black icon at the top, or
Ctrl+Alt+T) and bring everything up to date:

```
sudo apt update && sudo apt full-upgrade -y
```

It asks for the password from step 1. Let it finish, even if it takes a while: pulling the power while it runs leaves it
half done (see [If something goes wrong](#if-something-goes-wrong)).

## 4. Install MASS

In the terminal, type these two lines:

```
git clone https://github.com/MrEcosse/MASS.git ~/mass
~/mass/pi/install.sh
```

The first downloads MASS into a folder called `mass` in your home folder. The second sets the Pi up as a MASS display:
it asks for your password once, says what it does as it goes, and at the end offers to restart. Say yes.

If the Pi has a sound card (or the screen has speakers), it also asks **"Play music through this Pi as well?"**: see
[Music from the Pi itself](#music-from-the-pi-itself).

(Run it as yourself, **not** with `sudo`. See [what the installer does](#what-the-installer-does).)

## 5. Set it up from your phone

After the restart, MASS opens full screen with a QR code. Scan it with your phone, on the same Wi-Fi, and fill in your
Music Assistant address and token and the player(s) the display may use. Every part of the phone page is explained,
with pictures, in **[The settings: the phone setup page](phone-setup.md)**. That includes **screen sleep**, which the
installer has already prepared the Pi for.

## Music from the Pi itself

MASS controls any Music Assistant player: a smart speaker, an amp, another room. It can also make **the Pi itself a
player**, so the display plays its own music, out of a sound card into your amp or powered speakers. It uses
**[Sendspin](https://www.sendspin-audio.com/)**, Music Assistant's own way of streaming to players.

**What you need:** a **sound card**, as the Pi 5 has no headphone socket:
- a **DAC HAT**, a small board on the Pi's 40 pins, with RCA or headphone sockets. Tested: the
  **Waveshare PCM5122 Audio Board (A)**, which Raspberry Pi OS recognises by itself (as *IQaudIODAC*).
- or a **USB DAC**;
- or, with neither, the **screen's own speakers** over HDMI, if it has any.

In Music Assistant, the **Sendspin** player provider needs to be on (Settings › Providers; it usually is).

**Setting it up:** the installer asks *"Play music through this Pi as well?"*. Say yes, and give it a name for Music
Assistant (Enter takes *MASS* and the Pi's name). Or, any time later:

```
~/mass/pi/install.sh --player
```

It finds the sound card (a HAT or USB card first, the screen's HDMI sound only if there's nothing else), installs
Sendspin as a background service that starts at every boot, under its own user that can play sound and nothing else,
and points it at the card, converting the sound to whatever the card takes. A few seconds later the player appears in
Music Assistant. Then on the phone page, under **Players**, choose **This device** beside it: the phone page points it
out.

**Volume:**
- **Into powered speakers** (or headphones): MASS's volume, and Music Assistant's, sets the Pi's level. Set the card's
  own level once, fairly high, so the slider has its full range: `alsamixer`, F6 to choose the card, and the arrow keys
  on its level (*Digital* on the Waveshare board).
- **Into an amp with its own volume:** leave the slider near the top, and use the amp. Or have MASS turn the amp itself:
  see [Volume, mute and amplifiers](../../README.md#volume-mute-and-amplifiers).

**Taking the sound card out:** switch the Pi off first. With the card gone, the player still shows in Music Assistant but
plays nothing, so stop it too: `~/mass/pi/install.sh --remove-player`. (Running `~/mass/pi/install.sh --player` again
after fitting a card, or a different one, sets it up for that card.)

**Keeping it cool:** a HAT sits over the Pi, and on the official case it covers part of the fan. MASS and one stream
of music are a light load, but check once it has been playing for half an hour: `vcgencmd measure_temp` should be under
about 70 °C, and `vcgencmd get_throttled` should say `throttled=0x0`. If not, raise the HAT on taller spacers (with a
stacking header), or use the Pi's Active Cooler with the case lid off.

**Choosing the sound card yourself.** The installer picks one (a DAC HAT or USB first, then HDMI). To choose another,
give its name from `aplay -l`: `~/mass/pi/install.sh --player=vc4hdmi0` for the screen's HDMI sound, say, or the name
of a USB DAC. The player keeps that choice when the installer runs again.

## Updating MASS

Turn on **Check for updates** on the phone page (under *Updates*). When a new version of MASS is out, a dot appears on
the display's gear, and the phone page and the display's *About* settings say what's new, with an **Update** button,
and afterwards a **Go back** button. Your settings are kept. Raspberry Pi OS and the music player are updated from
there too, and all three can update by themselves overnight (the installer asks). **[Updating MASS](updates.md)** goes
through it all.

By hand, instead: `cd ~/mass && git pull && systemctl --user restart mass`, then restart the Pi (or press F5).

---

## What the installer does

`pi/install.sh` does these, each only if it isn't done already, so it is safe to run again (say after changing the
screen):

- **The desktop logs in by itself** (Desktop Autologin), so MASS can start with no one there, and **Raspberry Pi OS's
  own screen blanking is off**, as MASS has its own screen sleep. (Both through `raspi-config`, without its menus.)
- **`ddcutil`**, so screen sleep can turn the screen's backlight down over HDMI, and the `i2c-dev` module it needs,
  loaded at every start.
- **Your user in the `input` and `i2c` groups**: screen sleep reads the touch screen to wake it, and talks to the screen
  over HDMI.
- **A touch screen that also pretends to be a mouse** (many cheap panels send every touch twice, once as touch and once
  as a mouse): the installer finds it, by a USB device having both a touch-screen and a mouse part, and has the Pi ignore
  the mouse part, so the browser gets real touch and scrolling is smooth. It names the screen when it does this. An
  ordinary mouse is never touched.
- **MASS's server starts at boot** (a background service, restarted if it ever stops), **Chromium opens it full screen**
  when the desktop starts, and the desktop is plain black, so you see black rather than the wallpaper before MASS.
- **Updates from the display and the phone**: a small helper that installs Raspberry Pi OS's and the player's updates
  (`/usr/local/lib/mass/mass-system`, which only the administrator can change), its services and nightly timer, and a
  rule letting MASS start those four jobs and nothing else. It asks once whether to **keep everything up to date by
  itself, overnight** (`--auto-updates` / `--no-auto-updates` answer for you). See [Updating MASS](updates.md).
- **If you say yes (or give `--player`): the Pi plays music too**, as a Sendspin player in Music Assistant. It installs
  Sendspin under its own `sendspin` user (in the `audio` group, and nothing else), adds an output called `mass_player`
  that goes to the sound card it found (`/etc/alsa/conf.d/60-mass-player.conf`), and a service that starts at boot
  (`sendspin.service`). See [Music from the Pi itself](#music-from-the-pi-itself).
- At the end it says if the screen isn't at 2560x720, and offers to restart.

Options:

| Command | What it does |
|---|---|
| `~/mass/pi/install.sh --dry-run` | Says what it would do, and changes nothing. |
| `~/mass/pi/install.sh --user-only` | Only MASS's start-up and the black desktop: nothing that needs a password. |
| `~/mass/pi/install.sh --remove` | Takes MASS's start-up, the touch-screen rule and the update helper out again, and brings the normal desktop back. It leaves Desktop Autologin, screen blanking, `ddcutil` and your groups as they are. |
| `~/mass/pi/install.sh --player` | Makes the Pi a music player too, without asking (or sets it up again for a different sound card). `--no-player` doesn't ask. |
| `~/mass/pi/install.sh --auto-updates` | Keeps MASS, Raspberry Pi OS and the player up to date by themselves, overnight, without asking. `--no-auto-updates` turns that off. (The phone page can change each one.) |
| `~/mass/pi/install.sh --remove-player` | Stops the Pi being a player: the service and its output go. The `sendspin` user and Sendspin's files stay (`sudo userdel -r sendspin` removes them). |

<details><summary>Doing it by hand instead</summary>

- Desktop Autologin and screen blanking: `sudo raspi-config`, **System Options › Boot / Auto Login › Desktop Autologin**,
  and **Display Options › Screen Blanking › No**.
- `ddcutil`: `sudo apt install ddcutil`, then `echo i2c-dev | sudo tee /etc/modules-load.d/i2c-dev.conf` and
  `sudo modprobe i2c-dev`. `ddcutil detect` should name your screen.
- Groups: `sudo usermod -aG input,i2c $USER` (then restart).
- A touch screen that is also a mouse: `sudo libinput list-devices | grep -E "^Device|^Id|^Capabilities"` shows it twice
  with the same `Id` (such as `usb:27c0:0859`), once as *touch* and once as *pointer*. Then, with your two numbers:
  ```
  echo 'ACTION=="add|change", KERNEL=="event*", ATTRS{idVendor}=="27c0", ATTRS{idProduct}=="0859", ENV{ID_INPUT_MOUSE}=="1", ENV{LIBINPUT_IGNORE_DEVICE}="1"' | sudo tee /etc/udev/rules.d/90-mass-touch.rules
  ```
  and restart.
- Starting at boot: `~/mass/pi/install.sh --user-only`.
- Trying MASS without starting it at boot: `python3 ~/mass/serve.py`, and in another terminal
  `chromium --password-store=basic http://127.0.0.1:8000`.

</details>

## If something goes wrong

| What you see | What to do |
|---|---|
| **Forgotten the Pi's password** | In a terminal on the Pi, try `sudo passwd $USER`: on Raspberry Pi OS it often doesn't ask for the old one. If it does: put the card in another computer, add ` init=/bin/sh` to the end of the line in `cmdline.txt` (on the `bootfs` drive), start the Pi, and type `mount -o remount,rw /`, then `passwd yourname`, then `sync`; take ` init=/bin/sh` out again and restart. |
| `dpkg was interrupted, you must manually run 'sudo dpkg --configure -a'` | An update was cut off (often by pulling the power). Run `sudo dpkg --configure -a` and let it finish. |
| MASS doesn't start at boot | `systemctl --user status mass` shows whether the server is running and its last lines; `journalctl --user-unit=mass -n 50 --no-pager` shows more. Run `~/mass/pi/install.sh` again: it turns Desktop Autologin back on. |
| `journalctl --user` says *No journal files were found* | Raspberry Pi OS keeps them in the main log: use `journalctl --user-unit=mass` instead. |
| Something odd on the display | MASS keeps notes in `~/mass/diag.log`: `tail -n 40 ~/mass/diag.log`. Send them with any problem you report. |
| The screen went dark and won't wake | A key press or a mouse click usually wakes it. Over SSH: `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/$(id -u) wlopm --on '*'`. Then choose *Black, backlight turned down* on the phone page. |
| The touch screen stopped working | Unplug its USB cable and plug it in again, or restart the Pi. If it happens after screen sleep, don't use *Switched off*. If it started after installing, take the touch-screen rule out: `sudo rm /etc/udev/rules.d/90-mass-touch.rules && sudo reboot`. |
| Dragging the shelf or lists feels sticky | `tail ~/mass/diag.log`: `pointer: mouse` means the browser gets the touch screen as a mouse. If you plugged the screen in after installing, run `~/mass/pi/install.sh` again. |
| The picture isn't 2560 x 720 | Open the menu › Preferences › Screen Configuration and choose 2560x720, or add `video=HDMI-A-1:2560x720@60` to the end of the single line in `/boot/firmware/cmdline.txt` and restart. |
| A keyring password box at every start | Chromium was started without `--password-store=basic`: run `~/mass/pi/install.sh` again. |
| Run the installer again | Any time, say after changing the screen: it only changes what needs changing. `~/mass/pi/install.sh --dry-run` shows what it would do first. |
| The Pi's player is in Music Assistant but silent | `journalctl -u sendspin -n 30 --no-pager` shows its log. *Sample format not supported* means it isn't using MASS's output: run `~/mass/pi/install.sh --player` again. `aplay -l` lists the sound cards the Pi can see: if yours isn't there, switch off and check the HAT is pressed fully onto the pins. |
| Updating Sendspin | `sudo -u sendspin bash -lc 'uv tool upgrade sendspin' && sudo systemctl restart sendspin` |
| Forgotten the MASS settings PIN | `python3 ~/mass/serve.py --reset-pin`, then `systemctl --user restart mass`. |
