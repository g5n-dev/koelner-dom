[简体中文](README.md)　·　[English](README.en.md)　·　[Deutsch](README.de.md)

[![Cologne Cathedral, 313–2026. Open the interactive study](docs/img/cover-en.jpg)](https://g5n-dev.github.io/koelner-dom/?lang=en)

# Cologne Cathedral in Blender

**[Explore online](https://g5n-dev.github.io/koelner-dom/?lang=en)** · [Architectural history · 04:15](https://g5n-dev.github.io/koelner-dom/?lang=en#film/H/1) · [Assembly · 01:52](https://g5n-dev.github.io/koelner-dom/?lang=en#film/A/1) · [The lift · 00:42](https://g5n-dev.github.io/koelner-dom/crane/?lang=en#movie/1/read) · [Downloads](https://github.com/g5n-dev/koelner-dom/releases/tag/v1.0.0)

Stand in the high choir and look west. In [1322](https://g5n-dev.github.io/koelner-dom/panorama/#C1322/270/6/78) a wall cuts the cathedral in two. By [1449](https://g5n-dev.github.io/koelner-dom/panorama/#C1449/270/6/78) the wall bears paintings. From the very same point in [1863](https://g5n-dev.github.io/koelner-dom/panorama/#C1863/270/6/78) you can see down the nave. Which two piers once framed the wall?

This independent study follows one site beside the Rhine from Roman streets and a baptismal font to the Old Cathedral, the Gothic choir and the present towers. It includes the long pause in construction, the nineteenth-century campaign, wartime damage and the work of conservators today.

[![21 stages seen from a fixed viewpoint](docs/img/stages.webp)](https://g5n-dev.github.io/koelner-dom/?lang=en#time/1525)

## Work with the building

- **[Detailed Blender project](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Master.blend)**. Choose scene 01, frame 1441, to see the crane on the unfinished south tower. Jump to 2785 for the completed spires. Scene 14, frame 505, shows Peter. Scene 15 assembles his figure in ten groups. There are 17 scenes in all.
- **[Standard Blender project](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom.blend)**. The 14 scenes include both camera timelines and all historical states. The present-day model contains 1,660 mesh objects and about 10.31 million polygons counting instances. The detailed edition has about 14.14 million. Start in solid view.
- **[Compact GLB](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Study.glb)**. About 73 MB with embedded textures. Select one animation at a time. The first spans 190 seconds of history, the second 77 seconds of model assembly.
- **[Crane project, viewer and film](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Crane.zip)**. Trace the movement of the workers, wheels, drum, sheaves and stone. The twin treadwheels are a reconstruction hypothesis. [Inspect the stone](https://g5n-dev.github.io/koelner-dom/crane/?lang=en#part/40).

| [The choir](https://g5n-dev.github.io/koelner-dom/?lang=en#study/H16) | [Peter](https://g5n-dev.github.io/koelner-dom/figures/#F05-body) | [The harpist](https://g5n-dev.github.io/koelner-dom/figures/#F04-angel) |
| :---: | :---: | :---: |
| ![High choir](web/portal/art/r04.webp) | ![Peter](web/portal/art/s01.webp) | ![Harpist](web/portal/art/s02.webp) |

### A sidebar for Blender

[Download the optional Dom panel](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Navigator.zip) · [Illustrated instructions](navigator/README.md#english)

Drag the unopened ZIP into Blender. Confirm installation, open a project and press **N** over the 3D viewport. Choose **Dom** and **EN**. Search for `1525` followed by `G1787` to select the temporary roof. Try `1883` for the new choir roof, `S14` for its construction step and `A15` for the matching camera. Seven short trails follow individual objects through the building. The models work with or without this panel.

## Build from source

Use Python 3.10+ and Blender 5.2 LTS. The release was checked with 5.2.1. All geometry, materials and textures for the three models can be built offline. No add-ons are required. Set `BLENDER` or use `--blender` to specify a different executable. Output goes in `build/models`. Existing files are protected.

```sh
git clone https://github.com/g5n-dev/koelner-dom.git
cd koelner-dom
python3 build.py
```

To download the published files, choose individual packages or install all. The installer verifies sizes and SHA-256 digests and restores the local file names. Open `downloads/打开这里.html` for the complete edition and select English in the header.

```sh
python3 tools/download.py --list
python3 tools/download.py master index
python3 tools/download.py all
python3 tools/download.py all --check
```

## Follow one frame back to its construction

[Shot A15](https://g5n-dev.github.io/koelner-dom/?lang=en#study/A15) shows iron trusses. Its study camera is at frame 1425 of scene 09. The architectural state comes from frame 909 of scene 02. The marker for the end of this step is at 937. [Page 172 of the handbook](https://g5n-dev.github.io/koelner-dom/reader/#handbook/172) describes it. [truss](blender/Koelner_Dom.py#L2129) generates a frame, and [east_frames](blender/Koelner_Dom.py#L2382) handles the choir. To inspect the camera and export just the geometry added in this step, run the following after building the models.

```sh
python3 film/frame.py A15
python3 blender/stagecopy.py --source build/models/Koelner_Dom.blend --step 14 --only-step --out build/trusses.blend
```

[English scene guide](docs/library/README.txt) · [Illustrated index in three languages](https://g5n-dev.github.io/koelner-dom/media/text.html) · [48 historical entries](docs/history.md) · [26 modelling steps](docs/modelling.md) · [24 vector plates](https://g5n-dev.github.io/koelner-dom/drawing/) · [Reading room](https://g5n-dev.github.io/koelner-dom/reader/) · [Verification](evidence/README.md)

The portal, film captions and crane study offer Chinese, English and German. The books, longer articles and most specialist controls are in Chinese. The films have instrumental music and Chinese titles, with no narration. The [index](index) includes SRT and VTT files.

## Reading the evidence

The reconstruction draws on the cathedral’s [building history](https://www.koelner-dom.de/erleben/geschichte), [archaeology](https://www.koelner-dom.de/erleben/domgrabung), [dimensions](https://www.koelner-dom.de/erleben/der-dom-in-zahlen) and [workshop reports](https://www.koelner-dombauhuette.de/planung-bauerhalt/aktuelle-arbeiten). The [95-entry bibliography](index/文献与引用页.csv) links sources to book pages. The assembly sequence describes how to model today’s building. The historical sequence follows the available evidence.

313 marks a record of a bishop, with the location of his church still open. 1525 represents a period of interrupted work. After the celebrations of 1880, the timber frame above the choir survived until [its replacement in 1883](https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt). Early structures, work sites, machinery, figures, glazing and some damage are interpretive. The models and measurement tools are for study. They cannot replace a measured survey.

The programs are released under [GPL-3.0-or-later](LICENSE). See [NOTICE](NOTICE.txt) for separate works, music and font credits. This is an independent project without institutional endorsement.
