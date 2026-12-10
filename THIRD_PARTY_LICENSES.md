# 第三方组件与许可说明

JiaMCL 自身代码以 [MIT](LICENSE) 发布。最终 exe 里**打包进来**的第三方组件、以及运行期**调用的第三方服务**，分别列在下面。

最后更新：2026-12-11（v0.2.0）

---

## 一、随 exe 一起分发的软件组件

| 组件 | 版本 | 许可证 | 用途 | 是否修改 |
| --- | --- | --- | --- | --- |
| [PySide6](https://pypi.org/project/PySide6/)（Qt for Python） | 6.12.1 | LGPL-3.0（另有 GPL-3.0 与商业许可可选） | Qt 的 Python 绑定，整个 UI 都建立在它之上 | 否，使用官方 wheel，未修改 |
| [Qt 6](https://www.qt.io/) 运行库（Core / Gui / Widgets / Svg / Network 等） | 6.x | LGPL-3.0（另有 GPL-3.0 与商业许可可选） | PySide6 的底层 C++ 库 | 否，未修改 |
| [Shiboken6](https://pypi.org/project/shiboken6/) | 6.12.1 | LGPL-3.0 | PySide6 的绑定生成器运行库 | 否，未修改 |
| [qrcode](https://pypi.org/project/qrcode/) | ≥7.4 | BSD-3-Clause（Copyright © Lincoln Loop） | 网易云登录二维码生成 | 否 |
| [Pillow](https://pypi.org/project/pillow/) | ≥10.0 | MIT-CMU（HPND 变体） | qrcode 保存 PNG 时的依赖 | 否 |
| [PyInstaller](https://pyinstaller.org/)（打包期 + bootloader） | 6.22.3 | GPL-2.0-or-later **并附 bootloader 例外条款** | 把 Python 程序打包成单文件 exe；exe 内含其 bootloader | 否 |
| [Python](https://www.python.org/) 运行时 | 3.12.x | PSF-2.0 | 语言运行时 | 否 |

补充说明：

- 代码中只用到 Python 标准库（`urllib`、`ctypes`、`zipfile`、`hashlib`、`threading` 等），没有引入 `requests`、`numpy` 这类额外依赖。
- 字体使用系统字体，未打包任何字体文件。
- `assets/` 下的 `icon.ico`、`icon.png`、`logo.png`、`ai_avatar*.png` 由项目自带的 `tools/make_icon.py`、`tools/make_ai_avatar.py` 生成，属本项目原创，随 MIT 一起发布。

---

## 二、LGPL-3.0 合规说明（重要）

PySide6 与 Qt 采用 **LGPL-3.0**。LGPL 允许闭源程序动态链接使用它，但要求最终用户**能够替换其中的 LGPL 库**，并能获取对应源码。当前 `JiaMCL.spec` 使用 `--onefile`，Qt 的 DLL 被打进 exe 并在运行时解压到临时目录，属于"随程序分发 LGPL 库"，因此需要满足以下义务：

已满足：

- 未修改 Qt / PySide6 的任何代码，使用的是官方 PyPI wheel 的原始二进制
- 通过 Python 的动态导入使用，未做静态链接
- 在本文件中明确署名并给出许可证与源码地址

仍需注意 / 建议补齐：

1. **提供源码获取方式**：Qt 源码 <https://download.qt.io/official_releases/qt/>，PySide6 源码 <https://code.qt.io/cgit/pyside/pyside-setup.git/>。发布页应保留这些链接。
2. **允许替换**：onefile 模式下用户难以替换内部 Qt DLL。若要做到严格合规，建议改为 `--onedir` 分发，或在发布说明中提供获取未打包 DLL 的途径。
3. **附带许可证全文**：发布 Release 时建议同时上传 `LICENSE` 与 `THIRD_PARTY_LICENSES.md`，或在本仓库保留不动（本仓库已保留）。
4. 若未来要闭源商业分发且不愿承担 LGPL 义务，需购买 Qt 商业许可。

> 以上为工程层面的合规提示，不构成法律意见。正式对外分发前建议按实际情况确认。

---

## 三、运行期调用但不打包的第三方服务

这些不是"组件"，不受上述许可证约束，但受各自服务条款约束。

| 服务 | 地址 | 用途 | 条款要点 |
| --- | --- | --- | --- |
| Mojang 版本清单 / 资源 | `launchermeta.mojang.com`、`resources.download.minecraft.net` | 下载游戏本体、依赖库、资源文件 | 受 [Minecraft EULA](https://www.minecraft.net/eula) 约束；启动器只下载不打包，用户需自备正版账号才能进正版服 |
| BMCLAPI 镜像 | `bmclapi2.bangbang93.com` | 国内加速下载 | 公益镜像，请控制请求频率 |
| Adoptium Temurin | Adoptium API | 下载 JRE 8/17/21 | GPL-2.0 + Classpath Exception，仅下载不内嵌 |
| Fabric Meta | `meta.fabricmc.net` | 加载器元数据 | 开源项目公开接口 |
| NeoForged Maven | `maven.neoforged.net` | NeoForge 版本列表 | 公开 maven |
| Modrinth | `api.modrinth.com` | 模组搜索与下载 | 遵守其 API 使用规范，不滥用 |
| 微软账号登录 | `login.microsoftonline.com`、`login.live.com` | 正版登录 | 使用公开客户端流程，不收集用户凭据；令牌仅存本机 |
| authlib-injector | 第三方皮肤站 | 第三方登录 | 由用户自行配置的服务器提供 |
| e4mc | e4mc 服务 | 局域网联机隧道 | 公开服务，遵守其条款 |
| pollinations.ai | `text.pollinations.ai` | AI 助手 | 免费公开接口，无 SLA |
| 网易云音乐 / QQ 音乐 | 官方 Web 接口（非官方调用） | 音乐页与歌词 | **非官方接口**，仅个人使用，不提供下载、不再分发内容；版权归各平台所有，接口随时可能失效 |
| 微信开放平台 | `open.weixin.qq.com` | 扫码登录展示 | 仅展示二维码链接 |

---

## 四、明确不包含的内容

- **不含任何 Minecraft 游戏文件**（jar、assets、libraries、版本 json）。全部在用户机器上按官方地址下载，版权归 Mojang Studios / Microsoft。
- 不含 Forge / NeoForge 官方安装器二进制，按需从官方源获取。
- 不含任何第三方皮肤站资源。
- 不含音乐音频文件，音乐页为在线播放。

---

## 五、商标声明

Minecraft 是 Mojang Studios 的商标。Microsoft、Xbox、Xbox Live 是 Microsoft Corporation 的商标。网易云音乐、QQ 音乐分别为网易、腾讯的商标。本项目为第三方作品，与上述公司均无隶属、赞助或背书关系。

---

## 六、报告许可问题

若你是权利人，认为本仓库或发布产物侵犯了你的权益，请通过 [Issues](https://github.com/xzz678/JiaMCL/issues) 或仓库 README 中的联系方式提出，我们会在核实后处理。