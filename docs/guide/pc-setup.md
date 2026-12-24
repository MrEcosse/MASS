[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · PC setup · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md)

# Setting up a PC display (an old Intel NUC, say)

A Raspberry Pi 5 runs MASS well, but a small PC draws its animations more smoothly: the open spines, the glow behind
an album, the cassette deck. An old Intel NUC is ideal, and this guide follows one from bare to MASS: a **NUC5i3**
(5th-generation Core i3, 4 GB, a 120 GB SSD), whose Intel graphics Chromium handles well. Any 64-bit Intel or AMD
PC from about 2015 on should do the same.

The trade-off is power: a NUC uses roughly 6 to 10 W sitting at the shelf, where a Pi 5 uses 3 to 4 W. In return it
has room to spare for other jobs.

It ends up just like a Pi display: it starts at boot, logs in by itself, opens MASS full screen on a black screen,
updates itself from the phone page if you like, and can be a Music Assistant player. It uses the same installer, which
notices it is on a PC.

## What you need

- **The PC**, with its power supply, and a keyboard for the setup (afterwards it needs none).
- **The bar display**: see [the display we use](pi-setup.md#the-display-we-use).
- **Cables for the screen:**
  - **Picture:** check what came with the screen, and whether it fits your PC. Bar displays often have a **mini-HDMI**
    socket and come with a mini-HDMI to full-size HDMI cable, but many small PCs have no full-size HDMI socket: a NUC5,
    for one, has **mini-HDMI** and **mini DisplayPort**, so it needs a **mini-HDMI to mini-HDMI** cable (or mini
    DisplayPort to mini-HDMI). Look at the sockets on both before you start.
  - **Touch:** a **USB data cable** from the screen's touch (or USB-C) socket to one of the PC's USB sockets. Some
    screens also take their power this way, as [ours](pi-setup.md#the-display-we-use) does.
- **A USB stick** of 2 GB or more, for installing Debian (it is wiped).
- **Wired network** is easiest (Wi-Fi works too, if the PC has it: the installer asks).

## 1. Make the USB stick

On another computer:
1. Download Debian's installer: **debian-13.x.x-amd64-netinst.iso** from [debian.org/distrib](https://www.debian.org/distrib/)
   (the small "netinst" one; the rest comes over the network as it installs).
2. Write it to the stick with **[balenaEtcher](https://etcher.balena.io/)**: *Flash from file*, choose the ISO, *Select
   target*, choose the stick, *Flash*. (Raspberry Pi Imager's *Use custom* or Rufus do the same.)

Don't copy the ISO onto the stick as a file: that won't start. Written properly, the stick shows folders such as `EFI`,
`boot` and `pool`, not a single `.iso` file.

## 2. The BIOS, once

Switch on and press **F2** (on most NUCs; others use Del or F1) to open the BIOS settings:

- **Fast Boot: off** (*Boot › Boot Configuration*). With it on, a NUC doesn't look for USB sticks at all.
- **Boot USB Devices: on** there too. Secure Boot can stay on: Debian supports it.
- **After Power Failure: Power On** (*Power › Secondary Power Settings*). After a power cut it then starts again by
  itself, as a Pi does.
- If you can, update the BIOS first: Intel's NUC downloads are now on ASUS's support site.

Save and exit (**F10**).

## 3. Install Debian

1. Put the stick in and switch on, tapping **F10** straight away for the **boot menu**. Choose the entry starting
   **UEFI:** with the stick's name. (Use this menu even if you changed the boot order: a PC that had another system on it,
   Home Assistant OS say, otherwise starts that instead.)
2. Choose **Graphical install** (or plain **Install**, the same questions in a text menu, if the screens look odd).
3. Answer the questions as you like (language, keyboard, a name for the computer such as `mass-lounge`), except these:
   - **Root password: leave both boxes empty.** Your own user can then use `sudo`, which MASS's installer needs.
   - **Full name for the new user**: anything (it's only a label), such as your name or *MASS*.
   - **Username**: short and lower case, such as `mass`; it's what you log in with. Then a password you'll remember.
   - **Partitioning**: *Guided - use entire disk*. Choose the PC's own drive (its make and size, such as *Kingston 120 GB*),
     not the USB stick, then *All files in one partition*, then *Finish partitioning and write changes to disk* and
     *Yes*. This wipes the drive, and whatever was on it.
   - **Scan extra installation media**: No. **Archive mirror**: your country, then `deb.debian.org`; no proxy.
   - **Software selection**: untick **Debian desktop environment** and **GNOME**; tick **SSH server** and **standard
     system utilities**. MASS's installer brings the small desktop it needs.
   - **Install the GRUB boot loader**: Yes, on the PC's own drive.
4. When it's done, take the stick out and let it restart. You'll see a text login: log in with your username.

From now on you can also work from another computer: `ssh yourname@mass-lounge.local` (or the PC's address, which
`hostname -I` shows).

## 4. Install MASS

```
sudo apt install -y git
git clone https://github.com/MrEcosse/MASS.git ~/mass
~/mass/pi/install.sh
```

(The installer lives in the `pi` folder, but it works out that it's on a PC.) It asks for your password once, then:

- installs **labwc** (the small desktop a Pi uses), **Chromium**, **wlopm** (switching the screen off and on) and
  **greetd**, which logs you straight into labwc at every boot;
- installs **ddcutil**, so screen sleep can turn the backlight down, and adds you to the input and i2c groups;
- deals with a touch screen that also pretends to be a mouse, so the browser gets real touch;
- starts MASS's server at boot, and opens MASS full screen whenever the desktop starts;
- asks whether this PC should **play music** too (as a Sendspin player in Music Assistant), out of its headphone
  socket, a USB DAC, or the screen's HDMI;
- asks whether to keep MASS, Debian and the player **up to date by themselves**, overnight.

Then it offers to restart. After the restart the screen shows MASS's QR code: scan it with your phone and carry on with
[the phone setup](phone-setup.md), exactly as for a Pi. If the player was set up, choose **This device** beside it under
*Players*. The PC needs no keyboard after this.

`~/mass/pi/install.sh --dry-run` shows what it would do without changing anything, and it's safe to run again any
time. `~/mass/pi/install.sh --remove` takes MASS's start-up out again and puts Debian's own login back.

## Is it smooth?

It should be, straight away. To check that Chromium is using the graphics chip: with a keyboard plugged in, press
**Ctrl+T**, type `chrome://gpu` and Enter. Under *Graphics Feature Status*, *Compositing*, *Rasterization* and *WebGL*
should say **Hardware accelerated**. **Ctrl+W** closes it again. If they say *Software only*, tell us which PC it is
in an issue: Chromium can be told to use the chip anyway.

## When something isn't right

| What you see | What to do |
|---|---|
| The picture isn't 2560 x 720 | `WAYLAND_DISPLAY=wayland-0 wlr-randr` (over SSH) lists the outputs and their modes. Add a line to `~/.config/labwc/autostart`, before MASS's, such as `wlr-randr --output HDMI-A-1 --mode 2560x720` (or `--custom-mode 2560x720@60` if 2560x720 isn't listed; on mini DisplayPort the output is `DP-1`), and restart. |
| The screen doesn't dim when MASS sleeps | `ddcutil detect` should list the display. Some screens or ports don't pass the backlight control over HDMI; try the mini DisplayPort. The screen still switches off when it sleeps. |
| A text login instead of MASS | greetd didn't start: `systemctl status greetd`. Run `~/mass/pi/install.sh` again. |
| MASS doesn't start at boot | `systemctl --user status mass` and `journalctl --user-unit=mass -n 50 --no-pager`, as on a Pi. |
| The PC's player is silent (and not muted) | `aplay -l` lists the sound cards. A NUC's headphone socket is card *PCH*; the screen's HDMI sound is *HDMI*. `~/mass/pi/install.sh --remove-player`, then `--player` again, chooses afresh. |
| The first start stays on the Beyond the Veg logo | Press **F5** (or restart): MASS then starts. If it happens at every start, tell us in an issue. |
| No sound from the headphone socket | A fresh Debian can leave it muted. `alsamixer`, **F6** to choose *HDA Intel PCH*, raise *Master* and *Headphone* (**M** unmutes one showing *MM*), then `sudo alsactl store` to keep it. |
| The USB stick doesn't start, or the old system starts instead | Use the **F10** boot menu and its **UEFI:** entry for the stick; turn **Fast Boot** off in the BIOS; and check the stick was written with balenaEtcher (step 1). |
| It doesn't come back after a power cut | The BIOS setting *After Power Failure: Power On* (step 2). |

Everything else (updates, the PIN, the player's name) is the same as in [Setting up a Raspberry Pi display](pi-setup.md).
