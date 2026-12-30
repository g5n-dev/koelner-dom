# 完整的 26 道建模工序

[首页](../README.md) · [图文索引 / English / Deutsch](https://g5n-dev.github.io/koelner-dom/media/text.html#steps) · [营建史](history.md) · [Blender 重建与提取](../blender/README.md)

沿场景 02 的时间轴重建今天的教堂。每一步都列出完成帧、GLB 第二轨的时间、相关函数和核对方法。每个函数名直达 Python 原稿的定义行。要单独拿出本步新增几何，可在 [stagecopy.py](../blender/stagecopy.py) 中使用 `--step` 与 `--only-step`。

下列物体数指这一工序新增的网格对象数。同一对象可能包含完整的窗洞及许多装饰。同一网格也可以实例化多次。影片 A01 和 A28 为引子与结尾，工序 01–26 对应 A02–A27。视频中相机选取的状态可能稍早于完成标记。

[先放线，再立柱](#ch1)　·　[合起拱廊与门廊](#ch2)　·　[从低屋面到交叉塔](#ch3)　·　[在八角层上封顶](#ch4)　·　[把礼仪空间放回建筑](#ch5)

<a id="ch1"></a>

## 01　先放线，再立柱

![先放线，再立柱](../web/portal/art/r11.webp)

<a id="a1"></a>

### 01　场地与零标高

先给整座建筑找准方向。

Blender 1 帧　·　GLB 0 s　·　新增 3 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/1)　·　[A02](https://g5n-dev.github.io/koelner-dom/#study/A02)

**操作**　场景用米作单位。把西立面最西端定在 X = 0，向东取正，向北为 +Y。先搭展台与广场，在车站一侧分两段降下台阶。所有室内标高都从教堂地坪 Z = 0 量起。

**核对**　到场景 09 第 183 帧看十米网格。十字交点在 X = 79.20 米。尺寸标到建筑外缘，展台和行人都在量取范围之外。

[`podium` · 4800](../blender/Koelner_Dom.py#L4800) · [`plaza` · 4816](../blender/Koelner_Dom.py#L4816) · [`layout_drawing` · 6530](../blender/Koelner_Dom.py#L6530)

[手册 146](https://g5n-dev.github.io/koelner-dom/reader/#handbook/146) · [手册 147](https://g5n-dev.github.io/koelner-dom/reader/#handbook/147) · [线稿 V01](https://g5n-dev.github.io/koelner-dom/drawing/#V01) · [2026 年](history.md#y2026) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/1)

<a id="a2"></a>

### 02　基台与石铺地

把十字平面拆成几块地坪。

Blender 73 帧　·　GLB 3 s　·　新增 5 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/2)　·　[A03](https://g5n-dev.github.io/koelner-dom/#study/A03)

**操作**　从西向东排列四片矩形地坪。中间一片向南北伸出形成横厅，最东一片到 X = 116.36 米为止。沿七座小堂外缘依次取点，闭合最后一块多边形铺地。

**核对**　从正上方看地坪与横厅的接缝。基台只铺到墙身附近，西面折角扶壁和东端尖出的石作还会继续向外伸。

[`paving` · 1514](../blender/Koelner_Dom.py#L1514) · [`baseplate` · 1512](../blender/Koelner_Dom.py#L1512) · [`capplan` · 1500](../blender/Koelner_Dom.py#L1500)

[手册 148](https://g5n-dev.github.io/koelner-dom/reader/#handbook/148) · [手册 149](https://g5n-dev.github.io/koelner-dom/reader/#handbook/149) · [线稿 V01](https://g5n-dev.github.io/koelner-dom/drawing/#V01) · [1248 年](history.md#y1248) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/2)

<a id="a3"></a>

### 03　中殿及交叉墩

把圆柱拆成柱心和附柱。

Blender 145 帧　·　GLB 6 s　·　新增 22 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/3)　·　[A04](https://g5n-dev.github.io/koelner-dom/#study/A04)

**操作**　沿轴线两侧 Y = ±7.40 米排柱。把柱脚、柱身和柱头的不同半径连成一条纵剖折线，绕竖轴旋转得到柱心，再环列粗细相间的附柱。中央四墩另加高柱芯，接住交叉部。

**核对**　在平面里放大一个柱脚。四根主附柱分朝四个方向，细柱、环带和柱头叶饰共同形成束柱。改动柱距时同时检查肋拱端点。

[`pier` · 1516](../blender/Koelner_Dom.py#L1516) · [`lathe` · 183](../blender/Koelner_Dom.py#L183) · [`body` · 1774](../blender/Koelner_Dom.py#L1774)

[手册 150](https://g5n-dev.github.io/koelner-dom/reader/#handbook/150) · [手册 151](https://g5n-dev.github.io/koelner-dom/reader/#handbook/151) · [线稿 V01](https://g5n-dev.github.io/koelner-dom/drawing/#V01) · [1300 年](history.md#y1300) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/3)

<a id="a4"></a>

### 04　侧廊与回廊柱网

把两排侧廊转成环廊。

Blender 217 帧　·　GLB 9 s　·　新增 74 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/4)　·　[A05](https://g5n-dev.github.io/koelner-dom/#study/A05)

**操作**　接着在两侧约 15.45 米和 23.03 米处安排次柱与附墙柱。到东端改用两圈折线，内圈半径 7.39 米，外圈约 15.64 米。靠直段的第一跨单独拉长。

**核对**　在 04 场景用 D1 沿中轴走一遍。五廊在纵向平行，东头变成环绕祭坛的通道。回廊弯折处的柱线决定后面每块窗墙的方向。

[`body` · 1774](../blender/Koelner_Dom.py#L1774) · [`pier` · 1516](../blender/Koelner_Dom.py#L1516) · [`off` · 86](../blender/Koelner_Dom.py#L86)

[手册 152](https://g5n-dev.github.io/koelner-dom/reader/#handbook/152) · [手册 153](https://g5n-dev.github.io/koelner-dom/reader/#handbook/153) · [线稿 V01](https://g5n-dev.github.io/koelner-dom/drawing/#V01) · [1265 年](history.md#y1265) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/4)

<a id="a5"></a>

### 05　东端放射礼拜堂

为七座小堂分别定一个局部方向。

Blender 289 帧　·　GLB 12 s　·　新增 55 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/5)　·　[A06](https://g5n-dev.github.io/koelner-dom/#study/A06)

**操作**　取七条朝向，按 30° 递转。每堂用六个角点，内侧接环廊，外侧折成窗墙。靠近直段的首尾两堂裁平西缘。按各段端点求中点、长度与旋角，放入窗、翼墙和小尖塔。

**核对**　外墙几道折角会随光线分别变亮。框选同名窗时留意共享网格，若只想改一堂，先复制为单用户。六分拱壳留到第 10 步。

[`capplan` · 1500](../blender/Koelner_Dom.py#L1500) · [`lower_window` · 1623](../blender/Koelner_Dom.py#L1623) · [`chap_spur` · 1723](../blender/Koelner_Dom.py#L1723)

[手册 154](https://g5n-dev.github.io/koelner-dom/reader/#handbook/154) · [手册 155](https://g5n-dev.github.io/koelner-dom/reader/#handbook/155) · [线稿 V04](https://g5n-dev.github.io/koelner-dom/drawing/#V04) · [1265 年](history.md#y1265) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/5)

<a id="ch2"></a>

## 02　合起拱廊与门廊

![合起拱廊与门廊](../web/portal/art/r16.webp)

<a id="a6"></a>

### 06　侧廊窗墙与外墩

让窗墙真正开孔。

Blender 361 帧　·　GLB 15 s　·　新增 88 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/6)　·　[A07](https://g5n-dev.github.io/koelner-dom/#study/A07)

**操作**　先确定每跨净宽、起拱高度和顶端，再用两段圆弧合成尖拱。分开生成两侧墙垛与上方拱肩，把有窗格的透光面放在石框之后。沿外侧接入扶壁底座和出水兽。

**核对**　从窗孔旁横向移动，前后几层窗线应彼此错开。半跨为 a，起拱线以上的高度为 h 时，两侧圆弧共用半径 R = (a² + h²) / (2a)。

[`arch` · 498](../blender/Koelner_Dom.py#L498) · [`spandrel` · 510](../blender/Koelner_Dom.py#L510) · [`lower_window` · 1623](../blender/Koelner_Dom.py#L1623) · [`abutment` · 1921](../blender/Koelner_Dom.py#L1921)

[手册 156](https://g5n-dev.github.io/koelner-dom/reader/#handbook/156) · [手册 157](https://g5n-dev.github.io/koelner-dom/reader/#handbook/157) · [线稿 V05](https://g5n-dev.github.io/koelner-dom/drawing/#V05) · [1300 年](history.md#y1300) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/6)

<a id="a7"></a>

### 07　大拱廊及三拱廊

把墙面分为拱廊、三拱廊和高窗。

Blender 433 帧　·　GLB 18 s　·　新增 138 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/7)　·　[A08](https://g5n-dev.github.io/koelner-dom/#study/A08)

**操作**　沿柱头连接相邻柱心。在尖拱轮廓上逐道扫出石线脚，用拱肩补足上部墙体。大拱上方排列尺度更细的尖拱和短柱，构成三拱廊，侧面的承肋柱束继续向上。

**核对**　从中殿向侧廊看，最下面的大拱可以通行。上方那道窄廊的节奏更密，名称“三拱廊”不表示每跨只能开三个孔。

[`arcade` · 1557](../blender/Koelner_Dom.py#L1557) · [`triforium` · 1573](../blender/Koelner_Dom.py#L1573) · [`respond` · 1538](../blender/Koelner_Dom.py#L1538)

[手册 158](https://g5n-dev.github.io/koelner-dom/reader/#handbook/158) · [手册 159](https://g5n-dev.github.io/koelner-dom/reader/#handbook/159) · [线稿 V07](https://g5n-dev.github.io/koelner-dom/drawing/#V07) · [1322 年](history.md#y1322) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/7)

<a id="a8"></a>

### 08　横厅基座与门廊

先完成南北横厅的下层。

Blender 505 帧　·　GLB 21 s　·　新增 16 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/8)　·　[A09](https://g5n-dev.github.io/koelner-dom/#study/A09)

**操作**　在交叉部南北各接出四跨，两端以横厅正面封边。将门洞、侧部窗墙和角部支墩绕竖轴转到各自朝向。南北入口共用一组基本尺度，门楣与雕刻层次由各自参数控制。

**核对**　从横厅中轴看两端。门洞与后面的通道要相对，高处给尖拱巨窗和山墙留出净空。此时看到的局部空隙会在第 12 步补齐。

[`transepts` · 2097](../blender/Koelner_Dom.py#L2097) · [`tran_bases` · 2023](../blender/Koelner_Dom.py#L2023) · [`portal` · 860](../blender/Koelner_Dom.py#L860)

[手册 160](https://g5n-dev.github.io/koelner-dom/reader/#handbook/160) · [手册 161](https://g5n-dev.github.io/koelner-dom/reader/#handbook/161) · [线稿 V09](https://g5n-dev.github.io/koelner-dom/drawing/#V09) · [1855 年](history.md#y1855) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/8)

<a id="a9"></a>

### 09　塔脚与西面三门

在厚墙里一层层退进。

Blender 577 帧　·　GLB 24 s　·　新增 53 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/9)　·　[A10](https://g5n-dev.github.io/koelner-dom/#study/A10)

**操作**　用成组的折角扶壁、塔脚巨墩和塔厅拱跨建立双塔底部。按中门、左右侧门分别设跨宽，向里逐层退进门柱与拱券。沿拱弧排列小像，每尊像上再搭一座华盖。

**核对**　在 00 场景用 A4 看南塔下的彼得门，再用 B9 看中门。外墙转角处能看到石线脚与人物的真实厚度。雕像是概括性造型。

[`portal` · 860](../blender/Koelner_Dom.py#L860) · [`archivolt` · 816](../blender/Koelner_Dom.py#L816) · [`effigy` · 747](../blender/Koelner_Dom.py#L747) · [`west` · 1432](../blender/Koelner_Dom.py#L1432)

[手册 162](https://g5n-dev.github.io/koelner-dom/reader/#handbook/162) · [手册 163](https://g5n-dev.github.io/koelner-dom/reader/#handbook/163) · [线稿 V03](https://g5n-dev.github.io/koelner-dom/drawing/#V03) · [1380 年](history.md#y1380) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/9)

<a id="a10"></a>

### 10　侧廊肋架与拱壳

从边拱和对角肋求出拱壳。

Blender 649 帧　·　GLB 27 s　·　新增 70 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/10)　·　[A11](https://g5n-dev.github.io/koelner-dom/#study/A11)

**操作**　矩形跨取四角，回廊用梯形，小堂用六边形。每个角沿弯曲的对角肋升到拱心，边界尖拱与肋线之间再按高度插值成曲面。低区起拱约 12.87 米，顶高约 19.80 米。

**核对**　从上往下看拱壳的脊线，再从侧廊仰看凸出的石肋。曲面与肋条都在同一片网格中，拆分编辑时可按相连部分选择。

[`rectbay` · 1710](../blender/Koelner_Dom.py#L1710) · [`vault` · 1647](../blender/Koelner_Dom.py#L1647) · [`sweep` · 207](../blender/Koelner_Dom.py#L207)

[手册 164](https://g5n-dev.github.io/koelner-dom/reader/#handbook/164) · [手册 165](https://g5n-dev.github.io/koelner-dom/reader/#handbook/165) · [线稿 V08](https://g5n-dev.github.io/koelner-dom/drawing/#V08) · [1265 年](history.md#y1265) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/10)

<a id="a11"></a>

### 11　高侧窗与竖肋

让高侧窗接在柱束上。

Blender 721 帧　·　GLB 30 s　·　新增 95 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/11)　·　[A12](https://g5n-dev.github.io/koelner-dom/#study/A12)

**操作**　把高窗下的承肋柱从三拱廊旁继续升高。每跨按实际长度单独计算窗洞，再把细长竖梃、尖拱、窗头花饰和金属拉条装进石框。不同方向的窗共用图案生成和贴图规则。

**核对**　把相机放在中殿，视线沿柱束上移。最高一层是直接对外采光的高侧窗。想改变颜色时，先分清玻璃材质、贴图和石窗格。

[`respond` · 1538](../blender/Koelner_Dom.py#L1538) · [`clere` · 1602](../blender/Koelner_Dom.py#L1602) · [`window` · 619](../blender/Koelner_Dom.py#L619)

[手册 166](https://g5n-dev.github.io/koelner-dom/reader/#handbook/166) · [手册 167](https://g5n-dev.github.io/koelner-dom/reader/#handbook/167) · [线稿 V07](https://g5n-dev.github.io/koelner-dom/drawing/#V07) · [1322 年](history.md#y1322) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/11)

<a id="a12"></a>

### 12　横厅山墙和角塔

在巨窗上安置透雕山墙。

Blender 793 帧　·　GLB 33 s　·　新增 20 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/12)　·　[A13](https://g5n-dev.github.io/koelner-dom/#study/A13)

**操作**　下部门廊就位后，先立横厅两角的塔柱与梯塔，再把竖向窗组嵌入正中。窗头上方接三角形山墙，在外缘排列叶饰，山墙和角塔之间保留透空。

**核对**　取 A8 正对南横厅。大圆花嵌在尖拱轮廓内。石框和玻璃可分期替换，今天看见的彩色方格比十九世纪的石作晚得多。

[`tran_window` · 2007](../blender/Koelner_Dom.py#L2007) · [`tranframe` · 2040](../blender/Koelner_Dom.py#L2040) · [`tran_crest` · 2075](../blender/Koelner_Dom.py#L2075)

[手册 168](https://g5n-dev.github.io/koelner-dom/reader/#handbook/168) · [手册 169](https://g5n-dev.github.io/koelner-dom/reader/#handbook/169) · [线稿 V06](https://g5n-dev.github.io/koelner-dom/drawing/#V06) · [2007 年](history.md#y2007) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/12)

<a id="ch3"></a>

## 03　从低屋面到交叉塔

![从低屋面到交叉塔](../web/portal/art/r21.webp)

<a id="a13"></a>

### 13　侧廊及环廊屋面

低屋面沿着东端转弯。

Blender 865 帧　·　GLB 36 s　·　新增 11 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/13)　·　[A14](https://g5n-dev.github.io/koelner-dom/#study/A14)

**操作**　沿中殿两侧铺斜屋面，在横厅转角收头。东端以小堂的平面点为基础，逐片接出折面与排水边。北侧祭衣间和附楼同组放入，体量与细部按可见外观概括。

**核对**　从东端略高处观察每片斜面。低屋脊应落在三拱廊以下，避免把高侧窗遮住。附楼屋顶和主堂的连结也能在这个角度看清。

[`lowroof` · 2267](../blender/Koelner_Dom.py#L2267) · [`lowchevet` · 2287](../blender/Koelner_Dom.py#L2287) · [`sacristy` · 3641](../blender/Koelner_Dom.py#L3641)

[手册 170](https://g5n-dev.github.io/koelner-dom/reader/#handbook/170) · [手册 171](https://g5n-dev.github.io/koelner-dom/reader/#handbook/171) · [线稿 V02](https://g5n-dev.github.io/koelner-dom/drawing/#V02) · [1277 年](history.md#y1277) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/13)

<a id="a14"></a>

### 14　高区铁屋架

先架屋顶骨架，给拱顶留出空间。

Blender 937 帧　·　GLB 39 s　·　新增 5 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/14)　·　[A15](https://g5n-dev.github.io/koelner-dom/#study/A15)

**操作**　先做一榀三角桁架。下弦横过两面高墙，斜向杆件接到屋脊，再用竖杆与交叉斜撑分格。沿长堂、横厅与唱诗班分段布置铁架。后殿转角处改用折扇形。塔间段放在第 19 步。

**核对**　在场景 03 的 C3 看拱顶、铁架与铅皮之间的间隔。到场景 13 的 R04 至 R06，对照唱诗班橡木、冷杉、铁架三代构造。连接件为示意。

[`truss` · 2129](../blender/Koelner_Dom.py#L2129) · [`framing` · 2148](../blender/Koelner_Dom.py#L2148) · [`east_frames` · 2382](../blender/Koelner_Dom.py#L2382) · [`east_fan` · 2361](../blender/Koelner_Dom.py#L2361)

[手册 172](https://g5n-dev.github.io/koelner-dom/reader/#handbook/172) · [手册 173](https://g5n-dev.github.io/koelner-dom/reader/#handbook/173) · [线稿 V14](https://g5n-dev.github.io/koelner-dom/drawing/#V14) · [1860 年](history.md#y1860) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/14)

<a id="a15"></a>

### 15　双层飞扶壁

把高墙、过渡墩和外扶壁连成一组。

Blender 1009 帧　·　GLB 42 s　·　新增 228 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/15)　·　[A16](https://g5n-dev.github.io/koelner-dom/#study/A16)

**操作**　给每道长堂扶壁标出高墙、两条侧廊之间和外墙外侧三个点。靠内和靠外各跨一次，每跨分上下两道飞拱。东端各组绕后殿转向，横厅较窄，改成单跨双层。

**核对**　从 A7 沿飞拱看过去。下层靠近高拱的起拱区，上层接近高窗顶。斜拱将侧向作用传向墩体，石作表现用于理解构造，未作受力验算。

[`flyers` · 1972](../blender/Koelner_Dom.py#L1972) · [`flying` · 1874](../blender/Koelner_Dom.py#L1874) · [`stack_pier` · 1937](../blender/Koelner_Dom.py#L1937)

[手册 174](https://g5n-dev.github.io/koelner-dom/reader/#handbook/174) · [手册 175](https://g5n-dev.github.io/koelner-dom/reader/#handbook/175) · [线稿 V08](https://g5n-dev.github.io/koelner-dom/drawing/#V08) · [1300 年](history.md#y1300) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/15)

<a id="a16"></a>

### 16　高区拱顶与拱心石

在屋架下合上高拱顶。

Blender 1081 帧　·　GLB 45 s　·　新增 20 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/16)　·　[A17](https://g5n-dev.github.io/koelner-dom/#study/A17)

**操作**　沿约 31.76 米高的起拱线布置拱脚，把中殿与横厅各跨推到约 43.35 米。狭长跨里，纵拱与横拱的起点和曲线不同。后殿改用放射状肋线，在交点下方放置拱心石。

**核对**　从堂内看，铁屋架被遮在拱壳之上。对比 15 和 16 步的仰视，再打开 03 纵剖看两套结构之间的空隙。拱壳和拱心石同组就位。

[`vault` · 1647](../blender/Koelner_Dom.py#L1647) · [`rectbay` · 1710](../blender/Koelner_Dom.py#L1710) · [`square` · 1712](../blender/Koelner_Dom.py#L1712)

[手册 176](https://g5n-dev.github.io/koelner-dom/reader/#handbook/176) · [手册 177](https://g5n-dev.github.io/koelner-dom/reader/#handbook/177) · [线稿 V09](https://g5n-dev.github.io/koelner-dom/drawing/#V09) · [1863 年](history.md#y1863) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/16)

<a id="a17"></a>

### 17　铅板与屋脊花饰

让两条大屋脊在交叉部相遇。

Blender 1153 帧　·　GLB 48 s　·　新增 6 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/17)　·　[A18](https://g5n-dev.github.io/koelner-dom/#study/A18)

**操作**　沿总轴和横厅各建一条双坡屋面，把长坡拆成板带并抬起接缝。后殿用扇形折面围合。到两条屋脊的交叉区，单独补上四向连接与天沟，最后排入脊饰。

**核对**　对照 14、16、17 步，辨认桁架、拱壳和铅皮三层不同的几何。这里为了看清结构把外皮留到最后，十九世纪真实工序见 1860 年和 1863 年。

[`roof_main` · 2195](../blender/Koelner_Dom.py#L2195) · [`roof_apse` · 2234](../blender/Koelner_Dom.py#L2234) · [`crossing_roof` · 2246](../blender/Koelner_Dom.py#L2246) · [`crest` · 2181](../blender/Koelner_Dom.py#L2181)

[手册 178](https://g5n-dev.github.io/koelner-dom/reader/#handbook/178) · [手册 179](https://g5n-dev.github.io/koelner-dom/reader/#handbook/179) · [线稿 V02](https://g5n-dev.github.io/koelner-dom/drawing/#V02) · [1860 年](history.md#y1860) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/17)

<a id="a18"></a>

### 18　中央交叉塔

在中轴和横轴交点立小塔。

Blender 1225 帧　·　GLB 51 s　·　新增 21 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/18)　·　[A19](https://g5n-dev.github.io/koelner-dom/#study/A19)

**操作**　在 X = 79.20、Y = 0 处排出八只铁鞋，接上拉杆和中心环。向上架斜柱、带木钟架的鼓座、通廊和八片格构梁。塔冠装八尊天使，顶部的镀金星有十九个尖角。

**核对**　在 B6 看 109.12 米高的交叉塔。到场景 13 对照 R08 的铁架、R09 的新哥特式装饰与 R12 的新塔身。R13 与 R14 可见木钟架与四口唱诗钟。

[`iron_foundation` · 2725](../blender/Koelner_Dom.py#L2725) · [`drum_frame` · 2779](../blender/Koelner_Dom.py#L2779) · [`tower_lattice` · 2812](../blender/Koelner_Dom.py#L2812) · [`new_spire` · 2608](../blender/Koelner_Dom.py#L2608) · [`stellated_star` · 2666](../blender/Koelner_Dom.py#L2666)

[手册 180](https://g5n-dev.github.io/koelner-dom/reader/#handbook/180) · [手册 181](https://g5n-dev.github.io/koelner-dom/reader/#handbook/181) · [线稿 V15+V16](https://g5n-dev.github.io/koelner-dom/drawing/#V15+V16) · [1971 年](history.md#y1971) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/18)

<a id="ch4"></a>

## 04　在八角层上封顶

![在八角层上封顶](../web/portal/art/r29.webp)

<a id="a19"></a>

### 19　西立面第二层

补齐两座塔之间的最后几跨。

Blender 1297 帧　·　GLB 54 s　·　新增 61 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/19)　·　[A20](https://g5n-dev.github.io/koelner-dom/#study/A20)

**操作**　接高方塔巨墩、塔内墙与折角扶壁，穿插楼板和楼梯外壳。在两塔中间嵌入西大窗与山墙。同时回补西端塔间的两跨高拱、铁架与屋面，接上已经完成的中殿。

**核对**　用 A2 正投影检查西大窗对中，切到 A6 确认最西两跨与中殿接续。约在 1863 年，隔墙已拆，塔间的体量还留待西面续建。

[`west_middle` · 1148](../blender/Koelner_Dom.py#L1148) · [`west_pediment` · 1161](../blender/Koelner_Dom.py#L1161) · [`west_window_lacing` · 4737](../blender/Koelner_Dom.py#L4737)

[手册 182](https://g5n-dev.github.io/koelner-dom/reader/#handbook/182) · [手册 183](https://g5n-dev.github.io/koelner-dom/reader/#handbook/183) · [线稿 V03](https://g5n-dev.github.io/koelner-dom/drawing/#V03) · [1868 年](history.md#y1868) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/19)

<a id="a20"></a>

### 20　第三层与钟室

把楼梯、钟架和钟体分开。

Blender 1369 帧　·　GLB 57 s　·　新增 41 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/20)　·　[A21](https://g5n-dev.github.io/koelner-dom/#study/A21)

**操作**　继续砌起第三层方塔，加入转角塔墩与石螺旋梯。南塔内先放钟架，再把钟冠、钟腰和外翻的钟唇做成一条径向剖面，旋转成钟。各钟的吊耳与支撑朝向相应的架梁。

**核对**　用 B5 观察钟室。场景 07 中的 1918 年与 1924 年指向同一钟位，先见空架，再见圣彼得大钟。模型没有模拟摇钟和钟声。

[`third_storey` · 1118](../blender/Koelner_Dom.py#L1118) · [`tower_spiral` · 5180](../blender/Koelner_Dom.py#L5180) · [`belltower` · 1324](../blender/Koelner_Dom.py#L1324) · [`bell` · 1353](../blender/Koelner_Dom.py#L1353)

[手册 184](https://g5n-dev.github.io/koelner-dom/reader/#handbook/184) · [手册 185](https://g5n-dev.github.io/koelner-dom/reader/#handbook/185) · [线稿 V11](https://g5n-dev.github.io/koelner-dom/drawing/#V11) · [1924 年](history.md#y1924) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/20)

<a id="a21"></a>

### 21　八角层与扶壁塔簇

把方塔转换成八角形。

Blender 1441 帧　·　GLB 60 s　·　新增 48 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/21)　·　[A22](https://g5n-dev.github.io/koelner-dom/#study/A22)

**操作**　保留方塔四角的扶壁塔簇，在中间设八角平台。将一段钟廊透窗绕竖轴复制八次，再加外附柱、栏杆和内护栅。金属梯绕过中心空隙，分段升到观景层。

**核对**　从 E2 向上看梯段与平台的相交关系。模型按 386 级石梯与 147 级金属梯分组，合计 533 级。分段与北塔的对应做法是示意。

[`bell_face` · 1185](../blender/Koelner_Dom.py#L1185) · [`belfry_forest` · 1205](../blender/Koelner_Dom.py#L1205) · [`upper_platform` · 5198](../blender/Koelner_Dom.py#L5198) · [`steel_stair` · 5222](../blender/Koelner_Dom.py#L5222)

[手册 186](https://g5n-dev.github.io/koelner-dom/reader/#handbook/186) · [手册 187](https://g5n-dev.github.io/koelner-dom/reader/#handbook/187) · [线稿 V10](https://g5n-dev.github.io/koelner-dom/drawing/#V10) · [1876 年](history.md#y1876) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/21)

<a id="a22"></a>

### 22　镂空石肋与花轮

用石肋和中空花轮织出塔冠。

Blender 1513 帧　·　GLB 63 s　·　新增 32 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/22)　·　[A23](https://g5n-dev.github.io/koelner-dom/#study/A23)

**操作**　把塔冠分成八个扇区，高度越大，截面半径越小。沿各扇区边界扫出带线脚的主肋，在肋背插入卷叶。按每层可用净宽缩放窗花，把花轮跨接到两侧肋条。

**核对**　每塔有八件主肋和八组花轮。用 E1 从南塔里面仰望，可以透过孔洞见到天空。若调整收分，主肋和花轮要继续使用同一半径函数。

[`helmrad` · 1225](../blender/Koelner_Dom.py#L1225) · [`helmrib` · 1226](../blender/Koelner_Dom.py#L1226) · [`helmface` · 1248](../blender/Koelner_Dom.py#L1248)

[手册 188](https://g5n-dev.github.io/koelner-dom/reader/#handbook/188) · [手册 189](https://g5n-dev.github.io/koelner-dom/reader/#handbook/189) · [线稿 V10](https://g5n-dev.github.io/koelner-dom/drawing/#V10) · [1880 年](history.md#y1880) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/22)

<a id="a23"></a>

### 23　十字花封顶

把最后四厘米留在塔尖。

Blender 1585 帧　·　GLB 66 s　·　新增 2 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/23)　·　[A24](https://g5n-dev.github.io/koelner-dom/#study/A24)

**操作**　将十字花分成竖向石芯、三层伸臂与向外翻起的叶片。环绕石芯排列长短交错的枝条，再把同一组网格放到两个不同的顶座上，保留南北两塔的标高差。

**核对**　以教堂室内地坪为零，南塔最高点 157.22 米，北塔 157.18 米。透视中几乎看不出这四厘米，核对《构件索引》两件十字花的最高 Z 值即可。

[`capstone` · 1304](../blender/Koelner_Dom.py#L1304) · [`leaf` · 669](../blender/Koelner_Dom.py#L669) · [`west` · 1432](../blender/Koelner_Dom.py#L1432)

[手册 190](https://g5n-dev.github.io/koelner-dom/reader/#handbook/190) · [手册 191](https://g5n-dev.github.io/koelner-dom/reader/#handbook/191) · [线稿 V03](https://g5n-dev.github.io/koelner-dom/drawing/#V03) · [1880 年](history.md#y1880) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/23)

<a id="ch5"></a>

## 05　把礼仪空间放回建筑

![把礼仪空间放回建筑](../web/portal/art/r04.webp)

<a id="a24"></a>

### 24　高祭坛与木雕座

让木雕座席围合高唱诗班。

Blender 1657 帧　·　GLB 69 s　·　新增 182 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/24)　·　[A25](https://g5n-dev.github.io/koelner-dom/#study/A25)

**操作**　先抬高祭坛区，铺阶步和几何镶嵌纹样，再放高祭坛与烛台。沿两侧分排布置 104 个木雕座、端板和隔屏。在柱身前安放彩绘人物与华盖，补入拱肩绘饰。

**核对**　从 B1 顺着座席望向祭坛。每个座位可单选。柱像会在历史场景里被战时护箱遮护，别把它和 25 步装入的侧堂陈设混在一起。

[`stall` · 4219](../blender/Koelner_Dom.py#L4219) · [`high_altar` · 4268](../blender/Koelner_Dom.py#L4268) · [`pillar_icon` · 4126](../blender/Koelner_Dom.py#L4126) · [`mosaic` · 4330](../blender/Koelner_Dom.py#L4330)

[手册 192](https://g5n-dev.github.io/koelner-dom/reader/#handbook/192) · [手册 193](https://g5n-dev.github.io/koelner-dom/reader/#handbook/193) · [线稿 V07](https://g5n-dev.github.io/koelner-dom/drawing/#V07) · [1322 年](history.md#y1322) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/24)

<a id="a25"></a>

### 25　彩雕与堂内陈设

把圣龛做成一座微型教堂。

Blender 1729 帧　·　GLB 72 s　·　新增 168 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/25)　·　[A26](https://g5n-dev.github.io/koelner-dom/#study/A26)

**操作**　圣龛下层并列，上层架在两者中间。用小拱券划开立面，在每一格内布置金像、细柱与宝石，外加展示架。再放入长椅、侧祭台、墓葬与盖罗十字架等陈设。

**核对**　在 B2 看金龛，再到 K5 对照迁移前后的轴线小堂。圣龛、龛室、铁栅和今天的展架分别建模，不能当成一件永久固定的物体。

[`shrine` · 4014](../blender/Koelner_Dom.py#L4014) · [`gold_elevation` · 3942](../blender/Koelner_Dom.py#L3942) · [`pedestal` · 4035](../blender/Koelner_Dom.py#L4035) · [`gero_cross` · 4400](../blender/Koelner_Dom.py#L4400)

[手册 194](https://g5n-dev.github.io/koelner-dom/reader/#handbook/194) · [手册 195](https://g5n-dev.github.io/koelner-dom/reader/#handbook/195) · [线稿 V07](https://g5n-dev.github.io/koelner-dom/drawing/#V07) · [1973 年](history.md#y1973) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/25)

<a id="a26"></a>

### 26　管风琴与广场比例

用管风琴和行人校准尺度感。

Blender 1801 帧　·　GLB 75 s　·　新增 196 件　·　[三维视图](https://g5n-dev.github.io/koelner-dom/guide/#step/26)　·　[A27](https://g5n-dev.github.io/koelner-dom/#study/A27)

**操作**　沿北侧高处安装燕巢式管风琴，按音管分组调整管径与长度，补入悬挂灯具。在广场布置座凳、灯杆、树和行人。人物的姿态、衣色和朝向来自固定随机种子。

**核对**　先从 B3 看琴体与拱廊的相对尺度，再回到 A1 看广场的 106 个人物。完成状态与 00 场景的建筑和陈设相同。历史场景另有维修脚手架。

[`nestorgan` · 4544](../blender/Koelner_Dom.py#L4544) · [`organ_pipes` · 4524](../blender/Koelner_Dom.py#L4524) · [`casual_person` · 4927](../blender/Koelner_Dom.py#L4927) · [`site` · 5001](../blender/Koelner_Dom.py#L5001)

[手册 196](https://g5n-dev.github.io/koelner-dom/reader/#handbook/196) · [手册 197](https://g5n-dev.github.io/koelner-dom/reader/#handbook/197) · [线稿 V07](https://g5n-dev.github.io/koelner-dom/drawing/#V07) · [1998 年](history.md#y1998) · [看分步演示](https://g5n-dev.github.io/koelner-dom/#build/26)
