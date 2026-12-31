[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · PC setup · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Setting up a PC display (an old Intel NUC, say)

A Raspberry Pi 5 runs MASS well, but a small PC draws its animations more smoothly: the open spines, the glow behind
an album, the cassette deck. An old Intel NUC or an ex-office "tiny" PC is ideal, often cheaper second-hand than a Raspberry Pi 5 kit
([Choosing a PC](#choosing-a-pc)). This guide follows one from bare to MASS: a **NUC5i3** (5th-generation Core i3,
4 GB, a 120 GB SSD), whose Intel graphics Chromium handles well. Of course any later spec chip with more memory will potentially be even faster.

The trade-off is power: a NUC uses roughly 6 to 10 W sitting at the shelf, where a Pi 5 uses 3 to 4 W. In return it
has room to spare for other jobs.

It ends up just like a Pi display: it starts at boot, logs in by itself, opens MASS full screen on a black screen,
updates itself from the phone page if you like, and can be a Music Assistant player. It uses the same installer, which
notices it is on a PC.

## Choosing a PC

Unlike the Pi, there are hundreds of small PCs to choose from. The ones worth looking at are the **ex-office "tiny" or
"micro" PCs** that businesses replace every few years: about the size of a NUC, quiet, and plentiful second-hand. On
eBay, a 6th- or 7th-generation one goes for **around £75** (Dec 2026). A guaranteed refurbished one may cost more - but often about the price of a Raspberry Pi 5 kit.

What matters for MASS:
- **The graphics, more than the processor.** MASS's animations are drawn by the graphics chip, so that's what makes it
  smoother than a Pi. Go for **Intel 6th generation or newer** (a Core i3/i5/i7 numbered 6xxx onwards, such as an
  i5-6500T), an **Intel Pentium/Celeron J4xxx or N100**, or an **AMD Ryzen**. A 5th-generation Intel, like our NUC5i3,
  is about where the line is. Older ones (2nd to 4th generation, such as an i5-3470T) will run MASS, but their graphics
  may be no smoother than a Pi 5's, which defeats the point.
- **A low-power chip** keeps the running cost down: models ending in **T** or **U** (i5-6500T, i3-7100T, i5-5250U), or an
  N100. Expect roughly 6 to 12 W at the shelf.
- **4 GB of memory** is plenty, and **any SSD** will do (MASS and Debian use a few GB).
- **The video sockets.** Check them against the screen's (see the cables, below). A PC with a **full-size HDMI** socket
  can use the cable that comes with most bar displays (mini-HDMI to HDMI). Some may have only **DisplayPort**, which needs a
  DisplayPort to mini-HDMI cable.

Good ones to search for (6th to 8th generation):

| Model | Video sockets (usually) | Notes |
|---|---|---|
| **Dell OptiPlex 3040 / 3050 / 5050 / 7050 Micro** | HDMI and DisplayPort | Plentiful; the HDMI takes the screen's own cable |
| **Lenovo ThinkCentre M700 / M710q / M910q Tiny** | DisplayPort (two), some with HDMI | Very common; check which sockets a listing has |
| **HP EliteDesk / ProDesk 400 / 600 / 800 G2 or G3 Mini** | DisplayPort (two), some with HDMI | Look for one with its power supply |
| **Intel NUC, 5th generation on** (NUC5i3, NUC6i3, NUC7i3…) | mini-HDMI or HDMI, and mini DisplayPort or USB-C | Ours: a NUC5i3 |

**Buying new?** A new mini PC with a warranty is fine too, but the cheap new ones (around £100) are often a new box
around an old chip: a 4th-generation Core i3 such as the i3-4005U, or an old Celeron such as the J1900. Their graphics
are older than the used bargains', so skip those. A new one that suits MASS is an **Intel N100 or N150** box, which
costs about £240 or more in the UK (Dec 2026). The best value is still a used ex-office tiny PC.

**Not sure about one? Ask an AI assistant.** Copy the listing's details (the title and the specifications: processor,
graphics, memory, storage, video sockets, power supply) and paste them after this:

> I want to run MASS (github.com/MrEcosse/MASS), a full-screen Chromium web page with smooth CSS animations, on a mini
> PC with Debian 13, driving a 2560x720 bar touch screen over HDMI (the screen has a mini-HDMI socket). It can also play
> music as a Sendspin player. MASS's guide asks for Intel 6th generation graphics or newer (or an N100/N150 or AMD Ryzen),
> 4 GB of memory, an SSD, and a low-power chip if possible. For the PC below, tell me: is its graphics chip newer and
> faster than a Raspberry Pi 5's for drawing a web page; which video sockets it has and which cable I need for a
> mini-HDMI screen; about how much power it uses at idle; whether Debian supports it without fuss; whether a power supply
> is included; and whether the price is fair.
> Here is the listing:

It should give a clear yes or no and the cable to buy. Check anything that matters (the sockets most of all) against the
photos in the listing, since AI answers, like listings, can be wrong.

Things to check in a listing: that the **power supply** is included (many tiny PCs need their own, often a Lenovo or Dell
laptop-style brick); that it has an **SSD**, not only a hard disk; and **which video sockets** it has. The Windows licence
doesn't matter: Debian replaces it. Nor does a PC sold with Linux already on it (Linux Mint, Ubuntu): install Debian
over it as below, since MASS's installer expects Debian without a desktop.

## What you need

- **The PC**, with its power supply, and a keyboard for the setup (afterwards it needs none).
- **The bar display**: see [the display we use](pi-setup.md#the-display-we-use).
- **Cables for the screen:**
  - **Picture:** check what came with the screen, and whether it fits your PC. Bar displays often have a **mini-HDMI**
    socket and come with a mini-HDMI to full-size HDMI cable, but many small PCs have no full-size HDMI socket: a NUC5,
    for one, has **mini-HDMI** and **mini DisplayPort**, so it needs a **mini-HDMI to mini-HDMI** cable (or mini
    DisplayPort to mini-HDMI). Look at the sockets on both before you start.
  - **The Corsair Xeneon Edge**, which users have reported working, has a **full-size HDMI** socket, so an ordinary HDMI
    cable (or the PC's socket to HDMI) does; or, from a PC whose USB-C carries a picture (Thunderbolt or USB4), a single
    USB-C cable for picture, touch and power. See [also reported working](pi-setup.md#also-reported-working-the-corsair-xeneon-edge).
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

## Using the PC for other things too

MASS leaves a small PC idle most of the time, so it can do other jobs that run in the background (Music Assistant
itself, Home Assistant Container, an MQTT broker…). What works, what doesn't, and what can make the display or the
music stutter: **[Using the PC for other things too](pc-other-uses.md)**.

## When something isn't right

To type commands on the PC, use SSH from another computer (PowerShell on Windows, Terminal on a Mac):
`ssh yourname@` and the PC's address, which your router's list of devices shows, such as `ssh mass@192.168.1.50`.
(`ssh yourname@mass-lounge.local`, with the name you gave the PC, often works too.)


| What you see | What to do |
|---|---|
| The picture isn't 2560 x 720 | `WAYLAND_DISPLAY=wayland-0 wlr-randr` (over SSH) lists the outputs and their modes. Add a line to `~/.config/labwc/autostart`, before MASS's, such as `wlr-randr --output HDMI-A-1 --mode 2560x720` (or `--custom-mode 2560x720@60` if 2560x720 isn't listed; on mini DisplayPort the output is `DP-1`), and restart. |
| The screen doesn't dim when MASS sleeps | `ddcutil detect` should list the display. Some screens or ports don't pass the backlight control over HDMI; try the mini DisplayPort. The screen still switches off when it sleeps. |
| A text login instead of MASS | greetd didn't start: `systemctl status greetd`. Run `~/mass/pi/install.sh` again. |
| MASS doesn't start at boot | `systemctl --user status mass` and `journalctl --user-unit=mass -n 50 --no-pager`, as on a Pi. |
| The PC's player isn't in Music Assistant after a restart | Update MASS and run `~/mass/pi/install.sh` again (answer *Keep playing music*): the player now waits for the network before it starts. Until then, `sudo systemctl restart sendspin` brings it back. |
| The PC's player is silent (and not muted) | `aplay -l` lists the sound cards. A NUC's headphone socket is card *PCH*; the screen's HDMI sound is *HDMI*. Check it's playing out of the one you expect: the installer says which ("out of …"). |
| I'd like the sound from the screen's own speakers (for testing, say) | `~/mass/pi/install.sh --player=HDMI` plays out of the screen's HDMI sound; `--player=PCH` goes back to the headphone socket. Any name from `aplay -l` works, such as a USB DAC's. The player keeps that choice when the installer runs again. |
| The very first start, straight after the installer, stays on the Beyond the Veg logo | Press **F5** (or restart). It happens only once, while Chromium sets itself up; later starts go straight into MASS. |
| No sound from the headphone socket | A fresh Debian can leave it muted. `alsamixer`, **F6** to choose *HDA Intel PCH*, raise *Master* and *Headphone* (**M** unmutes one showing *MM*), then `sudo alsactl store` to keep it. |
| The USB stick doesn't start, or the old system starts instead | Use the **F10** boot menu and its **UEFI:** entry for the stick; turn **Fast Boot** off in the BIOS; and check the stick was written with balenaEtcher (step 1). |
| It doesn't come back after a power cut | The BIOS setting *After Power Failure: Power On* (step 2). |

Everything else (updates, the PIN, the player's name) is the same as in [Setting up a Raspberry Pi display](pi-setup.md).
