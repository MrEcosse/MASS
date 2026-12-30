[MASS](../../README.md) › [Contents](../../README.md#contents) · [Try it on a PC](try-on-a-pc.md) · [First sync](first-sync.md) · [Pi setup](pi-setup.md) · [PC setup](pc-setup.md) · [PC: other uses](pc-other-uses.md) · [Updates](updates.md) · [Albums](albums.md) · [Playlists](playlists.md) · [Podcasts](podcasts.md) · [Audiobooks](audiobooks.md) · [Radio](radio.md) · [Party](party.md) · [Room page](room.md) · [Sources](sources.md) · [Phone setup](phone-setup.md) · [Privacy](privacy.md) · [Developers](developers.md) · Translating

# Translating MASS

MASS's words are in English, but a translation can be added for any language: the display then shows its shelves,
buttons and messages in that language. Your music itself already shows in whatever language Music Assistant has it.

This page is for anyone who'd like to translate MASS. You need no programming: a translation is one text file.

## How a translation works

Every phrase MASS shows is written in English in its code. A translation is a file in the `lang` folder, named after the
language's code (`de.json` for German, `fr.json` for French, `pt-BR.json` for Brazilian Portuguese), that pairs each
English phrase with its translation:

```json
{
  "_language": "Deutsch",
  "Opening the shelf": "Regal wird geöffnet",
  "{name} is back": "{name} ist zurück",
  "Back to the shelf": ""
}
```

- **`_language`** is the language's own name for itself. It's what the phone setup page lists.
- **The left side is the English, exactly as it is.** Don't change it: MASS looks the phrase up by it.
- **The right side is yours.** A phrase left empty (`""`) shows in English, so a part-done translation already works,
  and you can fill it in over several goes.
- **Words in `{braces}` are filled in by MASS** (a player's name, a number, a time). Keep each one, spelled the same,
  but put it wherever your language needs it: `"Saved {station} to key {n}": "{station} auf Taste {n} gespeichert"`.
- **`<code>` and similar** in a phrase stay as they are.

The display picks the translation from the phone setup page: **Display › Language on the display**. That choice
appears once there is at least one translation.

## Starting a translation

With a copy of MASS (`git clone https://github.com/MrEcosse/MASS.git`):

```
python3 tools/lang.py new de Deutsch
```

That makes `lang/de.json` with every phrase, ready to fill in. (Or copy `lang/template.json` to `lang/de.json` and
change its `_language` line.) Fill in what you can, in any text editor that saves UTF-8.

To see it on a display, put the file in that display's `lang` folder, choose the language on the phone page, and the
display reloads in it.

## Checking it

```
python3 tools/lang.py check de
```

says how many phrases are translated, and warns if a translation lost or changed a `{placeholder}`. Please run it
before sending a translation.

## When MASS changes

New versions of MASS add phrases, and sometimes reword one. Bring a translation up to date with:

```
python3 tools/lang.py update de
```

It adds the new phrases (empty, to fill in) and moves any that MASS no longer uses into `"_unused"`, so a reworded
phrase's old translation is still there to copy from. `check` says when there's something to do.

## Sending it in

Attach your `lang/<code>.json` in the [Translations discussions](https://github.com/MrEcosse/MASS/discussions)
(the pinned post there says how), or open a pull request to the `dev` branch. A few corrections in a reply there are
just as welcome as a whole file. Please say which language and region it's for, and whether it's complete. Starting a
new language? Say so there first, so two people don't start the same one.

## Tips

- **Keep it short.** Many phrases are on buttons, labels on a radio dial or a tape deck, or lines on a narrow bar screen.
  If a phrase is much longer than the English it may not fit: a shorter wording is better than a literal one.
- **Match the tone.** MASS speaks plainly and warmly ("Back to the shelf", "Nothing playing yet").
- **Capital letters** in phrases like `PAUSE`, `MUTE` or `ROOM` are printed on the equipment: keep them in capitals.
- **Some markings stay English on purpose**, as they would on real equipment: the tape deck's "Chromium Logic
  Control", the tape types, the cassette inlays. They aren't in the file.
- **Plurals:** where English has one and many ("1 update available", "3 updates available") there are two phrases.
  Languages with more plural forms use the "many" one for the rest for now.
- **Dates and times** follow the language by themselves.

## What's translated so far

| Language | File | By |
|---|---|---|
| Svenska (Swedish) | `lang/sv.json` | Daniel Nylander ([yeager](https://github.com/yeager)); the phrases listed under `_review` still want a Swedish speaker's check |
| Deutsch (German) | `lang/de.json` | **AI draft**: corrections welcome |
| Español (Spanish) | `lang/es.json` | **AI draft**: corrections welcome |
| Français (French) | `lang/fr.json` | **AI draft**: corrections welcome |
| Italiano (Italian) | `lang/it.json` | **AI draft**: corrections welcome |

**AI drafts.** German, Spanish, French and Italian are starting points written by an AI (Claude) from MASS's code, so each phrase
was translated knowing what it does on the display. No one who speaks them has checked them yet, so some will read
oddly or be wrong. The phone shows them as *Deutsch (draft)* and so on, and English is always there to go back to.
To help, open the file, correct what you find (every phrase is listed under `_review`; take a phrase off the list once
you've checked it), and send it in as below. Once someone who speaks the language has been through it, remove
`"_draft": true` and put your name in `_credit`.

A key that starts with `_` is a note, not a phrase: `_language` is the name shown on the phone (`_draft` adds
"(draft)" after it), and others (such as `_credit` or `_review`) are kept as they are by `update`.

What can be translated:

The display: the shelves, the tape deck, the radio, the jukebox, the Room page, the Sources page, the settings panel
and messages. The phone setup page is next; it will use the same files, so a translation will simply gain more phrases
then (`update` adds them).

## For developers

Wrap anything the display shows in `t()` from `core/i18n.js`: `t('Opening the shelf')`, `t('{name} is back', { name })`.
`tn(n, 'one', 'many')` picks by a number. For phrases kept in a table and translated later, `mark('…')` marks them
for the tool, then `t(variable)` translates them. Where `t` is already a variable in a file, MASS imports it as `T` or
`tr`. Never build a phrase from pieces (`'Back to the ' + where`): translators can't reorder pieces, so use a placeholder.
`python3 tools/lang.py template` lists every phrase in `lang/template.json`; the test suite checks it's up to date.
