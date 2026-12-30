[简体中文](README.md)　·　[English](README.en.md)　·　[Deutsch](README.de.md)

[![科隆大教堂，313—2026 年的建筑史。进入互动导览](docs/img/cover-zh.jpg)](https://g5n-dev.github.io/koelner-dom/)

# 科隆大教堂 · Kölner Dom

**[打开互动导览](https://g5n-dev.github.io/koelner-dom/)**　·　[看营建史 04:15](https://g5n-dev.github.io/koelner-dom/#film/H/1)　·　[看分步装配 01:52](https://g5n-dev.github.io/koelner-dom/#film/A/1)　·　[看南塔吊运 00:42](https://g5n-dev.github.io/koelner-dom/crane/#movie/1/read)　·　[下载全部资料](https://github.com/g5n-dev/koelner-dom/releases/tag/v1.0.0)

在 1322 年的高唱诗班里向西看，一面墙挡住了视线。1449 年，墙上有了画。到 1863 年，同一个位置能一直望到西边。打开同一机位的三个全景，试着找出隔墙原来接在哪两根柱子之间。

**[1322 · 隔墙](https://g5n-dev.github.io/koelner-dom/panorama/#C1322/270/6/78)　 /　 [1449 · 壁画](https://g5n-dev.github.io/koelner-dom/panorama/#C1449/270/6/78)　 /　 [1863 · 贯通](https://g5n-dev.github.io/koelner-dom/panorama/#C1863/270/6/78)**

这项独立研究用 Blender 在同一片地基上重建不同年代的科隆大教堂。从罗马城的遗迹、洗礼池和旧主教座堂开始，经过哥特式新堂奠基、长期停工、十九世纪续建和战后修复，一直跟到今天的石匠工坊。模型可以拆开、换年代、切剖面，也可以从 Python 源码重新生成。

[![同机位选取的 21 个建筑状态，从旧堂到当代工坊](docs/img/stages.webp)](docs/history.md)

## 按年代读，或亲手建一遍

| 想看什么 | 从这里开始 |
| --- | --- |
| 这座建筑是怎样长出来的 | [六章、48 个历史节点](docs/history.md) · [史料与手册引用页](index/文献与引用页.csv) |
| 怎样在 Blender 中造出它 | [26 道工序、80 处源码](docs/modelling.md) · [场景与独立提取](blender/README.md) |
| 半座教堂如何使用了几个世纪 | [1525 年三维模型](https://g5n-dev.github.io/koelner-dom/guide/#year/1525) · [南塔木吊机](https://g5n-dev.github.io/koelner-dom/crane/) |
| 柱像和华盖怎样组合 | [彼得的钥匙](https://g5n-dev.github.io/koelner-dom/figures/#F05-icon) · [拆开看](https://g5n-dev.github.io/koelner-dom/figures/#F05-apart) · [柱像与乐师定位表](index/柱像与乐师.csv) |
| 剖开屋顶会看见什么 | [仰视铁架](https://g5n-dev.github.io/koelner-dom/#study/H32) · [纵剖](https://g5n-dev.github.io/koelner-dom/guide/#view/C3) · [A1 线稿](https://g5n-dev.github.io/koelner-dom/drawing/) |
| 查阅图版和文字 | [235 页手册](https://g5n-dev.github.io/koelner-dom/reader/#handbook/1) · [24 张 A2 图集](https://g5n-dev.github.io/koelner-dom/reader/#atlas/1) · [无脚本图文索引](https://g5n-dev.github.io/koelner-dom/media/text.html) |

## 选择工程

[精雕版](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Master.blend) 包含全套 17 个场景。直接打开，选择场景 **01**，输入帧号 **1441**，会看到矗立在半截南塔上的木吊机。切到 **2785**，双塔已经封顶。场景 **14** 的第 **505** 帧是彼得像，场景 **15** 从十组部件装回整尊雕像。

[标准版](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom.blend) 保留完整历史、建模过程与两部影片的运镜，共 14 个场景。两版的今日场景都使用 1,660 个网格物体。按实例展开，标准版约 1,031 万面，精雕版约 1,414 万面。切换大型场景时，建议先用实体显示。

[轻量 GLB](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Study.glb) 约 73 MB，可用支持 glTF 2.0 动画的查看器打开。选第一轨看历史，选第二轨看装配。两条动画分别播放。单独的[吊机工程与影片](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Crane.zip)可以追踪踏轮、卷筒、滑轮和石料之间的联动。

| [唱诗班](https://g5n-dev.github.io/koelner-dom/#study/H16) | [彼得](https://g5n-dev.github.io/koelner-dom/figures/#F05-body) | [竖琴乐师](https://g5n-dev.github.io/koelner-dom/figures/#F04-angel) |
| :---: | :---: | :---: |
| ![高唱诗班](web/portal/art/r04.webp) | ![彼得像](web/portal/art/s01.webp) | ![竖琴天使](web/portal/art/s02.webp) |

### 在 Blender 里查年份和构件

[下载可选的 Dom 侧栏](https://github.com/g5n-dev/koelner-dom/releases/download/v1.0.0/Koelner_Dom_Navigator.zip) · [图解和安装方法](navigator/README.md)

把 ZIP 拖进 Blender 并确认安装。在三维视图按 **N**，选 **Dom**。输入 `1525` 看未完的西塔，再查 `G1787`，会选中临时屋顶。输入 `1883` 跳到东部改铁架的过渡帧。`S14` 是建模工序，`A15` 是讲解同一道工序的镜头。七组构件专题可以沿时间追踪圣龛、十字架、塔顶吊机、铁屋架、钟和窗的位置与变化。侧栏在本机运行，主工程可独立使用。

## 从零重建

在仓库根目录运行。三套模型只需 Python 3.10+ 和 Blender 5.2 LTS，无需联网下载纹理。发布版使用 Blender 5.2.1。默认写入 `build/models`，每个模型都会重新打开检查。指定其他 Blender 安装位置可用 `--blender`。

```sh
git clone https://github.com/g5n-dev/koelner-dom.git
cd koelner-dom
python3 build.py
```

只想下载成品时，可选择分包。脚本使用 Python 标准库，校验文件大小和 SHA-256，保留原来的中文目录结构。完整安装后打开 `downloads/打开这里.html`。下载和自行构建彼此独立。

```sh
python3 tools/download.py --list
python3 tools/download.py master index
python3 tools/download.py all
python3 tools/download.py all --check
```

## 从一帧追到源代码

打开 [A15 的同机位对照](https://g5n-dev.github.io/koelner-dom/#study/A15)，拖动分界线。拍摄这一帧时，摄影机在场景 09 的第 1425 帧，屋架处于场景 02 的第 909 帧。到第 937 帧，这一步才标为完成。[手册第 172 页](https://g5n-dev.github.io/koelner-dom/reader/#handbook/172)记录了参数和核对方法。[truss](blender/Koelner_Dom.py#L2129) 定义一榀桁架，[east_frames](blender/Koelner_Dom.py#L2382) 处理东端。用下面两条命令能定位镜头并单独取出屋架。

```sh
python3 film/frame.py A15
python3 blender/stagecopy.py --source build/models/Koelner_Dom.blend --step 14 --only-step --out build/trusses.blend
```

[影片与镜头](film/README.md) · [剪辑与字幕](edit/README.md) · [南塔吊机](crane/README.md) · [GLB](exchange/README.md) · [矢量图纸](drawings/README.md) · [书籍排版](press/README.md) · [网页构建](web/README.md) · [下载与核验](tools/README.md) · [测试报告](evidence/README.md)

## 史料和解释的界限

[科隆主教座堂的营建史](https://www.koelner-dom.de/erleben/geschichte)、[考古资料](https://www.koelner-dom.de/erleben/domgrabung)、[主要尺寸](https://www.koelner-dom.de/erleben/der-dom-in-zahlen)与[营造工坊的修护记录](https://www.koelner-dombauhuette.de/planung-bauerhalt/aktuelle-arbeiten)构成主要依据。另有 [95 条文献索引](index/文献与引用页.csv)，可以回到手册对应页。模型遵循两条顺序。历史场景按史料编排，装配场景按今天的建模依赖组织。

313 年标记科隆已有主教的记录，现址建筑仍不确定。1525 年用来观察一段停建期。1880 年双塔封顶后仍有工程，唱诗班上方的木屋架到 [1883 年才换成铁架](https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt)。早期建筑、工地和机械、人物、彩窗、雕塑与部分战损均有推演。网页拾取和测距存在误差。模型只用于建筑史研究、教学和可视化。

程序以 [GPL-3.0-or-later](LICENSE) 发布。独立作品、影片内的器乐配乐与[字体](licenses)的说明见 [NOTICE](NOTICE.txt)。项目由独立创作者制作，与主教座堂及营造工坊无隶属关系。
