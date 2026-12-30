# 在 Blender 里继续做

[中文入口](../README.md) · [English](../README.en.md) · [Deutsch](../README.de.md) · [按工序定位源码](../docs/modelling.md)

[可选的 Blender 侧栏](../navigator/README.md)可以直接查找年份、镜头、工序和物体。下列操作也可以只用 Blender 自带的场景菜单与时间轴完成。

## 三条不同的时间线

打开 `Koelner_Dom_Master.blend`。到右上方选场景，在时间轴输入帧号。按数字小键盘 0 切换摄影机。两版都自带网格、材质和纹理，场景可以直接播放。编辑前请另存副本。

1. 场景 **01 / 07** 同步讲历史。第 1057 帧的东端已能独立使用，西面仍有旧堂。到第 2401 帧，隔墙拆去，轴线贯通。两个场景的区别在于取景。48 个节点从第 1 帧起，每隔 96 帧标一次。其间经过的实际年代长短不同。
2. 场景 **02** 演示怎样搭建今天的模型。第 937 帧高区铁屋架就位，第 1009 帧再加双层飞扶壁。标记只指示每一步的完成状态。需看某件刚出现时的画面，请查[构件索引](../index/构件索引_精雕版.csv)的“装配就位帧”。
3. 场景 **08 / 09** 用影片的时间码剪接上述内容。比如装配片 A15 横跨第 1345–1440 帧，取自 02 的第 14 道工序。原生相机轨迹可以编辑。中文题签和音乐在成片及[剪辑工程](../edit/README.zh.txt)中。

