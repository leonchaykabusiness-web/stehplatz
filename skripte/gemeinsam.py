"""Gemeinsame Helfer: Kartenebenen lesen, Zeit messen."""
import gzip
import json
import pathlib
import pickle
import time

import pandas as pd
import shapely

BASIS = pathlib.Path(__file__).resolve().parent.parent
AUS = BASIS / 'zwischen'
AUS.mkdir(exist_ok=True)
TAG = '20270112'          # ein gewöhnlicher Dienstag außerhalb der Ferien
VON, BIS = 540, 1080     # Tageszeit für die Auswertung: 9 bis 18 Uhr, in Minuten
t0 = time.time()


def sag(*a):
    print(f'{time.time() - t0:5.1f} s |', *a, flush=True)


def lies(name):
    with gzip.open(BASIS / 'rohdaten' / f'{name}.json.gz', 'rt') as d:
        return json.load(d)


def ebene(name):
    """Eine Kartenebene als Tabelle und Geometrien (beim zweiten Mal aus dem Zwischenspeicher)."""
    roh, merk = BASIS / 'rohdaten' / f'{name}.json.gz', AUS / f'roh_{name}.pkl'
    if not merk.exists() or merk.stat().st_mtime < roh.stat().st_mtime:
        with gzip.open(roh, 'rt') as d:
            F = [f for f in json.load(d)['features'] if f['geometry']]
        g = shapely.make_valid(shapely.from_geojson([json.dumps(f['geometry']) for f in F]))
        with open(merk, 'wb') as d:
            pickle.dump((pd.DataFrame([f['properties'] for f in F]), shapely.to_wkb(g)), d)
    with open(merk, 'rb') as d:
        T, g = pickle.load(d)
    return T, shapely.from_wkb(g)
