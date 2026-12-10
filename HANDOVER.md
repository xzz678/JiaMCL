# 交接日志

> 面向接手这个仓库的人。目标：读完这一份，就能改代码、能发版、知道哪些地方一碰就炸。
> 最后更新：2026-12-11（对应 v0.2.0：应用内议题提交 + CI 完善；版本号自 1.8.x 重新起算）

---

## 1. 一句话概览

JiaMCL 是一个 PySide6 写的 Minecraft 启动器，最终产物是**单个 Windows exe**。启动器自身不含游戏文件，只在用户机器上按官方 / 镜像地址下载；界面主打粉色主题、灵动视效、音乐页。

- 语言：Python 3.12（CI 固定），本地开发过 3.14
- UI：PySide6（Qt for Python）6.12.1
- 打包：PyInstaller 6.22.3，`JiaMCL.spec` 单文件 `--onefile --windowed`
- 代码规模：`core/` 约 30 个模块，`ui/` 约 20 个模块，纯 Python 无 C 扩展
- 发布：GitHub Actions 云端构建，产物挂 GitHub Releases

---

## 2. 目录与模块职责

```
main.py        入口。设置 DPI 感知、字体、主题、图标、创建 MainWindow。
               顺带保留了三个打包自检钩子（环境变量触发）：JIAMCL_AI_TEST、JIAMCL_NETEASE_TEST
core/          纯逻辑，不 import PySide6（除 workers 之外），可单独测试
ui/            界面，全部 PySide6
assets/        图标与 logo（icon.ico / icon.png / logo.png / ai_avatar*.png）
server/        站点侧文件：version.json + PHP 账号接口 + 部署脚本（不进 exe）
tools/         开发期一次性脚本，不参与打包，也不要 import 进主程序
```

### core/ 关键模块

| 文件 | 职责 | 注意 |
| --- | --- | --- |
| `config.py` | 全局配置、数据目录、**VERSION** | 版本号唯一来源；有 SakuraLauncher 旧配置迁移逻辑 |
| `plat.py` | 平台差异（Windows / macOS）目录与字体 | 改路径先看这里 |
| `meta.py` | Mojang 版本清单、规则判断、镜像回退 | 网络失败会逐级回退 |
| `install.py` | 原版安装：jar / libraries / natives / assets | 文件校验按 SHA1，失败重试 |
| `loaders.py` | Fabric / Forge / NeoForge 元数据与安装 | 14KB，加载器逻辑都在这 |
| `java.py` | 扫描本机 Java、下载 Temurin JRE | 按 MC 版本挑 8/17/21 |
| `launch.py` | 组装 classpath 与 JVM 参数、拉起进程 | 参数顺序错会直接崩，改动要实测 |
| `auth.py` | 离线登录 + 微软令牌链 | device code / PKCE 两套流程 |
| `authlib.py` | authlib-injector 第三方登录 | `BUILTIN_VERSION` 指注入器版本 |
| `secure.py` | 令牌加密存储 | Windows 用 DPAPI，macOS 退化为 keychain / base64 |
| `mods.py` | Modrinth 搜索与下载 | 按 game version + loader 过滤 |
| `netplay.py` | e4mc 联机 | 1.8.5 起按实例版本选 mods 目录 |
| `music*.py` / `netease*.py` / `qqmusic.py` | 音乐页数据 | **非官方接口，随时可能失效** |
| `ai.py` | AI 助手 | 走 pollinations.ai 公开接口 |
| `update.py` | 从自建站拉 `version.json` 比对版本 | 字段约定见 server/README.md |
| `crash.py` | 崩溃捕获与上报 | 产物落 `%TEMP%` 与 logs |
| `issue.py` | 议题提交：拼装报告、令牌/用户名脱敏、生成 GitHub 表单链接 | 纯逻辑无 Qt；测试在 `tools/test_issue.py` |

### ui/ 关键模块

