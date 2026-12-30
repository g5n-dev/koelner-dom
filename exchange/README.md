# 把两条时间线带出 Blender

在同一个模型里，**60 秒**可以是两个不同的画面。在 `01 · Baugeschichte` 轨上，南塔在半空停下，塔顶立着吊机。在 `02 · Aufbau` 轨上，模型已经进入西塔的最后几步。每次单独播放一轨，切换时取消混合。以今日状态打开且没有播放按钮的查看器，可能只支持静态 glTF。

[中文、英文和德文使用说明](README.txt) · [74 个时间标记](../index/时间标记.csv) · [1,991 件构件的对照表](../index/构件对照.csv) · [验证报告](../evidence/exchange/)

| 文件 | 适合观察 | 动画 |
| --- | --- | --- |
| `Dom_Study.glb` | 先看全貌，适合普通桌面浏览器 | 190 秒历史、77 秒装配 |
| `Dom.glb` | 门廊、飞扶壁、窗棂与柱像细部 | 完整双轨 |
| `Kran.glb` | 南塔吊机与三位工人 | 42 秒、1,009 个采样 |
| `Kran_Open.glb` | 移开六件外壳或支撑，观察卷筒和绳路 | 与完整吊机同一动作 |

每单位一米，+X 向东，+Y 向上，+Z 向南。每条动画从 0 秒开始，Blender 帧号为 `1 + 24 × 秒数`。建筑用阶跃缩放表达显隐，零缩放的部件应留在原位。文件中的相对次序可以变化，查构件请读 `node.extras.id`。例如数值 `1787` 对应 [G1787](https://g5n-dev.github.io/koelner-dom/guide/#part/1787)。影片另有剪辑时码，参见[影片说明](../film/README.md)。

## 下载与生成

以下命令都从仓库根目录运行。只要成品时使用 Python 标准库下载。`study` 单独提供轻量版。`models` 包含三份详细模型、两张索引表及说明。四个 GLB 都已嵌入贴图，无需额外的解码插件。

```sh
python3 tools/download.py study models
```

如需自己生成，先用 [build.py](../build.py) 建立精雕与吊机工程，或用 `python3 tools/download.py master crane` 获取两份工程，并在下面加 `--models downloads`。测试环境为 Python 3.12、Blender 5.2.1、Node 22.22、FFmpeg 8 和 libjpeg-turbo 的 `jpegtran`。Node 和后两种工具需可从命令行调用。建议使用桌面电脑并预留数 GB 临时空间。只有下载依赖需要网络。

```sh
python3 -m pip install numpy
npm ci --prefix exchange --ignore-scripts
python3 exchange/make.py --validate
```

结果在 `build/exchange/models`，报告在 `build/exchange/reports`。入口拒绝覆盖现有目录。再次生成可用 `--out build/exchange-2`。有[同机位映射](../film/README.md)时，加 `--registration` 指向含 `picking.json` 的目录，同时生成两张表。有[吊机网页数据](../crane/README.md)时，加 `--crane-data` 指向含 `scene.bin` 和 `data.json` 的目录，可逐帧核对吊机变换。这两个参数都接受本地路径。

生成过程分三步。`surfaces.py` 在 Blender 中对原材质取无光色样，保留五张彩窗。`export.py` 按构件索引读取网格和动画，复用同一网格的实例。`binary.py` 在嵌入 JPEG 前用 `jpegtran` 去掉来源路径和渲染时间。最后 `lite.cjs` 减少三角形与纹理分辨率，保留所有节点、时间标记和轨道。`--master-tiles` 与 `--crane-tiles` 可以复用上一轮的 `tiles-master` 与 `tiles-crane`。修改材质后请重新取样。

## 单独取一个年代或一道工序

这里 `blender` 表示 Blender 可执行文件。复制整块时将它换成自己的命令或完整路径。`--tiles` 可选，省去它就只用基础颜色。用 `--step 14` 获得含前十三道工序的模型，加 `--isolate` 只取这一步新增的铁屋架。

```sh
blender -b --factory-startup --disable-autoexec build/models/Koelner_Dom_Master.blend \
  --python-exit-code 1 -P exchange/export.py -- --year 1525 \
  --tiles build/exchange/tiles-master --out build/1525.glb

blender -b --factory-startup --disable-autoexec build/models/Koelner_Dom_Master.blend \
  --python-exit-code 1 -P exchange/export.py -- --step 14 --isolate --out build/trusses.glb
```

## 核验

`make.py` 默认运行 `verify.py`。`--validate` 还会运行 Khronos 校验器并重新打开 Blender 抽查全部标记与状态改变前后。下面的可选测试用 Three.js 从回环地址加载 GLB，复核每个标记的可见件数、动画长度和代表视图。使用已安装的 Chrome 可将最后一行加上 `--chrome`，并跳过浏览器下载。内存较小时可以只加 `--name Dom_Study`。

```sh
python3 -m pip install playwright pillow
python3 -m playwright install chromium
python3 exchange/review.py
python3 exchange/rebuilt.py downloads/通用模型 build/exchange/models
```

最后一步比较节点和材质描述、网格和动画的原始字节、解码后的颜色样本。不同平台、渲染器和 JPEG 版本可能引起差异。`Dom_Study` 的构件外包框对照原索引，坐标差的最大值约为 3.65 厘米。这个数字只描述网格简化对外包框的影响。量距请优先用 Blender 工程。关于建筑实物的精度，参见[历史说明](../README.md)。

## English

[Download the four self-contained glTF files](https://github.com/g5n-dev/koelner-dom/releases/tag/v0.8.0) with `python3 tools/download.py study models`. In either cathedral file, play one clip at a time. See [the trilingual notes](README.txt) for units, dates and identifiers. To rebuild, install NumPy, Node 22, FFmpeg and jpegtran, run `npm ci --prefix exchange --ignore-scripts` and then `python3 exchange/make.py --validate`. Use a new output path for each build.

## Deutsch

`python3 tools/download.py study models` lädt die vier GLB-Dateien. Beide Dommodelle enthalten zwei getrennte Animationen. Bitte immer nur eine davon abspielen. [Die dreisprachige Anleitung](README.txt) erläutert Zeitmarken, Einheiten und Bauteilnummern. Zum Erstellen sind NumPy, Node 22, FFmpeg und jpegtran erforderlich. Nach `npm ci --prefix exchange --ignore-scripts` erzeugt `python3 exchange/make.py --validate` die vier Modelle und prüft sie.
