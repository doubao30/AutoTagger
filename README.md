<div align="center">
  <img src="assets/AutoTagger_512.png" width="132" alt="AutoTagger 图标">
  <h1>AutoTagger 音乐元数据工坊</h1>
  <p><strong>全自动音乐元数据刮削与标签编辑工具</strong></p>
  <p>
    <img alt="平台" src="https://img.shields.io/badge/平台-Windows%2010%2F11%20·%20macOS%2010.15%2B-2f6f9f">
    <img alt="版本" src="https://img.shields.io/badge/版本-v1.5.0-1f7a3b">
    <img alt="协议" src="https://img.shields.io/badge/协议-GPL--3.0--only-555555">
  </p>
</div>

AutoTagger 是一款完全独立、本地运行的音乐元数据刮削与标签编辑工具，帮助你把本地音乐库整理得规范、完整、便于播放器识别。它可以自动匹配多个音乐数据源，批量补全歌名、歌手、专辑、年份、作词、作曲、流派等元数据，写入音频内嵌标签，内嵌或导出封面，下载并整理 LRC 歌词，还可以按规则批量重命名和整理歌曲文件。

> 支持 **Windows 10 / 11（x64）** 与 **macOS 10.15 Catalina 及以上（Intel x86_64 与 Apple Silicon arm64 通用）**。当前版本 **v1.5.0**，仅提供便携版，不提供 Linux 版本。

## 下载

前往 [Releases](../../releases) 页面下载对应版本的便携版。推荐使用最新的 **v1.5.0**：

| 版本 | Windows 便携版 | macOS 便携版 | 说明 |
| --- | --- | --- | --- |
| v1.5.0 | `AutoTagger-便携版-v1.5.0-Windows.exe` | `AutoTagger-便携版-v1.5.0-macOS.zip` | 支持 Windows 10/11 与 macOS 10.15+，仅便携版。 |
| v1.4.0 | `AutoTagger-便携版-v1.4.0.exe` | — | 历史版本，保留原有 Windows 便携版、安装版与源码。 |
| v1.3.1 | `AutoTagger-便携版-v1.3.1-Windows.exe` | — | 最早保留版本，确定默认设置与歌曲整理规则。 |

- Windows 便携版是单文件 exe，双击即可运行，无需安装。
- macOS 便携版是 `AutoTagger.app` 的 zip 压缩包，解压后放到任意目录即可运行；首次打开如提示“无法打开，因为无法验证开发者”，请右键 `AutoTagger.app → 打开`，或在终端执行：
  `xattr -dr com.apple.quarantine "/你的路径/AutoTagger.app"`

## 软件截图

![AutoTagger 主界面](screenshots/01-main.png)

主界面：左边是封面、可编辑标签字段和歌词预览，右边是批量歌曲列表；顶部工具栏可完成改变工作目录、添加文件、全选、一键补全元数据、保存标签、写入封面、下载歌词等操作。

![歌词下载与排版设置](screenshots/02-lyrics.png)

歌词设置：支持多歌词源匹配、时间轴与空白行清理、LRC 编码、双语排版预览等。

![封面选项](screenshots/03-cover.png)

封面与图片设置：封面搜索条件、内置图片压缩参数、艺术家连接符、ID3v2 / LRC 编码与歌词保存位置。

![重命名与整理设置](screenshots/04-organize.png)

重命名与整理：默认不整理歌曲文件，重命名格式默认是“歌曲名 - 歌手”；可选择按歌手或按专辑整理歌曲文件。

![性能与其他](screenshots/05-about.png)

性能与其他：超时时间、并发数量、界面语言以及版本和作者信息。

## 主要功能

