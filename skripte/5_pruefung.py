"""Schritt 5: Gegenprobe auf anderem Weg. Schlägt Stichproben einzeln in den Rohdaten nach und prüft alle Zahlen im Text.

Aufruf:  python3 skripte/5_pruefung.py [Startwert]
"""
import collections
import csv
import datetime
import heapq
import html
import io
import json
import math
import random
import re
import sys
import zipfile

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.spatial import cKDTree

from gemeinsam import BASIS, TAG, lies, sag

rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 7)
fehler = []


def pruefe(was, gut, *mehr):
    print('   stimmt ' if gut else '   FEHLER ', was, *mehr)
    if not gut:
        fehler.append(was)


B = pd.read_csv(BASIS / 'site' / 'tabellen' / 'haltestellen.csv')
Z = json.loads((BASIS / 'site' / 'daten' / 'zahlen.json').read_text())
probe = B.sample(300, random_state=rnd.randrange(10**6))

# --- 1. Takt: Fahrplan Zeile für Zeile lesen, ohne pandas ---------------------------------------
z = zipfile.ZipFile(BASIS / 'rohdaten' / 'fahrplan.zip')
lese = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), 'utf-8-sig'))
wt = datetime.datetime.strptime(TAG, '%Y%m%d').strftime('%A').lower()
gilt = {r['service_id'] for r in lese('calendar.txt') if r[wt] == '1' and r['start_date'] <= TAG <= r['end_date']}
for r in lese('calendar_dates.txt'):
    if r['date'] == TAG:
        (gilt.add if r['exception_type'] == '1' else gilt.discard)(r['service_id'])
bus = {r['route_id']: r['route_short_name'] for r in lese('routes.txt') if (r['route_type'] == '3' or r['route_type'].startswith('7') and len(r['route_type']) == 3) and not re.search(r'EV|Ersatz|^(U|S|RE|RB)\d', r['route_short_name'])}
bahn = {r['route_short_name'] for r in lese('routes.txt') if r['route_type'] in ('109', '400', '900')}      # S-Bahn, U-Bahn, Straßenbahn
bus = {k: n for k, n in bus.items() if n not in bahn}
fahrt = {r['trip_id']: bus[r['route_id']] for r in lese('trips.txt') if r['service_id'] in gilt and r['route_id'] in bus}
s = pd.read_pickle(BASIS / 'zwischen' / 'halte.pkl')
paare = s[(s.aus >= 0) & (s.bank != 'yes')].sample(60, random_state=rnd.randrange(10**6))
J = json.loads((BASIS / 'site' / 'daten' / 'halte.json').read_text())['h']
pause = {h for h, r in zip(B.halt_id, J) if any(len(q) > 4 for q in r[5])}      # Halte, an denen die Seite eine lange Pause nennt
wahl = set(probe.halt_id) | set(paare.stop_id) | set(s.stop_id[paare.aus]) | pause
zeit, letzter = collections.defaultdict(set), {}
with z.open('stop_times.txt') as d:
    kopf = next(csv.reader([d.readline().decode('utf-8-sig')]))
    kt, kd, ks, kn = (kopf.index(k) for k in ('trip_id', 'departure_time', 'stop_id', 'stop_sequence'))
    kp = kopf.index('pickup_type') if 'pickup_type' in kopf else None
    for zeile in d:
        t = zeile.split(b',', 1)[0].strip(b'"').decode() if kt == 0 else None
        if t is not None and t not in fahrt:
            continue
        r = next(csv.reader([zeile.decode()]))
        if r[kt] not in fahrt:
            continue
        n = int(r[kn])
        letzter[r[kt]] = max(letzter.get(r[kt], -1), n)
        if r[ks] in wahl:
            h, m = r[kd].split(':')[:2]
            m = int(h) * 60 + int(m)
            if 540 <= m < 1080 and (kp is None or r[kp] != '1'):
                zeit[r[ks]].add((r[kt], n, m))
