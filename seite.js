'use strict';
const $ = i => document.getElementById(i), fz = n => n.toLocaleString('de-DE'), esc = t => String(t).replace(/[&<>"]/g, z => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[z]);
const wort = n => ['null', 'ein', 'zwei', 'drei', 'vier'][n] || n, schlicht = t => t.toLowerCase().replace(/straße|strasse/g, 'str').replace(/ß/g, 'ss').replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue').replace(/[^a-z0-9]+/g, ' ').replace(/([a-z])\1+/g, '$1').trim(); /* doppelte Buchstaben zählen einfach: Kottbuser findet Kottbusser */
const rund = n => n >= 100 ? Math.round(n / 10) * 10 : n;
let H, ORTE, WEGE, jeOrt, wahl = -1, linie = 0, ganz = false, getippt = false;
const bereit = () => bereit.p ??= Promise.all([hole('halte.json'), hole('wege.json')]).then(([a, w]) => {
  H = a.h.map(([ort, x, y, bank, dach, linien, aus, alt, nah, id]) => ({ ort, x, y, bank, dach, linien, aus, alt, nah, id })); ORTE = a.orte; WEGE = w;
  jeOrt = ORTE.map(() => []); H.forEach((h, i) => jeOrt[h.ort].push(i)); jeOrt.forEach(l => l.sort((p, q) => H[q].linien[0][3] - H[p].linien[0][3]));
  if (bereit.f) { bereit.f = false; $('fehler').textContent = ''; }
}).catch(f => { bereit.p = undefined; bereit.f = true; $('fehler').textContent = 'Die Haltestellen konnten nicht geladen werden. Prüfe die Verbindung und versuch es noch einmal.'; throw f; });
/* Wer klickt, bevor die Startansicht steht, bekommt sie zuerst. Sonst gäbe es noch keine gewählte Haltestelle */
const gewaehlt = async () => { await bereit(); if (wahl < 0) gehe(H.findIndex(h => h.id === $('f').dataset.start), { sofort: true, nurAnsicht: true }); };
/* Erfüllt, sobald die Startansicht steht. Die Karte der Bezirke wartet darauf, auch wenn jemand sofort nach unten springt */
let startFertig; const begonnen = new Promise(r => { startFertig = r; });
const name = i => ORTE[H[i].ort][0], ziel = (h, l = 0) => WEGE[h.linien[l][2]]?.[1] || '';

/* ---------- Die Figur: steht oder sitzt ---------- */
const STEHT = [52, 40, 52, 84, 52, 118, 52, 152, 52, 48, 60, 70, 64, 90], SITZT = [36, 60, 36, 106, 72, 106, 72, 152, 36, 68, 50, 86, 68, 92];
let haltung = 0, lauf = 0;
function figur(t) {
  const p = STEHT.map((v, i) => v + (SITZT[i] - v) * t);
  $('koerper').setAttribute('d', `M${p[0]} ${p[1]}L${p[2]} ${p[3]}L${p[4]} ${p[5]}L${p[6]} ${p[7]}`); $('arm').setAttribute('d', `M${p[8]} ${p[9]}L${p[10]} ${p[11]}L${p[12]} ${p[13]}`);
  $('kopf').setAttribute('cx', p[0] + 1); $('kopf').setAttribute('cy', p[1] - 22); $('tasche').setAttribute('transform', `translate(${64 + 30 * t} ${90 + 36 * t})`); haltung = t;
}
function setze(z, sofort) {
  cancelAnimationFrame(lauf); if (sofort || ruhig || document.hidden) return figur(z);
  const a = haltung, t0 = performance.now(), s = n => { const t = Math.min(1, Math.max(0, (n - t0) / 520)), e = t < .5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2; figur(a + (z - a) * e); if (t < 1) lauf = requestAnimationFrame(s); }; lauf = requestAnimationFrame(s);
}

/* ---------- Warte mit: Aus der Wartezeit werden ein paar Sekunden, eine Minute dauert eine halbe ---------- */
const MUEDE = [45, 52, 57, 94, 47, 123, 54, 152, 46, 60, 53, 84, 58, 106], mitText = m => `Warte ${m} ${m === 1 ? 'Minute' : 'Minuten'} mit`;
let warteLauf = 0, warteUhr = 0;
function wartend(minute, sek, bank) {
  const m = bank ? 0 : Math.min(1, minute / 18), ab = bank ? 0 : Math.min(1, Math.max(0, minute - 7)), w = Math.sin(sek * 1.7) * (bank ? 0 : 1 + 2 * m), P = bank ? SITZT : STEHT, p = P.map((v, i) => v + (bank ? 0 : (MUEDE[i] - v) * m) + (i === 2 || i === 0 ? w : 0));
  if (bank) p[6] += Math.sin(sek * 2.2) * 9;
  $('koerper').setAttribute('d', `M${p[0]} ${p[1]}L${p[2]} ${p[3]}L${p[4]} ${p[5]}L${p[6]} ${p[7]}`); $('arm').setAttribute('d', `M${p[8]} ${p[9]}L${p[10]} ${p[11]}L${p[12]} ${p[13]}`);
  $('kopf').setAttribute('cx', p[0] + 1 + 8 * m); $('kopf').setAttribute('cy', p[1] - 22 + 4 * m);
  $('tasche').setAttribute('transform', bank ? 'translate(94 126)' : `translate(${p[12] + (88 - p[12]) * ab} ${p[13] + (112 - p[13]) * ab})`);
}
/* Bricht ab und stellt das Bild wieder auf die gewählte Haltestelle */
function warteEnde(zurueck) {
  cancelAnimationFrame(warteLauf); clearTimeout(warteUhr); warteLauf = warteUhr = 0; $('mitstand').textContent = ''; if (!zurueck) return;
  const h = H[wahl], [nr, takt] = h.linien[linie], sz = $('szene'); figur(h.bank === 1 ? 1 : 0); sz.style.setProperty('--t', Math.min(takt, 36)); sz.classList.toggle('bald', takt < 13); $('busschild').innerHTML = `<b>${esc(nr)}</b> ${takt} Minuten`; $('mit').textContent = mitText(takt);
}
$('mit').onclick = async () => {
  try { await gewaehlt(); } catch { return; } if (warteLauf || warteUhr) return warteEnde(true);
  const h = H[wahl], [nr, takt] = h.linien[linie], sz = $('szene'), bank = h.bank === 1, dauer = Math.min(12, Math.max(4, takt / 2)) * 1000; cancelAnimationFrame(lauf); sz.classList.remove('faehrt'); $('mitstand').textContent = '';
  const da = () => { warteLauf = 0; figur(0); sz.style.setProperty('--t', 0); sz.classList.add('bald'); $('busschild').innerHTML = `<b>${esc(nr)}</b> ist da`; $('mitstand').textContent = `${takt} Minuten ${bank ? 'im Sitzen' : h.bank ? 'gewartet' : 'im Stehen'}.`; $('mit').textContent = 'Zurück'; warteUhr = setTimeout(() => warteEnde(true), 9000); };
  if (ruhig) return da(); $('mit').textContent = 'Anhalten'; const t0 = performance.now();
  const s = n => { const t = Math.min(1, Math.max(0, (n - t0) / dauer)), rest = takt * (1 - t); if (t === 1) return da(); wartend(takt - rest, (n - t0) / 1000, bank); sz.style.setProperty('--t', Math.min(36, rest)); sz.classList.toggle('bald', rest < 13); $('busschild').innerHTML = `<b>${esc(nr)}</b> noch ${Math.ceil(rest)} Min.`; warteLauf = requestAnimationFrame(s); }; warteLauf = requestAnimationFrame(s);
};

/* ---------- Ansicht einer Haltestelle ---------- */
const klein = z => `<svg viewBox="0 0 110 160" aria-hidden="true"><use href="#${['steht', 'sitzt', 'unklar'][z]}"/></svg>`;
function zeige(sofort) {
  const h = H[wahl], [nr, takt, weg, n, pause] = h.linien[linie], sz = $('szene'), uhr = m => `${Math.floor(m / 60)}${m % 60 ? ':' + String(m % 60).padStart(2, '0') : ''}`;
  sz.dataset.bank = h.bank; sz.dataset.dach = h.dach; setze(h.bank === 1 ? 1 : 0, sofort); sz.style.setProperty('--t', Math.min(takt || 36, 36)); sz.classList.toggle('weit', !takt || takt > 30); sz.classList.toggle('bald', takt > 0 && takt < 13);
  if (!sofort && !ruhig) { sz.classList.remove('faehrt'); void sz.offsetWidth; sz.classList.add('faehrt'); }
  $('busschild').innerHTML = `<b>${esc(nr)}</b> ${takt ? `${takt} Minuten` : 'fährt selten'}`;
  $('druckort').textContent = `${name(wahl)}, ${steigname(wahl)}`;
  $('haupt').textContent = ['Hier wartest du im Stehen.', 'Hier kannst du sitzen.', 'Ob hier eine Bank steht, ist unklar.'][h.bank];
  $('dachwort').textContent = [['Ein Dach gibt es auch nicht.', 'Immerhin unter einem Dach.', 'Ob es ein Dach gibt, ist unklar.'], ['Ein Dach gibt es nicht.', 'Und du hast ein Dach über dem Kopf.', 'Ob es ein Dach gibt, ist unklar.'], ['Ein Dach gibt es nicht.', 'Ein Dach gibt es.', 'Ob es ein Dach gibt, ist auch unklar.']][h.bank][h.dach];
  $('warten').textContent = takt ? `Wer den Bus der Linie ${nr} knapp verpasst, wartet tagsüber meist ${takt} Minuten.${pause ? ` Aber zwischen ${uhr(pause[0])} und ${uhr(pause[1])} Uhr kommt hier kein Bus dieser Linie.` : ''}` : `Die Linie ${nr} fährt hier zwischen 9 und 18 Uhr nur ${n === 1 ? 'ein' : n === 2 ? 'zwei' : n === 3 ? 'drei' : n}mal.`;
  let a = '';
  if (h.bank === 2) a = 'Die Einträge dazu widersprechen sich oder fehlen. ';
  if (h.bank !== 1) {
    if (h.nah) a += `Eine andere Bank ist ${h.nah} m entfernt eingetragen. `;
    if (h.aus) { const [j, m, l, d] = h.aus; a += `Eine Bank hat ${h.linien.length > 1 ? `auf der Linie ${esc(l)} ` : ''}die Haltestelle <button type="button" class="link" data-zu="${j}">${esc(name(j))}</button>, ${Math.abs(d) === 1 ? 'einen Halt' : wort(Math.abs(d)) + ' Halte'} ${d < 0 ? 'früher' : 'später'}. Zu Fuß sind es ${fz(rund(m))} m, bei ruhigem Gehen etwa ${Math.max(1, Math.round(m / 50))} ${Math.round(m / 50) > 1 ? 'Minuten' : 'Minute'}.`; }
    else a += 'In Laufweite hat auf diesen Linien keine andere Haltestelle eine bekannte Bank.';
  }
  $('ausweg').innerHTML = a; $('ausweg').hidden = !a;
  const g = gegenueber(); $('zurueck').hidden = !g;
  if (g) $('zurueck').innerHTML = `${h.bank === g.bank && h.bank < 2 ? ['In der Gegenrichtung fehlt sie auch', 'Auch in der Gegenrichtung gibt es eine Bank'][h.bank] : ['In der Gegenrichtung fehlt die Bank', 'In der Gegenrichtung gibt es eine Bank', 'In der Gegenrichtung ist es unklar'][g.bank]}: <button type="button" class="link" data-zu="${g.i}">Richtung ${esc(g.ziel)}</button>`;
  warteEnde(); $('mit').hidden = !takt; $('mit').textContent = mitText(takt);
  $('linien').innerHTML = h.linien.length > 1 ? h.linien.map(([l], i) => `<button type="button" aria-pressed="${i === linie}" data-l="${i}">${esc(l)}</button>`).join('') : ''; $('linien').hidden = h.linien.length < 2;
  /* Die Linie als Perlschnur */
  const w = WEGE[weg], p = w ? w[2].indexOf(wahl) : -1;
  if (w) {
    const n = w[2].length, v = ganz ? 0 : Math.max(0, p - 4), b = ganz ? n : Math.min(n, p + 5), alle = w[2].filter(q => typeof q === 'number'), k0 = alle.filter(q => !H[q].bank).length, k2 = alle.filter(q => H[q].bank === 2).length; $('schnurtitel').textContent = `Linie ${nr} Richtung ${w[1]}`;
    $('schnur').innerHTML = w[2].slice(v, b).map((q, k) => { const da = typeof q === 'number', i = v + k, z = da ? H[q].bank : 2, t = da ? name(q).replace(/ \((?:[A-ZÄÖÜ][^)]*)\)$/, '') : q, s = da ? ['ohne Bank', 'mit Bank', 'unklar'][z] : i === n - 1 ? 'Endhalt' : 'keine Angabe';
      return `<li class="z${da ? z : 3}${i === p ? ' hier' : ''}${h.aus && q === h.aus[0] && h.bank !== 1 ? ' tipp' : ''}">${da ? `<button type="button" data-zu="${q}"${i === p ? ' aria-current="true"' : ''}>${klein(z)}<i></i><span>${esc(t).replaceAll('/', '/<wbr>')}</span><small>${s}</small></button>` : `<div><i></i><span>${esc(t).replaceAll('/', '/<wbr>')}</span><small>${s}</small></div>`}${h.aus && q === h.aus[0] && h.bank !== 1 ? `<em>${fz(rund(h.aus[1]))} m zu Fuß</em>` : ''}</li>`; }).join('');
    $('schnur').classList.toggle('vorn', v > 0); $('schnur').classList.toggle('hinten', b < n); $('schnur').classList.toggle('ganz', ganz);
    $('ganz').innerHTML = `${k0 ? `Auf dem ganzen Weg ${k0 === 1 ? 'hat eine' : 'haben ' + k0} von ${alle.length} Haltestellen keine Bank${k2 ? `, bei ${k2 === 1 ? 'einer' : k2} ist es unklar` : ''}` : k2 ? `Auf dem ganzen Weg haben ${alle.length - k2} von ${alle.length} Haltestellen eine Bank, bei ${k2 === 1 ? 'einer' : k2} ist es unklar` : `Auf dem ganzen Weg haben alle ${alle.length} Haltestellen eine Bank`}. ${n > 9 ? `<button type="button" class="link" id="alle">${ganz ? 'Weniger zeigen' : 'Alle zeigen'}</button>` : ''}`;
  } else { $('schnurtitel').textContent = `Linie ${nr}`; $('schnur').innerHTML = ''; $('schnur').className = ''; $('ganz').textContent = 'Für diese Linie fehlt hier der Linienplan.'; }
  brief(); stadtNeu?.();
}
/* Dieselbe Haltestelle und Linie, aber zurück. Bei mehreren zählt der nächste Steig. Endhalte zählen nicht, und auch keine Steige, von denen es zum selben nächsten Halt geht: Manche Linien haben mehrere Ziele in einer Richtung */
const danach = (i, l) => { const w = WEGE[H[i].linien[l][2]]?.[2], q = w?.[w.indexOf(i) + 1]; return typeof q === 'number' ? H[q].ort : q; };
function gegenueber() {
  const h = H[wahl], nr = h.linien[linie][0], z = ziel(h, linie), v = danach(wahl, linie); let b = null;
  for (const i of jeOrt[h.ort]) { if (i === wahl) continue; const g = H[i], k = g.linien.findIndex((l, k) => l[0] === nr && ziel(g, k) !== z && ziel(g, k) !== name(i) && (v === undefined || danach(i, k) !== v)), d = Math.hypot(g.x - h.x, g.y - h.y); if (k >= 0 && (!b || d < b.d)) b = { i, d, bank: g.bank, ziel: ziel(g, k) }; }
  return b;
}
const steigname = i => { const h = H[i], z = ziel(h), da = (q, k) => ziel(h, k) === z, l = h.linien.filter(da).map(q => q[0]), r = h.linien.filter((q, k) => !da(q, k)).map(q => q[0]); return z ? `Richtung ${z}: ${l.join(', ')}${r.length ? `, auch ${r.slice(0, 5).join(', ')}` : ''}` : [...l, ...r].join(', '); };
/* Führen zwei Steige in dieselbe Richtung, unterscheidet sie die Bank */
const auswahl = L => { const T = L.map(steigname); return T.map((t, k) => T.indexOf(t) === T.lastIndexOf(t) ? t : `${t} (${['ohne Bank', 'mit Bank', 'Bank unklar'][H[L[k]].bank]})`); };
/* Zuerst erscheint die Linie, auf der die nächste Bank liegt. Ist eine andere gewählt, steht sie mit in der Adresszeile und im geteilten Link */
const ueblich = h => Math.max(0, h.linien.findIndex(q => h.aus && h.bank !== 1 && q[0] === h.aus[2]));
const anker = () => { const h = H[wahl]; return '#halt=' + encodeURIComponent(h.id) + (linie === ueblich(h) ? '' : '&linie=' + encodeURIComponent(h.linien[linie][0])); };
function gehe(i, { l, sofort, nurAnsicht } = {}) {
  wahl = i; const h = H[i]; linie = l ?? ueblich(h);
  if (!nurAnsicht || !getippt) { $('halt').value = name(i); getippt = false; } const R = jeOrt[h.ort], T = auswahl(R); $('richtung').innerHTML = R.map((j, k) => `<option value="${j}"${j === i ? ' selected' : ''}>${esc(T[k])}</option>`).join(''); $('fehler').textContent = '';
  $('naehe').hidden = true; $('geteilt').textContent = ''; zeige(sofort); if (!nurAnsicht) { $('aendern').href = `https://www.openstreetmap.org/#map=19/${grad(h.x, h.y).map(g => g.toFixed(6)).join('/')}`; $('alter').textContent = ''; } hole('osm.json').then(o => { if (wahl !== i || !o[i]) return; $('aendern').href = 'https://www.openstreetmap.org/way/' + o[i][0]; $('alter').textContent = o[i][1] ? 'Zuletzt bearbeitet: ' + new Date(o[i][1] / 100 | 0, o[i][1] % 100 - 1, 1).toLocaleDateString('de-DE', { month: 'long', year: 'numeric' }) : ''; }).catch(() => {}); if (!nurAnsicht) history.replaceState(null, '', anker());
}

/* ---------- Suche ---------- */
let treffer = [], an = -1;
/* Genau dieser Name zuerst, dann ganze Wörter, dann Wortanfänge. „S“, „U“ und „S+U“ vor dem Namen zählen nicht mit. */
const rang = (s, q) => { if (s.trim() === q) return -1; const ohne = t => t.trim().replace(/^(s u|s|u) (?=.)/, ''), k = ohne(s) + ' '; q = ohne(q); return k === q + ' ' ? 0 : k.startsWith(q + ' ') ? 1 : k.startsWith(q) ? 2 : (s + ' ').includes(' ' + q + ' ') ? 3 : s.includes(' ' + q) ? 4 : 5; };
function suche(t) {
  const q = schlicht(t); if (!q) return []; const w = q.split(' '), L = [];
  ORTE.forEach(([n], i) => { const s = ORTE[i].s ??= ' ' + schlicht(n); if (w.every(x => s.includes(' ' + x)) || (q.length > 3 && s.includes(q))) L.push([rang(s, q), -jeOrt[i].reduce((a, j) => a + H[j].linien.reduce((c, l) => c + l[3], 0), 0), i]); });
  return L.sort((a, b) => a[0] - b[0] || a[1] - b[1]).slice(0, 7).map(l => l[2]);
}
function liste(L) { treffer = L; an = -1; $('vor').innerHTML = L.map((o, i) => `<li role="option" id="v${i}" aria-selected="false">${esc(ORTE[o][0])}${/\)$/.test(ORTE[o][0]) ? '' : `<small>${esc(ORTE[o][1])}</small>`}</li>`).join(''); $('halt').setAttribute('aria-expanded', !!L.length); $('halt').removeAttribute('aria-activedescendant'); }
function nimm(o) { liste([]); gehe(jeOrt[o][0]); }
/* Bei langsamem Netz ist man schneller als die Daten: Die Eingabe bleibt stehen, und nach dem Laden erscheinen die Vorschläge dazu */
$('halt').oninput = async e => {
  const t = e.target.value; getippt = true; if (!bereit.f) $('fehler').textContent = '';
  const noch = H ? 0 : setTimeout(() => { if (!H && !bereit.f) $('fehler').textContent = 'Einen Moment, die Haltestellen werden noch geladen.'; }, 500);
  try { await bereit(); } catch { return; } finally { clearTimeout(noch); }
  if (noch) $('fehler').textContent = ''; if (t === $('halt').value) document.activeElement === $('halt') ? liste(suche(t)) : klaeren();
};
$('halt').onfocus = e => { e.target.select(); bereit().catch(() => {}); };
/* Nach einer Auswahl ist das Feld noch aktiv, ein Klick soll neu anfangen */
$('halt').onclick = e => { if (!getippt) e.target.select(); };
/* Wer den Namen tippt und weitergeht, soll nicht die alte Antwort unter dem neuen Namen lesen: eindeutige Treffer übernehmen, sonst zurück */
const klaeren = () => { liste([]); const t = $('halt').value; if (!H || wahl < 0 || document.activeElement === $('halt') || t === name(wahl)) return; const q = schlicht(t), L = suche(t); if (L.length && (L.length === 1 || rang(' ' + schlicht(ORTE[L[0]][0]), q) <= 0)) nimm(L[0]); else { $('halt').value = name(wahl); getippt = false; } };
$('halt').onblur = () => setTimeout(klaeren, 160);
$('halt').onkeydown = e => {
  if (e.key === 'Escape') liste([]);
  if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && treffer.length) { e.preventDefault(); an = e.key === 'ArrowDown' ? (an + 1) % treffer.length : an <= 0 ? treffer.length - 1 : an - 1; [...$('vor').children].forEach((l, i) => l.setAttribute('aria-selected', i === an)); $('halt').setAttribute('aria-activedescendant', 'v' + an); }
};
/* Gewählt wird erst beim Antippen. Beim Aufsetzen des Fingers würde schon jedes Wischen über die Liste etwas auswählen */
$('vor').onmousedown = e => e.preventDefault(); $('vor').onclick = e => { const l = e.target.closest('li'); if (l) { nimm(treffer[[...$('vor').children].indexOf(l)]); } };
$('f').onsubmit = async e => { e.preventDefault(); await bereit(); const t = $('halt').value; if (an < 0 && wahl >= 0 && t === name(wahl)) return liste([]); const L = suche(t); if (an >= 0 || L.length) nimm(an >= 0 ? treffer[an] : L[0]); else { liste([]); $('fehler').textContent = !t.trim() ? 'Trag den Namen deiner Haltestelle ein.' : `„${t.slice(0, 40)}“ kenne ich nicht. Schreib den Namen so, wie er auf dem Haltestellenschild steht.`; } };
/* Beim Wechsel der Richtung bleibt es bei derselben Linie, wenn sie dort hält */
const aufLinie = (i, nr) => { const k = H[i].linien.findIndex(q => q[0] === nr); return k >= 0 ? { l: k } : {}; };
$('richtung').onchange = async e => { const i = +e.target.value; try { await gewaehlt(); } catch { return; } gehe(i, aufLinie(i, H[wahl].linien[linie][0])); };
document.addEventListener('click', async e => {
  if (e.target.id === 'alle') { ganz = !ganz; zeige(true); $('alle').focus({ preventScroll: true }); return; }
  const z = e.target.closest('[data-zu]'), l = e.target.closest('[data-l]'); if (!z && !l) return; const zu = z && +z.dataset.zu, aus = ['schnur', 'zurueck', 'ausweg', 'orte'].find(q => z?.closest('#' + q)); /* vor dem Warten merken: Danach ist die Ansicht vielleicht neu gebaut */
  try { await gewaehlt(); } catch { return; }
  if (l) { linie = +l.dataset.l; zeige(); $('geteilt').textContent = ''; history.replaceState(null, '', anker()); $('linien').querySelector(`[data-l="${linie}"]`)?.focus(); return; }
  /* Im Linienplan, zur Gegenrichtung und zur nächsten Bank bleibt es bei derselben Linie */
  gehe(zu, aus === 'ausweg' ? aufLinie(zu, H[wahl].aus?.[2]) : aus && aus !== 'orte' ? aufLinie(zu, H[wahl].linien[linie][0]) : {});
  if (aus === 'schnur') $('schnur').querySelector('[aria-current]')?.focus({ preventScroll: true }); else { $('ergebnis').focus({ preventScroll: true }); if (aus === 'orte') $('f').scrollIntoView({ behavior: ruhig ? 'auto' : 'smooth', block: 'center' }); }
});

