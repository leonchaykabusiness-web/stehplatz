"""Schritt 4: Dateien für die Seite und Tabellen zum Herunterladen."""
import json
import re
import shutil

import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree

from gemeinsam import AUS, BASIS, ebene, sag

LANG = 20            # Minuten: ab diesem Takt gilt die Wartezeit hier als lang
KLASSEN = [('alle 12 Minuten oder öfter', 0, 12.5), ('alle 13 bis 25 Minuten', 12.5, 25.5), ('seltener', 25.5, 1e9)]
SITE = BASIS / 'site'
for o in ('daten', 'tabellen'):
    shutil.rmtree(SITE / o, ignore_errors=True)
    (SITE / o).mkdir(parents=True)
schreib = lambda n, d: (SITE / 'daten' / n).write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')))

s = pd.read_pickle(AUS / 'halte.pkl')
W = json.loads((AUS / 'wege.json').read_text())
sauber = lambda n: re.sub(r'\s+', ' ', re.sub(r'\s*\(Berlin,?\)|^Berlin,\s*|\s*\[.*?\]', '', n)).strip()
s['name'] = s.stop_name.map(sauber)
s['ort'] = s['name'] + '|' + s['bezirk']      # gleicher Name im selben Bezirk ist ein Ort
s = s[s.abfahrten > 0].copy()
s['zustand'] = np.select([s.bank == 'yes', s.bank == 'no'], [1, 0], 2)
s['x'], s['y'] = s.x.round().astype(int), s.y.round().astype(int)

# Gleiche Namen an verschiedenen Orten bekommen den Bezirk dazu
orte = s.groupby('ort').agg(name=('name', lambda q: q.value_counts().index[0]), bezirk=('bezirk', lambda q: q.value_counts().index[0]))
doppelt = orte.name.duplicated(keep=False)
orte['titel'] = np.where(doppelt, orte.name + ' (' + orte.bezirk + ')', orte.name)

# --- Linienwege, die auf der Seite gebraucht werden: je Steig und Linie der häufigste -------------
neu = {alt: k for k, alt in enumerate(s.index)}
gebraucht, wahl = {}, {}
for k, q in enumerate(W):                      # nach Häufigkeit sortiert
    for h in q['h'][:-1]:
        if h in neu and (h, q['linie']) not in wahl:
            wahl[(h, q['linie'])] = gebraucht.setdefault(k, len(gebraucht))
ziel = lambda z: sauber(z or '')
alle_namen = pd.read_pickle(AUS / 'halte.pkl')
fremd = {}
wege = []
for k in gebraucht:
    q = W[k]
    # Halte ohne Einstieg am Tag (zum Beispiel Endhalte) stehen als Name da
    wege.append([q['linie'], ziel(q['ziel']), [neu[h] if h in neu else sauber(alle_namen.stop_name[h]) for h in q['h']]])
schreib('wege.json', wege)

halte = []
for alt, r in s.iterrows():
    linien = [[l, round(t) if t else 0, wahl.get((alt, l), -1), n] + ([list(p)] if p else []) for l, n, t, p in r.linien]
    aus = [neu[r.aus], int(r.aus_weg), r.aus_linie, int(r.aus_halte)] if r.aus in neu and r.zustand != 1 else 0
    halte.append([orte.index.get_loc(r.ort), r.x, r.y, int(r.zustand), {'yes': 1, 'no': 0}.get(r.dach, 2), linien, aus, int(r.ab65),
                  int(round(r.bank_karte)) if r.bank_karte <= 50 else 0, r.stop_id.split(':', 2)[2]])
# Nummer des Eintrags in OpenStreetMap und Monat der letzten Bearbeitung, für den Verweis „Angabe ändern“
schreib('osm.json', [[int(o.split('/')[1]), int(d[:4] + d[5:7])] if o.startswith('way/') else 0 for o, d in zip(s.osm.fillna(''), s.osm_stand.fillna(''))])
schreib('halte.json', dict(orte=[[t, b] for t, b in zip(orte.titel, orte.bezirk)], h=halte))

