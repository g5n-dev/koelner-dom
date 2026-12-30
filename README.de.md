[简体中文](README.md)　·　[English](README.en.md)　·　[Deutsch](README.de.md)

[![Kölner Dom, 313–2026. Zur interaktiven Ausgabe](docs/img/cover-de.jpg)](https://g5n-dev.github.io/koelner-dom/?lang=de)

# Der Kölner Dom in Blender

**[Rundgang starten](https://g5n-dev.github.io/koelner-dom/?lang=de)** · [Baugeschichte · 04:15](https://g5n-dev.github.io/koelner-dom/?lang=de#film/H/1) · [Modellaufbau · 01:52](https://g5n-dev.github.io/koelner-dom/?lang=de#film/A/1) · [Ein Hub am Südturm · 00:42](https://g5n-dev.github.io/koelner-dom/crane/?lang=de#movie/1/read) · [Downloads](https://github.com/g5n-dev/koelner-dom/releases/tag/v1.0.0)

Stellen Sie sich in den Hochchor und blicken Sie nach Westen. [1322](https://g5n-dev.github.io/koelner-dom/panorama/#C1322/270/6/78) steht dort eine Wand. [1449](https://g5n-dev.github.io/koelner-dom/panorama/#C1449/270/6/78) trägt sie Malereien. [1863](https://g5n-dev.github.io/koelner-dom/panorama/#C1863/270/6/78) reicht der Blick vom selben Standort bis ins Langhaus. Zwischen welchen Pfeilern stand die Wand?

Diese unabhängige Studie folgt der Baugeschichte eines Ortes am Rhein. Am Anfang stehen Spuren des römischen Köln, ein Taufbecken und der Alte Dom. Auf den Bau des gotischen Chors folgen die lange Unterbrechung, der Weiterbau im 19. Jahrhundert, Kriegsschäden und die Arbeit der heutigen Dombauhütte.

[![21 Bauzustände aus demselben Blickwinkel](docs/img/stages.webp)](https://g5n-dev.github.io/koelner-dom/?lang=de#time/1525)

## Mit dem Modell arbeiten

- **[Detailfassung für Blender](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Master.blend)**. Szene 01, Bild 1441 zeigt den Kran auf dem halbfertigen Südturm. In Bild 2785 sind beide Türme vollendet. Szene 14, Bild 505 zeigt Petrus. In Szene 15 setzt sich die Figur aus zehn Gruppen zusammen. Das Projekt enthält 17 Szenen.
- **[Standardfassung für Blender](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom.blend)**. Die 14 Szenen enthalten alle historischen Zustände und die Kamerafahrten beider Hauptfilme. Die Ansicht des heutigen Doms besteht aus 1.660 Mesh-Objekten. Zählt man die Instanzen mit, kommt die Standardfassung auf rund 10,31 Millionen Polygone, die Detailfassung auf 14,14 Millionen. Beginnen Sie mit der soliden Ansicht.
- **[Kompaktes GLB](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Study.glb)**. Rund 73 MB einschließlich Texturen. Die erste Sequenz zeigt 190 Sekunden Baugeschichte, die zweite 77 Sekunden Modellaufbau. Bitte nur eine Sequenz zur Zeit abspielen.
- **[Kranprojekt mit Film und 3D-Ansicht](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Crane.zip)**. Verfolgen Sie das Zusammenspiel von Arbeitern, Rädern, Seiltrommel, Rollen und Stein. Der Antrieb mit zwei Treträdern ist eine Hypothese. [Zum Stein am Kran](https://g5n-dev.github.io/koelner-dom/crane/?lang=de#part/40).

| [Hochchor](https://g5n-dev.github.io/koelner-dom/?lang=de#study/H16) | [Petrus](https://g5n-dev.github.io/koelner-dom/figures/#F05-body) | [Engel mit Harfe](https://g5n-dev.github.io/koelner-dom/figures/#F04-angel) |
| :---: | :---: | :---: |
| ![Hochchor](web/portal/art/r04.webp) | ![Petrus](web/portal/art/s01.webp) | ![Engel mit Harfe](web/portal/art/s02.webp) |

### Eine Seitenleiste für Blender

[Optionale Dom-Erweiterung herunterladen](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Navigator.zip) · [Bebilderte Anleitung](navigator/README.md#deutsch)

Die ungeöffnete ZIP-Datei in Blender ziehen und die Installation bestätigen. Im 3D-Fenster eines Projekts **N** drücken, dann **Dom** und **DE** wählen. Mit `1525` und danach `G1787` lässt sich das provisorische Dach auswählen. `1883` zeigt das neue Chordach, `S14` den zugehörigen Modellbauschritt und `A15` die Filmkamera. Sieben kurze Rundgänge verfolgen einzelne Bauteile und Ausstattungsstücke. Alle Projekte funktionieren auch ohne die Erweiterung.

## Modelle aus dem Quellcode erzeugen

Sie benötigen Python 3.10 oder neuer und Blender 5.2 LTS. Geprüft wurde die Ausgabe mit Version 5.2.1. Geometrie, Materialien und Texturen der drei Modelle entstehen lokal ohne zusätzliche Erweiterungen. Der Pfad zu Blender lässt sich mit `BLENDER` oder `--blender` angeben. Die Modelle werden unter `build/models` gespeichert. Bestehende Dateien bleiben erhalten.

```sh
git clone https://github.com/g5n-dev/koelner-dom.git
cd koelner-dom
python3 build.py
```

Alternativ können Sie die fertigen Dateien einzeln oder als Gesamtausgabe installieren. Das Hilfsprogramm kontrolliert Größen und SHA-256-Prüfsummen und stellt die ursprünglichen Dateinamen wieder her. Öffnen Sie für die Gesamtausgabe `downloads/打开这里.html` und wählen Sie oben Deutsch.

```sh
python3 tools/download.py --list
python3 tools/download.py master index
python3 tools/download.py all
python3 tools/download.py all --check
```

## Von einer Einstellung zum Bauteil

[Einstellung A15](https://g5n-dev.github.io/koelner-dom/?lang=de#study/A15) zeigt das eiserne Dachwerk. Die Kameraposition stammt aus Bild 1425 der Szene 09, der Bauzustand aus Bild 909 der Szene 02. Bild 937 markiert das Ende dieses Arbeitsschritts. [Seite 172 im Handbuch](https://g5n-dev.github.io/koelner-dom/reader/#handbook/172) erklärt den Aufbau. [truss](blender/Koelner_Dom.py#L2129) erzeugt einen Binder, [east_frames](blender/Koelner_Dom.py#L2382) behandelt den Chor. Die folgenden Befehle zeigen die Kameradaten und exportieren die in diesem Schritt hinzugefügten Bauteile. Die Modelle müssen dazu bereits vorliegen.

```sh
python3 film/frame.py A15
python3 blender/stagecopy.py --source build/models/Koelner_Dom.blend --step 14 --only-step --out build/trusses.blend
```

[Deutsche Anleitung](docs/library/LIESMICH.txt) · [Dreisprachiges Bildregister](https://g5n-dev.github.io/koelner-dom/media/text.html) · [48 Zeitstufen](docs/history.md) · [26 Arbeitsschritte](docs/modelling.md) · [24 Vektorzeichnungen](https://g5n-dev.github.io/koelner-dom/drawing/) · [Lesesaal](https://g5n-dev.github.io/koelner-dom/reader/) · [Prüfberichte](evidence/README.md)

Portal, Filmuntertitel und Kranstudie stehen auf Chinesisch, Englisch und Deutsch zur Verfügung. Die Bücher, längeren Artikel und die Bedienung der meisten Fachansichten sind chinesisch. Die Filme haben chinesische Titel und Instrumentalmusik ohne gesprochenen Kommentar. Im [Register](index) finden Sie Untertitel in den Formaten SRT und VTT.

## Quellen und Grenzen

Wichtige Grundlagen sind die [Baugeschichte](https://www.koelner-dom.de/erleben/geschichte), die [Domgrabung](https://www.koelner-dom.de/erleben/domgrabung), die [Hauptmaße](https://www.koelner-dom.de/erleben/der-dom-in-zahlen) und die [Berichte der Dombauhütte](https://www.koelner-dombauhuette.de/planung-bauerhalt/aktuelle-arbeiten). Das [Verzeichnis mit 95 Quellen](index/文献与引用页.csv) verweist auf die zugehörigen Buchseiten. Die Abfolge der digitalen Modellierung unterscheidet sich von der historischen Baufolge.

Für 313 ist ein Bischof belegt. Wo seine Kirche stand, bleibt offen. Das Jahr 1525 steht für eine Phase der Bauunterbrechung. Auch nach dem Fest von 1880 ging die Arbeit weiter. Der hölzerne Dachstuhl über dem Chor wurde [erst 1883 ersetzt](https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt). Frühe Bauten, Baustellen, Maschinen, Figuren, Glasfenster und einzelne Schäden sind interpretierend dargestellt. Die Modelle und Messwerkzeuge ersetzen kein Aufmaß.

Die Programme stehen unter [GPL-3.0-or-later](LICENSE). Hinweise zu eigenständigen Werken, der Filmmusik und den Schriften enthält [NOTICE](NOTICE.txt). Die Studie entstand unabhängig von Dom und Dombauhütte.
