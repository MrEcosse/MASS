[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · Pi setup · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md)

# Setting up a Raspberry Pi display

This page takes you from a new Raspberry Pi to MASS starting full screen on a bar display every time it is switched on.
Apart from waiting for downloads, it is a few minutes' work: flash a card, type two lines, scan a QR code.

**Contents:** [What you need](#what-you-need) · [1. Raspberry Pi OS](#1-put-raspberry-pi-os-on-the-card) ·
[2. Connect it up](#2-connect-the-screen) · [3. First start](#3-first-start) · [4. Install MASS](#4-install-mass) ·
[5. Set up from your phone](#5-set-it-up-from-your-phone) · [Updating](#updating-mass) ·
[What the installer does](#what-the-installer-does) · [If something goes wrong](#if-something-goes-wrong)

---

## What you need

- **A Raspberry Pi 5** and its official **27 W USB-C power supply** (a weaker supply can make the Pi slow down or the
  USB touch screen drop out).
- **A microSD card**, 32 GB or more.
- **A bar display**, 2560 x 720, with a touch screen. MASS is built and tested on a 2560 x 720 bar display with a USB
  touch screen. Any screen works for trying it (MASS fits itself to the width), but touch makes it what it is.
- **Cables for the screen:**
  - **Picture:** the Pi 5 has **micro-HDMI** sockets, so you need a cable from micro-HDMI to whatever the screen has
    (often **mini-HDMI** on bar displays, or full-size HDMI).
  - **Touch:** a **USB data cable** from the screen's touch (or USB-C) socket to one of the Pi's USB sockets. Some
    screens also take their power this way.

  > A screen that shows its picture over a single USB-C cable from a laptop won't do that from a Pi 5: the Pi's USB-C
  > socket only takes power. Use HDMI for the picture and USB for touch.
- For setting up: a **phone** on the same Wi-Fi, and for the first start a **USB keyboard** (and mouse, if you like).
  Afterwards you can do everything over the network from another computer (SSH), or with the keyboard.
- **Music Assistant** running somewhere on your network. If it is new, give its first sync time: see
  [Setting up Music Assistant for the first time](first-sync.md).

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
2. The **touch cable** from the screen to one of the Pi's USB sockets.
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

(Run it as yourself, **not** with `sudo`. See [what the installer does](#what-the-installer-does).)

## 5. Set it up from your phone

After the restart, MASS opens full screen with a QR code. Scan it with your phone, on the same Wi-Fi, and fill in your
Music Assistant address and token and the player(s) the display may use. Every part of the phone page is explained,
with pictures, in **[The settings: the phone setup page](phone-setup.md)**. That includes **screen sleep**, which the
installer has already prepared the Pi for.

## Updating MASS

Turn on **Check for updates** on the phone page (under *Updates*). When a new version of MASS is out, a dot appears on
the display's gear, and the phone page and the display's *About* settings say what's new, with an **Update** button.
MASS starts the new version once on its own first; if that fails it stays as it is, and if the display doesn't come
back on the new version within a couple of minutes, MASS goes back by itself. **Go back** returns to the version before.
Your settings are kept.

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
- At the end it says if the screen isn't at 2560x720, and offers to restart.

Options:

| Command | What it does |
|---|---|
| `~/mass/pi/install.sh --dry-run` | Says what it would do, and changes nothing. |
| `~/mass/pi/install.sh --user-only` | Only MASS's start-up and the black desktop: nothing that needs a password. |
| `~/mass/pi/install.sh --remove` | Takes MASS's start-up and the touch-screen rule out again, and brings the normal desktop back. It leaves Desktop Autologin, screen blanking, `ddcutil` and your groups as they are. |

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
| Forgotten the MASS settings PIN | `python3 ~/mass/serve.py --reset-pin`, then `systemctl --user restart mass`. |
