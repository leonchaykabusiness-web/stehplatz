"""Schritt 3: Wie lange wartet man, wer wohnt dort, und wo ist der nächste Halt mit Bank?"""
import collections
import json

import numpy as np
import pandas as pd
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree

from gemeinsam import AUS, BIS, VON, ebene, sag

UMKREIS = 300        # Meter Luftlinie, für die Menschen im Umfeld
WEIT = 1200          # Meter Fußweg, so weit wird nach einem Halt mit Bank gesucht

s = pd.read_pickle(AUS / 'steige.pkl').reset_index(drop=True)
A = pd.read_pickle(AUS / 'abfahrten.pkl')
nr = dict(zip(s.stop_id, s.index))
A['s'] = A.stop_id.map(nr)
A = A.sort_values(['trip_id', 'stop_sequence'], kind='stable')

# --- Takt: Abstand zwischen zwei Bussen derselben Linie, 9 bis 18 Uhr ---------------------------
tag = A[A.ein & A['min'].between(VON, BIS - 1)]
s['abfahrten'] = tag.groupby('s').size().reindex(s.index, fill_value=0)
def zusammen(m):
    """Zwei Busse einer Linie fast zur selben Minute (oft mit verschiedenem Ziel) zählen als einer, außer die Linie fährt dicht."""
    if (m[-1] - m[0]) / (len(m) - 1) < 8:
        return m
    o = [m[0]]
    for x in m[1:]:
        if x - o[-1] > 3:
            o.append(x)
    return np.array(o)


def luecke(m, takt):
    """Längste Zeit ohne Bus zwischen 9 und 18 Uhr, wenn sie viel länger ist als der Takt."""
    r = np.r_[VON, m, BIS]
    k = np.diff(r).argmax()
    return (int(r[k]), int(r[k + 1])) if r[k + 1] - r[k] >= max(90, 3 * takt) else None


L = collections.defaultdict(list)
for (i, linie), m in tag.groupby(['s', 'route_short_name'])['min']:
    m = np.unique(m)
    takt = float(np.median(np.diff(zusammen(m)))) if len(m) >= 4 else None
    L[i].append((linie, len(m), takt, luecke(m, takt) if takt else None))
s['linien'] = [sorted(L[i], key=lambda q: -q[1]) for i in s.index]
s['takt'] = [min([q[2] for q in l if q[2]], default=np.nan) for l in s.linien]     # die häufigste Linie zählt
s['im_dienst'] = s.takt.notna()
sag(f'Steige mit Einstieg zwischen 9 und 18 Uhr {(s.abfahrten > 0).sum()}, davon mit mindestens vier Fahrten einer Linie {s.im_dienst.sum()}')

# --- Menschen ab 65 im Umkreis, nach Flächenanteil der Wohnblöcke -------------------------------
E, eg = ebene('einwohner')
ALT = ['alter_65_u70', 'alter_70_u75', 'alter75_u80', 'alter_80plus']
bekannt = E[ALT].notna().any(axis=1)
sag(f"Menschen in Blöcken ohne Altersangabe: {E.ew2025[~bekannt].sum():.0f} von {E.ew2025.sum():.0f}")
E['ab65'], E['ab80'] = E[ALT].fillna(0).sum(axis=1), E.alter_80plus.fillna(0)
kreis = shapely.buffer(shapely.points(s.x, s.y), UMKREIS, quad_segs=12)
i, j = shapely.STRtree(eg).query(kreis, predicate='intersects')
teil = shapely.area(shapely.intersection(kreis[i], eg[j])) / shapely.area(eg[j])
for k in ('ab65', 'ab80', 'ew2025'):
    s[k] = np.bincount(i, weights=teil * E[k].values[j], minlength=len(s)).round()

# --- Fußweg zwischen den Haltestellen ------------------------------------------------------------
K, g = ebene('fusswege')
ids, iv = np.unique(np.r_[K.von_vp, K.bis_vp], return_inverse=True)
a, b, N = iv[:len(K)], iv[len(K):], len(ids)
c = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(N, N)), directed=False)[1]
m = c[a] == np.bincount(c).argmax()
g, a, b = g[m], a[m], b[m]
lang = np.maximum(shapely.length(g), .01)
pt = shapely.points(s.x, s.y)
_, kante = shapely.STRtree(g).query_nearest(pt, all_matches=False)
ab = shapely.distance(pt, g[kante])
pos = shapely.line_locate_point(g[kante], pt)
n = len(s)
hin = coo_matrix((np.r_[lang, pos + ab + .01, lang[kante] - pos + ab + .01],
                  (np.r_[a, N + np.arange(n), N + np.arange(n)], np.r_[b, a[kante], b[kante]])), shape=(N + n, N + n)).tocsr()
hin = hin.maximum(hin.T)
# Zwei Steige an derselben Wegkante sind auch direkt verbunden
von, nach, w = [], [], []
for _, q in pd.Series(np.arange(n)).groupby(kante):
    q = q.values
    for x in q:
        for y in q[q > x]:
            von.append(N + x); nach.append(N + y); w.append(abs(pos[x] - pos[y]) + ab[x] + ab[y] + .01)
