# Methode: Stehplatz

Stand der Daten: 28. Dezember 2026. Fahrplantag: Dienstag, 12. Januar 2027.

## Festlegungen

| Begriff | Festlegung | Warum |
|---|---|---|
| Haltestelle | Ein Bussteig im Fahrplan. Beide Fahrtrichtungen zählen einzeln | Auf der einen Straßenseite kann eine Bank stehen, auf der anderen nicht |
| Ausgewertet | Mindestens vier Busse einer Linie zwischen 9 und 18 Uhr, und die Angabe zur Bank ist eindeutig | Bei weniger Bussen lässt sich kein Takt angeben |
| Ohne Bank | In OpenStreetMap steht ausdrücklich `bench=no`. Fehlt die Angabe, gilt der Halt als unklar | Eine fehlende Eintragung ist kein Beleg für eine fehlende Bank |
| Unklar | Zu vielen Steigen gibt es zwei Einträge, die Wartefläche am Gehweg und den Haltepunkt. Widersprechen sie sich, wird der Halt nicht ausgewertet | So zählt kein Steig nach Gutdünken |
| Wartezeit | Mittlerer Abstand (Median) zwischen zwei Bussen derselben Linie. Bei mehreren Linien zählt die häufigste. Folgen zwei Busse einer Linie in höchstens 3 Minuten aufeinander, zählen sie als einer, außer die Linie fährt im Schnitt öfter als alle 8 Minuten | So lange wartet, wer den Bus knapp verpasst. Am S Wilhelmshagen fahren zwei Busse der Linie 161 mit verschiedenen Zielen fast gleichzeitig. Ohne die Regel stünden dort 2 statt 20 Minuten. Sie ändert 21 Steige |
| Lange Pause | Kommt zwischen 9 und 18 Uhr mindestens 90 Minuten lang kein Bus der Linie und ist das mindestens dreimal so lang wie der Takt, steht es dabei | Manche Linien fahren mittags nicht |
| Im Umkreis | Menschen ab 65 im Radius von 300 m, nach Flächenanteil der Baublöcke | |
| Nächster Halt mit Bank | Dieselbe Linie und Richtung, höchstens vier Halte entfernt, höchstens 1.200 m Fußweg. Die Linie hält an beiden Halten regelmäßig, und mindestens vier Fahrten zwischen 8 und 19 Uhr bedienen beide | Niemand soll zu einem Halt laufen, den der Bus nur ausnahmsweise anfährt |
| Nächste Haltestelle | Von der Mitte jedes Wohnblocks der nächste Bussteig in Luftlinie. Dazu gehören alle Steige mit demselben Namen im selben Bezirk. Für 90.911 von 747.652 Menschen ab 65 (12 %) hat keiner davon eine Bank, für weitere 39.419 ist es unklar. Auf der Seite steht deshalb „mindestens 90.000“ | Steht nur auf der anderen Straßenseite eine Bank, hilft sie für die Gegenrichtung. Zählt man allein den nächsten Steig, sind es 182.776 Menschen. Diese Zahl klingt größer, sagt aber weniger |
| Gegenrichtung | Ein Steig mit demselben Namen, an dem dieselbe Linie zu einem anderen Ziel fährt. Bei mehreren zählt der nächste | Hin- und Rückweg brauchen oft beide einen Sitzplatz. Fährt die Linie im Kreis oder endet sie dort, fehlt die Angabe |
| „Warte mit“ | Die mittlere Wartezeit läuft 120-mal so schnell ab, mindestens 4 und höchstens 12 Sekunden lang | Eine Zeichnung, keine Messung. Wie müde jemand wird, steht nicht in den Daten |
| Ruhiges Gehen | 50 m je Minute (3 km/h) | Eigene Festlegung |
| Vorschläge | Ohne Bank, ohne Dach, Takt ab 20 Minuten, auch keine andere Bank im Umkreis von 50 m eingetragen (OpenStreetMap und Straßenbefahrung 2014). Das trifft auf 535 Steige zu, ohne die Bedingung mit der anderen Bank wären es 632. Sortiert nach Menschen ab 65, Abstand untereinander mindestens 600 m | Ohne Mindestabstand stünden Nachbarhalte derselben Straße oben. Im Umkreis der 60 Vorschläge wohnen zusammen 39.828 Menschen ab 65, Überschneidungen zählen einmal |

