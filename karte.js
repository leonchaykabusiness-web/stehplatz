/* Kleine Kartenfläche auf Canvas. Ohne fremde Bibliothek. */
'use strict';
const ruhig = matchMedia('(prefers-reduced-motion: reduce)').matches;
const geholt = {};
const hole = p => geholt[p] ??= fetch('daten/' + p).then(a => { if (!a.ok) throw Error(p); return a.json(); }).catch(f => { delete geholt[p]; throw f; });

class Karte {
  constructor(c, malen) {
    this.c = c; this.x = c.getContext('2d'); this.malen = malen; this.m = [0, 0]; this.S = .01; this.masse();
    new ResizeObserver(() => { this.masse(); if (this.passend) this.zeige(this.passend, true); }).observe(c);
  }
  masse() {
    const r = this.c.getBoundingClientRect(); this.W = r.width || 1; this.H = r.height || 1; this.q = Math.min(2, devicePixelRatio || 1);
    const w = Math.round(this.W * this.q), h = Math.round(this.H * this.q); if (this.c.width !== w || this.c.height !== h) { this.c.width = w; this.c.height = h; }
  }
  px(x, y) { return [this.W / 2 + (x - this.m[0]) * this.S, this.H / 2 - (y - this.m[1]) * this.S]; }
  neu() { this.wartet ??= requestAnimationFrame(() => { this.wartet = undefined; this.x.setTransform(this.q, 0, 0, this.q, 0, 0); this.x.clearRect(0, 0, this.W, this.H); this.malen(this); }); }
  zeige(b, sofort) {
    this.passend = b; const S = Math.min((this.W - 28) / (b[2] - b[0]), (this.H - 28) / (b[3] - b[1])), m = [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2];
    cancelAnimationFrame(this.lauf); if (sofort || ruhig || document.hidden) { this.S = S; this.m = m; this.neu(); return; }
    const S0 = this.S, m0 = this.m, z = performance.now(), s = n => { const t = Math.min(1, Math.max(0, (n - z) / 600)), e = 1 - (1 - t) ** 3; this.S = S0 * (S / S0) ** e; this.m = m0.map((v, i) => v + (m[i] - v) * e); this.neu(); if (t < 1) this.lauf = requestAnimationFrame(s); };
    this.lauf = requestAnimationFrame(s);
  }
}
