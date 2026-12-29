# JiaMCL

多主题、深色 Glass 外壳的 Minecraft 启动器。单文件 exe，内置 Java / 游戏版本 / 模组下载与**微软正版登录**，不打包、不分发任何 Minecraft 游戏文件。

[![Build](https://github.com/xzz678/JiaMCL/actions/workflows/build.yml/badge.svg)](https://github.com/xzz678/JiaMCL/actions/workflows/build.yml)
[![Latest Release](https://img.shields.io/github/v/release/xzz678/JiaMCL?display_name=tag)](https://github.com/xzz678/JiaMCL/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## 下载

到 [Releases](https://github.com/xzz678/JiaMCL/releases/latest) 下载 `JiaMCL-x.y.z.exe`，双击即可运行。

- 每个 Release 都附带同名 `.exe.sha256`，可用 `certutil -hashfile JiaMCL-x.y.z.exe SHA256` 核对
- 首次启动若本机没有合适的 Java，启动游戏时会自动下载对应 Temurin 运行时

## 功能

| 模块 | 说明 |
| --- | --- |
| 界面 | 全应用深色：默认纯黑无光斑，可选壁纸与深色「灵动视效」（半透明磨砂卡片 / 静态柔光）；首页为深色启动界面（180px 可收起图标+文字导航轨、启动卡、最近存档卡片）；快照式转场；全局平滑滚动（300ms 缓出）、卡片悬停、按钮按压回弹、弹窗 / 启动淡入；默认逻辑窗口 1100×680，整体界面按 85% 缩放；9 个主页面 + 下载管理页；首页右侧为新闻主页（联网刷新 / 离线快照 / 图片 / 漏洞链接） |
| 下载管理 | 统一下载进度页：总体进度 / 速度 / 剩余文件，逐任务卡片与阶段百分比；开始安装或下载后自动打开，支持返回、移除已完成任务和清空已结束任务。底层为 64 线程全局调度，并发下载小文件与 HTTP Range 分片；设置里可调下载线程（4~128，重启生效） |
| 启动 | 离线登录或微软正版登录，自定义内存 / 玩家名 / 游戏目录，实时日志输出 |
| 实例 | 「版本即实例」管理当前游戏目录 `versions` 下的版本：概览 / 独立设置 / Mod 管理 / 导出整合包，支持每版本 Java、内存、参数与自动进服；Mod 禁用会把 `.jar` 重命名为 `.jar.jiamcl` |
| 存档 | 实例页「存档」标签：世界卡片（icon.png 预览、版本、模式、时间、大小）与三级存档预览（大图、种子、出生点、游戏天数、难度等）；支持备份 zip、打开文件夹、删除；1.20+ 可快速进入世界 |
| 嵌入式歌词 | QQ 音乐 / 网易云音乐共用的页内歌词面板：点「歌词」/ 封面 / 歌名后在当前音乐页内全区域显示；16ms 帧计时、弹簧滚动、当前句连续擦亮；右上角「全屏」/ F11 铺满整个屏幕（左侧显示当前歌曲封面），Esc 先退全屏再返回；空格播放 / 方向键切歌与快进 |
| 版本下载 | 从 Mojang 官方清单拉取全部版本（正式版 / 快照 / 远古），支持 BMCLAPI 镜像加速，一键安装客户端 jar、依赖库、natives、资源文件 |
| Java | 自动扫描本机 Java（含官方启动器自带运行时），缺失时从 Adoptium 下载 Temurin JRE（8 / 17 / 21），按版本自动匹配 |
| Fabric | 通过 Fabric Meta 生成安装配置，与对应原版版本合并后安装，无需额外安装器 |
| 资源 | 模组、整合包、资源包、光影、数据包都来自 Modrinth；点击整张卡片在启动器内打开详情页，按游戏版本 / 加载器筛选并选择具体版本安装；资源支持中文译名搜索，卡片 / 详情按「钠 \| Sodium」「实体渲染机制优化 \| Entity Culling」双语显示（无译名保持英文） |
| 微软登录 | 验证码（device code）流程，自动复制并打开网页；可选浏览器授权（PKCE + 本地回环）；Xbox Live → XSTS → Minecraft 令牌链，令牌自动续期 |
| 联机 | 陶瓦联机（Terracotta 0.4.2）：可选组件下载并校验、启用/停用、创建房间 / 加入房间 / 组件更新；显示房间码或连接地址、房间成员并支持复制；创建 / 加入时自动附加 EasyTier 社区在线公共中继节点（组件内置节点已失效）；支持复制联机日志；关闭窗口会停止本启动器管理的陶瓦帮助进程 |
| 音乐 | 网易云 / QQ 音乐页签，内嵌播放与歌词（使用非官方接口，见下方说明） |

资源中文译名索引数据随包内置，来源与许可见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。

## 微软正版登录

开箱即用，不需要注册 Azure 应用：启动器内置了 live.com 公共客户端，点「微软登录」会申请一个 8 位验证码、自动复制并打开 [microsoft.com/link](https://www.microsoft.com/link)，输入后自动完成。

- 令牌链：Microsoft token → Xbox Live → XSTS → Minecraft，自动续期
- 登录成功后启动游戏会带上正版 UUID、accessToken、userType=msa 与 XUID，可进正版服
- 想免输验证码：登录框底部「改用浏览器授权登录」，走本机回环自动回跳
- 想用你自己的 Azure 应用：设置里填「微软客户端 ID」（账户类型选「仅个人 Microsoft 账户」，验证码方式需开启「允许公共客户端流」）

## 从源码运行

```powershell
python -m pip install -r requirements.txt
python main.py
```

要求 Python 3.10+（CI 固定 3.12）。

## 打包

**本项目不在本地编译，全部由 GitHub Actions 在云端构建**，避免「谁的机器上能跑」这类问题。

- 推送到 `main`：自动跑源码检查 + 打包，产物以 Artifact 形式保留 14 天
- 打标签 `v1.8.5`：校验标签与 `core/config.py` 的 `VERSION` 一致后自动建 Release 并上传 exe 与 sha256

发布一个版本的完整流程见 [CONTRIBUTING.md](CONTRIBUTING.md#发版流程)。

> 万不得已需要在本地核对构建时，可执行 `python build.py`，但**不要把本地产物上传到 Release**。

## 目录

```
JiaMCL/
├─ main.py              入口：DPI、字体、主题、窗口
├─ core/                无界面逻辑
│  ├─ config.py         全局配置与版本号（VERSION 在这里）
│  ├─ plat.py           平台差异（Windows / macOS）
│  ├─ meta.py           Mojang 版本清单与镜像回退
│  ├─ install.py        原版安装（jar / libraries / natives / assets）
│  ├─ loaders.py        Fabric / Forge / NeoForge / Quilt / OptiFine 安装
│  ├─ java.py           Java 扫描与 Temurin 下载
│  ├─ launch.py         组装启动命令并拉起游戏
│  ├─ auth.py           离线 / 微软令牌链
│  ├─ authlib.py        authlib-injector 第三方登录
│  ├─ mods.py           Modrinth 搜索与下载
│  ├─ instances.py      版本即实例：列表、版本独立设置、重命名 / 删除、Mod 文件与导出
│  ├─ saves.py          存档 level.dat NBT 解析、列表、备份 zip、删除
│  ├─ net.py            全局下载引擎（文件级并发 + HTTP Range 分片）
│  ├─ netplay.py        联机地址辅助（从日志识别已开放房间，给内网 / 公网地址）
│  ├─ terracotta.py     陶瓦联机组件与本地帮助进程
│  ├─ music*.py / qqmusic.py / netease.py   音乐页数据
│  ├─ ai.py             AI 助手（pollinations.ai）
│  └─ update.py         版本更新提示
├─ ui/                  PySide6 界面
│  ├─ main_window.py    主窗口（深色启动首页 / 可收起导航轨）与页面调度
│  ├─ motion.py         快照转场与 MotionStack
│  ├─ home_widgets.py   首页版本字牌、最近存档卡片
│  ├─ saves_view.py     存档卡片列表与三级存档预览页
│  ├─ instance_page.py  实例页（概览 / 设置 / Mod 管理 / 导出 / 存档）
│  ├─ pages.py          首页 / 版本 / 设置等页面（体量最大）
│  ├─ theme.py          QSS 主题与配色
│  └─ *_dialog.py       各对话框
├─ assets/              icon.ico / icon.png / logo.png / 中文译名索引与新闻快照
├─ server/              自建站点侧文件（version.json + PHP 账号接口 + 联机中继）
├─ tools/               开发期一次性脚本（图标生成、界面截图、历史补丁），不参与打包
├─ .github/workflows/   云端构建与发布
└─ dist/                构建产物（不入库）
```

数据目录：`%APPDATA%\JiaMCL\`（config.json、java、meta、logs）；macOS 在 `~/Library/Application Support/JiaMCL/`。

## 服务端 / 更新提示

`server/` 下是站点侧文件，包含 `version.json`（更新提示）与账号接口的 PHP 实现，部署方式见 [server/README.md](server/README.md)。

启动器默认服务端地址为 `http://m.jiamc.cc:35164/jiamc`，可在「设置 → 服务器与服务」中修改。

## 文档

| 文件 | 内容 |
| --- | --- |
| [CHANGELOG.md](CHANGELOG.md) | 版本更新说明 |
| [HANDOVER.md](HANDOVER.md) | 交接日志：架构、模块、坑点、待办 |
| [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md) | 第三方组件与服务许可说明 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 提交规范、Issue 规范、发版流程 |

## 说明与免责

- 支持离线登录与微软正版登录；不含第三方皮肤站账号。
- 加载器由启动器自行拉取元数据安装，不随包分发安装器二进制。
- 下载源可在设置中切换：镜像加速（BMCLAPI）或 Mojang 官方；镜像失败会自动回退官方。
- 音乐页签使用网易云 / QQ 音乐的非官方接口，仅作个人使用，不提供下载与再分发；接口随时可能失效。
- 本项目与 Mojang Studios、Microsoft、网易、腾讯均无隶属关系。Minecraft 是 Mojang Studios 的商标。

## 许可证

[MIT](LICENSE)。第三方组件许可见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。


## Contributors

<a href="https://github.com/xzz678/JiaMCL/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=xzz678/JiaMCL" alt="Contributors" />
</a>

## Star History

<a href="https://www.star-history.com/?repos=xzz678%2FJiaMCL&type=timeline&logscale=&releases=&legend=bottom-right">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/chart?repos=xzz678/JiaMCL&type=timeline&theme=dark&logscale&legend=bottom-right" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/chart?repos=xzz678/JiaMCL&type=timeline&logscale&legend=bottom-right" />
   <img alt="Star History Chart" src="https://api.star-history.com/chart?repos=xzz678/JiaMCL&type=timeline&logscale&legend=bottom-right" />
 </picture>
</a>