sag('Fahrplan gelesen, Busfahrten', len(fahrt))
ab, takt = 0, 0
for h, n, t in zip(probe.halt_id, probe.abfahrten_9_bis_18, probe.takt_minuten):
    E = [(fahrt[f], m) for f, k, m in zeit[h] if k < letzter[f]]
    je = collections.defaultdict(set)
    for l, m in E:
        je[l].add(m)
    w = []
    for m in je.values():
        m = sorted(m)
        if len(m) >= 4:
            if m[-1] - m[0] >= 8 * (len(m) - 1):      # fast gleichzeitige Busse einer Linie zählen als einer
                e = m[:1]
                for x in m:
                    e += [x] if x > e[-1] + 3 else []
                m = e
            d = sorted(b - a for a, b in zip(m, m[1:]))
            w.append((d[(len(d) - 1) // 2] + d[len(d) // 2]) / 2)
    ab += len(E) == n
    takt += (not w and pd.isna(t)) or (bool(w) and abs(min(w) - (t if not pd.isna(t) else -9)) <= .5)
pruefe('Abfahrten 9 bis 18 Uhr', ab == len(probe), f'{ab} von {len(probe)}')
ohne, mit = 0, 0
for h, r in zip(B.halt_id, J):
    for q in r[5] if h in wahl else []:
        if q[1]:
            m = sorted({m for f, k, m in zeit[h] if k < letzter[f] and fahrt[f] == q[0]})
            lang = max((b - a, a, b) for a, b in zip([540] + m, m + [1080]))
            soll = lang[0] >= max(90, 3 * q[1])
            mit += soll
            ohne += soll != (len(q) > 4) or (soll and q[4][1] - q[4][0] != lang[0])
pruefe('lange Zeiten ohne Bus stehen auf der Seite', ohne <= 3, f'{mit} Linien an Steigen, {ohne} Abweichungen durch Rundung')
pruefe('Takt der häufigsten Linie', takt == len(probe), f'{takt} von {len(probe)}')

# --- 2. Bank: jeden Halt einzeln in OpenStreetMap suchen ------------------------------------------
T = Transformer.from_crs(4326, 25833, always_xy=True)
O = [e for e in lies('osm_halte') if e['tags'].get('bus') == 'yes' or e['tags'].get('highway') == 'bus_stop']


def abstand(e, x, y):
    if e['type'] == 'node':
        p = T.transform(e['lon'], e['lat'])
        return math.hypot(p[0] - x, p[1] - y)
    P = [T.transform(q['lon'], q['lat']) for q in e['geometry']]
    best = 1e9
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        l = (bx - ax) ** 2 + (by - ay) ** 2
        t = 0 if l == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / l))
        best = min(best, math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y))
    return best


ort = lambda e: (e['lon'], e['lat']) if e['type'] == 'node' else (e['geometry'][0]['lon'], e['geometry'][0]['lat'])
grob = np.array([T.transform(*ort(e)) for e in O])
gleich, anders, offen = 0, [], 0
for r in probe.itertuples():
    nah = [O[i] for i in np.where(np.hypot(grob[:, 0] - r.x_epsg25833, grob[:, 1] - r.y_epsg25833) < 90)[0]]
    fl = sorted((abstand(e, r.x_epsg25833, r.y_epsg25833), e['tags'].get('bench')) for e in nah if e['type'] == 'way' and e['tags'].get('bench'))
    if r.bank == 'unklar' or not fl or fl[0][0] > 15:
        offen += 1
    elif {'yes': 'ja', 'no': 'nein'}.get(fl[0][1]) == r.bank:
        gleich += 1
    else:
        anders.append(r.name)
quote = gleich / (gleich + len(anders))
pruefe('Bank wie an der nächstgelegenen Wartefläche', quote >= .97, f'{gleich} gleich, {len(anders)} anders, {offen} ohne Vergleich', anders[:6])

# --- 3. Menschen ab 65: zufällige Punkte im Umkreis statt Flächenschnitt ----------------------------
F = lies('einwohner')['features']
geo = shapely.from_geojson([json.dumps(f['geometry']) for f in F])
dichte = np.array([sum(f['properties'][k] or 0 for k in ('alter_65_u70', 'alter_70_u75', 'alter75_u80', 'alter_80plus')) for f in F]) / shapely.area(geo)
baum, ng = shapely.STRtree(geo), np.random.default_rng(rnd.randrange(10**6))
ab = []
for r in probe.head(80).itertuples():
    w, q = ng.random(6000) * 2 * np.pi, 300 * np.sqrt(ng.random(6000))
    i, j = baum.query(shapely.points(r.x_epsg25833 + q * np.cos(w), r.y_epsg25833 + q * np.sin(w)), predicate='intersects')
    ab.append(dichte[j].sum() / 6000 * math.pi * 300**2 - r.menschen_ab65_300m)
