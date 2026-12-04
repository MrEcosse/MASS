[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · Updates · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md)

# Updating MASS

New versions of MASS come out as **releases** on GitHub, each with a version number and a list of what's new
([all releases](https://github.com/MrEcosse/MASS/releases) · [CHANGELOG](../../CHANGELOG.md)). MASS can check for them
itself, tell you when one is out, and update on a tap, with a way back if you'd rather not keep it.

**Contents:** [Which version am I on?](#which-version-am-i-on) · [Turning on Check for updates](#turning-on-check-for-updates) ·
[When a new version is out](#when-a-new-version-is-out) · [Updating](#updating) · [Going back](#going-back) ·
[If something goes wrong](#if-something-goes-wrong) · [Updating by hand](#updating-by-hand) · [About the version numbers](#about-the-version-numbers)

## Which version am I on?

On the display, hold the gear (top right) and open **About**: the first line says *MASS 0.5.1*, say. The phone setup
page says it too, under *Updates*: "This display runs MASS 0.5.1".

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

Your settings (Music Assistant, players, the Room page, PIN and so on) are kept. You don't need to restart the Pi.

## Going back

After an update, **Go back to …** (the version you had before) appears on the display's *About* page and on the phone
page. Tap it and MASS returns to that version in the same way, again keeping your settings. It's there until the next
update.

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

The display picks up the new version by itself after a few seconds (or press F5). This always gets the very newest
code, which can be a little ahead of the latest release.

## About the version numbers

MASS versions have three parts, such as **0.5.1**: the last number goes up for small fixes, the middle one for new
features, and the first for big changes. The 0.x versions are a **preview** ahead of MASS 1.0: in daily use, but still
changing. What's in each version is in the [CHANGELOG](../../CHANGELOG.md).

For developers: releases are made with `tools/release.sh X.Y.Z` (see [For developers](developers.md)).
