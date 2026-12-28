#!/usr/bin/env python3
"""MASS's translations (docs/guide/translating.md).

  python3 tools/lang.py template        writes lang/template.json: every phrase the code passes to t(), tn() or mark()
  python3 tools/lang.py new de Deutsch  starts lang/de.json from the template (every phrase empty, to fill in)
  python3 tools/lang.py update de       adds phrases that are new since, and moves ones the code no longer uses to "_unused"
  python3 tools/lang.py check [de]      checks a language file (or all of them): its placeholders, and what's missing

Each English phrase is its own key, so a translation file reads like the screen: "Opening the shelf": "Regal wird
geöffnet". A phrase left empty shows in English. Only the standard library, like the rest of MASS.
"""
import json, pathlib, re, sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
LANG = ROOT / 'lang'
FILES = ['core', 'views', 'sections', 'skins', 'setup']          # the display's code (the phone page comes later)
# t('...') (or T('...') / tr('...') where t is taken), tn(n, '...', '...'), mark('...'): JS string literals with ' or " or ` (no ${...} inside)
CALL = re.compile(r'\b(?:t|T|tr|tn|mark|rich|E_)\(\s*(?:[^,()]+?,\s*)?((?:\'(?:[^\'\\]|\\.)*\'|"(?:[^"\\]|\\.)*"|`[^`$]*`)(?:\s*,\s*(?:\'(?:[^\'\\]|\\.)*\'|"(?:[^"\\]|\\.)*"|`[^`$]*`))?)')
LIT = re.compile(r'\'((?:[^\'\\]|\\.)*)\'|"((?:[^"\\]|\\.)*)"|`([^`$]*)`')
PH = re.compile(r'\{(\w+)\}')


def unquote(s):
    return re.sub(r'\\(.)', lambda m: {'n': '\n', 't': '\t'}.get(m.group(1), m.group(1)), s)


class SetupPhrases(HTMLParser):
    """Collect the same static text and attributes that setup/i18n.js localizes."""
    VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
    SKIP = {'script', 'style', 'svg', 'code'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.rich = set()
        self.found = {}

    def add(self, text):
        key = ' '.join(text.split())
        if key: self.found.setdefault(key, f'setup/index.html:{self.getpos()[0]}')

    def handle_starttag(self, tag, attrs):
        if not any(t in self.SKIP for t in self.stack) and tag not in self.SKIP:
            for name, value in attrs:
                if name == 'data-i18n' and value: self.add(value)
                if name in ('aria-label', 'title', 'placeholder') and value: self.add(value)
        if tag not in self.VOID:
            self.stack.append(tag)
            if any(name == 'data-i18n' for name, value in attrs): self.rich.add(len(self.stack))

    def handle_endtag(self, tag):
        if tag in self.stack:
            del self.stack[len(self.stack) - 1 - self.stack[::-1].index(tag):]
            self.rich = {n for n in self.rich if n <= len(self.stack)}

    def handle_data(self, data):
        if len(self.stack) not in self.rich and not any(t in self.SKIP for t in self.stack): self.add(data)


def phrases():
    found = {}
    for d in FILES:
        for f in sorted((ROOT / d).rglob('*.js')):
            for n, line in enumerate(f.read_text(encoding='utf-8').splitlines(), 1):
                if line.lstrip().startswith('//'): continue
                for m in CALL.finditer(line):
                    for g in LIT.finditer(m.group(1)):
                        s = unquote(next(x for x in g.groups() if x is not None))
                        if s.strip(): found.setdefault(s, f'{f.relative_to(ROOT)}:{n}')
    parser = SetupPhrases()
    parser.feed((ROOT / 'setup' / 'index.html').read_text(encoding='utf-8'))
    for key, location in parser.found.items(): found.setdefault(key, location)
    return found


def load(code):
    p = LANG / f'{code}.json'
    if not p.exists(): sys.exit(f'No lang/{code}.json (start one with: python3 tools/lang.py new {code} <its name>)')
    return json.loads(p.read_text(encoding='utf-8'))


def save(code, d):
    (LANG / f'{code}.json').write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def template():
    ph = phrases()
    LANG.mkdir(exist_ok=True)
    head = {'_language': 'English (the template: copy it with tools/lang.py new)', '_count': len(ph)}
    (LANG / 'template.json').write_text(json.dumps({**head, **{k: '' for k in ph}}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'lang/template.json: {len(ph)} phrases')
    return ph


def check(code, ph):
    d = load(code); bad = 0
    keys = [k for k in d if not k.startswith('_')]
    done = [k for k in keys if isinstance(d[k], str) and d[k].strip()]
    for k in done:
        if sorted(PH.findall(k)) != sorted(PH.findall(d[k])):
            print(f'  {code}: the placeholders differ: "{k}" -> "{d[k]}"'); bad += 1
    missing = [k for k in ph if k not in d]
    unused = [k for k in keys if k not in ph]
    print(f'{code} ({d.get("_language", "?")}): {len(done)} of {len(ph)} phrases translated'
          + (f', {len(missing)} new to add (tools/lang.py update {code})' if missing else '')
          + (f', {len(unused)} no longer used' if unused else ''))
    return bad


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if cmd == 'template': template()
    elif cmd == 'new':
        if len(sys.argv) < 4: sys.exit('Usage: tools/lang.py new <code> <name>, such as: new de Deutsch')
        code, name = sys.argv[2], ' '.join(sys.argv[3:])
        if not re.match(r'^[a-z]{2,3}(-[A-Za-z]{2,4})?$', code): sys.exit('A language code is like de, fr, nl or pt-BR')
        if (LANG / f'{code}.json').exists(): sys.exit(f'lang/{code}.json is there already: use update')
        ph = template(); save(code, {'_language': name, **{k: '' for k in ph}})
        print(f'lang/{code}.json: {len(ph)} phrases to translate')
    elif cmd == 'update':
        ph = phrases(); code = sys.argv[2]; d = load(code)
        old = {k: v for k, v in d.items() if not k.startswith('_')}
        unused = {**d.get('_unused', {}), **{k: v for k, v in old.items() if k not in ph and v}}
        new = {k: v for k, v in d.items() if k.startswith('_') and k != '_unused'}
        new.update({k: old.get(k, unused.pop(k, '')) for k in ph})
        if unused: new['_unused'] = unused
        save(code, new); check(code, ph)
    elif cmd == 'check':
        ph = phrases()
        # the template must list what the code has (python3 tools/lang.py template after changing a phrase)
        tp = LANG / 'template.json'
        have = [k for k in json.loads(tp.read_text(encoding='utf-8')) if not k.startswith('_')] if tp.exists() else []
        if have != list(ph):
            print(f'lang/template.json is out of date ({len(have)} phrases; the code has {len(ph)}): run python3 tools/lang.py template')
            sys.exit(1)
        codes = sys.argv[2:] or sorted(p.stem for p in LANG.glob('*.json') if p.stem != 'template')
        bad = sum(check(c, ph) for c in codes)
        if not codes: print(f'No translations yet. {len(ph)} phrases in the code.')
        sys.exit(1 if bad else 0)
    else: sys.exit(__doc__)