| 文件 | 职责 | 注意 |
| --- | --- | --- |
| `main_window.py` | 主窗口、页面调度、侧边导航 | 30KB |
| `pages.py` | 首页/版本/设置等主页面 | **69KB，最大单文件**，改动易冲突，建议拆 |
| `pages_extra.py` | 次要页面 | 44KB |
| `instance_page.py` | 实例（整合包）页 | 26KB |
| `music_native.py` | 沉浸式播放页 | 30KB |
| `theme.py` | QSS 与配色 | 改主题只动这里 |
| `issue_dialog.py` | 「提交议题」对话框（报告预览 / 复制 / 跳转表单） | 崩溃弹窗与设置页共用；配套 `core/issue.py` |
| `immersive.py` | 灵动视效 / 光斑 | 1.8.5 光斑加强在这里 |
| `workers.py` | 后台任务封装（QThread） | 网络请求一律走这里，别在主线程发 |

---

## 3. 一次启动发生了什么

1. `main.py` 设置 DPI、字体、主题，读 `cfg`
2. `MainWindow` 构建导航与各页面
3. 2 秒后 `core/update.py` 拉 `<server_base>/version.json`，比 `VERSION` 大就弹更新
4. 用户选版本 → `core/install.py` 补全该版本文件（缺失才下载，走镜像优先）
5. `core/java.py` 确认 Java（没有就下 Temurin）
6. `core/launch.py` 拼参数拉起 java 进程，日志回流到 UI

数据目录：Windows `%APPDATA%\JiaMCL\`，macOS `~/Library/Application Support/JiaMCL/`，内含 `config.json` / `java/` / `meta/` / `logs/`。

---

## 4. 外部依赖的服务（都是公开接口，别写死 key）

| 用途 | 地址 |
| --- | --- |
| 版本清单 | `launchermeta.mojang.com`、镜像 `bmclapi2.bangbang93.com` |
| 资源文件 | `resources.download.minecraft.net` |
| Java | Adoptium Temurin API |
| Fabric | Fabric Meta |
| NeoForge | `maven.neoforged.net` |
| 模组 | Modrinth API |
| 微软登录 | `login.microsoftonline.com` / `login.live.com` |
| AI | `text.pollinations.ai` |
| 音乐 | 网易云 / QQ 音乐非官方接口 |
| 自有服务端 | `http://m.jiamc.cc:35164/jiamc`（默认值，可在设置里改） |

**这些接口全部可能变**。接手后第一件事建议是把 `core/netease.py`、`core/qqmusic.py`、`core/ai.py` 各跑一次确认还活着。

---

## 5. 构建与发布（重要变化）

**从 1.8.5 起不在本地编译。** 全部由 `.github/workflows/build.yml` 在 `windows-latest` 上跑。

- `push` 到 `main` / 提 PR：代码检查（ruff + compileall + core/ui 导入 + 冒烟测试 + 文档检查）+ 打包，产物作为 Artifact 保留 14 天
- 打 `v1.8.5` 这类标签：先校验 `tag == core/config.py 的 VERSION`，再校验 CHANGELOG 有对应章节，自动创建 Release（说明取自 CHANGELOG），上传 `JiaMCL-1.8.5.exe` 与 `.sha256`，最后自动把 `server/version.json` 同步提交回 `main`

**版本号要同步的三处**（漏一处就会出现「文件名 1.8.4、界面显示 1.8.5」）：

1. `core/config.py` → `VERSION = "x.y.z"`（唯一来源，CI 读这里）
2. `main.py` → `SetCurrentProcessExplicitAppUserModelID("JiaMCL.x.y.z")`（影响任务栏图标分组）
3. `server/version.json` → `version` / `url`（决定老用户能不能收到更新提示；**打标签发布后 CI 会自动提交这一处**，不用手动改，但要盯一眼那次 bot 提交）

历史的 `tools/bump_1xx.py` 就是为同步这三处写的一次性脚本，**新版本不要再写这类脚本**，CI 已经接管。

本地提交前自查一条命令：`ruff check . && python tools/test_issue.py && python tools/ci_docs.py`（ruff 装在 requirements-dev.txt）。

---

### 代码签名