## Rechenweg

1. **Steige.** Im Fahrplan gibt es 5.352 Berliner Bussteige mit regelmäßigem Verkehr am Fahrplantag. Busse, die vorübergehend eine Bahn ersetzen, bleiben weg. Das sind Fahrten der Art „Ersatzverkehr“ und Busse, die den Namen einer U-Bahn, S-Bahn, Straßenbahn oder Regionalbahn tragen. Es fehlen auch die Endhalte, an denen niemand mehr einsteigt.
2. **Bank.** Jeder Steig bekommt den passenden Eintrag aus OpenStreetMap, nach Name und Entfernung. Zuerst zählt die Wartefläche (bis 20 m), dann der Haltepunkt. 336 Steige sind widersprüchlich, bei 161 fehlt die Angabe.
3. **Ergebnis.** Von 4.855 ausgewerteten Steigen haben 1.472 keine Bank (30,3 %). Je nachdem, was an den unklaren steht, sind es zwischen 27,5 % und 36,8 %.
4. **Wartezeit.** Ohne Bank sind 766 von 2.941 Steigen mit Takt bis 12 Minuten (26,0 %), 620 von 1.784 mit Takt von 13 bis 25 Minuten (34,8 %) und 86 von 130 mit seltenerem Takt (66,2 %).
5. **Ausweg.** Für 89 % der Steige ohne Bank gibt es in Reichweite einen Halt mit Bank. Der Fußweg dorthin ist im Median 399 m lang.

## Prüfungen

| Frage | Ergebnis |
|---|---|
| Stimmen Abfahrten und Takt? | Je Durchlauf 300 zufällige Steige, der Fahrplan ein zweites Mal ohne die Rechenbibliothek gelesen: 300 von 300 gleich, in jedem Durchlauf |
| Stimmt die Zuordnung der Bank? | Vergleich mit der nächstgelegenen Wartefläche: höchstens 2 von rund 270 vergleichbaren Steigen weichen je Durchlauf ab |
| Stimmt die Zahl der Menschen ab 65? | 80 Umkreise mit je 6.000 Zufallspunkten nachgemessen, größte Abweichung 37 Menschen, im Mittel 1 |
| Stimmen die 90.000 und die 40.000? | Mit zufälligen Punkten in den Wohnblöcken statt der Mitte nachgerechnet: 91.500 bis 91.800 und 39.800 bis 40.000 |
| Stimmt der Fußweg? | Rund 60 Wege je Durchlauf mit einem zweiten Suchverfahren: höchstens einer weicht mehr als 3 m ab, größter Unterschied 31 m |
| Fährt der Bus am genannten Halt mit Bank wirklich? | Alle 1.758 Paare geprüft: Die Linie hält an beiden regelmäßig. Ein früherer Stand nannte in acht Fällen einen Halt ohne regelmäßigen Verkehr. Das fiel in dieser Prüfung auf und ist behoben |
| Sind die Angaben aus OpenStreetMap glaubwürdig? | Die BVG nennt [3.709 Bushaltestellen mit Wartehäuschen](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-21214.pdf), diese Auswertung findet 3.794. Hier zählen alle Steige, auch ohne regelmäßigen Verkehr am Fahrplantag. In den sechs Bezirken ohne Straßenbahn liegen die Unterschiede zwischen minus 6 und plus 4 Prozent |
| Passt eine zweite amtliche Quelle? | In der Straßenbefahrung 2014 steht bei 77 % der Halte mit Dach ein Unterstand in höchstens 15 m Entfernung, bei Halten ohne Dach sind es 5 % |
| Stimmen die Angaben zur Bank mit der Wirklichkeit überein? | Von 198 zufällig gewählten Steigen neben offenen Fotostrecken (Panoramax, 2024 bis 2026) gab es zu 99 ein brauchbares Foto. 56 waren in zwei Durchgängen gleich und klar zu beurteilen, 54 davon passen. Alle 14 Steige ohne Bank sind bestätigt. Einzelheiten unten |
| Hängen Bank und Unterstand von 2014 zusammen? | Bei 80 von 100 Steigen mit Bank steht ein Unterstand von 2014 in höchstens 15 m Entfernung, bei denen ohne Bank bei 5 von 100 |
| Liegt der Zusammenhang mit dem Takt nur an der Lage in der Stadt? | Nein. In allen zwölf Bezirken fehlt die Bank öfter, wenn der Bus seltener als alle zwölf Minuten kommt. Der kleinste Abstand sind 6 Prozentpunkte (Mitte) |
| Sind die Angaben veraltet? | Selten. Von 4.855 ausgewerteten Steigen wurden 4.617 (95 %) seit Anfang 2024 noch einmal bearbeitet. Von diesen haben 30 von 100 keine Bank, genau wie insgesamt. Das Datum sagt nicht, ob dabei die Bank geprüft wurde |
| Sind sich die zwei Einträge je Steig einig? | Bei der Bank in 93 % der Fälle, beim Dach in 94 % |
| Stimmen die Zahlen im Text? | `5_pruefung.py` rechnet sie aus den fertigen Dateien nach |
| Kommt beim Nachrechnen dasselbe heraus? | Ja. Am 30. Dezember 2026 in leeren Ordnern mit Python 3.9 und 3.12 und dem Datenpaket vom Release gerechnet: Alle Dateien in `site/daten` und `site/tabellen` sind Byte für Byte gleich |

