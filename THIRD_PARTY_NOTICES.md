# 第三方组件与许可证说明

Zero Auto Tagger 本身以 **GNU General Public License v3.0 only（GPL-3.0-only）** 开源，完整条款见项目根目录的 `LICENSE`。

Zero Auto Tagger 使用的第三方组件如下，它们各自的许可证与版权归原作者所有：

| 组件 | 用途 | 许可证 |
| --- | --- | --- |
| PySide6（Qt for Python） | 图形界面（Qt） | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| mutagen | 读取与写入音频元数据、封面、歌词标签 | GPL-2.0-or-later |
| zhconv | 简繁中文转换 | GPL-2.0-or-later |
| Python | 运行时 | PSF-2.0 |
| PyInstaller | 打包 Windows 便携版（仅构建工具） | GPL-2.0-or-later（含 bootloader 例外条款） |

## 为什么选择 GPL-3.0

- `mutagen` 与 `zhconv` 使用 GPL 系列许可证，打包分发时需要遵守 GPL 的源代码开放要求。
- GPL-2.0-or-later 允许按 GPL-3.0 使用；`PySide6` 也提供 GPL-3.0 选项。
- 因此 Zero Auto Tagger 整体采用 GPL-3.0-only，与上述依赖兼容。发布便携版或安装版时，请同时提供对应版本的完整源码（即本仓库的源码与对应版本标签，例如 `v1.6.0`）。

## 分发注意

- 如果修改了 Zero Auto Tagger 的源码并对外发布新的便携版或安装版，需要按 GPL-3.0 公开修改后的完整源码。
- `PySide6`、`mutagen`、`zhconv` 等第三方组件仍受各自许可证保护，详见各组件官方仓库的 LICENSE 文件。
- 本软件按“现状”提供，不附带任何明示或默示担保；详见 `LICENSE`。