# --- Orte, an denen eine Bank zuerst helfen würde ---------------------------------------------------
K = s[(s.zustand == 0) & (s.dach == 'no') & (s.takt >= LANG) & (s.bank_karte > 50) & (s.bank_2014 > 50)].sort_values(['ab65', 'abfahrten'], ascending=False)
liste = {}
for bez, d in K.groupby('bezirk'):
    gewaehlt = []
    for alt, r in d.iterrows():
        if all(np.hypot(r.x - s.x[g], r.y - s.y[g]) >= 600 for g in gewaehlt):          # die Umkreise überschneiden sich nicht
            gewaehlt.append(alt)
        if len(gewaehlt) == 5:
            break
    liste[bez] = [[neu[g], None if np.isnan(s.flaeche_2014[g]) else int(round(s.flaeche_2014[g]))] for g in gewaehlt]
schreib('liste.json', liste)

# --- Umriss der Bezirke für die Karte -----------------------------------------------------------------
Z, zg = ebene('bezirke')
teile = []
for n, g in zip(Z.namgem, shapely.simplify(zg, 60)):
    teile.append([n, [[int(v) for v in shapely.get_coordinates(p.exterior).round().ravel()] for p in shapely.get_parts(g) if p.area > 5e5]])
schreib('bezirke.json', teile)

# --- Zahlen für den Text ---------------------------------------------------------------------------------
Q = s[s.im_dienst & (s.zustand < 2)]
o = Q.zustand == 0
E, eg = ebene('einwohner')
alt65 = E[['alter_65_u70', 'alter_70_u75', 'alter75_u80', 'alter_80plus']].fillna(0).sum(axis=1).values
mitte = shapely.get_coordinates(shapely.point_on_surface(eg))
D = s[s.im_dienst]
nah = lambda d: cKDTree(np.c_[d.x, d.y]).query(mitte)[0] <= 300
hat, mit = nah(D), nah(D[D.zustand != 0])
# Für wie viele Menschen ab 65 ist die nächste Haltestelle eine ohne Bank? (Luftlinie ab der Mitte des Wohnblocks)
n_ = cKDTree(np.c_[D.x, D.y]).query(mitte)[1]
naechste = D.zustand.values[n_]
# Dasselbe für die Haltestelle als Ganzes: 0 = in keiner Richtung eine Bank, 1 = mindestens eine, 2 = unklar
ganz = D.groupby('ort').zustand.agg(lambda q: 1 if (q == 1).any() else 2 if (q == 2).any() else 0)
naechste_ganz = ganz.reindex(D.ort.values[n_]).values
# Und wie viele wohnen im Umkreis der vorgeschlagenen Haltestellen? Überschneidungen zählen einmal
stelle = {n: a for a, n in neu.items()}
kreise = shapely.union_all([shapely.buffer(shapely.Point(s.x[stelle[i]], s.y[stelle[i]]), 300, quad_segs=12) for l in liste.values() for i, _ in l])
im_kreis = shapely.area(shapely.intersection(kreise, eg)) / shapely.area(eg)
r = Q[o]
kl = []
for n, a, b in KLASSEN:
    m = (Q.takt > a) & (Q.takt <= b)
    kl.append(dict(name=n, n=int(m.sum()), ohne=int((m & o).sum()), prozent=round(float((o[m]).mean() * 100), 1)))
