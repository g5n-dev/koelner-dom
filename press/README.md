# 从原稿重排手册与 A2 图集

[English](#english) · [Deutsch](#deutsch)

这两个中文版面的文字、绘图指令、标注、目录和链接都可以修改。排版时从发布的 PDF 取出原始 JPEG 文件。译文或改稿不需要重新渲染整座教堂。

## 复现

在仓库根目录运行。先用下载工具取得两册原书，也可把 GitHub Release 中原名的两份 PDF 放进 `downloads`。

```sh
python3 tools/download.py handbook atlas
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r press/requirements.txt
python press/make.py --library downloads --out build/press --check-master
```

Windows 下使用虚拟环境里的 `.venv\Scripts\python.exe` 运行后三条命令中的 Python 部分。若某个平台没有对应的预编译包，可以使用可用版本的 ReportLab、Pillow 与 PyMuPDF。更换字体、渲染器或排版库后需要重新检查断行与字形。

- 只排一册时加 `--book atlas` 或 `--book handbook`。
- 先用 `--extract` 只取图，修改后执行 `python press/make.py --out build/press --reuse`。保留各相对目录及文件名，就能换图。
- 每次使用新的输出目录，或明确复用一份工作副本。排版命令会更新该目录的成书和检查结果。请另存手工改过的 PDF。
- `--check-master` 在复现原版时使用。它按页核对文字、页面尺寸、链接及目标、图像文件与位置、目录和栅格化的画面。时间戳、内部文档编号可能随环境变化。修改版面后请省略这个选项。
- 默认针对 235 页手册和 24 张 A2 图纸检查页数和导航。主动改变页数时，需要同步修改页码表与检查逻辑。`--skip-qa` 可先生成试印稿。

## 改一段史料

假设要给 1883 年的东部铁屋架增补一条注释。先在 [catalog.py](catalog.py) 中定位对应的年份节点，在 [sources.py](sources.py) 添加或修订来源。若改变了正文长度，注意 [book/hist.py](book/hist.py) 里的分栏与字号。重排后看终端的缺字和溢出提示，点击文末索引回到那一页，再按图核对模型和现场的差别。

手册页码由 [book/plan.py](book/plan.py) 编排。正文、图注、影片分镜和两个网页阅读器有各自的数据，改动年份或引用时须核查它们的交叉引用。`data/references.json` 仅供试排局部页面时回查原版引用。

| 内容 | 文件 |
| --- | --- |
| A2 图集、图签、尺寸与索引 | [atlasdoc.py](atlasdoc.py) · [sheet.py](sheet.py) |
| 手册的章节、场景与图版导航 | [book/front.py](book/front.py) · [book/walk.py](book/walk.py) |
| 年代、人物、钟组与专题 | [catalog.py](catalog.py) · [studies.py](studies.py) · [backstory.py](backstory.py) |
| 构造与建模工序 | [craft.py](craft.py) · [book/tech.py](book/tech.py) · [book/make.py](book/make.py) |
| 几何示意与技术课 | [book/maths.py](book/maths.py) · [book/spatial.py](book/spatial.py) · [method.py](method.py) |
| 版面、字体、文字测量 | [printkit.py](printkit.py) · [book/kit.py](book/kit.py) · [edition.py](edition.py) |
| 构件、分镜与资料索引 | [book/ref.py](book/ref.py) · [../index](../index) · [../film/shots.json](../film/shots.json) |
| 原模型剖面、图版投影与图像指纹 | [data/plane](data/plane) · [data/lineart](data/lineart) · [data/photos.json](data/photos.json) |

## 图片与字体

原版图集有 60 份插图，手册有 347 份。图集里北横厅战前与重建后的两幅特定构造示意相同，因此两个文件名指向同一份图像内容。提取程序逐项核对 SHA-256 后写回原图，保留中文文字和几何线条在 PDF 中的矢量形式。摄影仍帧及剖面图使用这套模型原先的出版构图。修改建筑网格后，原图不会跟着移动。

九款排版字体取自本目录的 `fonts`、[影片题签字库](../film/artwork/fonts)和[图纸字库](../drawings)。随附字体的授权见 [licenses](../licenses)。

## English

Use the commands above from the repository root. `press/make.py` uses the two released volumes as sources of their embedded JPEGs. It checks each image by hash and rebuilds the text, linework, links and typography from source files. For a new layout omit `--check-master`. Use `--extract` followed by `--reuse` to edit or replace the extracted pictures. Images and section coordinates record a particular version of the model. Changing the 3D meshes alone does not update them.

## Deutsch

Die Befehle oben werden im Hauptverzeichnis ausgeführt. `press/make.py` liest die JPEG-Abbildungen aus den beiden veröffentlichten PDF-Dateien und prüft ihre Prüfsummen. Seitensatz, Verweise, Beschriftung und Vektorgrafiken entstehen aus den Quelldateien. Für eine geänderte Ausgabe entfällt `--check-master`. Mit `--extract` lassen sich die Bilder zunächst extrahieren und mit `--reuse` nach der Bearbeitung wieder einbinden. Die Abbildungen und Schnitte entsprechen einer bestimmten Modellfassung.
