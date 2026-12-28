// The phone follows its own language, independently of the display setting.
// Only the setup page and catalog endpoints are exposed to the LAN.
let dictionary = {};
export let phoneLocale = 'en';
export const mark = s => s;
export function t(s, vars = {}) {
  const value = dictionary[s] || s;
  return value.replace(/\{(\w+)\}/g, (match, key) => key in vars ? String(vars[key]) : match);
}
export function tn(n, one, many, vars = {}) {
  return t(new Intl.PluralRules(phoneLocale).select(n) === 'one' ? one : many, { n, ...vars });
}
export async function initPhoneLanguage() {
  dictionary = {}; phoneLocale = 'en';
  try {
    const response = await fetch('/setup/languages', { cache: 'no-store' });
    if (!response.ok) return;
    const available = await response.json();
    const candidates = (navigator.languages || [navigator.language]).filter(Boolean);
    for (const candidate of candidates) {
      if (candidate.split('-')[0].toLowerCase() === 'en') return;
      const code = Object.keys(available).find(c => c.toLowerCase() === candidate.toLowerCase())
        || Object.keys(available).find(c => c.toLowerCase() === candidate.split('-')[0].toLowerCase());
      if (!code) continue;
      const r = await fetch('/setup/catalog/' + encodeURIComponent(code) + '.json', { cache: 'no-store' });
      if (!r.ok) continue;
      const catalog = await r.json();
      dictionary = Object.fromEntries(Object.entries(catalog).filter(([k, v]) => !k.startsWith('_') && typeof v === 'string' && v.trim()));
      phoneLocale = code;
      return;
    }
  } catch { /* English remains available when the catalog cannot be loaded. */ }
}
export function localizeDocument(root) {
  if (root.documentElement) root.documentElement.lang = phoneLocale;
  function visit(node) {
    if (node.nodeType === 3) {
      const original = node.nodeValue, key = original.trim().replace(/\s+/g, ' ');
      if (!key) return;
      const translated = t(key);
      if (translated !== key) node.nodeValue = original.match(/^\s*/)[0] + translated + original.match(/\s*$/)[0];
      return;
    }
    if (node.nodeType === 1) {
      if (['SCRIPT', 'STYLE', 'SVG', 'CODE'].includes(node.tagName)) return;
      if (node.hasAttribute('data-i18n')) {
        // Keep real links and code elements intact while allowing translators to reorder them.
        const slots = new Map([...node.children].filter(el => el.hasAttribute('data-i18n-slot'))
          .map(el => [el.getAttribute('data-i18n-slot'), el]));
        for (const el of slots.values()) visit(el);
        const fragment = document.createDocumentFragment();
        for (const part of t(node.getAttribute('data-i18n')).split(/(\{\w+\})/)) {
          const slot = /^\{\w+\}$/.test(part) ? slots.get(part.slice(1, -1)) : null;
          fragment.append(slot || document.createTextNode(part));
        }
        node.replaceChildren(fragment);
        return;
      }
      for (const attr of ['aria-label', 'title', 'placeholder']) {
        if (node.hasAttribute(attr)) node.setAttribute(attr, t(node.getAttribute(attr)));
      }
      if (node.tagName === 'TEMPLATE') { visit(node.content); return; }
    }
    for (const child of node.childNodes) visit(child);
  }
  visit(root);
}
