# 在线与离线浏览 · Viewers

[预览版首页](https://g5n-dev.github.io/koelner-dom/) · [下载](../tools/README.md) · [模型](../blender/README.md)

本版发布六个专题。浏览器可打开 [三维导览](https://g5n-dev.github.io/koelner-dom/guide/)、[时光全景](https://g5n-dev.github.io/koelner-dom/panorama/)、[柱像图鉴](https://g5n-dev.github.io/koelner-dom/figures/)、[南塔木吊机](https://g5n-dev.github.io/koelner-dom/crane/)、[矢量图纸](https://g5n-dev.github.io/koelner-dom/drawing/) 和 [阅览室](https://g5n-dev.github.io/koelner-dom/reader/)。

从仓库根目录重建六个专题需要 Python 3.11+ 和预览版资料。选择空的输出路径。

```sh
python3 tools/download.py guide panorama figures cad crane archive
python3 web/build.py --library downloads --out site --only guide panorama figures drawing crane reader
```

要补齐首页、48 个年代、26 道装配工序和两部可在浏览器播放的短片，接着运行以下命令。这里直接复制发行版视频，文件大于线上压缩版。营建史的下载链接指向 GitHub 预览版。

```sh
python3 tools/download.py A
python3 web/preview.py --media downloads/镜头档案 --out site --online
cp downloads/科隆大教堂_分步装配.mp4 site/media/assembly.mp4
cp downloads/科隆大教堂_南塔吊运.mp4 site/crane/hoist.mp4
python3 -m http.server 8000 -d site --bind 127.0.0.1
```

打开 [本地首页](http://127.0.0.1:8000/)。只想离线阅读时，可用 `python3 tools/download.py all` 安装全部资料，再打开 `downloads/打开这里.html`。

完整影片门户及剪辑文件仍待全片素材。`portal` 下的源码包含后续镜头的配置。预览版只展示实际完成的镜头，未完成的镜头可以查分镜和手册。

The preview includes six viewers. The command above rebuilds those viewers from the release packages. The complete film portal requires the full film data.

Die Vorschau enthält sechs Anwendungen. Die Befehle oben erstellen sie aus den Paketen der Vorschau. Das vollständige Filmportal benötigt sämtliche Filmdateien.