bz = Q.assign(o=o).groupby('bezirk').o.agg(['size', 'sum', 'mean'])
# Hält der Befund auch innerhalb der Bezirke? Anteil ohne Bank bei dichtem Takt und bei seltenerem Bus
takt_bz = Q.assign(o=o, k=np.where(Q.takt <= 12.5, 'oft', 'selten')).groupby(['bezirk', 'k']).o.mean().unstack()
fp = json.loads((AUS / 'fahrplan.json').read_text())
zahlen = dict(
    steige=len(D), ausgewertet=len(Q), ohne=int(o.sum()), anteil=round(float(o.mean() * 100), 1),
    unsicher=int(D.unsicher.sum()), ohne_angabe=int(((D.zustand == 2) & ~D.unsicher).sum()),
    spanne=[round(float((D.zustand == 0).mean() * 100), 1), round(float((D.zustand != 1).mean() * 100), 1)],
    klassen=kl, lang_ohne=int((r.takt >= LANG).sum()), lang_ohne_dach=int(((r.takt >= LANG) & (r.dach == 'no')).sum()),
    vorschlaege=len(K), aus_bekannt=round(float((r.aus >= 0).mean() * 100)), aus_mitte=int(r.aus_weg.median()), aus_400=round(float((r.aus_weg <= 400).sum() / len(r) * 100)),
    ab65=int(alt65.sum()), ab65_mit_halt=int(alt65[hat].sum()), ab65_nur_ohne=int(alt65[hat & ~mit].sum()),
    ab65_naechste_ohne=int(alt65[naechste == 0].sum()), ab65_naechste_unklar=int(alt65[naechste == 2].sum()), ab65_keine_richtung=int(alt65[naechste_ganz == 0].sum()), ab65_keine_richtung_unklar=int(alt65[naechste_ganz == 2].sum()), ab65_vorschlaege=int((alt65 * im_kreis).sum()),
    dach_osm=int((s.dach == 'yes').sum()), halte_osm=int(s.dach.notna().sum()),
    bezirke={k: [int(v['size']), int(v['sum']), round(float(v['mean'] * 100))] for k, v in bz.iterrows()},
    takt_je_bezirk={k: [round(float(v.oft * 100), 1), round(float(v.selten * 100), 1)] for k, v in takt_bz.iterrows()},
    fahrplan=fp, stand={k: v['geladen'] for k, v in json.loads((BASIS / 'rohdaten' / 'stand.json').read_text()).items()})
schreib('zahlen.json', zahlen)

# --- Tabelle ------------------------------------------------------------------------------------------------
T = pd.DataFrame(dict(halt_id=s.stop_id, name=s.name, bezirk=s.bezirk, linien=[' '.join(q[0] for q in l) for l in s.linien],
                      bank=s.zustand.map({1: 'ja', 0: 'nein', 2: 'unklar'}), dach=s.dach.map({'yes': 'ja', 'no': 'nein'}).fillna('unklar'),
                      takt_minuten=s.takt.round().astype('Int64'), abfahrten_9_bis_18=s.abfahrten, menschen_ab65_300m=s.ab65.astype(int),
                      naechster_halt_mit_bank=[sauber(alle_namen.stop_name[a]) if a >= 0 and z != 1 else '' for a, z in zip(s.aus, s.zustand)],
                      fussweg_meter=s.aus_weg.where(s.zustand != 1).astype('Int64'), warteflaeche_2014_qm=s.flaeche_2014, osm=s.osm, osm_stand=s.osm_stand,
                      breite=s.stop_lat.astype(float).round(6), laenge=s.stop_lon.astype(float).round(6), x_epsg25833=s.x, y_epsg25833=s.y))
T.to_csv(SITE / 'tabellen' / 'haltestellen.csv', index=False)
# GeoJSON nach RFC 7946: Länge und Breite in WGS 84, damit jede Kartensoftware die Datei öffnet
f = [dict(type='Feature', geometry=dict(type='Point', coordinates=[a, b]), properties=dict(halt_id=i, name=n, bezirk=z, bank=k, takt_minuten=None if pd.isna(t) else int(t)))
     for a, b, i, n, z, k, t in zip(T.laenge, T.breite, T.halt_id, T.name, T.bezirk, T.bank, T.takt_minuten)]
(SITE / 'tabellen' / 'haltestellen.geojson').write_text(json.dumps(dict(type='FeatureCollection', features=f), ensure_ascii=False))
shutil.copy(BASIS / 'fotopruefung.csv', SITE / 'tabellen' / 'fotopruefung.csv')
s[['stop_id', 'name', 'zustand']].to_pickle(AUS / 'ausgabe.pkl')
je_ort = s.groupby('ort')[['x', 'y']]
spanne = je_ort.max() - je_ort.min()
weit = np.hypot(spanne.x, spanne.y)
sag('Gleicher Name, aber weit auseinander:', weit[weit > 700].round().to_dict())
sag(json.dumps({k: v for k, v in zahlen.items() if k not in ('stand', 'bezirke', 'takt_je_bezirk')}, ensure_ascii=False))
sag('Dateien', {p.name: p.stat().st_size // 1000 for p in sorted((SITE / 'daten').glob('*.json'))})
