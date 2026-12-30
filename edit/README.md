# 剪辑与字幕 · Video editing · Videoschnitt

[中文使用说明](README.zh.txt) · [English](README.en.txt) · [Deutsch](README.de.txt)

> **v0.8.0**　[营建史预览](https://github.com/g5n-dev/koelner-dom/releases/download/v0.8.0/Koelner_Dom_History_Preview.mp4)只含 H01–H42。完整剪辑工程需要全部 55 个镜头和两条原片音轨。本版提供剪辑脚本、[分镜与字幕](../index/分镜与字幕.csv)，不含 `Koelner_Dom_Edit.zip`。
>
> The preview includes the editing scripts and shot list. The editable film project needs all 55 history shots and both full soundtracks.
>
> Die Vorschau enthält die Schnittskripte und die Szenenliste. Für das Schnittprojekt werden alle 55 Szenen der Baugeschichte und beide vollständigen Tonspuren benötigt.

## 全片工程目录

以下步骤供已备齐全片素材的制作者使用。工程、原片和剪辑素材按下列相对位置存放。

```text
downloads/
  Koelner_Dom_Edit.blend
  科隆大教堂_营建史.mp4
  科隆大教堂_分步装配.mp4
  剪辑素材/
    History.mp4
    Assembly.mp4
    Titles/
    Fonts/
```

如需下载预览版的两部主片，可在仓库根目录运行 `python3 tools/download.py preview A`。请保留预览文件名，避免和全片混淆。

打开工程，顶部场景下拉框选 01 营建史或 02 分步装配。每一镜切开了画面、题签和三套可改文字，横向拖动时要同时选中同一镜的全部条带，包括隐藏的其他语言。原片配乐按整部影片放置，改动剪辑点后请检查音乐的落点。

## 保存不同语言的副本

以下示例使用 Blender 5.2 LTS。副本必须与原工程相邻。脚本会保留工程中的现有剪辑，遇到重名文件会停止。

```sh
blender -b --disable-autoexec downloads/Koelner_Dom_Edit.blend --python-exit-code 1 \
  -P edit/choose_language.py -- de --out Deutsch.blend
blender -b --disable-autoexec downloads/Koelner_Dom_Edit.blend --python-exit-code 1 \
  -P edit/choose_language.py -- clean --mute --out Picture.blend
```

支持 `zh`、`en`、`de`、`original` 和 `clean`。`original` 使用中文题签，`clean` 隐藏所有题签与文字，保留画面淡入淡出。`--mute` 同时关闭声音。加 `--reel A` 或 `--reel H` 可限定一部影片。

## 重新建立剪辑

在完整素材旁写一个新工程。`--app-template Video_Editing` 使 Blender 使用剪辑工作区。`--reels A` 可只生成装配片，默认 `HA` 生成两部。摄像机、材质和建造动作请在[建筑工程](../blender/README.md)中修改。

```sh
blender -b --factory-startup --app-template Video_Editing --disable-autoexec \
  --python-exit-code 1 -P edit/create.py -- --out downloads/MyEdit.blend
blender -b --factory-startup --disable-autoexec downloads/MyEdit.blend \
  --python-exit-code 1 -P edit/verify.py -- --out build/edit.json --proofs build/proofs --all-shots
```

`verify.py` 核对原始剪辑的引用、帧数、字幕、标记和淡化曲线。`--proofs` 另存预览，配合 `--all-shots` 可抽取每镜的原题签和中英德可编辑字幕，另有两幅无字参考。若已修改内容，可用项目副本做检查并相应调整断言。

### 换成自己的渲染

重新计算[两组画格](../film/README.md)后，在新的剪辑素材目录生成无字画面和题签。须使用 2560 × 1440 的 RGB 原画。`--film` 用于制作含声音和字幕的 720p 在线观看版。需要带 libx264 的 FFmpeg 和 ffprobe。

```sh
python3 edit/media.py H --frames rendered/H --out build/edit/剪辑素材/History.mp4
python3 edit/media.py A --frames rendered/A --out build/edit/剪辑素材/Assembly.mp4
python3 film/artwork/titles.py --out build/edit/剪辑素材/Titles
python3 edit/media.py H --film downloads/科隆大教堂_营建史.mp4 --out build/web/history.mp4
python3 edit/media.py A --film downloads/科隆大教堂_分步装配.mp4 --out build/web/assembly.mp4
```

将两部包含配乐的中文名成片放在 `build/edit` 中，重建命令的 `--out` 改为 `build/edit/MyEdit.blend`。创建程序会把用于文字的字体打包进工程，复制作品时请保留附带的字体说明和许可证。无字画面经过有损压缩。重新渲染的颜色和淡化与原片会有细微差异。南塔吊机使用[单独的镜头与题签工具](../crane/README.md)。
