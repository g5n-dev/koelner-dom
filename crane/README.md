# 南塔木吊机 · Kölner Domkran

[进入吊机专题](https://g5n-dev.github.io/koelner-dom/crane/) · [42 秒短片](https://g5n-dev.github.io/koelner-dom/crane/#movie/1/read) · [工程、影片与离线互动版](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Crane.zip) · [English](#english) · [Deutsch](#deutsch)

[![沿着踏板移动的工匠，吊机局部](../web/portal/art/domkran.webp)](https://g5n-dev.github.io/koelner-dom/crane/#plate/13/read)

1868 年，南塔上那台长期出现在科隆天际线上的木吊机被拆除。短片只追踪一块石料临近平台时的最后一段路。从[大教堂里的位置](https://g5n-dev.github.io/koelner-dom/#study/H20)进入，打开吊机外壳，观察工匠脚下的木条，再把视线移到[吊钳和石料](https://g5n-dev.github.io/koelner-dom/crane/#part/40)。

## 哪些细节有依据

[科隆总教区的吊机史](https://www.erzbistum-koeln.de/news/Vor-150-Jahren-verschwand-ein-Koelner-Wahrzeichen-der-Baukran-auf-dem-Dom/)描述了斜放的方形底框、两层木架、旋转轴与三木吊臂。四根底梁各约 9.70 m，中央橡木轴长逾 15 m。吊臂固定在轴上，石料还要靠另一根绳牵入。可对读[主教座堂的展览资料](https://www.koelner-dom.de/aktuelles/ausstellung-im-domforum-wiederbegruendung-der-koelner-dombauhuette-2)和[现代模型的报道](https://www.domradio.de/artikel/koelner-domkran-kehrt-auf-den-roncalliplatz-zurueck)。

踏轮在十九世纪已经不存，外形无法确知。双轮共轴、卷筒及导轮尺寸、吊钳、牵引装置、作业台、工人衣着和运行时间均为本次演示的设计。基座方位固定，模型保留了塔顶的局部石墙。以下数字来自模型，不能用于实物设备的设计、起重或安全判断。

> **预览版 v0.8.0**　短片第九镜的卷筒近景边缘能看到木辐的截面。随附的 Blender 工程已经调整机位，影片与网页仍保留原镜头。

## 从 Blender 里看

打开 `Koelner_Dom_Kran.blend`。场景 00 看完整外观，01 移去前侧遮挡，机位随时间轴切换。两场景共享所用的网格和动作。每秒 24 帧。第 1 帧是时间零，第 1009 帧是第 42 秒的终止姿态。成片取前 1008 帧。

| 帧 | 观察 |
| ---: | --- |
| 37 | 两位工匠开始踏动木轮，横轴带动卷筒 |
| 193 | 顺着主绳，找护罩内的导轮和臂尖滑轮 |
| 361 | 石料向上越过塔沿 |
| 505 | 牵引索介入，悬点朝平台移动 |
| 805 | 水平位移停止，石块仍有小幅余摆 |
| 841 | 主绳逐渐放出，石块开始下降 |
| 1009 | 石料停在两块垫木上，吊钳仍夹住石料 |

[逐帧数据](../index/吊机动作逐帧.csv) · [104 件物体](../index/吊机构件.csv) · [12 个镜头](script.py) · [14 个相机](views.py)

在[运动方程](motion.py)中，吊环的升降与水平位移按时间给定。程序沿圆轮切线、接触弧和直绳段计算长度，再用螺旋绳槽和进绳位置反求卷筒转角。吊点最多上升 3.203 m，向内移 3.770 m。导轮几何和卷筒绕行让收绳量与垂直升程略有区别。

吊环至石块中心简化成 1.145 m 的有阻尼短摆。`swings()` 在移动悬点参考系中用四阶龙格－库塔法求解，每帧 8 个子步。`gait()` 把踏点与轮转角联系起来。[工人](workers.py)、[木架](housing.py)和[联动部件](rig.py)都按同一个帧号取姿态。没有求解承重、风、木材挠曲、材料失效或完整接触力学。

## 重建和检查

在仓库根目录运行。安装 Blender 5.2 LTS 和 Python 3.10+。`index.py` 查一帧只需 Python。

```sh
python3 build.py --model crane --out build/hoist --report build/hoist-check
python3 crane/index.py 505
python3 crane/script.py build/subtitles-kran
```

构建器在每一帧核对物体姿态和指定部件之间的三角形相交，另查靴底与踏板、手与手柄的接触。[检查结果](../evidence/crane.json)含 104,936 次矩阵比较、2,476 次踏板接触与所选相交检测的样本号。范围和容差见 [verify.py](verify.py)。

## 渲染、制作题签和合成

以下命令使用 Cycles、Pillow 和带 libx264 的 FFmpeg。吊机画面为 1920 × 1200，嵌入 2560 × 1440 的动态图版。左侧显示渲染，边栏有同一帧的侧视示意和实时读数。图像序列从 0001 开始。`--gpu` 只在已配置支持的 Cycles 设备时添加。

```sh
blender -b --disable-autoexec build/hoist/Koelner_Dom_Kran.blend --python-exit-code 1 \
  -P crane/film.py -- --out build/k-frames --width 1920 --samples 22
python3 crane/titles.py build/k-titles
python3 crane/finish.py --frames build/k-frames --titles build/k-titles --out build/Hoist.mp4
```

`film.py` 支持 `--first`、`--last` 和 `--stride` 试拍。合成整片需连续的 1,008 个画格。上例生成无声影片。复现本片配乐时，在合成命令加 `--sound-from downloads/科隆大教堂_南塔吊运.mp4`。用 `--web build/Hoist.mp4 --out build/web/hoist.mp4` 生成适合网站的 720p 副本。

## 重新制作吊机网页

只改专题文字和界面时可以使用已有的三维与图像数据。重新建模后按下例导出。`downloads/镜头档案` 提供 H20 和 H34 两张历史背景图。需要 Python 3.11+ 和 cwebp。

```sh
blender -b --disable-autoexec build/hoist/Koelner_Dom_Kran.blend --python-exit-code 1 \
  -P web/crane/export.py -- --out build/rig
blender -b --disable-autoexec build/hoist/Koelner_Dom_Kran.blend --python-exit-code 1 \
  -P crane/plates.py -- --out build/k-plates --width 1632 --samples 48
python3 crane/index.py --out build/register --data build/rig/data.json
python3 web/crane/build.py pack --data build/rig --plates build/k-plates \
  --stills downloads/镜头档案 --out build/hoist
```

离线 HTML 不内嵌影片，旁边需放 `科隆大教堂_南塔吊运.mp4`。仅浏览模型、照片和曲线时无需加载影片。另见[整站构建](../web/README.md)。

## English

[Open the English crane exhibit](https://g5n-dev.github.io/koelner-dom/crane/?lang=en). Scene 00 shows the crane, scene 01 exposes the mechanism. The sequence follows the last metres of one lift. The framing, central shaft and fixed three-timber boom draw on historical accounts. The drive, crew, winding system and timing are interpretive. Run `python3 crane/index.py 505` to inspect the start of the inward pull. The model is for visual study only.

## Deutsch

[Zur deutschen Kranstudie](https://g5n-dev.github.io/koelner-dom/crane/?lang=de). Szene 00 zeigt den ganzen Kran, Szene 01 gibt den Blick auf das Innere frei. Dargestellt sind die letzten Meter eines Hebevorgangs. Unterbau, Drehachse und starrer Ausleger aus drei Balken folgen den historischen Beschreibungen. Antrieb, Besatzung, Seilführung und Dauer sind Annahmen. Mit `python3 crane/index.py 505` lässt sich der Beginn des Einziehens untersuchen. Das Modell dient ausschließlich der Veranschaulichung.
