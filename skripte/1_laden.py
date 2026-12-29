"""Schritt 1: Alle Ausgangsdaten laden. Nur Python-Standardbibliothek.

Aufruf:  python3 skripte/1_laden.py          (lädt nur, was in rohdaten/ fehlt)
         python3 skripte/1_laden.py --neu    (lädt alles neu)
"""
import concurrent.futures as cf
import datetime
import gzip
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ZIEL = pathlib.Path(__file__).resolve().parent.parent / 'rohdaten'
WFS = 'https://gdi.berlin.de/services/wfs/'
KOPF = {'User-Agent': 'open-data-research', 'Accept-Encoding': 'gzip'}

# Dateiname: Ebene im Geoportal Berlin
EBENEN = {
    'unterstand2014': 'strassenbefahrung:br_fahrgastunterstand',
    'warteflaeche2014': 'strassenbefahrung:cb_haltestellenwartebereich',
    'sitzbank2014': 'strassenbefahrung:bj_sitzbank',
    'einwohner': 'ua_einwohnerdichte_2025:ua_einwohnerdichte_2025',
    'fusswege': 'fussgaengernetz:b_strassenelemente',
    'bezirke': 'alkis_bezirke:bezirksgrenzen',
}
SEITE = 15000
SORT = {'fusswege': 'fid', 'einwohner': 'schluessel'}

# Bushaltestellen und Sitzbänke. „out meta“ liefert auch das Datum der letzten Änderung.
GEBIET = '[out:json][timeout:90];area["ISO3166-2"="DE-BE"][admin_level=4]->.b;'
OSM = {
    'osm_halte': GEBIET + '(node(area.b)[highway=bus_stop];node(area.b)[public_transport=platform];way(area.b)[public_transport=platform];);out meta geom;',
    'osm_baenke': GEBIET + 'nwr(area.b)[amenity=bench];out tags center;',
}
FAHRPLAN = 'https://www.vbb.de/gtfs'


def hole(url, daten=None, versuche=4):
    for n in range(versuche):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, daten, KOPF), timeout=120) as a:
                t = a.read()
                return gzip.decompress(t) if a.headers.get('Content-Encoding') == 'gzip' else t
        except Exception as fehler:
            if n == versuche - 1:
                raise
            print('   noch einmal:', fehler, flush=True)
            time.sleep(3 * (n + 1))


def ebene(name, typ):
    dienst = WFS + typ.split(':')[0]
    grund = dict(service='WFS', version='2.0.0', request='GetFeature', typeNames=typ)
    kopf = hole(dienst + '?' + urllib.parse.urlencode({**grund, 'resultType': 'hits'})).decode()
    anzahl = int(re.search(r'numberMatched="(\d+)"', kopf)[1])

    def seite(start):
        q = {**grund, 'outputFormat': 'application/json', 'srsName': 'EPSG:25833', 'count': SEITE, 'startIndex': start}
        if anzahl > SEITE:
            q['sortBy'] = SORT[name]
        return json.loads(hole(dienst + '?' + urllib.parse.urlencode(q)))['features']

    with cf.ThreadPoolExecutor(4) as pool:
        teile = list(pool.map(seite, range(0, anzahl, SEITE)))
    F = [f for t in teile for f in t]
    einzeln = len({f['id'] for f in F})
    if not len(F) == einzeln == anzahl:
        raise SystemExit(f'{name}: {anzahl} erwartet, {len(F)} geladen, {einzeln} verschiedene')
    return F


def osm(name):
    for server in ('https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter'):
        try:
            E = json.loads(hole(server, urllib.parse.urlencode({'data': OSM[name]}).encode(), 2))['elements']
            # Namen der Bearbeitenden werden nicht gebraucht und nicht gespeichert
            return [{k: v for k, v in e.items() if k not in ('user', 'uid', 'changeset', 'nodes')} for e in E]
        except Exception as fehler:
            print('   ', server, fehler)
    raise SystemExit('OpenStreetMap war nicht erreichbar. Später noch einmal starten.')


def main():
    ZIEL.mkdir(exist_ok=True)
    stand_datei = ZIEL / 'stand.json'
    stand = json.loads(stand_datei.read_text()) if stand_datei.exists() else {}

    def merke(name, quelle, anzahl):
        stand[name] = dict(ebene=quelle, anzahl=anzahl, geladen=datetime.date.today().isoformat())
        stand_datei.write_text(json.dumps(stand, indent=1))
        print(f'{name}: {anzahl}', flush=True)

    fehlt = lambda ziel: not ziel.exists() or '--neu' in sys.argv
    for name in [*EBENEN, *OSM]:
        ziel = ZIEL / f'{name}.json.gz'
        if fehlt(ziel):
            F = ebene(name, EBENEN[name]) if name in EBENEN else osm(name)
            with gzip.open(ziel, 'wt', compresslevel=4) as d:
                json.dump(dict(type='FeatureCollection', features=F) if name in EBENEN else F, d)
            merke(name, EBENEN.get(name, 'Overpass'), len(F))
    ziel = ZIEL / 'fahrplan.zip'
    if fehlt(ziel):
        ziel.write_bytes(hole(FAHRPLAN))
        merke('fahrplan', FAHRPLAN, ziel.stat().st_size)
    print('Alles da:', ', '.join(f"{k} {v['anzahl']}" for k, v in stand.items()))


if __name__ == '__main__':
    main()
