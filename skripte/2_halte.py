"""Schritt 2: Welche Haltestelle hat eine Bank?

Der Fahrplan kennt jeden einzelnen Steig (jede Fahrtrichtung hat einen eigenen). OpenStreetMap kennt die Ausstattung.
Hier werden beide zusammengeführt und die Angaben an amtlichen Zahlen geprüft.
"""
import collections
import difflib
import json
import re
import zipfile

import numpy as np
import pandas as pd
import shapely
from pyproj import Transformer
from scipy.spatial import cKDTree

from gemeinsam import AUS, BASIS, TAG, ebene, lies, sag

NAH = 35       # Meter: so weit darf der Haltepunkt aus OpenStreetMap vom Steig im Fahrplan entfernt sein
SCHWERPUNKT = lambda g: shapely.get_coordinates(shapely.centroid(g))
T = Transformer.from_crs(4326, 25833, always_xy=True)

# --- Fahrplan: alle Busfahrten eines gewöhnlichen Dienstags ---------------------------------
z = zipfile.ZipFile(BASIS / 'rohdaten' / 'fahrplan.zip')
tab = lambda n, **k: pd.read_csv(z.open(n), dtype=str, **k)
c, cd = tab('calendar.txt'), tab('calendar_dates.txt')
cd = cd[cd.date == TAG]
dienst = set(c[(c.tuesday == '1') & (c.start_date <= TAG) & (c.end_date >= TAG)].service_id)
dienst = (dienst | set(cd[cd.exception_type == '1'].service_id)) - set(cd[cd.exception_type == '2'].service_id)
r = tab('routes.txt')
typ = r.route_type.astype(int)
bus = (typ == 3) | typ.between(700, 799)
bahn, r = r[~bus], r[bus]
f = tab('trips.txt').merge(r[['route_id', 'route_short_name', 'agency_id']], on='route_id')
f = f[f.service_id.isin(dienst)]
# Busse, die vorübergehend eine Bahn ersetzen, tragen oft einfach deren Namen (U6, S41, M17). Sie zählen nicht mit.
betrieb = tab('agency.txt').set_index('agency_id').agency_name
bahnen = set(bahn.route_short_name[bahn.agency_id.map(betrieb).str.contains('Berliner Verkehrsbetriebe|S-Bahn Berlin')].dropna())
name = f.route_short_name.fillna('')
ersatz = name.str.contains('SEV|EV|Ersatz', regex=True) | name.str.match(r'(U|S|RE|RB)\d') | name.isin(bahnen)
sag('Ersatz für Bahnen:', sorted(set(name[ersatz])))
f = f[~ersatz]
sag(f'Fahrplan gültig {c.start_date.min()} bis {c.end_date.max()}, Busfahrten am {TAG}: {len(f)}, ausgelassene Ersatzfahrten {ersatz.sum()}')
fahrten = set(f.trip_id)
teile = [k[k.trip_id.isin(fahrten)] for k in pd.read_csv(
    z.open('stop_times.txt'), dtype={'trip_id': str, 'departure_time': str, 'stop_id': str, 'stop_sequence': 'int32', 'pickup_type': str},
    usecols=lambda s: s in ('trip_id', 'departure_time', 'stop_id', 'stop_sequence', 'pickup_type'), chunksize=2_000_000)]
A = pd.concat(teile).sort_values(['trip_id', 'stop_sequence'], kind='stable').reset_index(drop=True)
h = A.departure_time.str.split(':', expand=True).astype(int)
A['min'] = h[0] * 60 + h[1]
A['ein'] = A.duplicated('trip_id', keep='last') & (A.get('pickup_type', '0').fillna('0') != '1')   # am letzten Halt steigt niemand ein
A = A.merge(f[['trip_id', 'route_short_name', 'trip_headsign', 'direction_id']], on='trip_id')
s = tab('stops.txt')
s = s[s.stop_id.isin(set(A.stop_id)) & s.stop_id.str.startswith('de:11')].reset_index(drop=True)
P = np.c_[T.transform(s.stop_lon.astype(float), s.stop_lat.astype(float))]
sag(f'Bussteige in Berlin {len(s)}, davon mit Einstieg {s.stop_id.isin(set(A.stop_id[A.ein])).sum()}')

# --- OpenStreetMap: Angaben zur Bank --------------------------------------------------------
# Dort gibt es zu fast jedem Steig zwei Einträge: die Wartefläche am Gehweg (platform) und den Haltepunkt, oft auf der
# Fahrbahn (bus_stop). Die Wartefläche liegt sicher auf der richtigen Straßenseite, deshalb zählt sie zuerst.
kurz = lambda n: re.sub(r'\[.*?\]|\(.*?\)|berlin,?|\b(s\+u|s|u|bhf|haltestelle)\b|[^a-zäöüß0-9]', '', n.lower().replace('straße', 'str').replace('strasse', 'str'))
s['kurz'] = s.stop_name.map(kurz)


def form(e):
    if e['type'] == 'node':
        return shapely.Point(T.transform(e['lon'], e['lat']))
    return shapely.LineString(np.c_[T.transform([p['lon'] for p in e['geometry']], [p['lat'] for p in e['geometry']])])


