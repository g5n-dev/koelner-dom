[简体中文](README.md)　·　[English](README.en.md)　·　[Deutsch](README.de.md)

[![Kölner Dom · Baugeschichte](docs/img/cover-de.jpg)](https://g5n-dev.github.io/koelner-dom/)

# Kölner Dom · Baugeschichte

**[3D-Modell](https://g5n-dev.github.io/koelner-dom/guide/#year/1525)　·　[Alle 48 Stationen](https://g5n-dev.github.io/koelner-dom/?lang=de#history)　·　[Zeitfolge](docs/img/chronology-zh.webp)　·　[26 Arbeitsschritte](docs/modelling.md)　·　[Vorschau laden](https://github.com/g5n-dev/koelner-dom/releases/tag/v0.8.0)**

Die Zeitachse zeigt 16 der 48 historischen Ansichten aus Blender. Der Blickwinkel bleibt gleich. Die goldenen Linien zeigen den Dom von 1880. Entlang der Zeitachse wächst zuerst der Chor im Osten. Auf dem halben Südturm bleibt der hölzerne Kran mehr als vier Jahrhunderte stehen.

<a href="docs/history.md"><picture><source media="(max-width: 720px)" srcset="https://raw.githubusercontent.com/g5n-dev/koelner-dom/main/docs/img/timeline-de-mobile.webp"><img src="docs/img/timeline-de.webp" width="1440" alt="Bauchronik 313–2026. Sechzehn Ansichten in gleichem Maßstab entlang einer senkrechten Zeitachse. Alle 48 Stationen öffnen."></picture></a>

**Wo stand die Mauer?** Blicken Sie aus der Mitte des Hochchors nach Westen und hinauf. 1322 trennt eine Mauer den Chor von der Baustelle. 1449 trägt sie Gemälde. 1863 ist der Blick durch das Langhaus frei.

[**1322 · Mauer**](https://g5n-dev.github.io/koelner-dom/panorama/#C1322/270/52/77)　 /　 [**1449 · Malerei**](https://g5n-dev.github.io/koelner-dom/panorama/#C1449/270/52/77)　 /　 [**1863 · Durchblick**](https://g5n-dev.github.io/koelner-dom/panorama/#C1863/270/52/77)

## Modelle und Pläne

Die Detailfassung in Blender 5.2 LTS öffnen. In Szene **01** zeigt Bild **1441** den halben Turm und **2785** die fertigen Turmhelme. In Szene **14** führt Bild **505** zur Petrusfigur. Szene **02** folgt der Modellierung.

| Download | Ansehen |
| --- | --- |
| [Detailfassung · 17 Szenen](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Master.blend) | [Petrus mit Schlüssel](https://g5n-dev.github.io/koelner-dom/figures/#F05-icon) |
| [Standard · 14 Szenen](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom.blend) | [Bauzustand entnehmen](blender/README.md) |
| [GLB · zwei Animationen](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Study.glb) | [Vier Modelle](exchange/README.md) |
| [Blender-Seitenleiste](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Navigator.zip) | [Einrichtung](navigator/README.md) |
| [Handbuch · 235 Seiten (ZH)](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Handbook.pdf) | [Online lesen](https://g5n-dev.github.io/koelner-dom/reader/#handbook/1) |
| [24 Tafeln im Format A2](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Atlas.pdf) | [Längsschnitt](https://g5n-dev.github.io/koelner-dom/reader/#atlas/8) |
| [SVG- und DXF-Pläne](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Drawings.zip) | [Südansichten vergleichen](https://g5n-dev.github.io/koelner-dom/drawing/#V19) |
| [8K-Panoramen](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Panorama.zip) | [76 Ansichten, 22 Orte](https://g5n-dev.github.io/koelner-dom/panorama/) |
| [48 transparente Ansichten](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Chronicle.zip) | [Zeitachse](docs/img/timeline-de.webp) · [Mobil](docs/img/timeline-de-mobile.webp) |

## Filme · Vorschau 0.8

- [Baugeschichte · Einstellungen 1–42](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_History_Preview.mp4)　03:19.5　Bis zu den Schutzmaßnahmen 1939
- [Modellaufbau](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Assembly.mp4)　01:52　[Abspielen](https://g5n-dev.github.io/koelner-dom/media/assembly.mp4)
- [Südturmkran · Projekt und Film](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Crane.zip)　00:42　[Mechanik](https://g5n-dev.github.io/koelner-dom/crane/)

Chinesische Untertitel und eigene Instrumentalmusik ohne Sprecher. Die Vorschau enthält 42 von 55 geplanten Einstellungen. Im Kranfilm ist eine Speiche am Rand der Trommelaufnahme angeschnitten. Die Kamera der Blender-Datei ist bereits korrigiert. Die detaillierten Figuren sind in Arbeit.

## Aus dem Quellcode bauen

Im Projektordner mit Python 3.10+ und Blender 5.2 LTS ausführen. Der zweite Befehl lädt Dateien und prüft die SHA-256-Werte.

```sh
python3 build.py --model base
python3 tools/download.py master timeline handbook
```

[Blender](blender/README.md) · [Figuren](people/README.md) · [Kran](crane/README.md) · [Pläne](drawings/README.md) · [Film](film/README.md) · [Bücher](press/README.md) · [Prüfung](tools/README.md)

## Quellen und Grenzen

Unabhängige Rekonstruktion. 313 ist ein Bischof belegt. 1525 steht für den allmählichen Baustillstand. Das Chordach wurde 1883 auf Eisen umgestellt. Vorgängerbauten, Baustelle, Figuren, Glas und Teile der Kriegsschäden sind Annäherungen. Die Maße eignen sich weder zum Aufmaß noch für Bauarbeiten.

[Domgeschichte](https://www.koelner-dom.de/erleben/geschichte) · [Domgrabung](https://www.koelner-dom.de/erleben/domgrabung) · [Dachwerk](https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt) · [95 Quellen](index/文献与引用页.csv)

Code unter [GPL-3.0-or-later](LICENSE). Hinweise zu Modellen, Publikationen, Schriften und Filmen in [NOTICE](NOTICE.txt).