- 固定证书：自签名 Code Signing 证书，主体 CN=JiaMCL (xzz678), O=JiaMC, C=CN，RSA 3072 / SHA256，有效期至 2036-12-10
- 私钥不进仓库：.pfx 的 Base64 存在仓库 Secret CODE_SIGN_PFX_BASE64，口令存在 CODE_SIGN_PASSWORD
- CI 打包后执行 signtool sign /fd SHA256 /tr http://timestamp.digicert.com，再 signtool verify /pa，签名任何一步失败直接断构建
- 自签名证书不被公共 CA 信任，Windows 仍会提示「未知发布者」；要消除提示必须换成 OV/EV 商业代码签名证书并替换 Secret
- 更换证书会改变签名主体，老版本签名与新版不再一致，玩家需要重新信任

---

## 6. 已知问题与坑（按危险程度排序）

1. **`core/config.py` 第 32 行注释是乱码**：`# 浠庢棫鍚嶅瓧杩佺Щ閰嶇疆…`，是 UTF-8 文件被按 GBK 读再写回造成的。只影响注释，不影响运行，但说明**这批文件曾经被非 UTF-8 工具改写过**，用编辑器批量替换时注意别再把编码搞坏。
2. **1.8.4 的 Release 产物与版本号不一致**：文件名 1.8.4，内部 `VERSION` 已是 1.8.5。该 Release 是本地构建产物，建议删除或改用 CI 产物。1.8.7 起 CI 强制校验 tag == VERSION，同类问题不会再发生。
3. **`main.py` 里的版本号是硬编码字符串**，不跟 `VERSION` 联动。发版前务必手动改，或者后续改成 `from core.config import VERSION` 拼接。
4. **`upx=True` 但 CI runner 没有 UPX**：PyInstaller 会打一条 warning 然后跳过压缩，不影响产物，只是体积偏大。要么装 UPX，要么把 `upx` 关掉，别以为压缩生效了。
5. **onefile 首次启动慢**：每次运行都要解压到临时目录，杀软扫描会让首启 3–8 秒。这是 onefile 的固有代价，不是 bug。要快就换 `--onedir` + 安装包。
6. **`ui/pages.py` 69KB 单文件**：任何两个人同时改这个文件必然冲突。建议按页面拆成 `pages/home.py`、`pages/versions.py` 等。
7. **默认服务端是明文 HTTP**（`http://m.jiamc.cc:35164`）：账号 token 会在链路上裸奔。建议尽快上 HTTPS。
8. **`server/api/config.php` 里是数据库明文账号密码**：部署到 VPS 时要改成本机实际值，注意别把改好的版本提交回来。
9. **`tools/` 下有 200+ 个一次性脚本**（`patch_*` / `fix_*` / `probe_*` / `dbg_*`），都是历史补丁，现在没有任何地方调用。留着是为了溯源，别当生产代码看。
10. **音乐页与 AI 助手依赖非官方 / 免费公开接口**：随时失效，失效时表现为「一直加载中」，不是死循环。

---

## 7. 接手第一步

```powershell
# 1. 装依赖并跑起来
python -m pip install -r requirements.txt
python main.py

# 2. 确认能联网：打开一次「版本」页，看清单能不能拉到

# 3. 确认能登录：微软登录走一遍 device code

# 4. 确认发版链路：改个版本号 → 推 main → 看 Actions 是否绿
```

## 8. 待办（按优先级）

- [ ] 删除本地构建的 v1.8.4 Release，用 CI 产物发 v1.8.7
- [ ] 默认服务端切 HTTPS
- [ ] 拆分 `ui/pages.py` 与 `ui/pages_extra.py`
- [ ] `main.py` 版本号改为引用 `core.config.VERSION`
- [ ] 修 `core/config.py` 的乱码注释
- [ ] 关闭或安装 UPX，让 spec 与实际一致
- [ ] 补 `1.2.0` 之前的历史更新记录
- [ ] 音乐页接口做降级与超时，避免一直转圈
- [ ] 考虑给 exe 做代码签名（当前未签名，Windows SmartScreen 会警告）