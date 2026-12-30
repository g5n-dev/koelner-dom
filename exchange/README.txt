科隆大教堂  ·  通用三维模型
Kölner Dom  /  Portable models  /  Modelle für den Austausch
─────────────────────────────────────────────────────────────

01    先看哪个文件

  Dom_Study.glb      轻量教堂，适合熟悉整体与两条动画。单独下载。
  Dom.glb            精雕工程的通用版，展开后的模型很大。建议用桌面设备。
  Kran.glb           南塔木吊机、踏轮工与牵引工、石钳与石料，42 秒机械动作。
  Kran_Open.glb      同一个动作，移开 6 组遮挡视线的构件，便于检查。

单文件 GLB，贴图已嵌入。载入时建议开启环境光和阴影。若教堂停在今天的外观，
请到播放器里手动选择一条动画。不要混播两条时间线。软件如果没显示动画，
可使用项目附带的网页导览或 Blender 工程。教堂动画以整座建筑的构件显隐为主。
靠近雕像时请优先使用 Blender 精雕工程与《柱像图鉴》。

02    同一秒的两种含义

  01 · Baugeschichte      从 313 年至 2026 年，190 秒，48 个节点
  02 · Aufbau             现代建模的 26 道工序，77 秒

历史轨从早期遗址开始。同一段时长可能跨过数百年，也可能只前进几年。
跳到 28 秒看 1248 年的奠基，44 秒看 1322 年的高唱诗班。
60 秒是停建时期，低屋顶夹在高耸的东端与未完成的双塔之间。
116 秒到 1880 年。188 秒能看到南横厅外的维修架。
在装配轨道，39 秒看高区铁屋架，63 秒看开放的石塔冠，75 秒看全貌。
历史轨末尾比装配轨多出一座工地维修架。无穷远摄影地面在两轨中都省去。

03    查一件物体

在 GLB 节点 extras.id 读取编号，如 1787。构件对照.csv 中的 G1787 是同一物体。
在首页或互动导览搜索 G1787，可定位南横厅的临时棚顶。导览的 OBJ 编号只用于
它自己的网格顺序。时间标记.csv 提供对应手册页、原工程帧号和导览锚点。
构件对照.csv 最末一列按构件在 83 张对照图中的可见像素数排序。
没有出镜的物体仍有导览入口。装配列留空表示该构件只在历史场景中出现。

04    交换时的取舍

单位为米，GLB 的 X、Y、Z 对应 Blender 的 X、Z、−Y。X 向东，Y 向上，Z 向南。
动画时间从 0 秒开始。Blender 工程的 F 帧对应第 (F − 1) / 24 秒。
每秒 24 帧。切到 1525 年请用 01 的第 1441 帧。成片使用另一套镜头时间码。
建筑采用阶跃缩放控制可见性。零缩放的历史物件应保持隐藏。吊机使用逐帧的
平移、四元数和缩放。时间线总长 42 秒，第 1009 帧给出最后的检查姿态。
玻璃在不同渲染器上按近似亮度显示。石材、木纹与织锦重采样自原材质。
通用版省去了现场灯光、相机与程序着色器。轻量版进一步简化了网格和贴图。
请以 Blender 版检查尺寸。历史场地、早期形态、部分装饰与吊运操作均含推演。
模型用于观看与研究，实际修缮或结构判断请使用测绘及工程资料。

─────────────────────────────────────────────────────────────

English

Dom.glb is the detailed exchange model. Dom_Study.glb is a smaller, separate
download. Each has two independent clips. Play one at a time with no crossfade.
The unanimated pose shows the finished monument without the repair scaffold.

  01 · Baugeschichte    190 s. Historical sequence, 48 reference dates.
      28 s     1248     Foundation of the Gothic cathedral
      44 s     1322     Consecration of the high choir
      60 s     c.1525   Low roofs and the unfinished south tower
     116 s     1880     Both spires completed
     188 s     2026     The conservation site
  02 · Aufbau            77 s. Modelling sequence, 26 stages.
      39 s     Iron roof frame
      63 s     Openwork spires
      75 s     Completed assembly

The architecture uses STEP scale keys. Keep zero-scaled historical parts
hidden. The two tracks are separate from the edited films. One metre per unit.
The Y axis points up. East is +X, south is +Z. Frame F in Blender corresponds
to (F − 1) / 24 seconds. See 时间标记.csv for seconds, frames and book pages.
A numeric node extras.id such as 1787 is G1787 in 构件对照.csv and on the portal.
The table also lists each object’s Blender name and the registered film stills.

Kran.glb shows two treadwheel workers and a worker hauling the guide line.
Kran_Open.glb opens the housing and front bracing to reveal the mechanism.
Both run 42 seconds at 24 fps with 1009 samples including the end pose.
The rigging, platform and pace are interpretive. Lighting and material effects
vary between viewers. Use the original .blend for surface detail and lighting.
These studies contain historical hypotheses and are unsuitable for engineering.

─────────────────────────────────────────────────────────────

Deutsch

Dom.glb enthält die Detailfassung. Dom_Study.glb ist als kleinere Datei separat
erhältlich. Beide haben zwei unabhängige Animationen. Bitte immer nur eine
Sequenz abspielen und die Überblendung ausschalten. Die Grundstellung zeigt
den heutigen Dom ohne das Arbeitsgerüst. Eine Einheit entspricht einem Meter.
+X weist nach Osten, +Y nach oben, +Z nach Süden.

01 · Baugeschichte führt in 190 Sekunden durch 48 Zeitstufen. Der Zeitmaßstab
wechselt. Bei 28 s liegt die Grundsteinlegung von 1248, bei 44 s die Chorweihe
von 1322. Bei 60 s sieht man die niedrigen Dächer um 1525, bei 116 s den
Vollendungszustand von 1880 und bei 188 s das Gerüst der Dombauhütte.
02 · Aufbau zeigt 26 Arbeitsschritte am Modell in 77 Sekunden. Bei 39 s
erscheint das eiserne Dachwerk, bei 63 s die durchbrochenen Turmhelme.

Die Sichtbarkeit wird durch stufenweise Skalierung gesteuert. Objekte mit
Skalierung null bleiben ausgeblendet. Bild F entspricht (F − 1) / 24 Sekunden.
Die Schnittfassungen der Filme haben eigene Zeitcodes. Die Datei 时间标记.csv
verbindet Zeiten und Buchseiten. Die Kennung extras.id 1787 entspricht G1787
in der Datei 构件对照.csv und in der Suche des Portals.

Kran.glb zeigt den Kran am Südturm und drei Arbeiter. In Kran_Open.glb geben
geöffnete Verkleidung und Streben den Blick auf die Mechanik frei.
Die 1009 Stellungen einschließlich der Endstellung ergeben 42 Sekunden.
Die Rekonstruktion enthält Annahmen. Für die ursprüngliche Beleuchtung und
die prozeduralen Materialien bitte die Blender-Dateien verwenden.
Für technische Entscheidungen sind Vermessungen und Fachgutachten erforderlich.
