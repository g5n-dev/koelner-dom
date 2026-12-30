<!doctype html><html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=2,viewport-fit=cover">
<meta name="theme-color" content="#111f28">
<title>时光全景 · 科隆大教堂</title>
<style>__FONT__
__STYLE__</style>
</head>
<body>
<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" width="0" height="0" style="position:absolute">
 <defs>
 <symbol id="i-rose" viewBox="-25 -25 50 50"><g stroke-width="1.3">
 <circle r="23"/><circle r="19.8"/><circle r="4.25"/>
 <path id="petal" d="M-2.8-3.3 C-8-12-4-16 0-19 C4-16 8-12 2.8-3.3 L0-8.4Z"/>
 <use href="#petal" transform="rotate(45)"/><use href="#petal" transform="rotate(90)"/><use href="#petal" transform="rotate(135)"/><use href="#petal" transform="rotate(180)"/><use href="#petal" transform="rotate(225)"/><use href="#petal" transform="rotate(270)"/><use href="#petal" transform="rotate(315)"/>
 </g></symbol>
 <symbol id="i-map" viewBox="0 0 24 24"><path d="M2 5l6-2 8 2 6-2v16l-6 2-8-2-6 2zm6-2v16m8-14v16"/></symbol>
 <symbol id="i-compare" viewBox="0 0 24 24"><path d="M12 2v20M8 5H3v14h5M16 5h5v14h-5M9 12H4m3-3-3 3 3 3m8-3h5m-3-3 3 3-3 3"/></symbol>
 <symbol id="i-box" viewBox="0 0 24 24"><path d="m12 2 9 5v10l-9 5-9-5V7zm-9 5 9 5 9-5m-9 5v10"/><path d="m7.5 4.5 9 5" opacity=".67"/></symbol>
 <symbol id="i-notes" viewBox="0 0 24 24"><path d="M12 20Q8 17 2 18V4q6-1 10 2 4-3 10-2v14q-6-1-10 2Zm0-14v14M5 8q2-.4 4 1M5 12q2-.4 4 1m6-4q2-1.4 4-1m-4 5q2-1.4 4-1"/></symbol>
 <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v.5" stroke-width="2.2"/></symbol>
 <symbol id="i-clean" viewBox="0 0 24 24"><path d="M2 12q10-15 20 0-10 15-20 0ZM10 12a2 2 0 1 1 0 .01"/></symbol>
 <symbol id="i-pause" viewBox="0 0 24 24"><path d="M8 5v14m8-14v14" stroke-width="3.4"/></symbol>
 <symbol id="i-play" viewBox="0 0 24 24"><path d="M6 4.1v15.8L20 12Z" fill="currentColor"/></symbol>
 <symbol id="i-cross" viewBox="0 0 24 24"><circle cx="12" cy="12" r="7"/><path d="M2 12h5m10 0h5M12 2v5m0 10v5"/></symbol>
 <symbol id="i-close" viewBox="0 0 24 24"><path d="M5 5l14 14M5 19 19 5"/></symbol>
 <symbol id="i-left" viewBox="0 0 24 24"><path d="m15.6 4.5-8 7.5 8 7.5"/></symbol>
 <symbol id="i-right" viewBox="0 0 24 24"><path d="m8.4 4.5 8 7.5-8 7.5"/></symbol>
 <symbol id="i-next" viewBox="0 0 24 24"><path d="M3 12h17m-6-6 6 6-6 6"/></symbol>
 <symbol id="i-turn" viewBox="0 0 24 24"><path d="M8 3a9 9 0 1 1-4 13M3 9l5-6v6"/></symbol>
 <symbol id="i-size" viewBox="0 0 24 24"><path d="M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6"/></symbol>
 <symbol id="i-plus" viewBox="0 0 24 24"><path d="M5 12h14M12 5v14"/></symbol>
 <symbol id="i-minus" viewBox="0 0 24 24"><path d="M5 12h14"/></symbol>
 <symbol id="i-up" viewBox="0 0 24 24"><path d="M6 18 18 6M7.5 6H18v10.5"/></symbol>
 <symbol id="i-save" viewBox="0 0 24 24"><path d="M12 2v13m-5-5 5 5 5-5m-14 6v5h18v-5"/></symbol>
 <symbol id="i-undo" viewBox="0 0 24 24"><path d="M4 10h10a5 5 0 0 1 0 10h-4M4 10l6-6M4 10l6 6"/></symbol>
 <symbol id="i-ruler" viewBox="0 0 24 24"><path d="M2 16 16 2l6 6L8 22zM7 11l3 3m1-7 3 3m1-7 3 3M4 14l3 3"/></symbol>
 <symbol id="i-check" viewBox="0 0 24 24"><path d="m4 12 5 5L20 6"/></symbol>
 <symbol id="i-swap" viewBox="0 0 24 24"><path d="m15 3 5 5H3m6 13-5-5h17"/></symbol>
 <symbol id="i-search" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7.1"/><path d="m15 15 6 6"/></symbol>
 <symbol id="i-pins" viewBox="0 0 24 24"><path d="M20 10q0 4-8 12-8-8-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="2.8"/></symbol>
 </defs>
