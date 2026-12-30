# 工匠习作 · Workshop figures · Werkleute

[返回项目](../README.md) · [南塔吊机](../crane/README.md)

这是四名匿名成年工匠的制作中源码。踏轮工、牵引工和石匠的服装、样貌、姿势为历史情境推演。本预览版的吊机工程使用教学人物，尚未装入这些精细角色。

[头部](visage.py)与[双手](manus.py)的基础几何来自 [Blender Studio Human Base Meshes v1.4.1](https://download.blender.org/demo/asset-bundles/human-base-meshes/) 中 Dan Ulrich 的两件 CC0 网格。仓库只保留两份经处理的网格，见[提取步骤](extract.py)和[来源说明](../NOTICE.txt)。发须、衣料、骨架、眨眼与工具运动分别由此目录下的脚本构建。

坐姿、独脚凳与石工工具参考[纽伦堡市立图书馆，Mendel I，第 70 叶背面，约 1448 年](https://online-service.nuernberg.de/viewer/image/5d64f831-7a9d-47b4-9a01-d6a28f29ad99/145/)。这份异地手稿只提供图像参照。运行 `python3 people/cutting.py` 可查看 23 次落镐的帧号，需要 NumPy。

**English** · Work in progress. The crane film uses simplified teaching figures. The detailed crew are anonymous interpretations, informed in part by a Nuremberg manuscript.

**Deutsch** · Zwischenstand. Im Kranfilm sind vereinfachte Figuren zu sehen. Die detaillierten Figuren sind freie Rekonstruktionen. Eine Nürnberger Handschrift dient als Vergleich.
