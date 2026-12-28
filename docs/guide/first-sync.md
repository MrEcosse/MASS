[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · [Translating](translating.md)

# Setting up Music Assistant for the first time: be patient with the first sync

If you are setting up Music Assistant to try MASS, the first sync of a streaming service can take a while. The shelves fill
up as Music Assistant imports your library from each service, and with a large library on some services that takes hours.
It does get there: once the first sync is done, later syncs only fetch what changed and are quick. MASS picks up
new items by itself as Music Assistant finishes each sync, so the shelves fill up on the display as it goes.

Why: every service limits how fast an app may ask it for things, and Music Assistant keeps to those limits (it is built not
to hammer the services). How fast it may ask differs a lot from service to service. From Music Assistant's own code
(October 2026; the pace can change in later versions):

| Service | How fast Music Assistant may ask | What to expect at the first sync |
|---|---|---|
| **Spotify** | One request every 2 seconds, and that allowance is **shared by everyone** using Music Assistant's own Spotify app. Spotify can also make it wait longer when the shared allowance runs out. | **Slow.** A large library can take many hours: around a day for one of about 900 albums. Be patient, it will finish. To speed it up, use your own (free) Spotify Client ID: you then have an allowance of your own, up to one request a second (see [below](#your-own-spotify-client-id)). |
| **Apple Music** | Up to 4 requests a second, with an allowance shared by Music Assistant users; short waits now and then. | Usually fine. Occasional pauses of a few seconds. |
| **Tidal** | Up to 4 requests a second (tested by Music Assistant's developers without hitting the limit). | Fine. |
| **Qobuz** | Up to 2 requests a second. | Fine; a large library takes a little longer. |
| **Deezer** | About one request a second for some calls. | Fine. |
| **YouTube Music, SoundCloud** | Not paced by Music Assistant. Both are reached without an official app, so the service can block now and then. | Usually quick. |
| **Pandora** | Up to 4 requests a second. It brings stations rather than a library of albums. | Little to sync. |
| **Your own files, Plex, Jellyfin, Subsonic** | Your own server: no limit. | As fast as your server. |

## Your own Spotify Client ID
This speeds up how fast Music Assistant can read your Spotify library, whether Spotify plays through Soloist or librespot.
It is not a setting you can find later under the Spotify provider's settings (not even the advanced ones): Music Assistant
offers it only once, at the very end of adding Spotify, as an unticked box, **Use my own Spotify developer key (advanced,
optional)**, under "Spotify has been added to Music Assistant". It is easy to press Finish without noticing it.

If you didn't tick it then, add it by **reconfiguring** the Spotify provider in Music Assistant: that goes through the
Spotify steps again, and at the end you tick the box and follow the steps it shows (create an app on the
[Spotify Developer Dashboard](https://developer.spotify.com/dashboard), add the redirect address it gives you, and paste
the app's Client ID). Authorise it with the same Spotify account you signed in with. See also
[Music Assistant's Spotify page](https://www.music-assistant.io/music-providers/spotify/).

<!-- To do (Simon): the exact place of Reconfigure in Music Assistant, what it asks again, and how long a sync takes with a Client ID. -->

**Import album tracks makes the first sync longer, and everything after it faster.** By default, when Music Assistant adds
an album from a streaming service to your library, it imports only the album, not its tracks. Every time that album is
opened or played, Music Assistant then has to ask the service for the track list, and on a slow service such as Spotify
that means waiting: in MASS the album opens with "Getting the tracks…" and is slow to start. To avoid this, open the
service's provider settings in Music Assistant and, under **Sync/import options**, tick **Import album tracks**. The tracks
are then imported along with the albums (one more request per album at the first sync, which on Spotify adds to the wait),
and from then on albums open straight away and start playing without waiting on the service.

While the first sync runs, MASS works with what is already there, and albums that are not fully imported yet may be slow to
open. That is Music Assistant waiting on the service, not MASS.

---
Back to [How MASS works with Music Assistant](../../README.md#how-mass-works-with-music-assistant).
