# 24 张矢量图纸

打开 [V19 · 1525 年的南立面](https://g5n-dev.github.io/koelner-dom/drawing/#V19)，按 **C**，选择 V23。拖动分界线，观察穿过几个世纪的吊机在 1880 年那张图上对应哪一层。V13 和 V14 是另一组可对齐的图。它们显示东部唱诗班上方的木屋架和铁屋架。

## 读图

| 图号 | 内容 |
| --- | --- |
| V01、V02 | 地坪与柱网、屋顶平面 |
| V03–V06 | 西、东、南、北四个立面 |
| V07–V10 | 纵剖，长堂、横厅和西塔的横剖 |
| V11、V12 | 南塔钟室和螺旋梯 |
| V13–V16 | 东部屋架、交叉塔铁骨和外覆层 |
| V17–V24 | 与 V05 对齐的 1164、1322、1525、1842、1863、1876、1880、1945 年南立面 |

在图板上按 **/** 查块名，按 **L** 开关图层，按 **R** 取两个点量投影距离。默认吸附，按住 Alt 暂停吸附。按 F 看全图。点击一根线可以定位它所属的物体。例如 [V01_P0001](https://g5n-dev.github.io/koelner-dom/drawing/#V01/P0001) 指向中央门廊。相同的键也出现在 SVG 组号、DXF 块名和 `图纸与构件.csv` 中。这个编号只在一张图内有效。跨图请使用物体名和原型字段。

每张 SVG 有 841 × 594 毫米的完整 A1 图幅，横竖方向按内容确定。保留原纸张尺寸打印，核对图上标尺。文字已转为矢量轮廓。DXF 采用 AutoCAD 2010、米、1∶1 的二维模型空间。图层名末尾的 `CUT`、`PROFILE`、`CREASE` 和 `MATERIAL` 分别表示剖切、外轮廓、折角和异材相接的界线。与两套文件配套的[读图说明](guide.zh.txt)也可以离线使用。

## 用下载包复核

以下例子从仓库根目录运行。Python 3.12、ezdxf 1.4.5、fontTools 4.69.1 已实测。

```sh
python3 tools/download.py cad
python3 -m pip install ezdxf==1.4.5 fonttools==4.69.1
python3 drawings/audit.py --dxf V13 V14
python3 drawings/audit.py --dxf --out build-check.json
```

第一条校验核对两张屋架图，第二条核对全套。程序直接读取下载包，重组每张图的压缩线稿，按图层、图块、线形、坐标逐项对读 SVG、CSV 与 DXF。省略 `--dxf` 可只核对 SVG 和 CSV。详见[发行版报告](../evidence/drawings.json)。

如果只改图框、字型或 CAD 图层，可以直接使用下载包里的线，无需再次计算遮挡。

```sh
python3 web/build.py --only drawing --out build/plot
python3 drawings/sheet.py --input build/plot/drawing/lines --out build/new/SVG V19 V23
python3 drawings/exchange.py --input build/plot/drawing/lines --out build/new/DXF V19 V23
```

## 从 Blender 重新投影

标准版是图纸的几何依据。先运行 `python3 build.py --model base`，或者把命令中的工程路径改成已经下载的标准版。要求支持 C++17 的编译器和小端平台。下列 `blender` 可以替换为应用程序的完整路径。请为重建使用一个新目录。

```sh
mkdir -p build/cad
blender -b --factory-startup --disable-autoexec build/models/Koelner_Dom.blend \
  --python-exit-code 1 -P web/guide/export.py -- --out build/cad/geo
c++ -O3 -ffp-contract=off -std=c++17 drawings/visibility.cpp -o build/cad/visibility
python3 drawings/test.py build/cad/visibility
python3 drawings/project.py --geo build/cad/geo --out build/cad/views --bin build/cad/visibility
python3 drawings/stitch.py --input build/cad/views --out build/cad/data
```

先看一张图时可以在 `project.py`、`stitch.py` 和两条制图命令后都加 `V19`。目录表和网页需要完整的 24 张。以下步骤会生成一套可以在本地使用的图板。

```sh
LIB=build/cad/library
DST="$LIB/矢量图纸"
python3 drawings/sheet.py --input build/cad/data --out "$DST/SVG"
python3 drawings/exchange.py --input build/cad/data --out "$DST/DXF"
python3 drawings/exchange.py --input build/cad/data --out "$DST/DXF" --catalogue "$DST/图纸与构件.csv"
python3 web/drawing/build.py --input build/cad/data --out "$DST"
cp drawings/guide.zh.txt "$DST/读图说明.txt"
python3 drawings/audit.py --library "$LIB" --dxf
```

## 取线方法与局限

[project.py](project.py) 规定视轴、图界、切面和比例。[visibility.cpp](visibility.cpp) 沿固定视轴取可见线段，每毫米纸面默认取 15 个遮挡样本，折线的夹角阈值为 38°。[stitch.py](stitch.py) 以模型中 0.1 毫米为存储步长去重和接线，只连接同一物体、同一笔类的线段。完整图集含 4,789 个图块、2,736,530 条单线或折线、4,873,512 个线段。

图层开关只改变已经取出的线条。关闭前景图层，原来被挡住的线仍然缺失。斜杆在投影上会缩短。细线、省略的装饰、复原假设、表面相接处的遮挡判断都会影响读数。存储分辨率不代表现场精度。图纸供教学和研究使用。

## English

[Open the drawing table](https://g5n-dev.github.io/koelner-dom/drawing/?lang=en#V19). Press **C** and choose V23 to compare 1525 and 1880. Each sheet has a self-contained A1 SVG, a model-space DXF in metres and a CSV block index. Run `python3 drawings/audit.py --dxf` to check all 24 against the offline viewer. The dimensions refer to the reconstruction.

## Deutsch

[Zum Zeichentisch](https://g5n-dev.github.io/koelner-dom/drawing/?lang=de#V19). Mit **C** und V23 lassen sich die Zustände von 1525 und 1880 vergleichen. Zu jedem Blatt gehören eine A1-SVG, eine DXF im Modellbereich in Metern und ein Blockverzeichnis als CSV. `python3 drawings/audit.py --dxf` prüft alle 24 Blätter gegen die Offline-Darstellung. Die Maße beziehen sich auf das Modell.
