[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · PC: other uses · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Using the PC for other things too

> **If you understand what follows and are confident doing it yourself, this is how you can use a MASS PC for other
> jobs as well.** It's an outline, not a step-by-step guide, and it isn't something we can help with for individual
> setups: Debian, Docker and Home Assistant each have their own documentation and communities for that. If something
> goes wrong, `~/mass/pi/install.sh` puts MASS's own parts back, but it won't untangle anything else.

A MASS display spends most of its time showing a shelf and waiting for a tap, so a [small PC](pc-setup.md) has plenty
to spare. Anything that runs in the background, with no screen, keyboard or sound of its own, can usually share it.

## What works, and what doesn't

**Fine to add:** programs that run in the background and are used over the network or by other computers. For example:
- **Music Assistant itself.** A good fit: then the display and its music server are one box. It runs in Docker, the
  same as on any Linux machine.
- **Home Assistant Container** (see [below](#home-assistant)), an **MQTT broker** (Mosquitto), **Zigbee2MQTT** or
  **Z-Wave JS** with a USB stick, **Node-RED**, the **ESPHome** dashboard.
- Small network services: a backup target, a file share, a VPN such as Tailscale or WireGuard.

**Not on a MASS PC:**
- **Anything that wants the screen, keyboard, mouse or touch.** The screen belongs to MASS: there is no desktop to run
  other windows in, and opening one over MASS breaks the display. Don't install a full desktop (GNOME, KDE and the like):
  it brings its own login screen, which fights greetd, the one that starts MASS.
- **Anything else playing sound through the same sound card as the MASS player.** The player holds its card while it
  plays. Another program can use a *different* card (a USB DAC, say).
- **Changing how the network is managed** (NetworkManager instead of Debian's own, say) unless you know what you're
  doing: MASS and its player wait for the network at start-up, and need it to come up by itself.
- **Home Assistant OS** directly on the PC: it is a whole operating system and replaces Debian and MASS with it
  (in a virtual machine is different: [below](#home-assistant)).

## Home Assistant

There are three ways people ask about, and they're not equal:
- **Home Assistant Container** (in Docker) runs alongside MASS without trouble. You get Home Assistant itself, but not
  its add-ons: things like Zigbee2MQTT or Mosquitto run as their own containers instead. Home Assistant
  documents it under *Installation › Linux › Container*.
- **Home Assistant OS in a virtual machine** (KVM with `virt-manager`, using Home Assistant's KVM image) gives you the
  full Home Assistant, add-ons and all. It needs memory set aside for it: on a 4 GB PC that's tight (give the VM 2 GB
  and there are a few hundred MB to spare), so 8 GB is much more comfortable. USB sticks (Zigbee, Z-Wave) are passed through to the VM.
- **Home Assistant Supervised** (Home Assistant OS's Supervisor installed on Debian) isn't an option any more.
  Home Assistant deprecated it in 2025.6 and ended support with 2025.12,
  leaving Home Assistant OS and Home Assistant Container as the supported ways to install it.

Think too about what depends on what: if this one PC runs Home Assistant, Music Assistant and the display, then a
restart or a fault takes all three away together. Many people keep Home Assistant on its own machine for that reason.

## Keeping MASS smooth

MASS needs little: Chromium showing the page (most of its memory, and the graphics chip for the animations) and the
player, which needs a steady trickle of CPU so the music doesn't break up. On our NUC (4 GB, of which Debian sees
3.7 GB), Debian, MASS, Chromium and the player together use about **1.3 GB**, leaving about **2.4 GB** free. What gets in their way:

- **Memory.** On a 4 GB PC that's about 2.4 GB to share out. A Home Assistant Container uses 0.5 to 1 GB
  (more with a big history), Music Assistant a few hundred MB. When memory runs out, Linux starts swapping and
  everything stutters, the display first. `free -h` shows what's left: keep some in hand. 8 GB is worth it if you add
  more than one or two things.
- **Heavy, bursty CPU work.** Video transcoding (Plex, Jellyfin), camera recording with object detection (Frigate),
  compressing big backups, or building things: these can take every core for minutes, and then the animations judder
  and the music can drop out. Run them somewhere else, or hold them back: Docker's `--cpus=1.5`, or a lower priority
  (`nice`, or `CPUWeight=` in a service's settings).
- **The disk.** Home Assistant's database and camera recordings grow; a full SSD stops everything, MASS included.
  `df -h /` shows the space.
- **The network ports.** MASS uses **8000** (its server, and the phone setup page) and the player **8928**. Don't give
  them to anything else. (Home Assistant's 8123 and Music Assistant's 8095 are fine.)
- **Overnight updates.** If you turned on MASS's overnight updates, they install Debian's updates (about 3:30 am),
  including Docker's if it came from Debian or Docker's own package list, which restarts its containers. MASS never
  restarts the PC by itself, but plan on the odd restart for kernel updates. If you'd rather choose when, turn the
  system's overnight updates off on the phone page and keep MASS's own.

`htop` (`sudo apt install htop`) shows what's busy at a glance: if MASS stutters, look there first.