# Nächste Haltestelle ohne Bank und Umkreis der Vorschläge: jeder Wohnblock durch zufällige Punkte vertreten statt durch seine Mitte
menschen = dichte * shapely.area(geo)
kx = shapely.bounds(geo)
pb = np.repeat(np.arange(len(geo)), 60)
zu = kx[pb, :2] + ng.random((len(pb), 2)) * (kx[pb, 2:] - kx[pb, :2])
drin = shapely.contains_xy(geo[pb], zu[:, 0], zu[:, 1])
zu, pb = zu[drin], pb[drin]
gewicht = (menschen / np.maximum(np.bincount(pb, minlength=len(geo)), 1))[pb]
im = B[B.takt_minuten.notna()]
nahe = cKDTree(im[['x_epsg25833', 'y_epsg25833']].values).query(zu)[1]
ohne_bank = gewicht[im.bank.values[nahe] == 'nein'].sum() / gewicht.sum()
# Haltestelle als Ganzes: gleicher Name im selben Bezirk, alle Richtungen zusammen
alle_r = im.groupby(['name', 'bezirk']).bank.agg(set)
keine = np.array([alle_r[(a, b)] == {'nein'} for a, b in zip(im.name, im.bezirk)])
keine_r = gewicht[keine[nahe]].sum() / gewicht.sum() * Z['ab65']
pruefe('nächste Haltestelle in keiner Richtung mit Bank', abs(keine_r / Z['ab65_keine_richtung'] - 1) < .04, f"hier {keine_r:.0f}, Seite rechnet mit {Z['ab65_keine_richtung']}")
vorschlag = B.iloc[[i for l in json.loads((BASIS / 'site' / 'daten' / 'liste.json').read_text()).values() for i, _ in l]]
erreicht = gewicht[cKDTree(vorschlag[['x_epsg25833', 'y_epsg25833']].values).query(zu)[0] <= 300].sum()
pruefe('nächste Haltestelle ohne Bank', abs(ohne_bank * Z['ab65'] / Z['ab65_naechste_ohne'] - 1) < .03, f"hier {ohne_bank * Z['ab65']:.0f}, Seite rechnet mit {Z['ab65_naechste_ohne']}")
pruefe('Menschen ab 65 bei den 60 Vorschlägen', abs(erreicht / Z['ab65_vorschlaege'] - 1) < .05, f"hier {erreicht:.0f}, Seite rechnet mit {Z['ab65_vorschlaege']}")
ab = np.array(ab)
pruefe('Menschen ab 65 im Umkreis', np.abs(ab).max() < 60 and abs(ab.mean()) < 5, f'größte Abweichung {np.abs(ab).max():.0f}, im Mittel {ab.mean():.1f}')

# --- 4. Fußweg: eigener kürzester Weg im Fußgängernetz -------------------------------------------------
netz, kanten = collections.defaultdict(list), []
for f in lies('fusswege')['features']:
    p, g = f['properties'], f['geometry']
    c = [q[:2] for q in g['coordinates']] if g['type'] == 'LineString' else [q[:2] for t in g['coordinates'] for q in t]
    l = sum(math.dist(a, b) for a, b in zip(c, c[1:]))
    netz[p['von_vp']].append((p['bis_vp'], l))
    netz[p['bis_vp']].append((p['von_vp'], l))
    kanten.append((c, p['von_vp'], p['bis_vp'], l))
KA, KE = np.array([k[0][0] for k in kanten]), np.array([k[0][-1] for k in kanten])


def andocken(x, y):
    """Nächster Weg zu einem Punkt: Abstand, Strecke bis zu beiden Enden."""
    best = (1e9,)
    for i in np.where((np.hypot(KA[:, 0] - x, KA[:, 1] - y) < 400) | (np.hypot(KE[:, 0] - x, KE[:, 1] - y) < 400))[0]:
        c, v, b, l = kanten[i]
        bisher = 0
        for (ax, ay), (bx, by) in zip(c, c[1:]):
            q = math.hypot(bx - ax, by - ay)
            t = 0 if q == 0 else max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / q**2))
            d = math.hypot(ax + t * (bx - ax) - x, ay + t * (by - ay) - y)
            if d < best[0]:
                best = (d, i, {v: d + bisher + t * q, b: d + l - bisher - t * q})
            bisher += q
    return best