</svg>
<main id="page">
<div id="world">
 <canvas id="pan" tabindex="0" aria-label="可旋转的建筑全景。拖动、方向键转身，滚轮或双指缩放。点击查构件。"></canvas>
 <div id="dimmer"></div>
 <svg id="lineOverlay" aria-hidden="true"></svg>
 <div id="points"></div>
 <div id="grip" hidden data-capture><button id="handle" role="slider" aria-label="拖动对比线" aria-valuemin="3" aria-valuemax="97" aria-valuenow="50">__compare__</button></div>
 <div id="compinfo" hidden>
  <button class="stampl" id="ca" aria-label="选择左侧的年代"></button>
  <button id="swap" title="交换左右" aria-label="交换左右">__swap__</button>
  <button class="stampr" id="cb" aria-label="选择右侧的年代"></button>
 </div>
 <div id="lozenge" hidden></div>
 <div id="busy" role="status"><span></span>正在进入全景</div>
 <div id="error" hidden role="alert"></div>
</div>
<header id="head">
  <button class="brand" aria-label="科隆大教堂全景导言" data-do="info">__rose__<span><b>KÖLNER DOM</b><small>科隆大教堂　时光全景</small></span></button>
  <nav class="controls" id="modes">
   <button data-do="browse" title="选择位置与年代 [M]">__map__<span>换位置</span></button>
   <button data-do="compare" title="同机位切换对照 [C]">__compare__<span>年代对照</span></button>
   <button data-do="pick" title="查看构件和两点距离 [I]">__box__<span>查构件</span></button>
   <button data-do="notes" title="这段历史的图文与资料 [H]">__notes__<span>读历史</span></button>
  </nav>
  <nav class="controls isicons">
    <button class="ico" data-do="clean" title="隐藏界面 [V]" aria-label="隐藏界面">__clean__</button>
    <button class="ico" data-do="full" title="进入或退出全屏 [F]" aria-label="进入或退出全屏">__size__</button>
    <button class="ico" data-do="info" title="使用说明与全景下载" aria-label="使用说明与全景下载">__info__</button>
  </nav>
</header>
<div id="callout" hidden></div>
<section id="subject">
 <button id="where" data-do="browse" title="更换观察位置"></button>
 <h1></h1>
 <button id="subjectNote" data-do="notes"></button>
 <div id="turns"></div>
</section>
<aside class="hud" id="lensTools" aria-label="相机工具">
 <button id="compass" data-do="north" aria-label="转向正北" title="转向正北">
  <svg viewBox="-24 -24 48 48"><g id="needle"><path d="M0-14 4.6 7 0 4-4.6 7z"/><path d="M0 4 4.6 7 0 15 -4.6 7z" opacity=".5"/></g><circle r="20"/></svg>
  <span id="bearing">东</span>
 </button>
 <div class="controls stacked">
   <button class="ico" data-do="plus" title="放大 [+]" aria-label="放大">__plus__</button>
   <button class="ico" data-do="minus" title="缩小 [−]" aria-label="缩小">__minus__</button>
   <button class="ico" data-do="reset" title="复位 [R]" aria-label="视角复位">__cross__</button>
   <button class="ico" data-do="rotate" title="缓慢环视" aria-label="缓慢环视">__turn__</button>
 </div>
</aside>
<button id="plan" data-do="browse" title="打开全图"></button>
<footer id="bottom">
 <div id="strip">
   <div id="stripTitle"></div>
   <div id="years"></div>
 </div>
 <div id="bottomActions">
  <button data-do="tour" id="tourBtn" title="按年代游览各视点">__play__<span>循年漫游</span></button>
  <div class="controls mini">
   <button class="ico" data-do="prev" title="上一站" aria-label="上一站">__left__</button>
   <button class="ico" data-do="next" title="下一站" aria-label="下一站">__right__</button>
  </div>
 </div>
</footer>
<div id="player" hidden></div>
<div id="toast" role="status" aria-live="polite"></div>
<button id="returnBtn" data-do="clean" title="显示界面" aria-label="显示界面" hidden>__clean__</button>
<aside id="drawer" aria-label="观察记录" hidden><div class="dhead"><span id="drawerTitle"></span><button class="ico" data-do="close" title="关闭 [Esc]" aria-label="关闭">__close__</button></div>
 <div class="scroll" id="drawerBody"></div>
</aside>
<div id="shade" hidden></div>
<section id="catalog" role="dialog" aria-label="全景地图与位置目录" aria-modal="true" hidden>
 <div class="dhead"><span>__map__ 选择观察位置</span><button class="ico" data-do="close" title="关闭 [Esc]" aria-label="关闭">__close__</button></div>
 <div id="catLayout">
  <div id="maps"></div>
  <div id="catRight"><div id="finder"></div><div id="stations" class="scroll"></div></div>
 </div>
</section>
</main>
<noscript>请在启用 JavaScript 的浏览器中打开本地文件，保留同级的“全景数据”文件夹。</noscript>
<script>
const DATA=__DATA__
</script><script>
__LENS__
</script><script>
__APP__
</script></body></html>
