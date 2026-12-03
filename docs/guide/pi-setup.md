[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · Pi setup · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md)

# Setting up a Raspberry Pi display

This page takes you from a new Raspberry Pi to MASS starting full screen on a bar display every time it is switched on.
It takes about an hour, most of it waiting for downloads.

> An installer that does most of these steps by itself is on the way. Until then, the steps below are the way, and
> they are the ones MASS is used with every day.

**Contents:** [What you need](#what-you-need) · [1. Raspberry Pi OS](#1-put-raspberry-pi-os-on-the-card) ·
[2. Connect it up](#2-connect-the-screen) · [3. First start](#3-first-start) · [4. Download MASS](#4-download-mass) ·
[5. Try it](#5-try-it-by-hand) · [6. Start at boot](#6-start-mass-at-every-boot) · [7. Set up from your phone](#7-set-it-up-from-your-phone) ·
[8. Screen sleep](#8-screen-sleep-optional) · [9. Touch that is also a mouse](#9-a-touch-screen-that-is-also-a-mouse-optional) · [Updating](#updating-mass) · [If something goes wrong](#if-something-goes-wrong)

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

The first start takes a few minutes. The desktop appears.

1. Open a **Terminal** (the black icon at the top, or Ctrl+Alt+T) and bring everything up to date:
   ```
   sudo apt update && sudo apt full-upgrade -y
   ```
   (It asks for the password from step 1.) Let it finish, even if it takes a while: pulling the power while it runs
   leaves it half done (see [If something goes wrong](#if-something-goes-wrong)).
2. Open the settings tool:
   ```
   sudo raspi-config
   ```
   - **System Options › Boot / Auto Login › Desktop Autologin**: the Pi starts straight into the desktop, so MASS can
     start by itself.
   - **Display Options › Screen Blanking › No**: MASS has its own screen sleep, and the two shouldn't fight.

   Choose **Finish**, and say yes to restarting.
3. **Check the screen:** it should be the full 2560 x 720. If it isn't, open the menu › Preferences › Screen
   Configuration and choose 2560x720, or add `video=HDMI-A-1:2560x720@60` to the end of the single line in
   `/boot/firmware/cmdline.txt` and restart.
4. **Check the touch screen:** tap things on the desktop. (Some touch screens also tell the Pi they are a mouse. MASS
   works either way, but dragging is smoother with real touch: see [step 9](#9-a-touch-screen-that-is-also-a-mouse-optional).)

## 4. Download MASS

In a terminal:

```
git clone https://github.com/MrEcosse/MASS.git ~/mass
```

That puts MASS in a folder called `mass` in your home folder. Keeping it as a `git` copy makes updating one command.

## 5. Try it by hand

1. Start MASS's server:
   ```
   python3 ~/mass/serve.py
   ```
2. In a **second** terminal, open MASS in Chromium:
   ```
   chromium --password-store=basic http://127.0.0.1:8000
   ```
   (`--password-store=basic` stops Chromium asking for a keyring password, which MASS doesn't need.)
3. MASS shows a QR code. You can set it up now (step 7), or go on to step 6 first.
4. Close Chromium, and stop the server with **Ctrl+C** in its terminal.

## 6. Start MASS at every boot

```
~/mass/pi/install.sh
```

Run it as yourself, **not** with `sudo`. It:
- runs MASS's server as a background service, started at boot and restarted if it ever stops;
- opens Chromium full screen on MASS when the desktop starts;
- makes the desktop plain black with no icons, so you see black rather than the wallpaper before MASS appears.

Restart the Pi (`sudo reboot`). MASS should come up full screen by itself. (`~/mass/pi/install.sh --remove` takes all of
this out again and brings the normal desktop back.)

## 7. Set it up from your phone

Scan the QR code on the display with your phone, on the same Wi-Fi, and fill in your Music Assistant address and token,
and the player(s) the display may use. Every part of the phone page is explained, with pictures, in
**[The settings: the phone setup page](phone-setup.md)**.

## 8. Screen sleep (optional)

On the phone page, under **Display**, *The screen sleeps after* sends the screen to sleep when it hasn't been touched for
a while. The best way for it to sleep (the default) is **black, with the backlight turned down**, which needs one small
program, `ddcutil`, to turn the backlight down over HDMI:

```
sudo apt install ddcutil
echo i2c-dev | sudo tee /etc/modules-load.d/i2c-dev.conf
sudo modprobe i2c-dev
ddcutil detect
```

The second line makes sure the part `ddcutil` needs is loaded at every start. `ddcutil detect` should name your screen
(for example *Model: RTK FHD HDR*). If it says *Invalid display* or finds nothing, your screen doesn't allow its
backlight to be changed: choose **Black** on the phone page instead. How dark the backlight goes depends on the screen.

**Switched off** is also offered, but many bar displays switch their touch screen off with their power, and then a touch
can't wake them. Try it with a keyboard to hand before relying on it.

## 9. A touch screen that is also a mouse (optional)

Many cheap touch panels send each touch twice: once as a real touch screen, and once pretending to be a mouse. The
browser then often gets only the mouse, so dragging and flicking work (MASS handles that) but aren't as smooth as real
touch. You can tell the Pi to ignore the panel's mouse half:

1. List the input devices:
   ```
   sudo libinput list-devices | grep -E "^Device|^Kernel|^Id|^Capabilities"
   ```
   Look for your touch screen appearing **twice** with the same name and `Id`: once with **Capabilities: touch** and
   once with **Capabilities: pointer**. If it appears only once, as *touch*, there's nothing to do.
2. Note its `Id`, such as `usb:27c0:0859`: the first four characters after `usb:` are the maker (`27c0`), the next four
   the product (`0859`).
3. Make a rule that ignores the mouse half of that one device (put your two numbers in place of `27c0` and `0859`):
   ```
   echo 'ACTION=="add|change", KERNEL=="event*", ATTRS{idVendor}=="27c0", ATTRS{idProduct}=="0859", ENV{ID_INPUT_MOUSE}=="1", ENV{LIBINPUT_IGNORE_DEVICE}="1"' | sudo tee /etc/udev/rules.d/90-mass-touch.rules
   ```
4. Restart the Pi (`sudo reboot`) with a keyboard plugged in, just in case. The command from 9.1 should now show the
   screen once, as *touch*. Tap MASS, and `tail -n 5 ~/mass/diag.log` should say `pointer: touch`.

If touch stops working altogether, take the rule out again (with the keyboard, or over SSH):
`sudo rm /etc/udev/rules.d/90-mass-touch.rules && sudo reboot`.

## Updating MASS

```
cd ~/mass && git pull && systemctl --user restart mass
```

Then restart the Pi, or press F5 on a keyboard to reload the page.

---

## If something goes wrong

| What you see | What to do |
|---|---|
| **Forgotten the Pi's password** | In a terminal on the Pi, try `sudo passwd $USER`: on Raspberry Pi OS it often doesn't ask for the old one. If it does: put the card in another computer, add ` init=/bin/sh` to the end of the line in `cmdline.txt` (on the `bootfs` drive), start the Pi, and type `mount -o remount,rw /`, then `passwd yourname`, then `sync`; take ` init=/bin/sh` out again and restart. |
| `dpkg was interrupted, you must manually run 'sudo dpkg --configure -a'` | An update was cut off (often by pulling the power). Run `sudo dpkg --configure -a` and let it finish. |
| MASS doesn't start at boot | `systemctl --user status mass` shows whether the server is running and its last lines; `journalctl --user-unit=mass -n 50 --no-pager` shows more. Check that *Desktop Autologin* is on (step 3). |
| `journalctl --user` says *No journal files were found* | Raspberry Pi OS keeps them in the main log: use `journalctl --user-unit=mass` instead. |
| Something odd on the display | MASS keeps notes in `~/mass/diag.log`: `tail -n 40 ~/mass/diag.log`. Send them with any problem you report. |
| The screen went dark and won't wake | A key press or a mouse click usually wakes it. Over SSH: `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/$(id -u) wlopm --on '*'`. Then choose *Black, backlight turned down* on the phone page. |
| The touch screen stopped working | Unplug its USB cable and plug it in again, or restart the Pi. If it happens after screen sleep, don't use *Switched off*. If it started after step 9, take that rule out. |
| Dragging the shelf or lists feels sticky | `tail ~/mass/diag.log`: `pointer: mouse` means the browser gets the touch screen as a mouse. See step 9. |
| The picture isn't 2560 x 720 | See step 3.3. |
| A keyring password box at every start | Chromium was started without `--password-store=basic`: run `~/mass/pi/install.sh` again. |
| Forgotten the MASS settings PIN | `python3 ~/mass/serve.py --reset-pin`, then `systemctl --user restart mass`. |
