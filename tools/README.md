# 下载与验证 · Downloads · Downloads und Prüfung

[预览版 v0.8.0](https://github.com/g5n-dev/koelner-dom/releases/tag/v0.8.0) · [SHA-256](SHA256SUMS.txt) · [文件清单](release.json)

使用 Python 3.10 或更新版本。在仓库根目录运行。先列出包名与文件大小，再按需选取。下载器会校验下载包以及解包后的每个文件。

```sh
python3 tools/download.py --list
python3 tools/download.py master timeline handbook
python3 tools/download.py master timeline handbook --check
```

`all` 选择整套预览资料，`--out` 指定目标目录，`--from-dir` 从已有发行包安装。已有的同名文件若与清单不符，下载器停止并保留本地改动。程序不会自动安装 Blender 扩展。

**English** · Choose package IDs with `--list`. Downloaded archives and installed files are checked against the SHA-256 manifest. Use `--check` for a local audit.

**Deutsch** · `--list` zeigt alle Pakete. Archive und entpackte Dateien werden anhand der SHA-256-Werte geprüft. Mit `--check` lässt sich der vorhandene Bestand kontrollieren.
