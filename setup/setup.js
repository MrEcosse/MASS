import { t as tr, tn, mark, phoneLocale, initPhoneLanguage, localizeDocument } from './i18n.js';
await initPhoneLanguage();
localizeDocument(document);
(() => {
  const SECTIONS = [['albums', mark('Albums')], ['playlists', mark('Playlists')], ['podcasts', mark('Podcasts')], ['audiobooks', mark('Audiobooks')], ['radio', mark('Radio')]];
  const code = new URLSearchParams(location.search).get('k') || '';
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const rich = (key, vars) => esc(tr(key)).replace(/\{(\w+)\}/g, (m, k) => k in vars ? vars[k] : m);
  let state = null, built = false, playersSig = '', volSig = '', timer = 0, haChecked = '', haErr = '', haOk = false, entities = [], roomEnts = null, roomPick = null, roomSig = '', roomNames = {}, roomInv = [], wharpEnts = null, wharpPick = null, wharpSig = '';

  async function api(body) {
    const r = await fetch('/api/setup?k=' + encodeURIComponent(code), body === undefined ? { cache: 'no-store' }
      : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body), cache: 'no-store' });
    const j = await r.json().catch(() => ({}));
    if (r.status === 401) { gone(j.error); throw new Error(j.error); }
    if (!r.ok) throw new Error(j.error || tr("Something went wrong"));
    return j;
  }
  function gone(msg) {
    delete $('main').dataset.page;
    $('main').innerHTML = `<section class="gone"><h2>${esc(tr("Scan the code again"))}</h2><p>${esc(msg || tr('This setup link has expired.'))}</p>
      <p class="hint">${esc(tr("On the display: hold the gear at the bottom right, choose Phone setup, and scan the new code."))}</p></section>`;
    clearInterval(timer); timer = 0;
  }
  function flash(id) { const el = $('saved-' + id); el.classList.add('on'); setTimeout(() => el.classList.remove('on'), 1800); }
  async function save(id, body) {
    try { state = await api(body); flash(id); render(); }
    catch (e) { if (state) alert(e.message); }
  }

  function render() { renderMain(); renderUpdates(); }
  // MASS's own updates (updates.py): the version, whether a newer one is out, update / go back / check now
  function renderUpdates() {
    const u = state.updateStatus; if (!u || !$('up-status')) return;
    $('up-check').checked = !!(state.updates && state.updates.check);
    let h = `<p>${rich('This display runs {version}.', { version: '<b>MASS ' + esc(u.version) + '</b>' })}</p>`;
    if (u.busy) h += ("<p class=\"hint\">" + esc(tr("Updating… the display starts again by itself, and this page will follow.")) + "</p>");
    else if (u.branch) {   // a test copy following dev
      const p = u.pull || {};
      h += `<p class="hint">${rich('This display follows the {branch} branch, for testing: it updates to the latest work there, not to the releases (and not overnight).', { branch: '<b>' + esc(u.branch) + '</b>' })}</p>`;
      if (p.behind) h += `<p><b>${esc(tn(p.behind, '{n} new change on {branch}.', '{n} new changes on {branch}.', { branch: u.branch }))}</b></p><pre class="notes">${esc((p.changes || []).map(c => '- ' + c).join('\n'))}</pre>`
        + (p.dirty || p.ahead ? `<p class="hint warn">${rich('This copy has changes of its own, so update it with {command} on the {device}.', { command: '<code>git pull</code>', device: esc(state.device || 'Pi') })}</p>` : '');
      else if (u.checked && !u.error) h += `<p class="hint">${esc(tr('Up to date with {branch}.', { branch: u.branch }))}</p>`;
    }
    else if (u.available) h += `<p><b>${esc(tr('MASS {version} is available.', { version: u.latest.version }))}</b>${u.latest.url ? ` <a href="${esc(u.latest.url)}" target="_blank" rel="noopener">${esc(tr("More about it"))}</a>` : ''}</p>
      <pre class="notes">${esc(u.latest.notes || '')}</pre>` + (u.canUpdate ? '<p class="hint">Updating starts the new version once first; if it doesn\'t work, MASS stays as it is, and if the display doesn\'t come back on it, MASS goes back by itself. Your settings are kept.</p>'
        : ("<p class=\"hint\">" + esc(tr("This copy of MASS wasn't installed with git, so it can't update itself: update it by hand (see the README).")) + "</p>"));
    else if (u.checked && !u.error) h += ("<p class=\"hint\">" + esc(tr("Up to date.")) + "</p>");
    if (u.last && u.last.reason && ['failed', 'rolled-back'].includes(u.last.status)) h += `<p class="hint warn">${esc(u.last.reason)}</p>`;
    if (u.error) h += `<p class="hint warn">${esc(u.error)}</p>`;
    $('up-status').innerHTML = h;
    const pullable = u.branch && u.pull && u.pull.behind && !u.pull.dirty && !u.pull.ahead && !u.busy;
    $('up-now').hidden = !((u.available && u.canUpdate && !u.busy) || pullable);
    if (u.available) $('up-now').textContent = tr('Update to {version}', { version: u.latest.version });
    if (pullable) $('up-now').textContent = tr('Update from {branch}', { branch: u.branch });
    $('up-now').dataset.act = pullable ? 'pull' : 'update';
    $('up-back').hidden = !(u.back && !u.busy); if (u.back) $('up-back').textContent = u.back === 'before the update' ? tr("Go back to before the update") : tr('Go back to {version}', { version: u.back });
    const auto = (state.updates && state.updates.auto) || {};
    document.querySelectorAll('[data-auto]').forEach(c => { c.checked = !!auto[c.dataset.auto]; });
    renderSystem(u.system, auto);
  }
  // Raspberry Pi OS and the music player: done by the Pi's own helper (pi/mass-system), which MASS starts
  function renderSystem(sy, auto) {
    const box = $('sys-part'); if (!box) return;
    if (!sy || !sy.installed) {
      box.innerHTML = sy && sy.pi ? `<h3>${esc(tr('Raspberry Pi OS and the music player'))}</h3><p class="hint">${rich('To update these from here too, run {command} again on the Pi.', { command: '<code>~/mass/pi/install.sh</code>' })}</p>` : '';
      return;
    }
    const run = sy.running, when = t => t ? new Date(t * 1000).toLocaleString([], { weekday: 'short', hour: '2-digit', minute: '2-digit' }) : '';
    const os = sy.os || {}, sp = sy.sendspin, OS = esc(sy.osName || 'Raspberry Pi OS'), DEV = esc(sy.device || 'Pi');
    let h = `<h3>${OS}</h3>`;
    if (run === 'reboot') { box.innerHTML = `<h3>${OS}</h3><p><b>${esc(tr('Restarting the {device}…', { device: sy.device || 'Pi' }))}</b></p><p class="hint">${esc(tr("The display, and this page, are back in about a minute."))}</p>`; clearTimeout(sysTimer); sysTimer = setTimeout(pollSystem, 8000); return; }
    if (run === 'upgrade') h += `<p><b>${esc(tr("Installing updates…"))}</b></p><p class="hint warn">Don't switch the ${DEV} off until this says it has finished: that can leave the system half updated.</p>`;
    else if (run === 'check') h += ("<p class=\"hint\">" + esc(tr("Looking for updates…")) + "</p>");
    else if (os.error) h += `<p class="hint warn">${esc(os.error)}</p>`;
    else if (os.count) h += `<p><b>${esc(tn(os.count, '{n} update available', '{n} updates available'))}</b></p><p class="hint">${esc(os.packages.slice(0, 12).join(', '))}${os.count > 12 ? ', …' : ''}</p>`;
    else if (sy.checked) h += `<p class="hint">${esc(tr('Up to date (checked {time}).', { time: when(sy.checked) }))}</p>`;
    else h += ("<p class=\"hint\">" + esc(tr("Not checked yet: tap Check now above.")) + "</p>");
    if (!run && os.count) h += ("<div class=\"row\"><button data-sys=\"os-upgrade\">" + esc(tr("Install updates")) + "</button></div>");
    h += `<label class="chk"><input type="checkbox" data-auto="os"><span>${esc(tr("Install {system}'s updates by themselves, overnight", { system: sy.osName || 'Raspberry Pi OS' }))}</span></label>`;
    if (sp) {
      h += ("<h3>" + esc(tr("Music player (Sendspin)")) + "</h3>");
      const newer = sp.latest && sp.installed && sp.latest !== sp.installed;
      if (run === 'sendspin') h += ("<p class=\"hint\">" + esc(tr("Updating the player…")) + "</p>");
      else if (newer) h += `<p><b>${esc(tr('Sendspin {version} is available', { version: sp.latest }))}</b> ${esc(tr('(this {device} has {version})', { device: sy.device || 'Pi', version: sp.installed }))}</p><div class="row"><button data-sys="player-update">${esc(tr("Update the player"))}</button></div>`;
      else h += `<p class="hint">Sendspin ${esc(sp.installed || '?')}${sp.latest ? ': up to date' : ''}.</p>`;
      if (sp.error) h += `<p class="hint warn">${esc(sp.error)}</p>`;
      h += ("<label class=\"chk\"><input type=\"checkbox\" data-auto=\"sendspin\"><span>" + esc(tr("Update the player by itself, overnight")) + "</span></label>");
    }
    if (sy.reboot && !run) h += `<h3>${esc(tr("Restart needed"))}</h3><p class="hint">${esc(tr("Some updates only take effect after a restart (a new kernel, usually). The display is back in about a minute."))}</p><div class="row"><button data-sys="reboot">${esc(tr('Restart the {device}', { device: sy.device || 'Pi' }))}</button></div>`;
    if (sy.last && sy.last.message && !run) h += `<p class="hint${sy.last.ok ? '' : ' warn'}">${esc(when(sy.last.at))}: ${esc(sy.last.message)}</p>`;
    if (sy.outdated) h += `<p class="hint warn">${rich('MASS has a newer version of its system helper: run {command} again on the {device}.', { command: '<code>~/mass/pi/install.sh</code>', device: DEV })}</p>`;
    box.innerHTML = h;
    box.querySelectorAll('[data-auto]').forEach(c => { c.checked = !!auto[c.dataset.auto]; c.onchange = autoChange; });
    box.querySelectorAll('[data-sys]').forEach(b => b.onclick = () => {
      const a = b.dataset.sys;
      if (a === 'reboot' && !confirm(tr("Restart the {v0} now? Music playing on it stops for a minute.", {v0: (sy.device || 'Pi')}))) return;
      if (a === 'os-upgrade' && !confirm(tr("Install {v0}'s updates now? It can take a while: don't switch the {v1} off until it has finished.", {v0: (sy.osName || 'Raspberry Pi OS'), v1: (sy.device || 'Pi')}))) return;
      updateAct(a);
    });
    clearTimeout(sysTimer); if (run) sysTimer = setTimeout(pollSystem, 4000);
  }
  let polling = false, sysTimer = 0;
  async function pollSystem() {
    if (polling) return; polling = true;
    try { state = await api(); renderUpdates(); } catch (e) { /* the Pi restarting */ } finally { polling = false; }
  }
  function autoChange(e) { save('up', { updates: { auto: { [e.target.dataset.auto]: e.target.checked } } }); }
  async function updateAct(action) {
    try {
      const r = await fetch('/api/setup/update?k=' + encodeURIComponent(code), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ action }) });
      const j = await r.json().catch(() => ({}));
      if (r.status === 401) return gone(j.error);
      state.updateStatus = j; renderUpdates();
      if (j.error) alert(j.error); else flash('up');
      if (['update', 'back', 'pull'].includes(action) && !j.error) setTimeout(waitForUpdate, 4000);
      else if (!j.error) { clearTimeout(sysTimer); sysTimer = setTimeout(pollSystem, 2500); }
    } catch (e) { alert(tr("That did not work")); }
  }
  // after Update / Go back: MASS restarts; ask again until it answers on the other version
  async function waitForUpdate(n = 0) {
    try { state = await api(); render(); if (!state.updateStatus.busy) return; } catch (e) { /* restarting */ }
    if (n < 60) setTimeout(() => waitForUpdate(n + 1), 3000);
  }
  function renderMain() {
    if (!built) {
      $('main').innerHTML = $('t-main').innerHTML; built = true;
      $('server').value = state.ma.server || '';
      $('browse').value = String(state.browseSeconds || 30);
      // the display's language: English, and any lang/<code>.json (only shown once there is a translation)
      const langs = Object.entries(state.languages || {});
      $('lang-box').hidden = !langs.length;
      $('lang').innerHTML = ("<option value=\"en\">" + esc(tr("English")) + "</option>") + langs.map(([c, n]) => `<option value="${esc(c)}">${esc(n)}</option>`).join('');
      $('lang').value = state.lang || 'en';
      $('party').checked = state.party !== false;
      const sl = state.sleep || {};
      $('sleep').value = String(sl.minutes || 0); $('sleep-playing').checked = sl.awakePlaying !== false; $('sleep-mode').value = ['black', 'dim', 'off'].includes(sl.mode) ? sl.mode : 'dim';
      if ($('sleep').selectedIndex < 0) $('sleep').value = '0';
      $('sections').innerHTML = SECTIONS.map(([id, label]) => `<div class="sw"><span>${esc(tr(label))}</span><input type="checkbox" data-section="${id}" aria-label="${esc(tr('Show {name}', { name: tr(label) }))}"></div>`).join('');
      document.querySelectorAll('[data-section]').forEach(c => { c.checked = !(state.sections && state.sections[c.dataset.section] === false); });
      $('save-ma').onclick = () => {
        const server = $('server').value.trim(), token = $('token').value.trim();
        if (!server) return alert(tr("Enter the Music Assistant address"));
        if (!token && !state.ma.tokenSet) return alert(tr("Paste a token"));
        save('ma', { ma: { server, token } }).then(() => { $('token').value = ''; });
      };
      $('save-players').onclick = () => {
        const ticks = [...document.querySelectorAll('[data-allow]')];
        const allowed = ticks.filter(c => c.checked).map(c => c.dataset.allow);
        if (ticks.length && !allowed.length) return alert(tr("Tick at least one player"));
        const me = document.querySelector('[name=me]:checked');
        save('players', { players: { allowed: ticks.length && allowed.length === ticks.length ? null : allowed, thisDevice: me && me.value ? me.value : null } });
      };
      $('save-display').onclick = () => {
        const sections = {}; document.querySelectorAll('[data-section]').forEach(c => { sections[c.dataset.section] = c.checked; });
        if (!Object.values(sections).some(Boolean)) return alert(tr("Leave at least one section on"));
        save('display', { sections, browseSeconds: +$('browse').value, party: $('party').checked, lang: $('lang').value || 'en',
          sleep: { minutes: +$('sleep').value, awakePlaying: $('sleep-playing').checked, mode: $('sleep-mode').value } });
      };
      $('save-pin').onclick = () => { const p = $('pin').value.trim(); if (!/^\d{4,8}$/.test(p)) return alert(tr("A PIN is 4 to 8 digits")); save('pin', { pin: p }).then(() => { $('pin').value = ''; }); };
      $('clear-pin').onclick = () => save('pin', { pin: '' });
      $('scan').onclick = () => save('scan', { scanAt: Date.now() });
      $('up-check').onchange = () => save('up', { updates: { check: $('up-check').checked } });
      document.querySelectorAll('#updates > label [data-auto]').forEach(c => c.onchange = autoChange);
      $('up-now').onclick = () => { if (confirm(tr("Update MASS now? The display starts again by itself."))) updateAct($('up-now').dataset.act || 'update'); };
      $('up-back').onclick = () => { if (confirm(tr("Go back to the version before?"))) updateAct('back'); };
      $('up-ask').onclick = () => updateAct('check');
      $('ha-server').value = state.ha.server || '';
      $('save-ha').onclick = () => {
        const server = $('ha-server').value.trim(), token = $('ha-token').value.trim();
        if (!server) return alert(tr("Enter the Home Assistant address"));
        if (!token && !state.ha.tokenSet) return alert(tr("Paste a token"));
        save('ha', { ha: { server, token } }).then(() => { $('ha-token').value = ''; haChecked = ''; });
      };
      $('clear-ha').onclick = () => { if (confirm(tr("Remove the Home Assistant token from the display? IR amps stop working until you add one again."))) save('ha', { ha: { token: '', clear: true } }).then(() => { haChecked = ''; }); };
      $('vol-list').onchange = e => { if (e.target.matches('select[data-mode]')) showVolume(); };
      $('vol-list').onclick = e => {
        const b = e.target.closest('[data-try]'); if (!b) return;
        const id = b.closest('.vp').dataset.player;
        fetch('/api/setup/amp?k=' + encodeURIComponent(code), { method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ player: id, action: b.dataset.try }) })
          .then(r => r.json().then(j => { if (!r.ok) alert(j.error || tr("That did not work")); }))
          .catch(() => alert(tr("That did not work")));
      };
      $('room-find').oninput = () => renderRoom(true);
      $('room-area').onchange = () => {
        const a = (roomEnts.areas || []).find(x => x.id === $('room-area').value);
        if (a && !$('room-title').value.trim()) $('room-title').value = a.name;   // the area's name is a good room name
        renderRoom(true);
      };
      $('room-title').oninput = () => renderRoom(true);   // the names without it, in the shorter-name boxes
      document.getElementById('room').addEventListener('input', e => { const n = e.target.dataset && e.target.dataset.name; if (n) roomNames[n] = e.target.value; });
      document.getElementById('room').addEventListener('change', e => {
        const c = e.target;
        if (c.dataset && c.dataset.inv) { roomInv = roomInv.filter(x => x !== c.dataset.inv); if (c.checked) roomInv.push(c.dataset.inv); return; }
        if (!c.dataset || !c.dataset.part) return;
        const part = c.dataset.part, list = roomPick[part];
        if (part === 'climate') roomPick.climate = c.value ? [c.value] : [];
        else if (c.checked) { if (!list.includes(c.value)) list.push(c.value); }
        else roomPick[part] = list.filter(x => x !== c.value);
        renderRoom(true);   // a ticked one gets its name box
      });
      $('main').addEventListener('click', e => {
        const a = e.target.closest('[data-go]'), j = e.target.closest('[data-jump]');
        if (a) { e.preventDefault(); go(a.dataset.go); } else if (j) { e.preventDefault(); jump(j.dataset.jump); }
      });
      showPage();
      wharpEvents();
      $('save-room').onclick = () => save('room', { room: { title: $('room-title').value.trim(), area: $('room-area').value, names: roomNames, inverted: roomInv.filter(x => roomPick.covers.includes(x)), ...roomPick } }).then(() => { roomSig = ''; });
      $('save-volume').onclick = () => {
        const volume = {};
        for (const row of document.querySelectorAll('.vp')) {
          const mode = row.querySelector('[data-mode]').value;
          if (mode === 'wharp') { volume[row.dataset.player] = { mode }; continue; }
          if (mode !== 'ir') continue;
          const v = k => row.querySelector(`[data-f=${k}]`).value.trim();
          if (!v('up') || !v('down')) return alert(tr('Choose the volume up and volume down scripts for {name}', { name: row.dataset.name }));
          volume[row.dataset.player] = { mode: 'ir', up: v('up'), down: v('down'), mute: v('mute'), steps: row.querySelector('[data-f=steps]').checked };
        }
        if (Object.keys(volume).length && !state.ha.tokenSet) return alert(tr("Save the Home Assistant address and token first"));
        save('volume', { volume });
      };
    }
    roomSummary(); wharpSummary(); haSummary();
    $('token').placeholder = state.ma.tokenSet ? tr("Saved (paste a new one to change it)") : tr("Paste a long-lived token");
    renderVolume();
    renderRoom();
    renderWharp();
    $('pin-state').textContent = state.pinSet ? tr("The settings on the display are locked with a PIN.") : tr("No PIN: anyone at the display can open the settings.");
    // what the display says about its connection
    const rep = state.report || {}, st = rep.status, age = rep.at ? Date.now() / 1000 - rep.at : 1e9, el = $('status');
    el.className = 'status';
    if (!state.configured) el.textContent = tr("Not connected yet: enter the address and token.");
    else if (!st || age > 600) el.textContent = tr("Waiting for the display to connect…");
    else if (st.connected) {
      el.classList.add('good');
      const who = st.user && st.user.name ? ` as ${st.user.name}` : '';
      el.textContent = tr("Connected{v0} · {v1} players in Music Assistant{v2}", {v0: (who), v1: ((rep.players || []).length), v2: (st.server ? ' ' + st.server : '')});
      const acc = $('ma-account');
      if (acc) acc.hidden = !who;
    }
    else { el.classList.add('bad'); el.textContent = tr('The display could not connect: {error}', { error: st.error || tr('unknown error') }); }
    // the players (only redrawn when the list changes, so ticks in progress aren't lost)
    const players = rep.players || [], pi = state.piPlayer || '',
      sig = JSON.stringify(players.map(p => [p.id, p.name, p.available])) + JSON.stringify(state.players) + pi;
    if (sig !== playersSig) {
      playersSig = sig;
      const allowed = state.players.allowed, me = state.players.thisDevice, mine = players.find(p => pi && p.name === pi);
      $('player-hint').innerHTML = mine && me !== mine.id
        ? `${rich('This {device} plays music itself, as {player}: choose "This device" beside it, then Save players.', { device: esc(state.device || 'Pi'), player: '<b>' + esc(pi) + '</b>' })}` : '';
      $('player-list').innerHTML = players.length ? players.map(p => `<div class="pl">
          <input type="checkbox" data-allow="${esc(p.id)}" ${!allowed || allowed.includes(p.id) ? 'checked' : ''} aria-label="${esc(tr('Use {name}', { name: p.name }))}">
          <div>${esc(p.name)}<small>${p === mine ? esc(tr('this {device}', { device: state.device || 'Pi' })) + ' · ' : ''}${esc(p.provider || '')}${p.available ? '' : ' · ' + esc(tr('offline'))}${state.player === p.id ? ' · ' + esc(tr('in use')) : ''}</small></div>
          <label class="me"><input type="radio" name="me" value="${esc(p.id)}" ${me === p.id ? 'checked' : ''}>${esc(tr("This device"))}</label></div>`).join('')
        + `<div class="pl"><span></span><div class="hint" style="margin:0">${esc(tr("No player is this display's own"))}</div><label class="me"><input type="radio" name="me" value="" ${me ? '' : 'checked'}>${esc(tr("None"))}</label></div>`
        : ("<p class=\"hint\">" + esc(tr("The players appear here once the display has connected to Music Assistant.")) + "</p>");
    }
  }

  // the Volume card: a row for each player this display may use
  function renderVolume() {
    const players = ((state.report || {}).players || []).filter(p => !state.players.allowed || state.players.allowed.includes(p.id));
    const sig = JSON.stringify(players.map(p => [p.id, p.name])) + JSON.stringify(state.volume) + state.ha.tokenSet + wharpReady();
    if (sig !== volSig) {
      volSig = sig;
      const field = (k, a, label) => `<label>${label}</label><input type="text" list="ha-ents" data-f="${k}" value="${esc(a[k] || '')}"
        autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="script.amp_${k === 'mute' ? 'mute' : 'volume_' + k}">`;
      $('vol-list').innerHTML = players.length ? players.map(p => {
        const a = (state.volume || {})[p.id] || {}, ir = a.mode === 'ir', wh = wharpReady();
        return `<div class="vp" data-player="${esc(p.id)}" data-name="${esc(p.name)}">
          <div class="top"><span>${esc(p.name)}</span><select data-mode aria-label="${esc(tr('Volume for {name}', { name: p.name }))}">
            <option value="ma">${esc(tr("Music Assistant"))}</option>${wh ? `<option value="wharp" ${a.mode === 'wharp' ? 'selected' : ''}>${esc(tr("WHARP remote"))}</option>` : ''}${!wh || ir ? `<option value="ir" ${ir ? 'selected' : ''}>${esc(tr("IR amp"))}</option>` : ''}</select></div>
          <div class="ir" ${ir ? '' : 'hidden'}>
            ${field('up', a, tr('Volume up'))}${field('down', a, tr('Volume down'))}${field('mute', a, tr('Mute toggle (optional)'))}
            <label class="chk"><input type="checkbox" data-f="steps" ${a.steps ? 'checked' : ''}><span>${rich('My volume scripts repeat themselves: send them a {steps} count', { steps: '<code>steps</code>' })}</span></label>
            <p class="hint">${rich("Scripts or buttons. Each press runs the script once, unless it takes {steps}. Set the player's own volume to fixed in Music Assistant, so there is only one volume control.", { steps: '<code>steps</code>' })}</p>
            <div class="try" ${ir && state.volume[p.id] ? '' : 'hidden'}><button class="plain" data-try="down">${esc(tr("Try −"))}</button><button class="plain" data-try="up">${esc(tr("Try +"))}</button><button class="plain" data-try="mute" ${a.mute ? '' : 'hidden'}>${esc(tr("Try mute"))}</button></div>
          </div></div>`;
      }).join('') : ("<p class=\"hint\">" + esc(tr("The players appear here once the display has connected to Music Assistant.")) + "</p>");
    }
    showVolume();
    // check Home Assistant once it is set up (and again after it changes), and fill the script lists
    const haSig = state.ha.server + state.ha.tokenSet;
    if (state.ha.tokenSet && haChecked !== haSig) {
      haChecked = haSig; haErr = ''; haOk = false; $('ha-status').className = 'status'; $('ha-status').textContent = tr("Checking Home Assistant…");
      fetch('/api/setup/ha?room=1&wharp=1&k=' + encodeURIComponent(code), { cache: 'no-store' }).then(r => r.json()).then(j => {
        const el = $('ha-status');
        if (j.ok) {
          entities = j.entities || [];
          $('ha-ents').innerHTML = entities.map(x => `<option value="${esc(x.id)}">${esc(x.name)}</option>`).join('');
          roomEnts = j.room || null; roomSig = ''; renderRoom();
          wharpEnts = j.wharp || null; wharpSig = ''; renderWharp();
          haOk = true; haSummary();
          el.className = 'status good'; el.textContent = tr("Connected · {v0} scripts and buttons", {v0: (entities.length)});
        } else { el.className = 'status bad'; el.textContent = haErr = j.error || tr('Home Assistant did not answer'); renderRoom(); renderWharp(); haSummary(); }
      }).catch(() => { $('ha-status').className = 'status bad'; $('ha-status').textContent = haErr = tr('Could not check Home Assistant'); renderRoom(); haSummary(); });
    } else if (!state.ha.tokenSet) { haChecked = ''; haOk = false; haErr = ''; $('ha-status').className = 'status'; $('ha-status').textContent = tr("Not set up yet: enter the address and token."); }
  }
  // the IR fields show only for a player set to IR
  function showVolume() {
    let any = false;
    for (const row of document.querySelectorAll('.vp')) {
      const ir = row.querySelector('[data-mode]').value === 'ir'; any ||= ir;
      row.querySelector('.ir').hidden = !ir;
    }
    $('vol-off').hidden = !!state.ha.tokenSet;
  }

  // Pages: the main settings (no #), Home Assistant set up (#ha), and its pages (#volume, #room). They are all in the
  // page at once, so choices not saved yet survive going back and forth. "‹ …" goes up a level: the phone's Back when
  // that is where it came from, so Back and the link never disagree.
  const UP = { ha: '', volume: 'ha', room: 'ha', wharp: 'ha' };
  const here = () => { const h = location.hash.slice(1); return h in UP ? h : ''; };
  function showPage() {
    const main = $('main');
    if (!main || !built) return;
    const page = here();
    for (const el of main.children) el.classList.toggle('offpage', (el.dataset.page || '') !== page);
    window.scrollTo(0, 0); markJump();
  }
  function go(page) {
    const from = here();
    if (UP[from] === page) {   // up a level
      if ((history.state || {}).from === page) return history.back();   // this entry was opened from there
      history.replaceState(null, '', location.pathname + location.search + (page ? '#' + page : '')); return showPage();
    }
    location.hash = page; history.replaceState({ from }, '');
  }
  // the menu at the top of the main settings: jump to a card, and show which one is on screen
  function jump(id) { const el = $(id); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
  function markJump() {
    const nav = $('jump'); if (!nav || here()) return;
    document.documentElement.style.setProperty('--jump-h', nav.offsetHeight + 8 + 'px');
    let cur = '';
    for (const a of nav.querySelectorAll('[data-jump]')) { const el = $(a.dataset.jump); if (el && el.getBoundingClientRect().top < nav.offsetHeight + 26) cur = a.dataset.jump; }
    // at the very bottom the last cards can't scroll up to the menu: mark the last one on screen
    if (innerHeight + scrollY >= document.documentElement.scrollHeight - 4)
      for (const a of nav.querySelectorAll('[data-jump]')) { const el = $(a.dataset.jump); if (el && el.getBoundingClientRect().top < innerHeight - 40) cur = a.dataset.jump; }
    for (const a of nav.querySelectorAll('[data-jump]')) a.classList.toggle('on', a.dataset.jump === cur);
  }
  window.addEventListener('scroll', () => requestAnimationFrame(markJump), { passive: true });
  window.addEventListener('hashchange', showPage);
  // the lines that say what is set up: Home Assistant on the main settings, amp volume on its card, and the
  // volume line under the players
  function irPlayers() {
    const names = Object.fromEntries(((state.report || {}).players || []).map(p => [p.id, p.name]));
    return Object.entries(state.volume || {}).filter(([, a]) => a && a.mode === 'ir').map(([id]) => names[id] || id);
  }
  const and = a => new Intl.ListFormat(phoneLocale, { style: 'long', type: 'conjunction' }).format(a);
  function haSummary() {
    const ir = irPlayers(), rm = state.room || {}, n = ['climate', 'switches', 'scenes', 'covers'].reduce((t, k) => t + (rm[k] || []).length, 0);
    const link = ("<a href=\"#\" data-go=\"ha\">" + esc(tr("Home Assistant set up")) + "</a>");
    $('vol-line').innerHTML = ir.length
      ? rich('Volume and mute go through Music Assistant, except for {players}: {amp}, through {link}.', { players: esc(and(ir)), amp: esc(ir.length === 1 ? tr('its IR amp') : tr('their IR amps')), link })
      : rich('Volume and mute go through Music Assistant, including an amp linked to a player there. For an amp that only answers to infrared, see {link}.', { link });
    $('vol-sum').textContent = ir.length ? tn(ir.length, '{players}: IR amp. Other players through Music Assistant.', '{players}: IR amps. Other players through Music Assistant.', { players: and(ir) }) : tr("Every player through Music Assistant.");
    const bits = [];
    if (!state.ha.tokenSet) bits.push('Optional, not set up. Only for a Room page, a WHARP remote or an IR amp.');
    else {
      bits.push(haErr ? 'Not connected: ' + haErr : haOk ? 'Connected' : 'Checking…');
      if (ir.length) bits.push(`IR amp for ${and(ir)}`);
      if (wharpReady()) bits.push('WHARP remote');
      if (n) bits.push('Room page' + (rm.title ? ': ' + rm.title : ''));
    }
    $('ha-sum').textContent = bits.join(' · ');
    if (wharpReady()) $('vol-sum').textContent = Object.values(state.volume || {}).some(a => a && a.mode === 'wharp')
      ? tr("Through the WHARP remote for the room's player.") : tr("WHARP looks after the room's amp: choose WHARP remote for the room's player.");
    for (const id of ['vol-link', 'room-link', 'wharp-link']) $(id).classList.toggle('off', !state.ha.tokenSet);
  }
  // the Room page's card: what is on it, or that it is off
  function roomSummary() {
    const rm = state.room || {}, n = k => (rm[k] || []).length, el = $('room-sum');
    if (!el) return;
    const bits = [n('climate') && 'heating', n('switches') && `${n('switches')} ${n('switches') === 1 ? 'light or switch' : 'lights or switches'}`,
      n('scenes') && `${n('scenes')} scene${n('scenes') === 1 ? '' : 's'}`, n('covers') && `${n('covers')} ${n('covers') === 1 ? 'curtain or blind' : 'curtains or blinds'}`].filter(Boolean);
    el.textContent = bits.length ? `${rm.title ? rm.title + ': ' : 'On: '}${bits.join(', ')}.`
      : tr("Off. Heating, lights, scenes and blinds on the display.");
  }

  // ---- the WHARP remote: the room's Activity Selector, its Send Key script, and each activity's controls ----
  const LAYOUTS = [['tv', mark('Smart TV')], ['box', mark('Streaming box')], ['disc', mark('Disc player')], ['volume', mark('Volume only')], ['music', mark('Music Assistant')]];
  // as the display's guess (views/sources.js guessLayout)
  function guessLayout(name) {
    const n = ' ' + String(name).toLowerCase() + ' ';
    if (/fire|apple|roku|shield|chromecast|kodi|plex|sky|freeview|youview|stream|stick|box/.test(n)) return 'box';
    if (/\btv\b|television|telly/.test(n)) return 'tv';
    if (/\bcd\b|disc|blu-?ray|dvd/.test(n)) return 'disc';
    if (/music|sonos|spotify|listen|wiim|mass\b|assistant/.test(n)) return 'music';
    return 'volume';
  }
  // spare keys for extra buttons, f12 downwards, then the coloured ones (never the Router's activity_1..8)
  const SPARE = ['f12', 'f11', 'f10', 'f9', 'f8', 'f7', 'f6', 'f5', 'f4', 'f3', 'f2', 'f1', 'red', 'green', 'yellow', 'blue'];
  const wharpReady = () => !!(state && state.wharp && state.wharp.selector && state.wharp.script && state.ha.tokenSet);
  const isOff = o => String(o).trim().toLowerCase() === 'off';
  function wharpSummary() {
    const w = state.wharp || {}, el = $('wharp-sum'); if (!el) return;
    if (!wharpReady()) { el.textContent = tr("Optional: use the display as a remote for the room's TV and AV."); return; }
    const sel = ((wharpEnts || {}).selectors || []).find(x => x.id === w.selector), n = sel ? sel.options.filter(o => !isOff(o)).length : Object.keys(w.acts || {}).length;
    el.textContent = tn(n, '{n} source · through {script}.', '{n} sources · through {script}.', { script: w.script.split('.')[1] }) + (Object.values(state.volume || {}).some(a => a && a.mode === 'wharp') ? ' ' + tr('Volume goes through WHARP.') : '');
  }
  function renderWharp() {
    const ok = !!(state.ha.tokenSet && wharpEnts);
    $('wharp-off').hidden = ok; $('wharp-on').hidden = !ok;
    const there = ("in <a href=\"#\" data-go=\"ha\">" + esc(tr("Home Assistant set up")) + "</a>, under Connection");
    if (!ok) { $('wharp-off').innerHTML = !state.ha.tokenSet ? rich('Set up Home Assistant first: {link}.', { link: there })
      : haErr ? rich('{error}. Check the address and token {link}.', { error: esc(haErr), link: there }) : tr("Checking Home Assistant…"); return; }
    const sig = JSON.stringify(state.wharp) + JSON.stringify(wharpEnts);
    if (sig !== wharpSig) {
      wharpSig = sig;
      const w = state.wharp || {};
      wharpPick = { selector: w.selector || '', script: w.script || '', left: w.left || 'clock', acts: JSON.parse(JSON.stringify(w.acts || {})) };
      const opt = (list, cur, none) => `<option value="">${none}</option>` + list.map(x => `<option value="${esc(x.id)}" ${x.id === cur ? 'selected' : ''}>${esc(x.name)} (${esc(x.id)})</option>`).join('');
      // nothing chosen yet: WHARP's own come first in the lists, so suggest them
      const s0 = wharpPick.selector || ((wharpEnts.selectors[0] || {}).id || '').includes('wharp') && wharpEnts.selectors[0].id || '';
      const c0 = wharpPick.script || ((wharpEnts.scripts[0] || {}).id || '').includes('wharp') && wharpEnts.scripts[0].id || '';
      $('wharp-sel').innerHTML = opt(wharpEnts.selectors, s0, tr('Choose the Activity Selector'));
      $('wharp-script').innerHTML = opt(wharpEnts.scripts, c0, tr('Choose the Send Key script'));
      wharpPick.selector = $('wharp-sel').value; wharpPick.script = $('wharp-script').value;
      for (const r of document.querySelectorAll('[name=wharp-left]')) r.checked = r.value === wharpPick.left;
      renderActs();   // (only when something changed, so a button being typed isn't lost)
    }
  }
  // a row per activity on the chosen selector: its layout, extra buttons, and what to map
  function renderActs() {
    const sel = (wharpEnts.selectors || []).find(x => x.id === wharpPick.selector), f = $('wharp-found');
    if (!sel) { f.className = 'status'; f.textContent = tr("Choose the Activity Selector: the dropdown helper WHARP's Router follows."); $('wharp-acts').innerHTML = ''; return; }
    const acts = sel.options.filter(o => !isOff(o));
    f.className = 'status ' + (acts.length && sel.options.some(isOff) ? 'good' : 'bad');
    f.textContent = !acts.length ? tr("That selector has no activities.") : tr("Found {v0} activities: {v1}", {v0: (sel.options.length), v1: (sel.options.join(', '))})
      + (sel.options.some(isOff) ? '' : tr(". It has no Off option, which WHARP needs."));
    for (const o of acts) if (!wharpPick.acts[o]) wharpPick.acts[o] = { layout: guessLayout(o), extras: [] };
    const keep = document.activeElement && document.activeElement.dataset && document.activeElement.dataset.addfor;
    $('wharp-acts').innerHTML = acts.map(o => {
      const a = wharpPick.acts[o], ex = a.extras || [], keys = ex.map(x => `<code>${esc(x.key)}</code>`);
      const ph = { tv: 'e.g. HDMI 2', box: 'e.g. Netflix' }[a.layout] || 'e.g. Radio';
      return `<div class="wa" data-act="${esc(o)}"><div class="top"><b>${esc(o)}</b><select data-layout aria-label="${esc(tr('Controls for {name}', { name: o }))}">
          ${LAYOUTS.map(([v, l]) => `<option value="${v}" ${a.layout === v ? 'selected' : ''}>${esc(tr(l))}</option>`).join('')}</select></div>
        ${a.layout === 'music' ? ("<p class=\"hint\">" + esc(tr("Chooses the activity, then goes back to the shelves: the music is played from MASS.")) + "</p>") : `
        ${ex.length ? `<div class="chips">${ex.map((x, i) => `<span class="chip">${esc(x.label)} <code data-key="${i}" title="Change the key">${esc(x.key)}</code><button data-del="${i}" aria-label="Remove ${esc(x.label)}">✕</button></span>`).join('')}</div>` : ''}
        ${ex.length < 8 ? `<div class="add"><input type="text" maxlength="24" placeholder="${esc(tr('Add a button, {example}', { example: ph }))}" data-addfor="${esc(o)}" autocomplete="off"><button class="plain" data-add>${esc(tr("Add"))}</button></div>` : ''}
        ${ex.length ? `<p class="status">${rich('In the {activity} Device Mapper, map {keys} to what each button should do.', { activity: esc(o), keys: new Intl.ListFormat(phoneLocale, { style: 'long', type: 'conjunction' }).format(keys.map((_, i) => String(i))).replace(/\d+/g, i => keys[Number(i)]) })}</p>` : ''}`}</div>`;
    }).join('');
    if (keep) { const i = document.querySelector(`[data-addfor="${CSS.escape(keep)}"]`); if (i) i.focus(); }
  }
  function wharpEvents() {
    $('wharp-sel').onchange = () => { wharpPick.selector = $('wharp-sel').value; renderActs(); };
    $('wharp-script').onchange = () => { wharpPick.script = $('wharp-script').value; };
    for (const r of document.querySelectorAll('[name=wharp-left]')) r.onchange = () => { wharpPick.left = r.value; };
    const W = $('wharp-acts'), actOf = el => wharpPick.acts[el.closest('[data-act]').dataset.act];
    const add = row => {
      const inp = row.querySelector('[data-addfor]'), label = inp.value.trim(), a = actOf(row); if (!label) return;
      const used = a.extras.map(x => x.key), key = SPARE.find(k => !used.includes(k));
      if (!key) return alert(tr("No spare keys left for this activity"));
      a.extras.push({ label, key }); renderActs();
      const again = W.querySelector(`[data-addfor="${CSS.escape(row.dataset.act)}"]`); if (again) again.focus();
    };
    W.addEventListener('change', e => { if (e.target.dataset.layout !== undefined) { actOf(e.target).layout = e.target.value; renderActs(); } });
    W.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset.addfor) { e.preventDefault(); add(e.target.closest('[data-act]')); } });
    W.addEventListener('click', e => {
      const t = e.target, a = t.closest('[data-act]') && actOf(t);
      if (t.dataset.add !== undefined) return add(t.closest('[data-act]'));
      if (t.dataset.del !== undefined) { a.extras.splice(+t.dataset.del, 1); return renderActs(); }
      if (t.dataset.key !== undefined) {
        const x = a.extras[+t.dataset.key], k = prompt(tr("The WHARP key \"{v0}\" sends (f1 to f12, red, green, yellow, blue, or another key name):", {v0: (x.label)}), x.key);
        if (k == null) return;
        const v = k.trim();
        if (!/^[a-z0-9_]{1,24}$/.test(v)) return alert(tr("A WHARP key name is lower case, like f12 or red"));
        if (/^activity_\d+$/.test(v)) return alert(tr("{key} is kept for the Router's activity keys", { key: v }));
        if (a.extras.some((y, i) => y.key === v && i !== +t.dataset.key)) return alert(tr('{key} is already used in this activity', { key: v }));
        x.key = v; renderActs();
      }
    });
    $('save-wharp').onclick = () => {
      if (!wharpPick.selector || !wharpPick.script) return alert(tr("Choose the Activity Selector and the Send Key script"));
      const sel = wharpEnts.selectors.find(x => x.id === wharpPick.selector), acts = {};
      for (const o of sel.options.filter(o => !isOff(o))) acts[o] = wharpPick.acts[o];
      save('wharp', { wharp: { ...wharpPick, acts } }).then(() => { wharpSig = ''; volSig = ''; render(); });
    };
    $('clear-wharp').onclick = () => { if (confirm(tr("Turn the WHARP remote off? The Sources page goes from the display."))) save('wharp', { wharp: { selector: '', script: '' } }).then(() => { wharpSig = ''; volSig = ''; render(); }); };
  }

  // the Room card: what Home Assistant has, by part; ticked ones first, in the order they were ticked
  const PARTS = ['climate', 'switches', 'scenes', 'covers'];
  const LIMIT = { switches: 10, scenes: 8, covers: 4 };   // as serve.py's ROOM_MAX: the essentials, not everything
  function renderRoom(filtering) {
    const ok = !!(state.ha.tokenSet && roomEnts);
    $('room-off').hidden = ok; $('room-on').hidden = !ok;
    const there = ("in <a href=\"#\" data-go=\"ha\">" + esc(tr("Home Assistant set up")) + "</a>, under Connection");
    if (!ok) { $('room-off').innerHTML = !state.ha.tokenSet ? rich('Set up Home Assistant first: {link}.', { link: there })
      : haErr ? rich('{error}. Check the address and token {link}.', { error: esc(haErr), link: there }) : tr("Checking Home Assistant…"); return; }
    const sig = JSON.stringify(state.room) + JSON.stringify(roomEnts);
    if (sig !== roomSig) {
      roomSig = sig;
      const rm = state.room || {};
      roomPick = Object.fromEntries(PARTS.map(p => [p, [...(rm[p] || [])]]));
      roomNames = { ...(rm.names || {}) }; roomInv = [...(rm.inverted || [])];
      if (document.activeElement !== $('room-title')) $('room-title').value = rm.title || '';
      // areas, when Home Assistant says which entity is in which; the saved one, or the one named like the room
      const areas = roomEnts.areas || [];
      $('room-area-box').hidden = !areas.length;
      $('room-area').innerHTML = ("<option value=\"\">" + esc(tr("All areas")) + "</option>") + areas.map(a => `<option value="${esc(a.id)}">${esc(a.name)}</option>`).join('');
      const byName = areas.find(a => a.name.toLowerCase() === String(rm.title || '').trim().toLowerCase());
      $('room-area').value = areas.some(a => a.id === rm.area) ? rm.area : byName ? byName.id : '';
    } else if (!filtering) return;
    const find = $('room-find').value.trim().toLowerCase(), area = $('room-area').value;
    const title = $('room-title').value.trim().toLowerCase();
    const short = n => title && n.toLowerCase().startsWith(title + ' ') ? n.slice(title.length + 1) : n;   // as the display shows it
    for (const part of PARTS) {
      const all = roomEnts[part] || [], picked = roomPick[part], by = Object.fromEntries(all.map(x => [x.id, x]));
      const list = [...picked.map(id => by[id] || { id, name: tr('{id} (not found)', { id }) }), ...all.filter(x => !picked.includes(x.id))]
        .filter(x => picked.includes(x.id) || ((!area || x.area === area) && (!find || (x.name + ' ' + x.id).toLowerCase().includes(find))));
      const kind = part === 'climate' ? 'radio' : 'checkbox';
      $('room-' + part).innerHTML = (part === 'climate' ? `<label class="sw"><span>${esc(tr("None"))}</span><input type="radio" name="rc" data-part="climate" value="" ${picked.length ? '' : 'checked'}></label>` : '')
        + (list.length ? list.map(x => {
          const full = LIMIT[part] && picked.length >= LIMIT[part] && !picked.includes(x.id);   // that part is full: untick one first
          const row = `<label class="sw"><span>${esc(x.name)}<small>${esc(x.id)}</small></span><input type="${kind}" ${kind === 'radio' ? 'name="rc"' : ''} data-part="${part}" value="${esc(x.id)}" ${picked.includes(x.id) ? 'checked' : ''} ${full ? 'disabled' : ''}></label>`;
          return picked.includes(x.id) ? `<div class="rnw">${row}<input class="rn" type="text" maxlength="30" data-name="${esc(x.id)}" value="${esc(roomNames[x.id] || '')}" placeholder="${esc(tr('Name on the display: {name}', { name: short(x.name) }))}" aria-label="${esc(tr('Name on the display for {name}', { name: x.name }))}" autocomplete="off">${part === 'covers'
            ? `<label class="chk rv"><input type="checkbox" data-inv="${esc(x.id)}" ${roomInv.includes(x.id) ? 'checked' : ''}> ${esc(tr("Reversed: Home Assistant says open when it is closed"))}</label>` : ''}</div>` : row;
        }).join('')
        : `<p class="hint">${area || find ? tr('Nothing of this kind here.') : tr('Nothing of this kind in Home Assistant.')}</p>`);
    }
  }

  async function refresh() { try { state = await api(); render(); } catch (e) { /* shown already */ } }
  if (!code) gone(tr('This page needs the code from the QR code on the display.'));
  else { refresh(); timer = setInterval(refresh, 3000); }
})();
