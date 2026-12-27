# AutoTagger · 音乐元数据工坊 v1.5.1

AutoTagger 是一个完全独立、本地运行的音乐元数据刮削与标签编辑工具：自动识别歌名、歌手、专辑、年份、作词、作曲、封面和歌词，写入音频内嵌标签，并可按规则重命名、整理歌曲文件、导出封面和 LRC 歌词。

- 平台：**Windows 10 / 11（x64）**。
- 版本形态：**只提供 Windows 便携版**，不提供安装版、macOS 或 Linux 版本。
- 开源协议：**GPL-3.0-only**，详见 `LICENSE` 与 `THIRD_PARTY_NOTICES.md`。
- 作者邮箱：**z18126222832@iCloud.com**（软件内“帮助 → 有问题？请发邮件”可一键复制邮箱地址）。

![AutoTagger](assets/AutoTagger.png)

## 下载与使用

发布包在 GitHub 的 **Releases** 页面下载：

| 系统 | 下载文件 | 使用方式 |
| --- | --- | --- |
| Windows 10/11 x64 | `AutoTagger-v1.5.1-portable-win.exe` | 单文件便携版，双击即可运行，无需安装。 |

另提供 `AutoTagger-v1.5.1-source.zip` 源码包和 `AutoTagger-v1.5.1-docs.docx` 使用说明文档。

## 默认设置（v1.5.1）

- **写入音频标签**：开启。
- **内嵌封面**：开启。
- **封面单独保存**：开启，默认在音乐根目录生成 `picture` 文件夹保存封面（无需手动指定文件夹名）。
- **LRC 歌词另存文件**：开启；默认（不整理歌曲时）保存在音乐根目录的 `lyrics` 文件夹，同样无需手动指定文件夹名。
- **覆盖封面保存**：开启。
- **覆盖歌词保存**：开启。
- **重命名与整理**：默认不整理歌曲文件（`none`）；重命名默认开启，格式为 `歌曲名 - 歌手`。
- **歌词来源 / 翻译 / 简繁转换等选项**：保持原样（歌词下载四个来源全部开启；默认不翻译；简体转换 `none`；UTF-8 保存）。

## 歌曲文件整理规则

“重命名与整理”指的是**歌曲文件整理**（不是歌词整理）：

1. **默认不整理**：歌曲保留在原目录，只按 `歌曲名 - 歌手` 重命名；封面单独保存在歌曲所在目录的 `picture` 文件夹，歌词另存在音乐根目录的 `lyrics` 文件夹。
2. **选择按歌手或按专辑分类**后：
   - 歌曲文件移动到音乐根目录下的 `歌手名` 或 `专辑名` 文件夹；
   - **LRC 文件永远跟着歌曲原文件走**：与歌曲同目录、同名；
   - **Picture 封面文件夹**仍然在音乐根目录下，与“周杰伦”“周深”等歌手文件夹并列，例如 `music/picture/青花瓷 - 周杰伦.jpg`；
   - 关闭整理后，一切恢复默认目录结构。
3. 重命名默认格式为 `{title} - {artist}`（歌曲名 + 歌手），可在设置中修改。
4. “一键补全”默认补全全部字段，不勾选“只补空字段”；封面和歌词的保存选项保持默认覆盖行为。

## 功能特性

- 多来源搜索歌曲元数据，自动打分与合并；只补空字段模式可选。
- 读取和写入 MP3 / FLAC / M4A / OGG / OPUS / WAV / APE / WMA 等常见格式的标签。
- 内嵌封面与单独导出封面（`picture` 文件夹）。
- LRC 歌词下载、内嵌、另存、时间轴/空行清理、简繁转换、中英双语排版。
- 按歌手/专辑整理歌曲文件，LRC 跟随歌曲，封面独立目录。
- 性能选项、日志、任务取消、拖拽导入、命令行模式。
- “帮助”菜单提供“有问题？请发邮件”，点击即可复制作者邮箱并弹窗提示。

## 从源码运行

需要 Python 3.10 及以上（推荐 3.12），在 Windows 上执行：

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Windows 也可以直接双击 `运行源码版.bat`。

## 构建便携版

在 Windows 上执行：

```powershell
pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm AutoTagger.spec
```

产物为 `dist/AutoTagger.exe`，对应发布文件名为 `AutoTagger-v1.5.1-portable-win.exe`。

## 命令行模式

```powershell
AutoTagger-v1.5.1-portable-win.exe --cli --dir "D:\Music" --dry-run
```

## 项目结构

```text
AutoTagger/
├─ autotagger/                  # 核心代码（UI、刮削源、歌词、封面、标签写入、整理引擎）
├─ assets/                      # 图标（ico / png）
├─ docs/                        # 使用说明文档
├─ app.py                       # 入口
├─ AutoTagger.spec              # Windows 便携版 PyInstaller 配置
├─ requirements.txt
├─ LICENSE                      # GPL-3.0-only
└─ THIRD_PARTY_NOTICES.md
```

## 开源协议与第三方组件

本项目以 **GPL-3.0-only** 开源。第三方依赖：PySide6（LGPL-3.0 / GPL-2.0 / GPL-3.0 三选一）、mutagen（GPL-2.0-or-later）、zhconv（GPL-2.0-or-later）、Python（PSF-2.0）、PyInstaller（GPL-2.0-or-later，含 bootloader 例外）。详见 `THIRD_PARTY_NOTICES.md`。

## 版本记录

- **v1.5.1**：帮助与关于页面联系方式更新为作者邮箱 **z18126222832@iCloud.com**，移除旧 QQ 联系方式；关于页面不再显示 macOS 支持信息；仅提供 Windows 10/11 x64 便携版。
- **v1.5.0**：改为只发布 Windows 10/11 x64 便携版，不再提供 Linux 版本。
- **v1.4.0**：加入作者联系方式；提供便携版与源码编写版。
- **v1.3.1**：按用户指定确定默认设置与歌曲文件整理规则（默认不整理；LRC 跟随歌曲；`picture` 与歌手/专辑文件夹并列；默认重命名 `歌曲名 - 歌手`）。
- **v1.3.0**：重构设置界面与元数据刮削流程。

---

作者邮箱：**z18126222832@iCloud.com** · 欢迎反馈问题和建议。