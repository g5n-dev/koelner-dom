[简体中文](README.md)　·　[English](README.en.md)　·　[Deutsch](README.de.md)

[![科隆大教堂 · Kölner Dom](docs/img/cover-zh.jpg)](https://g5n-dev.github.io/koelner-dom/)

# 科隆大教堂 · Kölner Dom

**[三维导览](https://g5n-dev.github.io/koelner-dom/guide/#year/1525)　·　[完整年表 · 48 站](docs/history.md)　·　[48 帧动图](docs/img/chronology-zh.webp)　·　[26 道工序](docs/modelling.md)　·　[预览版下载](https://github.com/g5n-dev/koelner-dom/releases/tag/v0.8.0)**

从公元 313 年科隆主教见载，到今天仍在修缮的双塔，我们在 Blender 里用同一机位记录了 48 个历史节点。下图选取其中 16 个，金线勾出 1880 年的轮廓。沿时间轴往下看，东端唱诗班先落成，西面的木吊机却在半截南塔上留了四百多年。

<a href="docs/history.md"><picture><source media="(max-width: 720px)" srcset="https://raw.githubusercontent.com/g5n-dev/koelner-dom/main/docs/img/timeline-zh-mobile.webp"><img src="docs/img/timeline-zh.webp" width="1440" alt="313 至 2026 年的科隆大教堂。纵向时间轴以同一机位、同一比例呈现 16 个关键时点。点图阅读全部 48 个节点。"></picture></a>

**沿同一视线，找那道消失的墙。** 站在高唱诗班中央，向西抬头。1322 年，隔墙把礼仪空间和工地分开。到 1449 年，墙顶已绘有壁画。1863 年隔墙拆除，目光终于可以穿过中殿。

[**1322 · 隔墙**](https://g5n-dev.github.io/koelner-dom/panorama/#C1322/270/52/77)　 /　 [**1449 · 壁画**](https://g5n-dev.github.io/koelner-dom/panorama/#C1449/270/52/77)　 /　 [**1863 · 贯通**](https://g5n-dev.github.io/koelner-dom/panorama/#C1863/270/52/77)

## 打开模型与图纸

在 Blender 5.2 LTS 打开精雕版，选场景 **01**。第 **1441** 帧是停工时期的南塔，第 **2785** 帧是双塔封顶。转到场景 **14** 第 **505** 帧看彼得像。场景 **02** 展示现代建模的装配顺序。

| 下载 | 入口与说明 |
| --- | --- |
| [精雕版 · 17 个场景](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Master.blend) | [彼得与钥匙](https://g5n-dev.github.io/koelner-dom/figures/#F05-icon) |
| [标准版 · 14 个场景](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom.blend) | [场景与年代提取](blender/README.md) |
| [轻量 GLB · 两条动画](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Study.glb) | [四个通用模型](exchange/README.md) |
| [Blender 侧栏](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Navigator.zip) | [安装与跳转](navigator/README.md) |
| [235 页中文手册](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Handbook.pdf) | [在线翻阅](https://g5n-dev.github.io/koelner-dom/reader/#handbook/1) |
| [24 张 A2 图版](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Atlas.pdf) | [纵剖面](https://g5n-dev.github.io/koelner-dom/reader/#atlas/8) |
| [SVG 与 DXF 图纸](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Drawings.zip) | [对比历年南立面](https://g5n-dev.github.io/koelner-dom/drawing/#V19) |
| [8K 时光全景](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Panorama.zip) | [22 站，76 幅](https://g5n-dev.github.io/koelner-dom/panorama/) |
| [年表 · 48 张透明图](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Chronicle.zip) | [桌面长图](docs/img/timeline-zh.webp) · [手机长图](docs/img/timeline-zh-mobile.webp) |

## 影片 · 预览版 0.8

- [营建史 · 前 42 镜](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_History_Preview.mp4)　03:19.5　截至 1939 年的战时保护
- [分步装配](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Assembly.mp4)　01:52　[在线播放](https://g5n-dev.github.io/koelner-dom/media/assembly.mp4)
- [南塔吊机 · 工程与影片](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Crane.zip)　00:42　[交互拆解](https://g5n-dev.github.io/koelner-dom/crane/)

三部影片配有中文字幕和原创器乐，无旁白。营建史规划 55 镜，本版只收录连续完成的 42 镜。吊机短片的卷筒近景边缘可见木辐截面，随附工程已改机位。高精度工匠仍在制作中。

## 从源码重建

在仓库根目录运行，需要 Python 3.10+ 和 Blender 5.2 LTS。第二条命令从发行页获取预览版文件并校验 SHA-256。

```sh
python3 build.py --model base
python3 tools/download.py master timeline handbook
```

[建模](blender/README.md) · [工匠](people/README.md) · [吊机](crane/README.md) · [图纸](drawings/README.md) · [影片](film/README.md) · [出版](press/README.md) · [年表排版](chronicle/README.md) · [在线展览](web/README.md) · [下载与校验](tools/README.md)

## 史料与复原边界

本项目是独立的建筑史复原。313 年对应主教见载，1525 年代表渐次停工的年代。1880 年双塔落成后，东部木屋架到 1883 年才改为铁架。早期建筑、工地、人物、玻璃图案和部分战损含推演。图像和尺寸不宜用作测绘或施工依据。

[主教座堂史](https://www.koelner-dom.de/erleben/geschichte) · [考古](https://www.koelner-dom.de/erleben/domgrabung) · [屋架史](https://www.domradio.de/artikel/das-dach-des-koelner-doms-ist-150-jahre-alt) · [95 条文献](index/文献与引用页.csv)

程序采用 [GPL-3.0-or-later](LICENSE)。模型、影像、出版物、字体及第三方素材的使用范围见 [NOTICE](NOTICE.txt)。