def zuordnen(E, weit):
    """Jedem Steig höchstens einen Eintrag geben: erst gleicher Name, dann kürzeste Entfernung."""
    g, namen = np.array([form(e) for e in E]), [kurz(e['tags'].get('name', '')) for e in E]
    pt = shapely.points(P)
    i, j = shapely.STRtree(g).query(pt, predicate='dwithin', distance=weit)
    d = shapely.distance(pt[i], g[j])
    anders = [bool(namen[b]) and difflib.SequenceMatcher(None, s.kurz[a], namen[b]).ratio() < .6 for a, b in zip(i, j)]
    zu, weg = {}, set()
    for _, _, a, b in sorted(zip(anders, d, i, j)):
        if a not in zu and b not in weg:
            zu[a] = b
            weg.add(b)
    return [E[zu[a]] if a in zu else None for a in range(len(s))]


E = lies('osm_halte')
punkt = lambda e: e['tags'].get('highway') == 'bus_stop'
flaeche = zuordnen([e for e in E if not punkt(e) and e['tags'].get('bus') == 'yes'], 20)
halt = zuordnen([e for e in E if punkt(e)], NAH)
ja_nein = lambda e, k: e['tags'].get(k) if e and e['tags'].get(k) in ('yes', 'no') else None
for k, spalte in (('bench', 'bank'), ('shelter', 'dach')):
    s[spalte + '_flaeche'], s[spalte + '_punkt'] = [ja_nein(e, k) for e in flaeche], [ja_nein(e, k) for e in halt]
    s[spalte] = s[spalte + '_flaeche'].fillna(s[spalte + '_punkt'])
s['osm_stand'] = [(a if a and (ja_nein(a, 'bench') or not b) else b)['timestamp'][:10] if (a or b) else None for a, b in zip(flaeche, halt)]
s['osm'] = [f"{e['type']}/{e['id']}" if e else '' for e in (a or b for a, b in zip(flaeche, halt))]
sag(f"Steige mit Angabe zur Bank: {s.bank.notna().mean():.1%} (Wartefläche {s.bank_flaeche.notna().mean():.1%}, Haltepunkt {s.bank_punkt.notna().mean():.1%})")
for k in ('bank', 'dach'):
    m = s[k + '_flaeche'].notna() & s[k + '_punkt'].notna()
    sag(f'{k}: beide Einträge vorhanden {m.sum()}, gleich {(s[k + "_flaeche"] == s[k + "_punkt"])[m].mean():.1%}')
# Widersprechen sich die beiden Einträge, gilt die Angabe als unsicher und wird nicht ausgewertet
s['unsicher'] = s.bank_flaeche.notna() & s.bank_punkt.notna() & (s.bank_flaeche != s.bank_punkt)
s.loc[s.unsicher, 'bank'] = None

# --- Andere Sitzgelegenheiten in der Nähe, amtliche Daten von 2014, Bezirk ----------------------
B = lies('osm_baenke')
BP = np.c_[T.transform([e.get('lon', e.get('center', {}).get('lon')) for e in B], [e.get('lat', e.get('center', {}).get('lat')) for e in B])]
s['bank_karte'] = cKDTree(BP).query(P)[0].round(1)
s['bank_2014'] = cKDTree(SCHWERPUNKT(ebene('sitzbank2014')[1])).query(P)[0].round(1)
s['dach_2014'] = cKDTree(SCHWERPUNKT(ebene('unterstand2014')[1])).query(P)[0].round(1)
W, wg = ebene('warteflaeche2014')
wd, wi = cKDTree(SCHWERPUNKT(wg)).query(P)
s['flaeche_2014'] = np.where(wd <= 20, shapely.area(wg)[wi].round(1), np.nan)
Z, zg = ebene('bezirke')
(i, j), d = shapely.STRtree(zg).query_nearest(shapely.points(P), return_distance=True, all_matches=False)
s.loc[i, 'bezirk'] = Z.namgem.values[j]
sag('Steige knapp außerhalb der Stadtgrenze:', (d > 0).sum(), 'größter Abstand', d.max().round(), 'm')
s['x'], s['y'] = P.T

# --- Gegenprobe ----------------------------------------------------------------------------------
v = lambda m: f'{m.mean():.1%} von {len(m)}'
sag('Unterstand 2014 höchstens 15 m entfernt: Dach heute ja', v(s.dach_2014[s.dach == 'yes'] <= 15), '| Dach heute nein', v(s.dach_2014[s.dach == 'no'] <= 15))
sag('Bank und Dach', dict(collections.Counter(zip(s.bank.fillna('?'), s.dach.fillna('?')))))
s.drop(columns='kurz').to_pickle(AUS / 'steige.pkl')
A[A.stop_id.isin(set(s.stop_id))].drop(columns=['departure_time', 'pickup_type'], errors='ignore').to_pickle(AUS / 'abfahrten.pkl')
(AUS / 'fahrplan.json').write_text(json.dumps(dict(von=c.start_date.min(), bis=c.end_date.max(), tag=TAG)))
sag('gespeichert')