diff = []
for r in paare.itertuples():
    y = s.loc[r.aus]
    (_, i, A), (_, j, E) = andocken(r.x, r.y), andocken(y.x, y.y)
    if i == j:
        continue
    H, fertig, best = [(d, k) for k, d in A.items()], set(), 1e9
    heapq.heapify(H)
    while H:
        d, k = heapq.heappop(H)
        if d >= best:
            break
        if k in fertig:
            continue
        fertig.add(k)
        if k in E:
            best = min(best, d + E[k])
        for n, l in netz[k]:
            if n not in fertig and d + l < 2500:
                heapq.heappush(H, (d + l, n))
    diff.append(best - r.aus_weg)
diff = np.array(diff)
pruefe('Fußweg zum nächsten Halt mit Bank', (np.abs(diff) <= 3).mean() >= .95, f'{(np.abs(diff) <= 3).sum()} von {len(diff)} auf 3 m gleich, größter Unterschied {np.abs(diff).max():.0f} m')
luft = np.hypot(paare.x.values - s.x[paare.aus].values, paare.y.values - s.y[paare.aus].values)
pruefe('kein Fußweg kürzer als die Luftlinie', (paare.aus_weg.values >= luft - 3).all())
alle = s[s.aus >= 0]          # hier alle Paare, nicht nur eine Stichprobe
pruefe('die Linie hält an beiden Halten regelmäßig', all(l in {q[0] for q in a} & {q[0] for q in b} for l, a, b in zip(alle.aus_linie, alle.linien, s.linien[alle.aus])), len(alle), 'Paare')
pruefe('dort steht eine Bank', (s.bank[alle.aus] == 'yes').all())
beide = [len({f for f, _, _ in zeit[r.stop_id] if fahrt[f] == r.aus_linie} & {f for f, _, _ in zeit[s.stop_id[r.aus]]}) for r in paare.itertuples()]
pruefe('laut Fahrplan halten dieselben Busse an beiden', min(beide) >= 3, 'mindestens', min(beide), 'Fahrten von 9 bis 18 Uhr')

# --- 5. Amtliche Zahlen der BVG (Drucksache 19/21214) ------------------------------------------------------
bvg = {'Charlottenburg-Wilmersdorf': 284, 'Spandau': 377, 'Steglitz-Zehlendorf': 465, 'Tempelhof-Schöneberg': 380, 'Neukölln': 305, 'Reinickendorf': 380}
hier = s[s.dach == 'yes'].groupby('bezirk').size()
for k, v in bvg.items():
    print(f'            {k}: BVG {v}, hier mit Dach {hier[k]} ({(hier[k] / v - 1):+.0%})')
a, b = sum(bvg.values()), int(hier[list(bvg)].sum())
pruefe('Dächer in sechs Bezirken ohne Straßenbahn', abs(b / a - 1) < .1, f'BVG {a}, hier {b}')
pruefe('Dächer in ganz Berlin', abs((s.dach == 'yes').sum() / 3709 - 1) < .05, f"BVG 3709, hier {(s.dach == 'yes').sum()}")
u = {k: (s.dach_2014[s.dach == k] <= 15).mean() for k in ('yes', 'no')}
sag(f"Vermessung 2014: Unterstand in der Nähe bei {u['yes']:.0%} der Halte mit Dach und {u['no']:.0%} der Halte ohne Dach")