### Die Fotoprüfung

- **Auswahl:** 99 Steige ohne und 99 mit Bank, zufällig gezogen aus allen Steigen, an denen in höchstens 18 m Entfernung eine Fotostrecke vorbeiführt. Die Fotos stammen von wenigen Strecken, vor allem aus Charlottenburg, Spandau, Reinickendorf und Pankow. Die Stichprobe steht also nicht für ganz Berlin.
- **Zwei Durchgänge:** Die Bilder hat eine KI (Claude) beurteilt. Im ersten Durchgang wurden unklare Fälle und Abweichungen noch einmal angesehen, dabei war die Angabe aus der Karte zum Teil bekannt. Der zweite Durchgang lief in zufälliger Reihenfolge, ohne Namen, ohne Karte und ohne das erste Ergebnis. Es war dieselbe KI, also keine unabhängige zweite Person. Die 56 gezählten Bilder wurden am 29.12.2026 ein drittes Mal angesehen, größer und wieder ohne Namen und Karte: 56-mal dasselbe Urteil.
- **Ergebnis:** 56 Steige bekamen beide Male dasselbe klare Urteil, 23 waren beide Male nicht zu beurteilen, bei 20 gingen die Urteile auseinander. Gezählt werden nur die 56. Bei den 20 lag es meist daran, dass ein Durchgang das Bild für zu unklar hielt. Dreimal übersah der zweite Durchgang ein Wartehäuschen (Quellweg, Malchow/Dorfstr., Kuno-Fischer-Str.). Offen bleibt Pastor-Niemöller-Platz (`de:11000:900131005::3`): Die Karte nennt eine Bank, auf dem einzigen Foto ist keine zu sehen, es reicht aber nicht bis zur Haltestelle.
- **Wartehäuschen:** Auf vielen Bildern ist nur das Häuschen zu erkennen. Es zählt als „mit Bank“, außer man sieht, dass sie fehlt. Die Bestätigung für „mit Bank“ ist deshalb schwächer als die für „ohne Bank“.
- **Abweichungen:** Messegelände/ICC (Foto von September 2024) und Umspannwerk Malchow (Juli 2024). Die Karte nennt dort eine Bank, auf keinem der Fotos ist eine zu sehen.
- **Nachsehen:** `fotopruefung.csv` enthält zu allen 99 Steigen Datum, beide Urteile und den Link zum Bild. Bei `passt` steht „offen“, wenn der Steig nicht gezählt wird. Die Rundumbilder öffnen sich mit Blick zur Haltestelle.

## Grenzen