/* ---------- In der Nähe und Teilen ---------- */
/* Breite und Länge in Meter (EPSG:25833), Reihe nach Krüger. Gerechnet wird im Browser, der Standort wird nirgends hingeschickt. */
function meter(br, la) {
  const G = Math.PI / 180, f = 1 / 298.257222101, n = f / (2 - f), A = 6378137 / (1 + n) * (1 + n * n / 4 + n ** 4 / 64) * .9996, e = 2 * Math.sqrt(n) / (1 + n), s = Math.sin(br * G), l = (la - 15) * G;
  const t = Math.sinh(Math.atanh(s) - e * Math.atanh(e * s)), x = Math.atan2(t, Math.cos(l)), y = Math.atanh(Math.sin(l) / Math.hypot(1, t)), a = [n / 2 - 2 / 3 * n * n + 5 / 16 * n ** 3, 13 / 48 * n * n - 3 / 5 * n ** 3, 61 / 240 * n ** 3];
  return [500000 + A * a.reduce((v, k, i) => v + k * Math.cos(2 * (i + 1) * x) * Math.sinh(2 * (i + 1) * y), y), A * a.reduce((v, k, i) => v + k * Math.sin(2 * (i + 1) * x) * Math.cosh(2 * (i + 1) * y), x)];
}
/* Zurück zu Breite und Länge, schrittweise angenähert. Damit der Link zu OpenStreetMap auch ohne Eintrag an die richtige Stelle führt */
function grad(x, y) { let br = 52.5, la = 13.4; for (let i = 0; i < 8; i++) { const [a, b] = meter(br, la); br += (y - b) / 111250; la += (x - a) / (111320 * Math.cos(br * Math.PI / 180)); } return [br, la]; }
$('nah').onclick = () => {
  const k = $('nah'), fertig = t => { k.removeAttribute('aria-busy'); k.textContent = 'In meiner Nähe suchen'; $('fehler').textContent = t || ''; }, name_ = 'Such deine Haltestelle über den Namen.';
  if (k.hasAttribute('aria-busy')) return; $('naehe').hidden = true; if (!navigator.geolocation) return fertig('Dieser Browser kennt deinen Standort nicht. ' + name_);
  k.setAttribute('aria-busy', 'true'); k.textContent = 'Standort wird gesucht'; $('fehler').textContent = '';
  navigator.geolocation.getCurrentPosition(async p => {
    try { await bereit(); } catch { return fertig($('fehler').textContent); }
    const [x, y] = meter(p.coords.latitude, p.coords.longitude), je = {}, L = H.map((h, i) => [Math.hypot(h.x - x, h.y - y), i]).sort((a, b) => a[0] - b[0]).filter(([, i]) => (je[H[i].ort] = (je[H[i].ort] || 0) + 1) <= 2).slice(0, 6);
    if (L[0][0] > 3000) return fertig('In deiner Nähe liegt keine Berliner Bushaltestelle. ' + name_);
    fertig(); $('naehe').innerHTML = L.map(([d, i]) => `<li><button type="button" data-zu="${i}"><b>${esc(name(i))}</b><span>${fz(Math.max(10, Math.round(d / 10) * 10))} m, ${['ohne Bank', 'mit Bank', 'Bank unklar'][H[i].bank]}</span><small>${esc(steigname(i))}</small></button></li>`).join(''); $('naehe').hidden = false; $('naehe').querySelector('button').focus({ preventScroll: true });
  }, f => fertig((f.code === 1 ? 'Der Standort ist nicht freigegeben. ' : 'Der Standort war nicht zu finden. ') + name_), { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
};
$('teilen').onclick = async () => {
  $('geteilt').textContent = '';
  try { await gewaehlt(); } catch { return; } const url = location.href.split('#')[0] + anker();
  if (navigator.share && matchMedia('(pointer: coarse)').matches) { try { await navigator.share({ title: `Bushaltestelle ${name(wahl)}`, url }); return; } catch (e) { if (e.name === 'AbortError') return; } }
  try { await navigator.clipboard.writeText(url); $('geteilt').textContent = 'Link ist kopiert.'; } catch { history.replaceState(null, '', url); $('geteilt').textContent = 'Der Link steht jetzt oben in der Adresszeile.'; }
};

/* ---------- Zettel für die Küche oder die Handtasche ---------- */
$('zetteln').onclick = async () => {
  try { await gewaehlt(); } catch { return; }
  const h = H[wahl], [nr, takt] = h.linien[linie], g = gegenueber(), z = ziel(h, linie), punkt = (a, b) => `<li><b>${a}</b> ${b}</li>`;
  $('zettel').innerHTML = `<h2>${esc(name(wahl))}</h2><p>Bus ${esc(nr)}${z ? ` Richtung ${esc(z)}` : ''}</p><div>${klein(h.bank)}<p>${['Keine Bank', 'Mit Bank', 'Bank unklar'][h.bank]}<br>${['Kein Dach', 'Mit Dach', 'Dach unklar'][h.dach]}</p></div><ul>${punkt('Der Bus kommt', takt ? `meist alle ${takt} Minuten.` : 'nur selten. Bitte vorher in den Fahrplan schauen.')}${h.bank !== 1 && h.nah ? punkt('Nächste Bank:', `${h.nah} m entfernt.`) : ''}${h.bank !== 1 && h.aus ? punkt(h.nah ? 'Haltestelle mit Bank:' : 'Nächste Bank:', `${esc(name(h.aus[0]))}, ${Math.abs(h.aus[3]) === 1 ? 'einen Halt' : wort(Math.abs(h.aus[3])) + ' Halte'} ${h.aus[3] < 0 ? 'früher' : 'später'}${h.linien.length > 1 ? ` auf der Linie ${esc(h.aus[2])}` : ''}. Zu Fuß ${fz(rund(h.aus[1]))} m.`) : ''}${g ? punkt('Zurück', `Richtung ${esc(g.ziel)}: ${['keine Bank', 'mit Bank', 'Bank unklar'][g.bank]}.`) : ''}</ul><small>Tagsüber zwischen 9 und 18 Uhr, Stand 28. Dezember 2026. Die Angaben zu Bank und Dach haben Freiwillige in OpenStreetMap eingetragen. Bitte einmal vor Ort nachsehen.${location.protocol === 'https:' ? ' ' + esc(location.host + location.pathname) : ''}</small>`;
  document.documentElement.classList.add('zettel'); print();
};
/* Das iPhone meldet das Ende des Druckens schon, während der Druckdialog noch offen ist. Mit Touchscreen bleibt der Zettel deshalb bis zur nächsten Berührung */
const druckEnde = () => document.documentElement.classList.remove('zettel');
addEventListener('afterprint', () => matchMedia('(any-pointer: coarse)').matches ? addEventListener('pointerdown', druckEnde, { once: true }) : druckEnde());

/* ---------- Text an die Verwaltung ---------- */
function brief() {
  const h = H[wahl], [nr, takt] = h.linien[linie], [n, b] = ORTE[h.ort], z = ziel(h, linie), da = h.bank === 1;
  $('briefinfo').textContent = da ? `An der gewählten Haltestelle ${n} steht schon eine Bank. Wähle oben eine andere, dann passt sich der Text an.` : `Der Text passt zu der Haltestelle, die du oben gewählt hast: ${n}`;
  $('brieffeld').hidden = da; if (da) return;
  $('brief').value = `Sitzgelegenheit an der Bushaltestelle ${n}, Linie ${nr}${z ? ` Richtung ${z}` : ''}

Guten Tag,

an der Bushaltestelle ${n}${n.includes(b) ? '' : ` in ${b}`}, Linie ${nr}${z ? ` Richtung ${z}` : ''}, ${h.bank ? 'ist unklar, ob es eine Sitzgelegenheit gibt. Die Einträge in OpenStreetMap widersprechen sich oder fehlen.' : 'gibt es keine Sitzgelegenheit.'} ${takt ? `Tagsüber kommt der Bus dort meist alle ${takt} Minuten.` : 'Der Bus fährt dort nur selten.'}${h.alt >= 50 ? ` Im Umkreis von 300 Metern wohnen rund ${fz(rund(h.alt))} Menschen ab 65 Jahren.` : ''}

${h.bank ? 'Falls dort keine steht, prüfen Sie bitte' : 'Bitte prüfen Sie'}, ob eine Bank, ein Klappsitz oder eine Anlehnhilfe möglich ist. Reicht der Platz nicht, freue ich mich über eine kurze Begründung.

Mit freundlichen Grüßen`;
  $('kopiert').textContent = '';
  $('amt').textContent = `Bezirksamt ${b}`; $('amt').href = `https://www.berlin.de/ba-${b.toLowerCase().replace('ö', 'oe')}/`;
}
$('kopieren').onclick = async () => { try { await navigator.clipboard.writeText($('brief').value); $('kopiert').textContent = 'Text ist kopiert.'; } catch { $('brief').select(); $('kopiert').textContent = 'Der Text ist markiert. Kopiere ihn mit Strg C oder Cmd C.'; } };

/* ---------- Karte und Vorschläge je Bezirk ---------- */
/* Die Vorschläge für den Bezirk der ersten Haltestelle stehen schon in der Seite, damit beim Nachladen nichts verrutscht. Lädt die Karte nicht, wird es alle fünf Sekunden noch einmal versucht. Wer vorher einen anderen Bezirk wählt, darf nicht die Liste des alten sehen */
let stadtNeu, bezirkSelbst = false; $('bezirk').onchange = () => { bezirkSelbst = true; const o = $('orte'); o.style.minHeight = o.offsetHeight + 'px'; o.innerHTML = ''; $('bezirktext').textContent = 'Die Liste erscheint, sobald sie geladen ist.'; };
const stadtDa = new IntersectionObserver(async e => {
  if (!e.some(q => q.isIntersecting)) return; stadtDa.disconnect(); const T = 'Die Karte lädt nicht. Sie erscheint, sobald die Verbindung wieder da ist.';
  try { await stadtKarte(); if ($('stadtinfo').textContent === T) $('stadtinfo').textContent = 'Wähle einen Punkt auf der Karte.'; } catch { $('stadtinfo').textContent = T; setTimeout(() => { stadtDa.observe($('bezirk')); stadtDa.observe($('stadt')); }, 5000); }
}, { rootMargin: '400px' });
async function stadtKarte() {
  const [, L, G, Z] = await Promise.all([begonnen.then(gewaehlt), hole('liste.json'), hole('bezirke.json'), hole('zahlen.json')]), sel = $('bezirk'); let bez = '', nah = -1;
  const rahmen = T => { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; T.forEach(p => { for (let i = 0; i < p.length; i += 2) { a = Math.min(a, p[i]); c = Math.max(c, p[i]); b = Math.min(b, p[i + 1]); d = Math.max(d, p[i + 1]); } }); return [a, b, c, d]; };
  const k = new Karte($('stadt'), k => {
    const c = k.x; c.lineJoin = 'round';
    for (const [n, T] of G) { c.beginPath(); for (const p of T) { for (let i = 0; i < p.length; i += 2) { const q = k.px(p[i], p[i + 1]); i ? c.lineTo(...q) : c.moveTo(...q); } c.closePath(); } c.fillStyle = n === bez ? '#fff' : '#f4e9f1'; c.fill(); c.strokeStyle = '#cfb3c7'; c.lineWidth = 1.5; c.stroke(); }
    const r = Math.max(1.7, Math.min(5, k.S * 90));
    for (const z of [1, 2, 0]) { c.fillStyle = ['#8c1c74', '#a9a2a8', '#a9a2a8'][z]; c.beginPath(); for (const h of H) { if (h.bank !== z || (bez && ORTE[h.ort][1] !== bez)) continue; const [x, y] = k.px(h.x, h.y); c.moveTo(x + r, y); c.arc(x, y, z ? r * .7 : r, 0, 7); } c.fill(); }
    if (bez) L[bez].forEach(([i], n) => { const [x, y] = k.px(H[i].x, H[i].y); c.beginPath(); c.arc(x, y, 14, 0, 7); c.fillStyle = '#ffd400'; c.fill(); c.strokeStyle = '#2b0a24'; c.lineWidth = 2.5; c.stroke(); c.fillStyle = '#2b0a24'; c.font = '750 17px Halt, sans-serif'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(n + 1, x, y + 1); });
    for (const i of [wahl, nah]) if (i >= 0) { const [x, y] = k.px(H[i].x, H[i].y); c.beginPath(); c.arc(x, y, 17, 0, 7); c.strokeStyle = '#2b0a24'; c.lineWidth = 3; c.stroke(); }
  });
  stadtNeu = () => k.neu();
  const wechsel = sofort => { bez = sel.value; const T = bez ? G.find(g => g[0] === bez)[1] : G.flatMap(g => g[1]); k.zeige(rahmen(T), sofort);
    const liste = (bez ? L[bez] : []).map(([i, f]) => { const h = H[i]; return `<li><button type="button" class="link" data-zu="${i}">${esc(name(i))}</button><span>${esc(steigname(i))}</span><span>Rund ${fz(rund(h.alt))} Menschen ab 65 im Umkreis, Bus alle ${Math.min(...h.linien.map(q => q[1]).filter(Boolean))} Minuten${f ? `, Wartefläche ${f} m²` : ''}</span></li>`; }).join(''); if ($('orte').innerHTML !== liste) $('orte').innerHTML = liste; $('orte').style.minHeight = ''; /* Gleiches bleibt stehen, sonst ginge ein Antippen in genau diesem Moment ins Leere */
    const q = Z.bezirke[bez], satz = q ? `Im Bezirk haben ${fz(q[1])} von ${fz(q[0])} ausgewerteten Haltestellen keine Bank, also ${q[2]} von 100.` : ''; if ($('bezirktext').textContent !== satz) $('bezirktext').textContent = satz;
    $('ortetext').hidden = !!bez; $('stadt').setAttribute('aria-label', bez ? `Karte von ${bez} mit den fünf Vorschlägen aus der Liste` : 'Karte aller Bushaltestellen in Berlin, die ohne Bank sind hervorgehoben'); };
  sel.onchange = () => wechsel(); if (!bezirkSelbst) sel.value = ORTE[H[wahl].ort][1]; wechsel(true); document.fonts?.load('750 17px Halt').then(() => k.neu());
  const finde = e => { const r = k.c.getBoundingClientRect(), X = e.clientX - r.left, Y = e.clientY - r.top; let d = 22, t = -1; H.forEach((h, i) => { if (bez && ORTE[h.ort][1] !== bez) return; const [x, y] = k.px(h.x, h.y), q = Math.hypot(x - X, y - Y); if (q < d) { d = q; t = i; } }); return t; };
  const info = i => { nah = i; k.neu(); $('stadtinfo').innerHTML = i < 0 ? 'Wähle einen Punkt auf der Karte.' : `<button type="button" class="link" data-zu="${i}">${esc(name(i))}</button>, ${esc(steigname(i))}: ${['ohne Bank', 'mit Bank', 'unklar'][H[i].bank]}`; };
  k.c.onclick = e => info(finde(e)); k.c.onpointermove = e => { if (e.pointerType === 'mouse') k.c.style.cursor = finde(e) < 0 ? '' : 'pointer'; };
}
stadtDa.observe($('bezirk')); stadtDa.observe($('stadt'));

/* ---------- Die Reihen: Alle sitzen, dann stehen die ohne Bank auf ---------- */
if (!ruhig) document.querySelectorAll('.leute').forEach(R => {
  const S = [...R.querySelectorAll('.s')], fest = S.map(s => s.innerHTML); let lauf = 0;
  const male = (s, t) => { const p = STEHT.map((v, i) => SITZT[i] + (v - SITZT[i]) * t), c = s.children; c[0].setAttribute('cx', p[0] + 1); c[0].setAttribute('cy', p[1] - 22); c[1].setAttribute('d', `M${p[0]} ${p[1]}L${p[2]} ${p[3]}L${p[4]} ${p[5]}L${p[6]} ${p[7]}`); c[2].setAttribute('d', `M${p[8]} ${p[9]}L${p[10]} ${p[11]}L${p[12]} ${p[13]}`); c[3].setAttribute('opacity', 1 - t); s.classList.toggle('s', t > .35); };
  const ende = () => { cancelAnimationFrame(lauf); S.forEach((s, i) => { s.innerHTML = fest[i]; s.classList.add('s'); }); removeEventListener('beforeprint', ende); };
  const vor = new IntersectionObserver(e => { if (!e.some(q => q.isIntersecting)) return; vor.disconnect(); addEventListener('beforeprint', ende);
    S.forEach(s => { s.innerHTML = '<circle r="14" fill="currentColor" stroke="none"/><path stroke-width="17"/><path stroke-width="10"/><path d="M14 122H60M22 122V158M50 122V158" stroke-width="6"/>'; male(s, 0); });
    const los = new IntersectionObserver(e => { if (!e.some(q => q.isIntersecting)) return; los.disconnect(); const t0 = performance.now() + 250;
      const s = n => { let offen = false; S.forEach((f, i) => { const t = Math.min(1, Math.max(0, (n - t0 - i * 75) / 480)); male(f, t < .5 ? 2 * t * t : 1 - (2 - 2 * t) ** 2 / 2); if (t < 1) offen = true; }); if (offen) lauf = requestAnimationFrame(s); else ende(); }; lauf = requestAnimationFrame(s); setTimeout(ende, 4000);
    }, { threshold: .7 }); los.observe(R);
  }, { rootMargin: '300px 0px' }); vor.observe(R);
});

/* Der Sprung zu den Ergebnissen soll die gewählte Haltestelle nicht aus der Adresszeile löschen */
document.querySelector('.sprung').onclick = e => { if (!location.hash.includes('halt=')) return; e.preventDefault(); const z = $('befund'); z.tabIndex = -1; z.scrollIntoView(); z.focus({ preventScroll: true }); };

const RUNDGANG = [
  { ziel: '#f', titel: 'Deine Haltestelle', text: 'Tipp hier den Namen ein und wähl die Richtung. Zum Ausprobieren steht schon eine da.' },
  { ziel: '#ergebnis', titel: 'Sitzen oder stehen', text: 'Hier steht, ob es eine Bank und ein Dach gibt, wie lange du wartest und wo die nächste Bank ist.' },
  { ziel: '#zetteln', titel: 'Für alle ohne Handy', text: 'Der Zettel zeigt alles in großer Schrift. Druck ihn aus und gib ihn weiter.' },
  { ziel: '.buehne .rand', titel: 'Warte mit', text: 'Die Wartezeit läuft jetzt im Zeitraffer ab. So fühlt sie sich im Stehen oder im Sitzen an.', wenn: () => !$('mit').hidden, an: () => { if (!$('mit').hidden && !warteLauf && !warteUhr) $('mit').click(); }, ab: () => { if (warteLauf || warteUhr) warteEnde(true); } },
  { ziel: '#schnur', titel: 'Deine Linie', text: 'Wer sitzt, hat eine Bank. Wer steht, hat keine. Tipp auf eine Haltestelle, um sie anzusehen.' },
  { ziel: '.reihen', titel: 'Ganz Berlin', text: 'Je seltener der Bus kommt, desto öfter fehlt die Bank. Das ist das wichtigste Ergebnis.' },
  { ziel: '#brieffeld', titel: 'Eine Bank anregen', text: 'Der Text an BVG und Bezirk ist schon geschrieben. Schau vorher selbst nach, ob die Bank wirklich fehlt.' },
];
/* ---------- Rundgang ---------- */
const rundgang = () => import('./rundgang.js').then(m => m.default(RUNDGANG, $('rundgang'))).catch(() => { $('fehler').textContent = 'Der Rundgang konnte nicht geladen werden. Prüfe die Verbindung und versuch es noch einmal.'; });
$('rundgang').onclick = rundgang;
/* Ein Link mit ?rundgang startet ihn gleich. Danach verschwindet der Zusatz, damit er nicht in kopierten Links landet */
const rundgangLink = () => { if (new URLSearchParams(location.search).has('rundgang')) { history.replaceState(null, '', location.pathname + location.hash); rundgang(); } };

/* ---------- Start ---------- */
const ausAdresse = async () => { const q = new URLSearchParams(location.hash.slice(1)), id = q.get('halt'); if (!id) return false; await bereit(); const i = H.findIndex(h => h.id === id); if (i < 0) return false; gehe(i, { ...aufLinie(i, q.get('linie')), sofort: true }); return true; };
addEventListener('hashchange', ausAdresse);
(async () => {
  figur($('szene').dataset.bank === '1' ? 1 : 0);
  const warte = t => new Promise(r => setTimeout(r, t)); if (!location.hash.includes('halt=')) { await Promise.race([Promise.allSettled(['450', '750'].map(g => document.fonts?.load(g + ' 1em Halt'))), warte(1500)]); await Promise.race([new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))), warte(300)]); await warte(80); }
  try { if (!await ausAdresse()) { await gewaehlt(); } } catch { /* Meldung steht schon da */ }
  startFertig(); rundgangLink();
})();