# --- 6. Zahlen im Text --------------------------------------------------------------------------------------
Q = B[B.takt_minuten.notna() & B.bank.isin(['ja', 'nein'])]
o = Q.bank == 'nein'
seite = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', (BASIS / 'site' / 'index.html').read_text())))
de = lambda n: f'{n:,}'.replace(',', '.')
t = s.loc[s.stop_id.isin(Q.halt_id)].set_index('stop_id').takt.reindex(Q.halt_id).values
k = [(t <= 12.5), (t > 12.5) & (t <= 25.5), (t > 25.5)]
im_dienst = B[B.takt_minuten.notna()]
unklar = (im_dienst.bank == 'unklar').sum()
for text in (f'An {round(o.mean() * 100)} von 100 Berliner Bushaltestellen', f'Ausgewertet sind {de(len(Q))}', f'Davon haben {de(int(o.sum()))} keine Bank',
             *(f'{round(o[m].mean() * 100)} von 100 ohne Bank' for m in k), *(f'({de(int(m.sum()))} Haltestellen)' for m in k),
             'etwa jede achte Person' if .115 < Z['ab65_keine_richtung'] / Z['ab65'] < .133 else 'Anteil prüfen', f"Für mindestens {de(Z['ab65_keine_richtung'] // 10000 * 10000)} Menschen ab 65 hat die nächste Bushaltestelle in keiner Richtung eine Bank", f"Diese {len(vorschlag)} Bänke lägen in der Nähe von rund {de(round(Z['ab65_vorschlaege'], -4))} Menschen ab 65", f"In ganz Berlin sind {Z['vorschlaege']} Haltestellen ohne Bank und Dach", f"Das betrifft {Z['unsicher']}, bei weiteren {Z['ohne_angabe']}",
             f'zwischen {round(o.sum() / len(im_dienst) * 100)} und {round((o.sum() + unklar) / len(im_dienst) * 100)} von 100',
             f"nennt 3.709 Bushaltestellen mit Wartehäuschen, die Karte {de(int((s.dach == 'yes').sum()))}"):
    pruefe('Text: ' + text, text in seite)
pruefe('unklar plus ohne Angabe', unklar == Z['unsicher'] + Z['ohne_angabe'])
L = json.loads((BASIS / 'site' / 'daten' / 'liste.json').read_text())
R = [B.iloc[i] for l in L.values() for i, _ in l]
pruefe('Vorschläge: ohne Bank, ohne Dach, Takt ab 20', len(R) == 60 and all(r.bank == 'nein' and r.dach == 'nein' and r.takt_minuten >= 20 for r in R), len(R))
# Der Bezirk der ersten Haltestelle steht fest in der Seite, damit beim Nachladen nichts verrutscht
roh = (BASIS / 'site' / 'index.html').read_text()
start, fest = re.search(r'<option selected>([^<]+)', roh)[1], re.search(r'<ol id="orte">(.*?)</ol>', roh, re.S)[1]
V, zahl = [B.iloc[i] for i, _ in L[start]], lambda q: [int(n.replace('.', '')) for n in re.findall(q, fest)]
pruefe('fest eingetragene Vorschläge gleichen den Daten', re.findall(r'data-zu="\d+">([^<]+)<', fest) == [html.escape(v['name'], quote=False) for v in V] and zahl(r'data-zu="(\d+)"') == [i for i, _ in L[start]]
       and zahl(r'Rund ([\d.]+) Menschen') == [int(v.menschen_ab65_300m / 10 + .5) * 10 for v in V] and zahl(r'alle (\d+) Minuten') == [int(v.takt_minuten) for v in V] and zahl(r'Wartefläche (\d+)') == [f for _, f in L[start] if f], start)
