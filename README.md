# JiaMCL

粉色主题的 Minecraft 启动器。单文件 exe，内置 Java / 游戏版本 / 模组下载与**微软正版登录**，不打包、不分发任何 Minecraft 游戏文件。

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
| 启动 | 离线登录或微软正版登录，自定义内存 / 玩家名 / 游戏目录，实时日志输出 |
| 版本下载 | 从 Mojang 官方清单拉取全部版本（正式版 / 快照 / 远古），支持 BMCLAPI 镜像加速，一键安装客户端 jar、依赖库、natives、资源文件 |
| Java | 自动扫描本机 Java（含官方启动器自带运行时），缺失时从 Adoptium 下载 Temurin JRE（8 / 17 / 21），按版本自动匹配 |
| Fabric | 通过 Fabric Meta 生成安装配置，与对应原版版本合并后安装，无需 Forge 安装器 |
| 模组 | Modrinth 搜索，按游戏版本 + 加载器（Fabric / 原版）过滤，直接下载到 `.minecraft/mods` |
| 微软登录 | 验证码（device code）流程，自动复制并打开网页；可选浏览器授权（PKCE + 本地回环）；Xbox Live → XSTS → Minecraft 令牌链，令牌自动续期 |
| 联机 | e4mc 局域网联机，按游戏目录 `versions` 里的版本挑选 mods 目录 |
| 音乐 | 网易云 / QQ 音乐页签，内嵌播放与歌词（使用非官方接口，见下方说明） |
| 反馈 | 崩溃弹窗与设置页可一键生成脱敏议题报告（令牌 / 用户名路径自动打码），跳转 GitHub 议题表单 |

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

- 推送到 `main`：自动跑代码检查（ruff / 模块导入 / 文档与编码）、冒烟测试与打包，产物以 Artifact 形式保留 14 天
- 打标签 `v0.2.0`：校验标签与 `core/config.py` 的 `VERSION`、CHANGELOG 章节一致后，自动建 Release（说明取自 CHANGELOG）并上传 exe 与 sha256，发布后自动同步 `server/version.json` 回 `main`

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
│  ├─ loaders.py        Fabric / Forge / NeoForge 元数据与安装
│  ├─ java.py           Java 扫描与 Temurin 下载
│  ├─ launch.py         组装启动命令并拉起游戏
│  ├─ auth.py           离线 / 微软令牌链
│  ├─ authlib.py        authlib-injector 第三方登录
│  ├─ issue.py          议题提交：报告拼装与脱敏
│  ├─ mods.py           Modrinth 搜索与下载
│  ├─ netplay.py        e4mc 联机
│  ├─ music*.py / qqmusic.py / netease.py   音乐页数据
│  ├─ ai.py             AI 助手（pollinations.ai）
│  └─ update.py         版本更新提示
├─ ui/                  PySide6 界面
│  ├─ main_window.py    主窗口与页面调度
│  ├─ pages.py          首页 / 版本 / 设置等页面（体量最大）
│  ├─ theme.py          QSS 主题与配色
│  └─ *_dialog.py       各对话框
├─ assets/              icon.ico / icon.png / logo.png
├─ server/              自建站点侧文件（version.json + PHP 账号接口）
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
- Forge / NeoForge 安装器为内置拉取，未携带安装器二进制。
- 下载源可在设置中切换：镜像加速（BMCLAPI）或 Mojang 官方；镜像失败会自动回退官方。
- 音乐页签使用网易云 / QQ 音乐的非官方接口，仅作个人使用，不提供下载与再分发；接口随时可能失效。
- 本项目与 Mojang Studios、Microsoft、网易、腾讯均无隶属关系。Minecraft 是 Mojang Studios 的商标。

## 许可证

[MIT](LICENSE)。第三方组件许可见 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。