- **全自动匹配音乐数据源**：自动从多个平台搜索歌曲元数据，综合打分并按优先级补全。
- **全自动补全音乐标签**：歌名、歌手、专辑、专辑艺术家、年份、音轨号、碟号、流派、作曲、作词、版权、注释等字段一次补全；支持“只补空字段”。
- **批量写入音频标签**：支持 MP3、FLAC、M4A、OGG、OPUS、WAV、APE、WMA 等常见音频格式。
- **封面管理**：自动搜索、内嵌高清封面，也可单独保存到 `picture` 文件夹。
- **LRC 歌词管理**：自动匹配歌词源并另存为 `.lrc`，支持覆盖保存、时间轴清理、空白行清理、简繁转换和中英双语排版。
- **批量重命名与整理**：默认重命名格式为 `歌曲名 - 歌手`；可按歌手或按专辑整理歌曲文件，LRC 始终跟随歌曲原文件，封面 `picture` 文件夹与歌手/专辑文件夹并列。
- **本地运行**：所有音频处理都在本机完成，不需要上传音乐文件；软件不会收集你的音乐文件内容。
- **双平台支持（v1.5.0）**：Windows 10/11 x64 与 macOS 10.15+（Intel + M 系列通用）均可使用便携版。

## 默认设置

- 写入音频标签：开启。
- 内嵌封面：开启。
- 默认将封面单独存文件夹：开启（文件夹名 `picture`，位于音乐根目录或歌曲目录）。
- 默认保存 LRC 歌词为另存文件：开启（默认保存在音乐根目录的 `lyrics` 文件夹）。
- 覆盖封面保存、覆盖歌词保存：开启。
- 歌曲文件整理：默认不整理；重命名默认开启，格式为“歌曲名 - 歌手”。
- 歌词下载四个来源全部开启；默认不翻译、不做简繁转换、以 UTF-8 保存。
- “一键补全”默认补全全部字段，不勾选“只补空字段”。

## 版本历史

- **v1.5.0**：新增 macOS 10.15+ 通用版（Intel x86_64 + Apple Silicon arm64）；支持 Windows 与 macOS 便携版；不再提供 Linux；帮助菜单保留作者 QQ 730494540。
- **v1.4.0**：帮助菜单加入作者 QQ 730494540；提供 Windows 便携版、安装版和源码编写版。
- **v1.3.1**：按用户指定的设置截图确定默认设置与“歌曲文件整理”规则（默认不整理；LRC 跟随歌曲文件；`picture` 与歌手/专辑文件夹并列；重命名默认“歌曲名 - 歌手”）。
- **v1.3.0**：重构设置界面与元数据刮削流程。

三个版本的源码分别保存在以下目录：

- [versions/v1.3.1](versions/v1.3.1)
- [versions/v1.4.0](versions/v1.4.0)
- [versions/v1.5.0](versions/v1.5.0)

历史版本的 exe、源码压缩包和使用说明文档可在 [Releases](../../releases) 页面按版本下载。

## 从源码运行

需要 Python 3.10 及以上版本：

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS:
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

## 构建便携版

Windows 便携版：

```powershell
pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm AutoTagger.spec
```

macOS 通用便携版需要在 macOS 上使用 Python 3.11 universal2 构建：

```bash
bash build_macos.sh
```

构建说明详见 v1.5.0 源码目录中的 `README.md`，以及 [docs/使用说明-macOS.txt](docs/使用说明-macOS.txt)。

## 开源协议与第三方组件

本项目以 **GPL-3.0-only** 开源，完整条款见 [LICENSE](LICENSE)。

使用的第三方组件：PySide6（LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only）、mutagen（GPL-2.0-or-later）、zhconv（GPL-2.0-or-later）、Python（PSF-2.0）、PyInstaller（GPL-2.0-or-later，含 bootloader 例外）。详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

- 修改并分发本软件时，请遵守 GPL-3.0，公开修改后的完整源码。
- 本软件按“现状”提供，不附带任何明示或默示担保。

## 作者

- 作者 QQ：**730494540**
- 软件内“帮助”菜单也可查看并复制作者 QQ。

欢迎下载使用、提交问题和提出改进建议。