netz = (hin + coo_matrix((w, (von, nach)), shape=hin.shape).tocsr() + coo_matrix((w, (nach, von)), shape=hin.shape).tocsr()).tocsr()
sag(f'Fußwegenetz: {len(lang)} Wege, Abstand der Steige zum Netz im Mittel {ab.mean():.1f} m')

# --- Linienwege: die Folge der Halte je Linie und Richtung ---------------------------------------
F = A[A['min'].between(VON - 60, BIS + 60)]
folge = F.groupby('trip_id').agg(h=('s', tuple), m=('min', tuple), linie=('route_short_name', 'first'), ziel=('trip_headsign', 'first'))
wege = collections.defaultdict(list)
for h, mi, linie, ziel in folge.itertuples(index=False):
    wege[(linie, h)].append((mi, ziel))
W = []
for (linie, h), f in wege.items():
    if len(h) < 2:
        continue
    dauer = np.median([[q - mi[0] for q in mi] for mi, _ in f], axis=0).astype(int)
    W.append(dict(linie=linie, h=h, n=len(f), dauer=dauer.tolist(), ziel=collections.Counter(z for _, z in f).most_common(1)[0][0]))
W.sort(key=lambda q: -q['n'])
sag(f'Linienwege {len(W)}')

# --- Nächster Halt mit Bank derselben Linie in derselben Richtung ---------------------------------
bank = (s.bank == 'yes').values
# Die Linie muss an beiden Halten regelmäßig halten, und mindestens vier Fahrten müssen beide bedienen. Sonst liefe jemand
# zu einem Halt, den der Bus nur bei einer Umleitung oder auf einem seltenen Zweig der Linie anfährt.
ziele = collections.defaultdict(dict)      # Steig ohne Bank -> anderer Steig -> (Linie, Halte davor oder danach)
regel = [{l[0] for l in q} for q in s.linien]
gemeinsam = collections.Counter()
for q in W:
    for p, x in enumerate(q['h'][:-1]):
        for y in set(q['h'][max(0, p - 4):min(len(q['h']) - 1, p + 5)]):
            gemeinsam[q['linie'], x, y] += q['n']
for q in W:
    h = q['h']
    for p, x in enumerate(h[:-1]):
        if not bank[x]:
            for r in range(max(0, p - 4), min(len(h) - 1, p + 5)):
                if bank[h[r]] and h[r] != x and q['linie'] in regel[x] & regel[h[r]] and gemeinsam[q['linie'], x, h[r]] >= 4:
                    ziele[x].setdefault(h[r], (q['linie'], r - p))
start = np.array(sorted(ziele))
s['aus'], s['aus_weg'], s['aus_linie'], s['aus_halte'] = -1, np.nan, '', 0
for block in np.array_split(start, max(1, len(start) // 300)):
    D = dijkstra(netz, directed=False, indices=N + block, limit=WEIT)
    for x, d in zip(block, D):
        z = [(d[N + y], y) for y in ziele[x] if np.isfinite(d[N + y])]
        if z:
            w, y = min(z)
            s.loc[x, ['aus', 'aus_weg', 'aus_linie', 'aus_halte']] = [y, round(w), *ziele[x][y]]
s['aus'] = s.aus.astype(int)
s.to_pickle(AUS / 'halte.pkl')
(AUS / 'wege.json').write_text(json.dumps(W, default=int))

# --- Befund -------------------------------------------------------------------------------------
Q = s[s.im_dienst & s.bank.notna()]
ohne = Q.bank == 'no'
sag(f'Ausgewertet {len(Q)}, ohne Bank {ohne.sum()} = {ohne.mean():.1%}')
klasse = pd.cut(Q.takt, [0, 7, 12, 17, 25, 1000], labels=['bis 7', '8 bis 12', '13 bis 17', '18 bis 25', 'mehr'])
print(Q.assign(k=klasse, o=ohne * 100, d=(Q.dach == 'no') * 100).groupby('k', observed=True).agg(n=('o', 'size'), ohne_bank=('o', 'mean'), ohne_dach=('d', 'mean'), ab65=('ab65', 'median')).round(1))
print('nach Zahl der Menschen ab 65 im Umkreis'); print(Q.assign(k=pd.qcut(Q.ab65, 5), o=ohne * 100).groupby('k', observed=True).o.agg(['size', 'mean']).round(1))
print('nach Anteil ab 65'); an = Q.ab65 / Q.ew2025.where(Q.ew2025 >= 200); print(Q.assign(k=pd.qcut(an, 5), o=ohne * 100).groupby('k', observed=True).o.agg(['size', 'mean']).round(1))
r = Q[ohne]
sag(f'Ohne Bank, Takt ab 18 Minuten: {(r.takt >= 18).sum()} | nächster Halt mit Bank bekannt {(r.aus >= 0).mean():.0%}, Fußweg Median {r.aus_weg.median():.0f} m, höchstens 400 m {(r.aus_weg <= 400).mean():.0%}')
sag(f'Ohne Bank, aber eine andere Bank höchstens 30 m entfernt: {(r.bank_karte <= 30).mean():.0%}')
print(Q.takt.round().value_counts().sort_index().to_string()[:900])
