COLOGNE CATHEDRAL   /   KÖLNER DOM                                 v1.0.0
An architectural history in Blender                                       313–2026
══════════════════════════════════════════════════════════════════════════

Start with 打开这里.html and select English in the header. The portal, film
captions, historical summaries and crane study are available in three languages.
The books and most of the specialist viewers use Chinese. The illustrated
index 镜头档案/text.html works without JavaScript. Open 镜头档案/stages.webp
for a short sequence of 21 views from the same point.

The archive works offline once all packages are installed. External references
and GitHub require a connection. Keep the original folder and file names.
The web interfaces work best in a desktop browser with WebGL.

FILMS

  04:15    科隆大教堂_营建史.mp4        55 shots · 14 chapters
           Follow the building from Roman Cologne through the Old Cathedral,
           the long pause in construction, completion, war and conservation.
  01:52    科隆大教堂_分步装配.mp4      28 shots · 26 modelling operations
           A contemporary sequence for building the model of today's church.
  00:42    科隆大教堂_南塔吊运.mp4      12 shots · one continuous lift
           Follow a stone from the ground, past the workers, onto the wall.

All three films run at 24 fps, 2560 × 1440, with Chinese titles and instrumental
music. There is no narration. English and German subtitles are available in
重建与索引. The film atlas links the two longer reels to matched clay renders,
cameras, written sources and objects. Try H16, H20 or H34. Find G1661 for the
shrine in the Old Cathedral, G1763 for the maintenance scaffold, and K040 for
the stone in the crane exhibit. Each G number identifies a Blender object,
which can comprise many stones.

EXPERIMENTS

  In 科隆大教堂_时光全景.html, choose station C. Look west in 1322, 1449 and
  1863. Notice what happens to the wall blocking the view from the choir.
  There are 76 full-sphere 8K views from 22 stations. Keep 全景数据 next to the
  page. The tools show model distances. Narrow edges can select a neighbour.

  Explore 科隆大教堂_互动导览.html and open 矢量图纸/index.html to compare the
  south elevation in 1525 and 1880. The A1 drawings include SVG and DXF files.
  Find Peter’s keys in 科隆大教堂_柱像图鉴.html. Open the casing of the crane
  in 科隆大教堂_南塔吊机.html and trace the path of the rope.

BLENDER 5.2 LTS

  Koelner_Dom_Master.blend   17 scenes with detailed choir sculptures
  Koelner_Dom.blend          14 scenes, smaller and used in the handbook
  Koelner_Dom_Kran.blend     Standalone crane, exterior and cutaway
  Koelner_Dom_Edit.blend     Video editing timelines for both longer films

  Koelner_Dom_Navigator.zip  Optional offline Blender panel. Drag the intact
     ZIP into Blender and confirm installation. Press N in the 3D viewport,
     choose Dom and EN. Try 1525, then G1787 for the temporary roof. S14 and
     A15 point to the iron roof and the film shot. Intermediate dates use
     proportional frames. Search K040 in the crane project for the block.
     Leave Local View before switching between scenes.

Choose the scene at the top of the window. Set the frame on the timeline.
Numpad 0 toggles the camera. Start in solid mode. No add-ons or auto-run
scripts are required for the models. One unit is one metre. Positive X points
east, positive Y north, positive Z up.

  00 Today without the scaffold. 01 History. 07 Close views of the same dates.
     Try frames 193 (873), 673 (1248), 1057 (1322), 1441 (c. 1525), 2017 (1842),
     2785 (1880), 2817 (1883), 3457 (1945) and 4513 (2026). Spacing is uneven.
  02 Model assembly. Frame 937 shows the iron roof frame after step 14.
  03 Long section. 04 Plan. 05 Dusk. 06 Study of the façade drawing Riss F.
  08 History cameras, frames 1–6120. 09 Assembly cameras, frames 1–2688.
  10 Building phases. 11 Exploded view. 12 Cross sections and tower ascent.
  13 Roof structures. Compare oak, fir and iron at frames 217, 289 and 361.
  14 Detailed figures. Peter at 505, harp at 457. 15 Assembly of Peter from
     ten groups over frames 1–321. Compare stone, gold and colour at 361,
     409 and 457. 16 The figures in their original architectural setting.

In the separate editing file, scenes 01 and 02 correspond to the two films.
Keep 剪辑素材 and the two Chinese-named films together with the project.
Channel 1 reads the music from the respective finished film. Use just one of
channels 3–6 for original titles or editable Chinese, English or German text.
The crane has 1009 poses. Its film shows frames 1–1008.

PORTABLE EDITION

  通用模型/Dom_Study.glb is the compact model. Dom.glb contains more detail.
  Play just one animation at a time. History lasts 190 s, modelling 77 s.
  Try 60 and 116 seconds in the first. The portable models use Y up.
  The crane is available as Kran.glb and Kran_Open.glb.

  Browse the two books in 阅览室/index.html. Use the original PDFs for printing.
  科隆大教堂_营建史与建模手册.pdf, 235 pages. History begins on p. 10, modelling
  on p. 144. The roof is on pp. 172–173. There are 95 sources in the index.
  科隆大教堂_建筑图集_A2.pdf, 24 A2 plates. High resolution PNGs are in
  建筑图像 and 精雕选图. Scripts, CSV tables and subtitles are in 重建与索引.

  Source     https://github.com/g5n-dev/koelner-dom
  Online     https://g5n-dev.github.io/koelner-dom/?lang=en
  Install    python3 tools/download.py all
  Verify     python3 tools/download.py all --check --out "path-to-this-folder"

The installer restores the original file names needed for local links.
Dates can stand for whole periods. Early structures, construction sites,
workers, glazing, patterns and some damage are interpretations. The twin
treadwheels are a hypothesis. The study cannot replace surveys or engineering
analysis. For licences and credits see 授权说明.
