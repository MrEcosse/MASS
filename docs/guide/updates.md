[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · Updates · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Updating MASS

New versions of MASS come out as **releases** on GitHub, each with a version number and a list of what's new
([all releases](https://github.com/MrEcosse/MASS/releases) · [CHANGELOG](../../CHANGELOG.md)). MASS can check for them
itself, tell you when one is out, and update on a tap, with a way back if you'd rather not keep it. On a Pi set up with
MASS's installer, it does the same for **Raspberry Pi OS** and the Pi's own **music player**, and it can do all of it
**by itself, overnight**.

**Contents:** [Which version am I on?](#which-version-am-i-on) · [Turning on Check for updates](#turning-on-check-for-updates) ·
[When a new version is out](#when-a-new-version-is-out) · [Updating](#updating) · [Going back](#going-back) ·
[Raspberry Pi OS and the music player](#raspberry-pi-os-and-the-music-player) · [Updating by itself, overnight](#updating-by-itself-overnight) ·
[If something goes wrong](#if-something-goes-wrong) · [Updating by hand](#updating-by-hand) · [About the version numbers](#about-the-version-numbers)

**On a [PC display](pc-setup.md)** it all works the same way: where this page says Raspberry Pi OS, read Debian, and
for the Pi read the PC (the display and the phone page say so themselves).

## Which version am I on?

On the display, hold the gear (top right) and open **About**: the first line says *MASS 1.0.0*, say. On a display that
follows dev, it also says which build of dev: its date and commit, such as *1.1.1 · dev 29 Dec, 21:02 (2508de0)*. The phone setup
page says it too, under *Updates*: "This display runs MASS 1.0.0".

## Turning on Check for updates

Checking is **off to start with**. To turn it on:

1. Open the phone setup page (scan the QR code on the display, or hold the gear and choose *Phone setup*).
2. Scroll to **Updates** and tick **Check for updates once a day**.

That's all. A minute after MASS starts, and then about once a day, MASS's server on the Pi asks GitHub for the latest
release. It sends nothing about you, your music or your home: it is the same as opening the releases page in a browser
([Privacy and security](privacy.md) has the details). Nothing changes on the Pi until you choose to update.

You can also look straight away at any time with **Check now**, on the phone page or on the display's *About* page,
whether or not the daily check is on.

## When a new version is out

- A small **dot appears on the display's gear**.
- The display's **About** page and the phone page's **Updates** section say which version is out, with what's new in it,
  and an **Update** button.

<p align="center"><img src="../media/display-update.jpg" alt="The display's About page: MASS 0.6.0 is available, what's new, Update to 0.6.0 and Check now" width="560">
&nbsp; <img src="../media/phone-updates.jpg" alt="The phone page's Updates: check once a day, MASS 0.6.0 is available, what's new, Update and Check now" width="250"></p>

*(0.6.0 here is a pretend version, for the pictures.)*

If there's nothing new, it says **Up to date** (the display adds when it last checked).

## Updating

Tap **Update to …** on the display or the phone. Then:

1. The display says *Updating MASS…*.
2. MASS fetches the new version from GitHub and **tries it once on its own first**, before switching over. If the new
   version doesn't start, MASS stays on the version you had and says why.
3. MASS restarts on the new version, and the display **reloads by itself** a few seconds later. *About* shows the new
   version number.
4. From 1.2.0 on, the display then shows **What's new**, once: a few lines about the new version, and a QR code for the
   MASS community. Tap **Got it** to put it away. (Not on a new install, and not while a party is on.)

Your settings (Music Assistant, players, the Room page, PIN and so on) are kept. You don't need to restart the Pi.

## Going back

After an update, **Go back to …** (the version you had before) appears on the display's *About* page and on the phone
page. Tap it and MASS returns to that version in the same way, again keeping your settings. It's there until the next
update.

## Raspberry Pi OS and the music player

On a Pi set up with [MASS's installer](pi-setup.md#4-install-mass), the *Updates* section also has:

- **Raspberry Pi OS:** how many updates there are, and an **Install updates** button (on the display, *Install*, then
  tap again to be sure). They're the same updates as `sudo apt full-upgrade` would install. While they install, the
  phone page says **don't switch the Pi off**: cutting the power half way leaves the system half updated. (If it happens,
  the next update finishes the cut-off one first.) Unlike MASS, an OS update has no *Go back*.
- **The music player** (if the Pi plays music itself, [with Sendspin](pi-setup.md#music-from-the-pi-itself)): the
  version it has and the latest, and an **Update the player** button. The player restarts, so music on it stops for a
  moment.
- **Restart needed:** some updates (a new kernel, usually) only take effect after a restart. Then a dot shows on the
  display's gear, and both the display and the phone page offer **Restart the Pi**. The display is back in about a
  minute.

**Check now** looks for all three at once.

<p align="center"><img src="../media/display-update-system.jpg" alt="The display's About page: MASS up to date; Raspberry Pi OS with 12 updates and Install; the music player with Sendspin 9.2.0 available and Update; Restart needed, with Restart the Pi" width="620">
&nbsp; <img src="../media/phone-updates-system.jpg" alt="The phone page's Updates: MASS, Raspberry Pi OS with its updates listed and Install updates, the music player with Update the player, and Restart the Pi, each with its own 'by itself, overnight' switch" width="250"></p>

*(The updates here are pretend ones, for the pictures.)*

**How MASS is allowed to do this.** MASS's server runs as you, not as the Pi's administrator, and updating the system
needs more than that. So the installer adds a small helper (`/usr/local/lib/mass/mass-system`) that only the
administrator can change, and a rule that lets MASS *start* its four jobs (look for updates, install them, update the
player, restart the Pi) and nothing else. MASS can't change what the jobs do, or run anything else as administrator.
The jobs also carry on by themselves if MASS restarts half way (an update to Chromium, say). `pi/install.sh --remove`
takes all of it out again.

If the phone page says *"To update these from here too, run ~/mass/pi/install.sh again"*, the Pi was set up before
MASS could do this: running the installer again adds it (and changes nothing else that's already set up).

## Updating by itself, overnight

Each of the three has its own switch on the phone page: **Update MASS by itself, overnight**, **Install Raspberry Pi
OS's updates by themselves, overnight**, and **Update the player by itself, overnight**. The installer asks once,
*"Keep MASS, Raspberry Pi OS and the music player up to date by themselves, overnight?"*, and sets all three (change
any of them on the phone page later).

- **MASS** updates itself between 3 and 5 in the morning, once a night, in the same careful way as tapping *Update*: it
  tries the new version first, and goes back by itself if the display doesn't come back on it. Music playing at the
  time carries on: it plays on the player, not on the display.
- **Raspberry Pi OS and the player** are updated at about half past three (at a slightly different time each night, so
  not every MASS asks the servers at once). If the Pi was off then, it's done soon after it next starts.
- **The Pi doesn't restart by itself.** When an update needs a restart, the gear's dot and *Restart the Pi* say so, and
  you choose when.
- What happened shows under *Updates*, such as *"Sat 03:41: Overnight: Installed 3 updates."*

## Trying the latest work (dev)

New work goes to the **dev** branch before it is released. A display can follow dev instead of the releases, to try
things early. **It is experimental:** things may break or not work, and dev can change several times a day. Best kept to
a display you don't mind being out of action now and then.

To follow dev, do what Android phones do for their developer options: on the display, hold the gear, open **About**, and
**tap the big MASS logo seven times**. From the third tap, the display counts down the taps left. Then it asks
**Follow the dev branch?**, with a warning: tap **Follow dev** twice to go ahead, or **Cancel**. (If a PIN locks the
settings, it is needed first, as for anything else in them.)

MASS then switches with the same care as an update: dev has to start first, and the display has to come back on it, or
MASS goes back by itself. From then on, **About** says *Following dev*:

- **Check now** shows how many new changes there are on dev, by their titles, and the gear gets a dot.
- **Update from dev** brings it up to date, and **Go back to before the update** undoes that.
- It doesn't update itself overnight, and isn't offered the releases.
- **Back to the releases** (tap it twice) takes it back to the latest release, and normal updates again.

## If something goes wrong

- **The display doesn't come back on the new version** within a couple of minutes: MASS goes back to the version before
  by itself, and the *Updates* section says it did.
- **"GitHub has no MASS release to offer yet"** or **"Couldn't reach GitHub"**: the check didn't get an answer (no
  internet on the Pi, or GitHub busy). Nothing has changed; MASS tries again the next day, or tap *Check now* later.
- **"This copy of MASS wasn't installed with git"**: MASS was copied onto the Pi as a ZIP rather than with the
  `git clone` line in [Setting up a Raspberry Pi display](pi-setup.md). Update it by hand (below), or set it up again
  with `git clone`; your `settings.json` can be copied across.

## Updating by hand

On the Pi (or over SSH):

```
cd ~/mass && git pull && systemctl --user restart mass
```

and for Raspberry Pi OS, `sudo apt update && sudo apt full-upgrade`, and the player,
`sudo -u sendspin bash -lc 'uv tool upgrade sendspin' && sudo systemctl restart sendspin`.

The display picks up the new version by itself after a few seconds (or press F5). This always gets the very newest
code, which can be a little ahead of the latest release.

## About the version numbers

MASS versions have three parts, such as **1.0.0**: the last number goes up for small fixes (1.0.1), the middle one for
new features (1.1.0), and the first for big changes (2.0.0). MASS 1.0 is the first full release; the 0.5 versions before
it were previews. What's in each version is in the [CHANGELOG](../../CHANGELOG.md).

For developers: releases are made with `tools/release.sh X.Y.Z` (see [For developers](developers.md)).
