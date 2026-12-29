/* Rundgang: führt in kurzen Schritten durch die Seite. Nichts wird gesperrt, man kann nebenbei alles ausprobieren.
   schritte: [{ ziel: 'CSS-Auswahl', schmal: 'Ziel am Handy', titel, text, wenn(), an(), ab() }].
   an() führt etwas vor, ab() stellt es wieder zurück. text darf eine Funktion sein. Ohne sichtbares Ziel oder wenn wenn() nein sagt, fällt ein Schritt weg */
let ende;
export default function rundgang(schritte, knopf) {
  ende?.();
  const ruhig = matchMedia('(prefers-reduced-motion:reduce)').matches, k = document.createElement('div'), wo = s => document.querySelector(innerWidth < 1100 && s.schmal || s.ziel), da = s => wo(s)?.offsetHeight && (!s.wenn || s.wenn());
  k.id = 'rundkarte'; k.tabIndex = -1; k.setAttribute('role', 'region'); k.setAttribute('aria-label', 'Rundgang');
  k.innerHTML = '<div aria-live="polite"><p class="zahl"></p><p class="titel"></p><p class="satz"></p></div><p class="wahl"><button type="button" class="knopf" data-w="1"></button><button type="button" class="knopf zweit" data-w="-1">Zurück</button><button type="button" class="link" data-w="0">Beenden</button></p>';
  const [zahl, titel, satz] = k.querySelectorAll('div p'), [vor, zurueck, schluss] = k.querySelectorAll('button'); let jetzt, ziel;
  /* Wer unterwegs etwas anderes wählt, ändert auch, was es zu zeigen gibt. Deshalb wird vor jedem Schritt neu gesucht */
  const neben = r => { for (let j = jetzt ? schritte.indexOf(jetzt) + r : 0; schritte[j]; j += r) if (da(schritte[j])) return schritte[j]; };
  const rolle = y => scrollTo({ top: Math.max(0, y), behavior: ruhig ? 'instant' : 'smooth' });
  const hin = () => {
    const q = ziel.getBoundingClientRect(), frei = innerHeight - (innerWidth < 900 ? k.offsetHeight + 12 : 0), y = scrollY + q.top - (q.height + 40 < frei ? (frei - q.height) / 2 : 20);
    if (Math.abs(y - scrollY) > 8) rolle(y);
    /* Verdeckt der Kasten rechts mehr vom Ziel als links, wechselt er die Seite */
    const b = k.offsetWidth + 40, frei2 = q.left > b && q.right > innerWidth - b && q.bottom + scrollY - y > innerHeight - k.offsetHeight - 40; k.classList.toggle('links', frei2);
  };
  /* Manches lädt erst beim Vorbeiscrollen und schiebt das Ziel weiter. Deshalb zweimal nachstellen, außer jemand scrollt selbst */
  let uhren = []; const halt = () => { uhren.forEach(clearTimeout); uhren = []; };
  const weg = () => { jetzt?.ab?.(); ziel?.classList.remove('rundziel'); };
  const zeige = s => {
    weg(); jetzt = s; ziel = wo(s); ziel.classList.add('rundziel'); const S = schritte.filter(q => q === s || da(q)), letzter = !neben(1);
    zahl.textContent = `${S.indexOf(s) + 1} von ${S.length}`; titel.textContent = s.titel; satz.textContent = typeof s.text === 'function' ? s.text() : s.text; zurueck.hidden = !neben(-1); vor.textContent = letzter ? 'Selbst ausprobieren' : 'Weiter'; schluss.hidden = letzter;
    s.an?.(); hin(); halt(); uhren = [900, 1900].map(t => setTimeout(hin, t));
  };
  const taste = e => { if (!k.contains(e.target) || !['Tab', 'Shift', 'Enter', ' '].includes(e.key)) halt(); if (e.key === 'Escape' && !e.target.matches?.('[role=combobox]')) ende(); };
  const daneben = e => { if (!k.contains(e.target)) halt(); };
  ende = () => {
    weg(); halt(); ende = null; k.remove(); removeEventListener('keydown', taste); removeEventListener('wheel', halt); removeEventListener('touchmove', halt); removeEventListener('pointerdown', daneben);
    if (!ziel.matches('button,a,input')) ziel.tabIndex = -1; ziel.focus({ preventScroll: true });
  };
  k.onclick = e => {
    const w = e.target.closest('button')?.dataset.w; if (!w) return; if (w === '0') return ende();
    const s = neben(+w); if (s) return zeige(s); if (w === '-1') return;
    ende(); rolle(0); knopf.focus({ preventScroll: true });
  };
  addEventListener('keydown', taste); addEventListener('wheel', halt, { passive: true }); addEventListener('touchmove', halt, { passive: true }); addEventListener('pointerdown', daneben); document.body.append(k); zeige(neben(1)); k.focus({ preventScroll: true });
}
