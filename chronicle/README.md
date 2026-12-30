# 营建年表 · Bauchronik

[纵轴长图](../docs/img/timeline-zh.webp) · [手机长图](../docs/img/timeline-zh-mobile.webp) · [48 幅动图](../docs/img/chronology-zh.webp) · [年代与证据](../docs/history.md)

全套图版共用一台正交相机，水平跨度 254 米，每幅 2304 × 1944 像素。板岩色展台和黄铜边是模型底座。金线由 1880 年的模型按同一相机投影取得。特写另选机位。

[年表下载包](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_Chronicle.zip)含透明 PNG、相机矩阵和 WebP 动图。图中的年份是历史状态标识。确切事件的年代以图注为准，刻度间隔不表示实际年数。

- [plates.py](plates.py) 读取精雕版的 01 场景。
- [tracing.py](tracing.py) 复用[矢量图纸](../drawings/README.md)的可见线算法。
- [details.py](details.py) 单独取景罗马遗迹、旧堂和临时屋架。
- [ribbon.py](ribbon.py) 排版 README 的 16 个节点。[typeset.py](typeset.py) 排版 48 个节点的动图。
- [notes.psv](notes.psv) 含简体中文、英语和德语的逐年短注。

在 [预览版](https://github.com/g5n-dev/koelner-dom/releases/tag/v0.8.0)中，`python3 tools/download.py timeline` 提供 48 张透明底图、节点数据与动图。`pack.py pictures` 用于准备图片。独立查看器的模板仍在制作中，`pack.py build` 暂不可用。当前可在[营建年表](https://g5n-dev.github.io/koelner-dom/#history)逐站查看图版、特写和手册页。

The selected views use identical scale and orientation. The gold lines show the model of 1880. Dates refer to the events in the captions. The spacing is by event.

Alle Hauptansichten verwenden dieselbe Projektion. Die goldenen Linien zeigen den Bauzustand 1880. Für die Datierung ist die jeweilige Bildunterschrift maßgeblich.
