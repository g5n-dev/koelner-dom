# 影片、镜头及同机位研究

[首页](../README.md) · [剪辑台](../edit/README.md) · [吊机短片](../crane/README.md) · [English](#english) · [Deutsch](#deutsch)

> **预览版 v0.8.0**　[营建史前 42 镜](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_History_Preview.mp4)共 4,788 帧，时长 3 分 19.5 秒，止于 1939 年的战时保护。H43–H55 可查分镜。分步装配与南塔吊运已收录全片。

| 代号 | Blender 场景 | 镜数 | 全片规划 | 可直接打开的例子 |
| --- | --- | --- | --- | --- |
| H · 营建史 | 08 | 55 | 6,120 帧，04:15，14 章 | [H16 的柱像](https://g5n-dev.github.io/koelner-dom/#study/H16) · [H20 的塔顶](https://g5n-dev.github.io/koelner-dom/#study/H20) |
| A · 分步装配 | 09 | 28 | 2,688 帧，01:52，28 章 | [A15 的桁架](https://g5n-dev.github.io/koelner-dom/#study/A15) · [A24 的十字花](https://g5n-dev.github.io/koelner-dom/#study/A24) |

两片的母版均为 2560 × 1440、24 fps。画面含中文题签。配乐为通过 Sound 生成的原创器乐，无旁白。在线放映版为 1280 × 720，主工程中的相机可以另行渲染。各镜头的起止帧、取材状态、手册页及采样设定见[分镜表](../index/分镜与字幕.csv)。

## 一帧有三个编号

[![铁屋架，在石拱合拢之前](../web/portal/art/r21.webp)](https://g5n-dev.github.io/koelner-dom/#study/H32)

1. `H16` 是第 16 镜。输入这个代号，工具选取同机位研究使用的画格。
2. `01:18:12` 是从 0 开始的分、秒、帧时码。在 24 fps 下对应第 1885 帧，渲染文件为 `001884.png`。命令行输入的帧号与 Blender 一样从 1 计。
3. 影片第 1885 帧使用场景 01 的第 1057 帧，后者对应 1322 年。物体状态、布光、镜头焦距、画幅偏移和相机位置分开计算。

在仓库根目录执行，无需安装 Blender。`--find` 查询取材场景中已启用的物体，画面内是否实际可见还取决于视锥和遮挡。

```sh
python3 film/frame.py H16
python3 film/frame.py 01:18:12 --json
python3 film/frame.py A 1425
python3 film/frame.py H20 --find 吊机
python3 film/frame.py --verify
```

[frame.py](frame.py) 读取 [shots.json](shots.json) 的运动参数和索引，重算 [8,808 个画格](../evidence/frames.csv)。时间轴中 H14–H16、H33–H46 使用精雕版。H 的其他镜头和整部 A 使用标准版。这两份工程中的时间轴都可以播放，生成影片时依上述规则分配。

## 只渲染一个画格

下列命令假设已经在仓库根目录执行过 `python3 build.py`，且可从终端调用 `blender`。默认只生成各镜头的同机位研究画格。快速试拍时可设 `--width 960 --samples 8`，改回正式尺寸时另换目录。没有可用设备时程序回退到 CPU，也可加 `--cpu`。

```sh
blender -b --factory-startup --disable-autoexec build/models/Koelner_Dom_Master.blend \
  --python-exit-code 1 -P film/render.py -- H --out build/test-H --ids H16 --width 960 --samples 8
```

想换成某个指定画格，使用 `--sequence --first 1845 --last 1845`。修改模型、灯光或取景后使用新目录或加 `--overwrite`，确保不再复用先前生成的 PNG。

## 重渲两部影片

第一、二条把互补的镜头写入同一目录。第三条处理装配片。可分段运行，输出命名保持全片的帧号。建议为画格、缓存、临时编码和结果留出至少 70 GB。不同设备、渲染器版本和降噪设置会影响最终像素。

```sh
blender -b --disable-autoexec build/models/Koelner_Dom.blend --python-exit-code 1 \
  -P film/render.py -- H --out rendered/H --sequence
blender -b --disable-autoexec build/models/Koelner_Dom_Master.blend --python-exit-code 1 \
  -P film/render.py -- H --out rendered/H --sequence
blender -b --disable-autoexec build/models/Koelner_Dom.blend --python-exit-code 1 \
  -P film/render.py -- A --out rendered/A --sequence
```

### 题签、字幕和章节

题签程序使用 Pillow、NumPy 和 [artwork/fonts](artwork/fonts) 的字体。`finish.py` 需要 PATH 中有带 libx264 的 FFmpeg 和 ffprobe。独立题签可在透明背景上重绘。英语与德语版使用 [translations.psv](translations.psv) 中的短句。

```sh
python3 -m pip install Pillow numpy
python3 film/artwork/titles.py --out build/Titles
python3 film/subtitles.py --out build/subtitles
python3 film/finish.py H --frames rendered/H --titles build/Titles --cuts build/cuts-H --out build/History.mp4
python3 film/finish.py A --frames rendered/A --titles build/Titles --cuts build/cuts-A --out build/Assembly.mp4
```

仅预览一镜时使用 `--ids H16`，并去掉 `--out build/History.mp4`。需要合并已编码的完整镜头集时，以 `--join` 替代 `--frames`。单独生成的影片默认为无声。`--sound-from` 可以直接复用相应成片中已同步的声音，用于本项目的重剪，全程无需另存音轨。

## 从拍摄位置得到可点选的表面

每一对画格采用同一个镜位。Cycles 生成彩色画面，Workbench 呈现网格与边缘。拾取图来自对相应三维状态的几何投影。切换采样、光照或曝光不会改变几何投影。改变机位、物体位置或网格后需要重建。网页只在固定的研究画格上提供构件拾取。

下面是完整的核验流程。需要 Python 的 NumPy、C++17 编译器与 libwebp 的 `cwebp`。Workbench 在后台模式仍可能需要图形上下文。命令按 POSIX shell 编写。`register.py` 创建的三角形中间数据可以在最后打包通过后移除。

```sh
blender -b --disable-autoexec build/models/Koelner_Dom.blend --python-exit-code 1 \
  -P film/study.py -- --out build/clay
blender -b --disable-autoexec build/models/Koelner_Dom_Master.blend --python-exit-code 1 \
  -P film/study.py -- --out build/clay
blender -b --disable-autoexec build/models/Koelner_Dom.blend --python-exit-code 1 \
  -P film/register.py -- --out build/standard --rays 203
blender -b --disable-autoexec build/models/Koelner_Dom_Master.blend --python-exit-code 1 \
  -P film/register.py -- --out build/master --rays 203
c++ -O3 -std=c++17 film/surfaces.cpp -o build/surfaces
build/surfaces build/standard
build/surfaces build/master
python3 film/pack.py --standard build/standard --master build/master --studies build/clay \
  --out build/registered --complete
python3 web/portal/stills.py --history rendered/H --assembly rendered/A --studies build/clay \
  --registration build/registered --out build/stills
```

`pack.py` 将编号、材质与相机深度分别编码，校验每幅图的投影和射线对照。细小轮廓处可能落在相邻表面。[质量记录](../evidence/quality.json)与[相机清单](../evidence/cameras.json)对应已发行的画面。重新生成时浮点舍入和压缩库可能改变文件摘要。网页打包器默认核对发布版摘要。维护新版本时请先审阅新报告，再为 `web/portal/build.py` 指定 `--local-maps`，按新生成的 `cameras.json` 核验。这样能保留原版的验证依据。可直接使用已发布的资料[重建网页](../web/README.md)。

## English

Preview 0.8 includes H01–H42 (199.5 seconds, through 1939), the complete assembly film and the crane short. The 6,120-frame figure describes the planned history film.

Run from the repository root. `frame.py` maps a date, camera and model state to each frame of the two main films. Use `--sequence` to render the whole film. Without it, the script renders the representative shot frames. Supply the standard project for A and for H except shots 14–16 and 33–46, which use the detailed edition. The PNG files are numbered from zero. Blender frames start at one. The final commands above reproduce the study projections and compare them with independent Blender rays.

## Deutsch

Die Vorschau 0.8 enthält H01–H42 (199,5 Sekunden, bis 1939), den vollständigen Modellaufbau und den Kranfilm. Die 6.120 Bilder beziehen sich auf die geplante Gesamtlänge der Baugeschichte.

Alle Befehle gehen vom Hauptverzeichnis aus. `frame.py` ordnet jedem Filmbild einen Zeitpunkt, eine Kamera und einen Modellzustand zu. Mit `--sequence` werden alle Bilder berechnet, sonst nur die ausgewählten Einzelbilder. Für A und den größten Teil von H wird die Standardfassung verwendet. H14–H16 und H33–H46 verwenden die Detailfassung. Die PNG-Dateien beginnen bei null, die Blender-Bilder bei eins. Die letzte Befehlsfolge erstellt und prüft die Projektionen zur Bauteilauswahl.
