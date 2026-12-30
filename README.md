# Stehplatz

![Eine Person mit Tasche steht an einer Haltestelle, der Bus kommt in 20 Minuten](site/bild/vorschau.jpg)

Kannst du hier sitzen, bis der Bus kommt? Die Seite zeigt für jede Berliner Bushaltestelle, ob dort eine Bank steht, wie lange man tagsüber wartet und wo auf derselben Linie die nächste Bank ist. Dazu kommen Dach und Gegenrichtung und ein Zettel in großer Schrift zum Ausdrucken.

Beitrag zum Open-Data-Ideenwettbewerb Berlin 2026/27 von Leon Chayka.

## Ansehen

Live: https://leonchaykabusiness-web.github.io/stehplatz/

Auf dem eigenen Rechner:

```bash
python3 -m http.server 8000 --directory site
```

Danach http://localhost:8000 öffnen. Die Seite besteht aus HTML, CSS und JavaScript ohne fremde Bibliotheken und lädt nichts von anderen Servern. Jede Haltestelle lässt sich verlinken, zum Beispiel mit `#halt=900045152::1`.

## Nachrechnen

Python 3.9 bis 3.12, für neuere Versionen gibt es die festgelegten Pakete nicht fertig. Rund 2 GB Arbeitsspeicher, etwa zweieinhalb Minuten.

```bash
pip install -r requirements.txt
python3 skripte/1_laden.py
python3 skripte/2_halte.py
python3 skripte/3_rechnen.py
python3 skripte/4_ausgabe.py
python3 skripte/5_pruefung.py
```

| Schritt | Aufgabe |
|---|---|
| `1_laden.py` | Lädt sechs Kartenebenen des Geoportals, Haltestellen und Bänke aus OpenStreetMap und den Fahrplan des VBB |
| `2_halte.py` | Verbindet die Bussteige des Fahrplans mit den Angaben aus OpenStreetMap |
| `3_rechnen.py` | Bestimmt Takt, Menschen ab 65 im Umkreis und den Fußweg zum nächsten Halt mit Bank |
| `4_ausgabe.py` | Schreibt die Dateien für die Seite und die Tabellen |
| `5_pruefung.py` | Rechnet Stichproben auf anderem Weg nach und kontrolliert alle Zahlen im Text |

Ohne weitere Angabe lädt Schritt 1 den aktuellen Stand, dann ändern sich die Zahlen mit der Stadt. Wer genau die veröffentlichten Zahlen nachrechnen will, nimmt den Datenstand vom 28. Dezember 2026: `stehplatz-rohdaten.zip` am Release herunterladen und in den Hauptordner entpacken. Schritt 1 lädt dann nichts nach. `TAG` in `gemeinsam.py` legt den Fahrplantag fest.

## Tabellen

Alle liegen in `site/tabellen/`. Die ersten beiden haben denselben Inhalt: 5.358 Bussteige, davon 5.352 mit mindestens vier Bussen einer Linie zwischen 9 und 18 Uhr. Spalten sind Bank (ja, nein, unklar), Dach, Takt, Zahl der Menschen ab 65 im Umkreis und nächster Halt mit Bank.

| Datei | Form |
|---|---|
| `haltestellen.csv` | Tabelle |
| `haltestellen.geojson` | Karte, Koordinaten in Länge und Breite (WGS 84) |
| `fotopruefung.csv` | 99 Haltestellen, auf offenen Straßenfotos zweimal nachgesehen, mit Link zum Bild und dessen Lizenz. Quelle der Seite ist `fotopruefung.csv` im Hauptordner |

## Auf eine andere Stadt übertragen

Nötig sind ein Fahrplan im GTFS-Format, ein Fußwegenetz, Einwohner nach Alter je Block, die Stadtgrenze und Haltestellen, bei denen in OpenStreetMap die Angabe zur Bank steht (`bench`). In Berlin fehlt sie nur bei 3 von 100, das lohnt sich vorher nachzusehen. Alle Quellen stehen in `1_laden.py`, Fahrplantag und Tageszeit in `gemeinsam.py`. Auf Berlin zugeschnitten sind außerdem die Namen der Verkehrsbetriebe in `2_halte.py`, das Koordinatensystem (EPSG:25833) und die Straßenvermessung von 2014. Sie liefert nur die Größe der Wartefläche und eine Gegenprobe. Ausprobiert ist das bisher nur für Berlin.

## Lizenzen

- Programmcode: MIT, siehe `LICENSE`
- Texte und Gestaltung: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de), Namensnennung „Leon Chayka“
- Tabellen und `site/daten/`: enthalten Daten von © [OpenStreetMap-Mitwirkenden](https://www.openstreetmap.org/copyright) und stehen deshalb unter der [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)
- Zwei Fotos in `site/bild/`: StefanHRT und Macsico über Panoramax, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.de), Ausschnitte
- Schrift: Teilmenge von Atkinson Hyperlegible Next, SIL Open Font License 1.1, siehe `site/schrift/`
- Quelldaten: siehe [METHODE.md](METHODE.md)