pruefe('fest eingetragene Zahlen des Bezirks', 'Im Bezirk haben {1} von {0} ausgewerteten Haltestellen keine Bank, also {2} von 100.'.format(*Z['bezirke'][start]) in seite)
an = Q.menschen_ab65_300m
ges = s.set_index('stop_id').ew2025.reindex(Q.halt_id).values
m = ges >= 200
viert = pd.qcut(an[m].values / ges[m], 4, labels=False)
print('            ohne Bank nach Anteil der Menschen ab 65 (Viertel):', [round(o[m][viert == i].mean() * 100) for i in range(4)])
# --- 7. Bezirke, Fotos, Vermessung 2014 und die ganze Linie -------------------------------------------------
selten = Q.takt_minuten > 12.5
je = {b: (o[(Q.bezirk == b) & ~selten].mean() * 100, o[(Q.bezirk == b) & selten].mean() * 100) for b in sorted(Q.bezirk.unique())}
pruefe('in allen zwölf Bezirken fehlt die Bank öfter, wenn der Bus seltener kommt', len(je) == 12 and all(v[1] > v[0] for v in je.values()), 'kleinster Abstand', f'{min(v[1] - v[0] for v in je.values()):.1f} Punkte')
pruefe('dieselben Anteile in zahlen.json', all(max(abs(je[b][i] - Z['takt_je_bezirk'][b][i]) for i in (0, 1)) < .06 for b in je))
pruefe('Zahlen je Bezirk', all(Z['bezirke'][b] == [int((Q.bezirk == b).sum()), int(o[Q.bezirk == b].sum()), round(o[Q.bezirk == b].mean() * 100)] for b in je))
F = pd.read_csv(BASIS / 'fotopruefung.csv', dtype=str)
g = F[F.passt.isin(['ja', 'nein'])]
bank = B.set_index('halt_id').bank
pruefe('Fotos: Angaben stehen so in der Tabelle', (bank.reindex(g.halt_id).values == g.bank_laut_osm.values).all() and F.halt_id.is_unique, len(F), 'Haltestellen')
ohne = g[g.bank_laut_osm == 'nein']
pruefe('Fotos: gezählt wird nur, was zweimal gleich beurteilt ist', (g.urteil_1 == g.urteil_2).all() and ((g.urteil_1.str.startswith('Bank') == (g.bank_laut_osm == 'ja')) == (g.passt == 'ja')).all() and not (F[F.passt == 'offen'].eval('urteil_1 == urteil_2') & ~F[F.passt == 'offen'].urteil_1.str.startswith('nicht')).any())
pruefe('Fotos: Jahre 2024 bis 2026', F.foto_datum.dropna().str[:4].isin(['2024', '2025', '2026']).all())
for text in (f'wurden {len(F)} Haltestellen auf offenen Straßenfotos', f"{len(g)} waren beide Male klar zu erkennen, bei {(g.passt == 'ja').sum()} davon passt die Karte", f"alle {len(ohne)} ohne Bank"):
    pruefe('Text: ' + text, text in seite)
pruefe('Fotos: ohne Bank immer bestätigt, zwei Abweichungen mit Bank', (ohne.passt == 'ja').all() and list(g[g.passt == 'nein'].bank_laut_osm) == ['ja', 'ja'])
im = s[s.im_dienst] if 'im_dienst' in s else s
w = {k: round((im.dach_2014[im.bank == k] <= 15).mean() * 100) for k in ('yes', 'no')}
text = f"bei {w['yes']} von 100 Haltestellen mit Bank ein Unterstand, bei denen ohne Bank nur bei {w['no']} von 100"
pruefe('Text: ' + text, text in seite)
G = json.loads((BASIS / 'site' / 'tabellen' / 'haltestellen.geojson').read_text())['features']
P = np.array([f['geometry']['coordinates'] for f in G])
um = np.column_stack(Transformer.from_crs(4326, 25833, always_xy=True).transform(P[:, 0], P[:, 1]))
pruefe('GeoJSON in Längen- und Breitengrad, wie die Norm es verlangt', len(P) == len(B) and np.abs(um - B[['x_epsg25833', 'y_epsg25833']].values).max() < 1.1)
O = json.loads((BASIS / 'site' / 'daten' / 'osm.json').read_text())
pruefe('Links zu OpenStreetMap', len(O) == len(B) and all((f'way/{q[0]}' == r) if q else True for q, r in zip(O, B.osm)))
neu = Q.osm_stand.astype(str) >= '2024'
text = f"{round(neu.mean() * 100)} von 100 wurden seit Anfang 2024 noch einmal bearbeitet. Zählt man nur diese, fehlt die Bank ebenfalls an {round(o[neu].mean() * 100)} von 100"
pruefe('Text: ' + text, text in seite, f'{neu.sum()} von {len(Q)}, ohne Bank {o[neu].mean() * 100:.1f} %')
W = json.loads((BASIS / 'site' / 'daten' / 'wege.json').read_text())
linie = [q[2] for q in W if q[0] == '101' and q[1].startswith('Sachtlebenstr')][0]
an = B.bank.iloc[[i for i in linie if isinstance(i, int)]]
text = f"haben {(an == 'nein').sum()} von {len(an)} Haltestellen keine Bank, bei {(an == 'unklar').sum()} ist es unklar"
pruefe('Text: ' + text, text in seite)
sag('Fehler:', fehler or 'keine')
sys.exit(bool(fehler))