主工程和吊机使用米。X 向东，Y 向北，Z 向上。原点在西立面的基准面，长轴向东延伸。教堂外包络与摄影场地、树木、地面、工地和相机的包络要分开量取。模型长度约 144.58 m，横厅宽约 86.25 m，南塔最高点约 157.22 m。[座堂尺寸表](https://www.koelner-dom.de/erleben/der-dom-in-zahlen)用于约束主要尺寸。其余大量比例来自图面解释和程序建模。

| 场景 | 可以检查什么 |
| --- | --- |
| 00、05 | 白天与夜色下的教堂。00 撤去 2026 年临时工作架 |
| 01、07 | [48 个历史节点](../docs/history.md)，同一时间的全貌与特写 |
| 02 | [26 道建模工序](../docs/modelling.md)，第 1 帧至第 1849 帧 |
| 03、04 | 纵剖与平剖，比较通廊、墩网、拱壳和屋架 |
| 06 | 中世纪西立面图 F 的模型示意。可与[原图资料](https://www.koelner-dom.de/kunstwerke/riss-f)对读 |
| 08、09 | [营建史与建模影片](../film/README.md)的 83 个镜头，24 fps |
| 10、11 | 依建造时间着色，按 35 组分解构造 |
| 12 | T1–T5 分别从第 1、97、193、289、385 帧开始，穿过长堂、交叉部、塔和楼梯 |
| 13 | 18 个细节，每 72 帧切换。217、289、361 看三代唱诗班屋架。433 看铁鞋，793 看天使 |
| 14 | 近看 14 尊柱像。第 457 帧看竖琴，第 505 帧看彼得 |
| 15 | 1–321 帧从十组构件装回彼得像。361、409、457 比较素石、贴金和彩绘 |
| 16 | 回到高唱诗班，核对柱像和高窗的位置 |

14 至 16 属于精雕版。详见[柱像与乐师表](../index/柱像与乐师.csv)和[分部索引](../index/柱像部件.csv)。工程里有大量链接网格。编辑一个窗格之前，若只希望它单独变化，先使网格数据成为单用户副本。高级材质与纹理建议使用 Cycles 查看。

## 在新目录里重建

在仓库根目录运行。使用 Python 3.10+ 和安装版 Blender，发行版测试环境为 Blender 5.2.1 LTS。Blender 自带的 NumPy 已够用。主模型的生成不需要下载资产或联网。安装在非标准位置时，指定 `--blender "/path/to/blender"` 或设置 `BLENDER`。

```sh
python3 build.py --out build/models --report build/reports --threads 6
```

也可以只构建一项。下面的命令彼此独立，各自选用新的目的地。

```sh
python3 build.py --model base --out build/base
python3 build.py --model master --out build/new-master --base build/base/Koelner_Dom.blend
python3 build.py --model crane --out build/hoist
```

如果省略 `--base`，精雕版连同它所需的标准版一起生成。程序为每个模型启动干净的后台进程，先生成场景，再移除工作区路径，最后回读副本并检查。已有目标文件时停止。对自定义变体，可用 `--no-check` 跳过要求与本版吻合的检查。单独运行 [Chorfiguren.py](Chorfiguren.py) 而不指定 `--base` 则只做雕塑研究。

## 提取一座旧堂、一段屋架或一个年代

[stagecopy.py](stagecopy.py) 会载入选定的源文件，冻结目标帧的状态，清理无关场景并重新打开输出检查。输出是一个可继续编辑的静态文件。修改后请保留原工程以备切换时期。以下示例接在完整重建命令之后运行。

```sh
python3 blender/stagecopy.py --source build/models/Koelner_Dom_Master.blend --list
python3 blender/stagecopy.py --source build/models/Koelner_Dom_Master.blend --year 1525 --out build/1525.blend
python3 blender/stagecopy.py --source build/models/Koelner_Dom_Master.blend --history-frame 2817 --out build/1883.blend
python3 blender/stagecopy.py --source build/models/Koelner_Dom.blend --step 14 --only-step --out build/trusses.blend
```

`--step 14` 单用会保留前 14 步累计结果。加 `--only-step` 后只有本步物体和单独的取景。还可以指定 `--build-frame 935`。`--year` 支持 313 到 2026，非节点年份按两个已知标记之间的比例换算，只能表达阶段过渡。

## 源码导读

| 问题 | 阅读入口 |
| --- | --- |
| 石材怎样变化，玻璃如何生成 | [石材节点](Koelner_Dom.py#L303) · [着色器](Koelner_Dom.py#L456) |
| 窗的尖拱、竖梃与门廊层次 | [尖拱](Koelner_Dom.py#L498) · [窗](Koelner_Dom.py#L619) · [门廊](Koelner_Dom.py#L860) |
| 八边塔身如何过渡到镂空塔冠 | [八角立面](Koelner_Dom.py#L1185) · [塔冠曲线](Koelner_Dom.py#L1225) · [封顶十字花](Koelner_Dom.py#L1304) |
| 中殿、肋架和侧向支承 | [墩柱](Koelner_Dom.py#L1516) · [拱壳](Koelner_Dom.py#L1647) · [飞扶壁](Koelner_Dom.py#L1874) |
| 19 世纪的金属屋架 | [桁架](Koelner_Dom.py#L2129) · [东端](Koelner_Dom.py#L2382) · [更替](Koelner_Dom.py#L2448) |
| 交叉塔与十九角星 | [星](Koelner_Dom.py#L2659) · [塔基](Koelner_Dom.py#L2725) · [格构](Koelner_Dom.py#L2812) |
| 旧堂、工地与战时防护 | [罗马遗迹](Koelner_Dom.py#L3168) · [旧堂](Koelner_Dom.py#L3312) · [战时机位](Koelner_Dom.py#L3467) · [吊机](Koelner_Dom.py#L3681) |
| 圣龛、座席、十字架与管风琴 | [圣龛](Koelner_Dom.py#L4014) · [木座](Koelner_Dom.py#L4219) · [十字架](Koelner_Dom.py#L4400) · [管风琴](Koelner_Dom.py#L4544) |
| 柱像的外形和配色 | [颜料](Chorfiguren.py#L300) · [面部](Chorfiguren.py#L491) · [衣褶](Chorfiguren.py#L888) · [持物](Chorfiguren.py#L1257) · [原位陈列](Chorfiguren.py#L2067) |
| 历史、装配、剖面与灯光 | [状态](Koelner_Dom.py#L5916) · [关键帧](Koelner_Dom.py#L5959) · [剖切](Koelner_Dom.py#L6080) · [夜景](Koelner_Dom.py#L6274) |

## 校验与重现

```sh
python3 build.py --verify-only --out build/models --report build/rechecked
blender -b --factory-startup --disable-autoexec build/models/Koelner_Dom_Master.blend \
  --python-exit-code 1 -P blender/fingerprint.py -- \
  --out build/detailed.json --compare evidence/geometry/Koelner_Dom_Master.json
```

[结构检查](verify_project.py)会遍历标记、相机、网格与构造关系。[吊机检查](../crane/verify.py)另含逐帧姿态。`fingerprint.py` 用于同一平台的进一步比对。它覆盖顶点、带方向的面、平滑与材质分配、UV、嵌入图像、关键帧与部分节点参数。`--details` 输出逐块摘要。

剖切操作可以按不同的顺序返回同一批点和面。[section_check.py](section_check.py) 固定每个多边形的起始角，保留绕向与每角纹理坐标，再对记录排序。加 `--raw-sections` 才会进一步要求底层编号一致。`.blend` 整体大小、应用程序版本和界面状态都可能变化。核验下载文件应使用发行清单的 SHA-256。比较重建模型请看结构与几何检查，两者用途不同。

## English

Run the first command from the root with Python 3.10+ and Blender 5.2 LTS. The default builds and checks all three models from local sources. For one model use `--model base`, `--model master` or `--model crane`. Output files must be new. The `stagecopy.py` examples export editable stills of historical dates and individual construction stages. For the scene keys see the [English guide](../docs/library/README.txt).

## Deutsch

Zum Erzeugen aller drei Modelle genügt der erste Befehl im Hauptverzeichnis mit Python 3.10+ und Blender 5.2 LTS. Einzelne Modelle lassen sich mit `--model base`, `--model master` oder `--model crane` wählen. Bitte neue Zielpfade verwenden. Die Beispiele mit `stagecopy.py` erzeugen bearbeitbare Einzelzustände aus der Baugeschichte oder dem Modellaufbau. Die Szenen erklärt die [deutsche Anleitung](../docs/library/LIESMICH.txt).