- **Die Bank selbst ist nicht amtlich belegt.** Bei den Dächern passt die Summe zu den Zahlen der BVG. Für die Bänke gibt es nur die Fotoprüfung mit 56 Steigen. Rund 60 % der letzten Änderungen an den genutzten Einträgen stammen von einer einzelnen Person. Das spricht für einheitliche Angaben, macht aber auch abhängig von ihr.
- **Anlehnhilfen fehlen.** Der Nahverkehrsplan lässt sie anstelle von Sitzen zu. An einem Halt ohne Bank kann also trotzdem eine Anlehnhilfe stehen.
- **Die seltensten Busse sind wenige Halte.** Die 66 von 100 beruhen auf 130 Steigen.
- **Kein Nachweis der Ursache.** Seltene Busse fahren oft am Stadtrand. Ob dort der Platz fehlte, der Bedarf gering war oder etwas anderes den Ausschlag gab, steht nicht in den Daten.
- **Kein Altersgefälle.** Nach dem Anteil der Menschen ab 65 in vier gleich große Gruppen geteilt, sind 35, 27, 26 und 29 von 100 Halten ohne Bank. Gegenden mit vielen Älteren sind also nicht schlechter ausgestattet.
- **Andere Bänke.** Bei 8 % der Halte ohne Bank ist in OpenStreetMap eine andere Bank in höchstens 30 m Entfernung eingetragen. Die Seite nennt sie.
- **Keine Fahrgastzahlen.** Wo besonders viele Menschen warten, lässt sich mit offenen Daten nicht sagen.
- Der [Nahverkehrsplan 2019 bis 2023](https://senstadt-bln.de/irimages/nvp2019-2023_broschuere.pdf) ist die letzte veröffentlichte Fassung, die ich gefunden habe. Laut [Senatsantwort 19/26061](https://pardok.parlament-berlin.de/starweb/adis/citat/VT/19/SchrAnfr/S19-26061.pdf) galt er im Mai 2026 weiter. Der Nachfolger ist laut Senatsverwaltung in Arbeit. Dessen [Entwurf vom März 2026](https://web.archive.org/web/20260325100838/https://www.berlin.de/sen/uvk/_assets/verkehr/verkehrsplanung/oeffentlicher-personennahverkehr/nahverkehrsplan/beteiligung/entwurf_nvp_2026-2028.pdf) nennt Sitzmöglichkeiten an Haltestellen notwendig (Seite 82 und 83). Ob der Satz in der Endfassung bleibt, ist offen.
- **Vorarbeiten.** Eine Zählung an 2.964 Haltestellen in [San Francisco](https://its.berkeley.edu/node/3321) (2022) fand dasselbe Muster: An Linien mit seltenen Bussen gibt es am wenigsten Sitze. Für Berlin habe ich keine solche Auswertung gefunden.

## Daten

| Datensatz | Stelle, Lizenz | Verwendung |
|---|---|---|
| [VBB-Fahrplandaten via GTFS](https://daten.berlin.de/datensaetze/vbb-fahrplandaten-via-gtfs) | Verkehrsverbund Berlin-Brandenburg, CC BY 4.0 | Steige, Linien, Takt |
| [Einwohnerdichte 2025](https://daten.berlin.de/datensaetze/einwohnerdichte-2025-umweltatlas-wfs-b2654f6b) | Amt für Statistik Berlin-Brandenburg, CC BY 3.0 DE, bearbeitet | Menschen ab 65 |
| [Fußgängernetz](https://daten.berlin.de/datensaetze/fussgangernetz-wfs-f1995e5e) | Geoportal Berlin, dl-de/zero-2-0 | Fußwege |
| [Straßenbefahrung 2014](https://daten.berlin.de/datensaetze/strassenbefahrung-2014-wfs-a6b235f6) | Geoportal Berlin, dl-de/zero-2-0 | Größe der Wartefläche, Gegenprobe der Dächer |
| [Bezirke](https://daten.berlin.de/datensaetze/alkis-berlin-bezirke-wfs-ced31d7d) | Geoportal Berlin, dl-de/zero-2-0 | Bezirk, Karte |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | © Mitwirkende, ODbL 1.0 | Bank und Dach |
| [Panoramax](https://api.panoramax.xyz) | StefanHRT und Macsico, CC BY-SA 4.0, Ausschnitte | Zwei Fotos auf der Seite, dazu Links für die Fotoprüfung |

Aus OpenStreetMap werden keine Namen der Bearbeitenden gespeichert.

## Einsatz von KI

Claude (Anthropic) half bei Ideensuche, Recherche, Datenaufbereitung, Programmcode, Gestaltung, Texten, Prüfskripten und beim Beurteilen der Straßenfotos. Die Seite selbst nutzt keine KI.
