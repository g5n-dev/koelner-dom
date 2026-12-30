[简体中文](README.md)　·　[English](README.en.md)　·　[Deutsch](README.de.md)

[![Cologne Cathedral · Kölner Dom](docs/img/cover-en.jpg)](https://g5n-dev.github.io/koelner-dom/)

# Cologne Cathedral · Kölner Dom

**[Explore in 3D](https://g5n-dev.github.io/koelner-dom/guide/#year/1525)　·　[All 48 dates](https://g5n-dev.github.io/koelner-dom/?lang=en#history)　·　[Animated chronology](docs/img/chronology-zh.webp)　·　[26 building steps](docs/modelling.md)　·　[Preview downloads](https://github.com/g5n-dev/koelner-dom/releases/tag/v0.8.0)**

These 16 views come from a sequence of 48 historical studies made in Blender with a fixed camera. The gold outline shows the cathedral in 1880. The choir rises in the east while a timber crane stays on the unfinished south tower for more than four centuries.

<a href="docs/history.md"><picture><source media="(max-width: 720px)" srcset="https://raw.githubusercontent.com/g5n-dev/koelner-dom/main/docs/img/timeline-en-mobile.webp"><img src="docs/img/timeline-en.webp" width="1440" alt="Vertical timeline of Cologne Cathedral, 313–2026. Sixteen views at one scale. Open the complete chronology of 48 entries."></picture></a>

**Find the missing wall.** Look up towards the west from the centre of the high choir. In 1322 a wall separates worshippers from the building site. By 1449 it carries paintings. In 1863 you can see right down the nave.

[**1322 · Partition**](https://g5n-dev.github.io/koelner-dom/panorama/#C1322/270/52/77)　 /　 [**1449 · Paintings**](https://g5n-dev.github.io/koelner-dom/panorama/#C1449/270/52/77)　 /　 [**1863 · Open nave**](https://g5n-dev.github.io/koelner-dom/panorama/#C1863/270/52/77)

## Model and drawings

Open the Master file in Blender 5.2 LTS. In scene **01**, frame **1441** shows the unfinished tower and **2785** the completed spires. In scene **14** jump to frame **505** to study St Peter. Scene **02** follows the modelling sequence.

| Download | Explore |
| --- | --- |
| [Master · 17 scenes](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Master.blend) | [St Peter and the keys](https://g5n-dev.github.io/koelner-dom/figures/#F05-icon) |
| [Standard · 14 scenes](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom.blend) | [Extract a state](blender/README.md) |
| [Study GLB · two animations](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Study.glb) | [Four portable models](exchange/README.md) |
| [Blender panel](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Navigator.zip) | [Setup and shortcuts](navigator/README.md) |
| [235-page handbook (ZH)](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Handbook.pdf) | [Read online](https://g5n-dev.github.io/koelner-dom/reader/#handbook/1) |
| [24 A2 plates](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Atlas.pdf) | [Long section](https://g5n-dev.github.io/koelner-dom/reader/#atlas/8) |
| [SVG and DXF drawings](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Drawings.zip) | [Compare south elevations](https://g5n-dev.github.io/koelner-dom/drawing/#V19) |
| [8K panoramas](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Panorama.zip) | [76 views, 22 stations](https://g5n-dev.github.io/koelner-dom/panorama/) |
| [48 transparent plates](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Chronicle.zip) | [Desktop](docs/img/timeline-en.webp) · [Mobile](docs/img/timeline-en-mobile.webp) |

## Films · Preview 0.8

- [History · shots 1–42](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_History_Preview.mp4)　03:19.5　Through the protection of the cathedral in 1939
- [Assembly](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Assembly.mp4)　01:52　[Watch](https://g5n-dev.github.io/koelner-dom/media/assembly.mp4)
- [South tower crane · project and film](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Crane.zip)　00:42　[Mechanism](https://g5n-dev.github.io/koelner-dom/crane/)

Chinese captions and original instrumental music, without narration. This preview contains 42 of 55 planned history shots. A spoke is clipped at the edge of the drum shot in the crane film. The supplied Blender camera is corrected. The detailed figures are in progress.

## Build from source

Run from the repository root with Python 3.10+ and Blender 5.2 LTS. The second command downloads selected files and checks SHA-256.

```sh
python3 build.py --model base
python3 tools/download.py master timeline handbook
```

[Blender](blender/README.md) · [Figures](people/README.md) · [Crane](crane/README.md) · [Drawings](drawings/README.md) · [Film](film/README.md) · [Books](press/README.md) · [Checks](tools/README.md)

## Evidence and limits

An independent reconstruction. The year 313 records a bishop. 1525 represents a gradual halt. The choir roof was converted to iron in 1883, after completion of the spires in 1880. Earlier buildings, workshops, figures, glass and some war damage are interpretive. Dimensions are unsuitable for survey or construction.

[Cathedral history](https://www.koelner-dom.de/erleben/geschichte) · [Archaeology](https://www.koelner-dom.de/erleben/domgrabung) · [Roof history](https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt) · [95 references](index/文献与引用页.csv)

Code is [GPL-3.0-or-later](LICENSE). See [NOTICE](NOTICE.txt) for models, publications, fonts, films and other assets.
