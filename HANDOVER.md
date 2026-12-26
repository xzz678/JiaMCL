# 交接日志

> 面向接手这个仓库的人。目标：读完这一份，就能改代码、能发版、知道哪些地方一碰就炸。
> 最后更新：2026-12-26（对应 v1.17.1）

---

## 1. 一句话概览

JiaMCL 是一个 PySide6 写的 Minecraft 启动器，最终产物是**单个 Windows exe**。启动器自身不含游戏文件，只在用户机器上按官方 / 镜像地址下载。1.9.0 起界面换成 PCL-Living-Fork 的 **Glass 外壳**（左侧导航轨 + 二级侧栏 + 玻璃卡片），1.12.0 起全应用深色化。

- 语言：Python 3.12（CI 固定）
- UI：PySide6（Qt for Python）6.12.1
- 打包：PyInstaller 6.22.3，`JiaMCL.spec` 为 `--onefile --windowed`
- 代码规模：`core/` 35 个模块、`ui/` 35 个模块，纯 Python 无 C 扩展
- 发布：GitHub Actions 云端构建 + 固定证书签名，产物挂 GitHub Releases

---

## 2. 目录与模块职责

```
main.py        入口。DPI 感知、QT_SCALE_FACTOR（默认 0.85）、主题、图标、MainWindow；
               顺带保留打包自检钩子（环境变量触发）：JIAMCL_AI_TEST / JIAMCL_MINIMAL_TEST / JIAMCL_QQ_PLAY_TEST
core/          纯逻辑，只有 workers 相关才碰 Qt，可单独测试
ui/            界面，全部 PySide6
assets/        图标、logo、AI 头像，以及 PCL 新闻快照与 Wiki 数据（pcl_news_cache.xaml / pcl_wiki_entries.txt）
server/        站点侧文件：version.json + PHP 账号接口 + 自建中继（不进 exe）
tools/         开发期一次性脚本与 CI 校验脚本（tools/ci_*.py），不参与打包
.github/       CI（.github/workflows/build.yml）、Issue / PR 模板
```

### core/ 关键模块

| 文件 | 职责 | 注意 |
| --- | --- | --- |
| `config.py` | 全局配置、数据目录、**VERSION** | 版本号唯一来源；含 SakuraLauncher 旧配置迁移 |
| `net.py` | 全局下载引擎：文件级并发 + HTTP Range 分片 | 默认 64 槽，`JIAMCL_DOWNLOAD_THREADS` 可调（4–128） |
| `install.py` | 原版安装：jar / libraries / natives / assets | 按 SHA1 校验，坏源回退 |
| `meta.py` | Mojang 版本清单与规则判断 | 镜像逐级回退 |
| `loaders.py` | Fabric / Forge / NeoForge / Quilt / OptiFine | 1.8.53 补齐 Quilt / OptiFine |
| `java.py` | 扫本机 Java、下载 Temurin JRE | 按 MC 版本挑 8 / 17 / 21 |
| `launch.py` | 组 classpath 与 JVM 参数、拉起进程 | 参数顺序错直接崩，改动必须实测 |
| `instances.py` | 实例（版本即实例）扫描与元数据 | 1.8.55 起按 PCL 结构重写 |
| `mods.py` / `modpacks.py` | Modrinth 搜索下载、整合包 | 支持 PCL 中文名匹配 |
| `saves.py` | 存档扫描与「继续游玩」 | 1.11.0 引入 |
| `terracotta.py` | 陶瓦联机（Terracotta 0.4.2） | 1.17.0 起替代 e4mc；公共节点见第 6 节 |
| `relay.py` + `server/relay/` | 自建联机中继（1.8.39） | 分享码直连；真实配置不入库 |
| `netplay.py` | 从日志识别已开放房间，给内网 / 公网地址 | 辅助能力，不负责打通 |
| `auth.py` | 离线登录 + 微软令牌链 | device code / PKCE 两套流程 |
| `authlib.py` | authlib-injector 第三方登录 | `BUILTIN_VERSION` 指注入器版本 |
| `secure.py` | 令牌加密存储 | Windows 用 DPAPI |
| `accounts.py` / `account.py` | 账号列表与持久化 | 与 secure 配合 |
| `memory.py` | 内存优化（提权清理） | 1.8.46 提权加固、1.9.3 修子进程权限 |
| `news.py` | PCL2 新闻主页数据 | 离线快照落在 assets |
| `music*.py` / `netease*.py` / `qqmusic.py` | 音乐页数据 | **非官方接口，随时可能失效** |
| `ai.py` | AI 助手 | 走 pollinations.ai 公开接口 |
| `update.py` | 拉 `server/version.json` 比对版本 | 字段约定见 `server/README.md` |
| `issue.py` / `crash.py` | 崩溃捕获、应用内议题提交（自动脱敏） | 产物落 `%TEMP%` 与 logs |
| `skin.py` / `skins_lib.py` / `sysinfo.py` / `content.py` / `gamedir.py` / `plat.py` / `wechat.py` | 皮肤、系统信息、目录与平台差异 | 改路径先看 `plat.py` |

### ui/ 关键模块

| 文件 | 职责 | 注意 |
| --- | --- | --- |
| `main_window.py` | 主窗口、导航轨、页面调度 | 63KB，改动易冲突 |
| `pages.py` | 首页 / 版本 / 设置等主页面 | **92KB，最大单文件**，建议按页拆 |
| `pages_extra.py` | 次要页面 | 62KB |
| `instance_page.py` | 实例页（概览 / 设置 / Mod / 导出） | 67KB，1.8.55 按 PCL 重写 |
| `terracotta_page.py` | 联机页（OnlinePage） | 1.17.0 接陶瓦 |
| `download_manager.py` | PCL 风格下载管理进度页 | 开始下载自动打开 |
| `news_panel.py` | 首页右侧 PCL2 新闻 | 1.15.0 |
| `saves_view.py` | 存档管理视图 | 1.11.0 |
| `motion_fx.py` / `motion.py` | PCL 风格全局动效（平滑滚动、悬停、按压回弹） | 1.16.0；改滚动参数只动这里 |
| `theme.py` | QSS 与配色、强调色联动 | 改主题只动这里 |
| `immersive.py` / `music_native.py` | 沉浸式播放与歌词 | 1.13.x 重写 |
| `minimal.py` / `minimal_pages.py` | 极简页（仍有代码路径，可从主窗口切） | 不是死代码，别随手删 |
| `workers.py` | 后台任务封装（QThread） | 网络请求一律走这里，别在主线程发 |

---

## 3. 一次启动 / 下载 / 联机发生了什么

启动：

1. `main.py` 设 DPI、缩放、字体、主题，读 `cfg`
2. `MainWindow` 构建导航轨与各页面，`install_motion_fx` 装全局动效
3. 2 秒后 `core/update.py` 拉 `<server_base>/version.json`，比 `VERSION` 大就提示更新
4. 选版本 → `core/install.py` 补文件（缺失才下，镜像优先，走 `core/net.py` 全局下载槽）
5. `core/java.py` 确认 Java → `core/launch.py` 拼参数拉起进程，日志回流 UI

联机（1.17.x）：`terracotta.py` 首次下载 0.4.2 组件 → 以 `--hmcl handshake.json` 拉起本地帮助进程 → 建房 / 进房 → 公共节点从 EasyTier 社区监测站获取并缓存 10 分钟。

数据目录：Windows `%APPDATA%\JiaMCL\`，内含 `config.json` / `java/` / `meta/` / `logs/`。

---

## 4. 外部依赖（都是公开接口，别写死 key）

| 用途 | 地址 |
| --- | --- |
| 版本清单 | `launchermeta.mojang.com`、镜像 `bmclapi2.bangbang93.com` |
| 资源文件 | `resources.download.minecraft.net` |
| Java | Adoptium Temurin API |
| 加载器 | Fabric Meta、`maven.neoforged.net`、Quilt、OptiFine |
| 模组 | Modrinth API |
| 微软登录 | `login.microsoftonline.com` / `login.live.com` |
| 陶瓦联机 | `github.com/burningtnt/Terracotta`、Gitee 镜像、EasyTier 社区监测站 |
| AI | `text.pollinations.ai` |
| 音乐 | 网易云 / QQ 音乐非官方接口 |
| 自有服务端 | `http://m.jiamc.cc:35164/jiamc`（默认值，设置页可改） |

这些接口全部可能变。接手后第一件事：把 `core/netease.py`、`core/qqmusic.py`、`core/ai.py`、`core/terracotta.py` 各跑一次确认还活着。

---

## 5. 构建与发布

**不在本地编译。** 全部由 `.github/workflows/build.yml` 云端跑：

- `push` 到 `main` / 提 PR：代码检查 + 打包，产物作为 Artifact 保留 14 天
- 打 `v1.17.1` 这类标签：先校验 `tag == core/config.py 的 VERSION`，再签名、生成 SHA256、自动建 Release 并上传 exe + `.sha256` + `LICENSE` + `THIRD_PARTY_LICENSES.md`，最后把 `server/version.json` 同步提交回 main
- 标签里带 `-`（如 `v0.1.0-beta`）自动勾「预发布版」

CI 的检查项（`check` job，Linux）：

1. `ruff check .`（`ruff.toml` 里只开「会炸」的规则：E9 / F，风格类 E402 / E741 / F811 / F841 暂时 ignore）
2. `python -m compileall core ui main.py`
3. core 基础导入 + `core.issue` 导入
4. 离屏 Qt 下 import 全部 `ui.*` 模块（`QT_QPA_PLATFORM=offscreen`）
5. `tools/test_issue.py` 冒烟
6. `tools/ci_docs.py`（打标签时 `--strict`）：UTF-8、version.json 字段、CHANGELOG 有当前版本、文档内相对链接可达

**版本号要同步的三处**（漏一处就会出现「文件名 1.17.1、界面显示别的」）：

1. `core/config.py` → `VERSION = "x.y.z"`（唯一来源，CI 读这里）
2. `main.py` → `SetCurrentProcessExplicitAppUserModelID("JiaMCL.x.y.z")`（影响任务栏分组，仍是硬编码）
3. `server/version.json` → `version` / `url`（Release 时 CI 自动改，平时不用管）

`CHANGELOG.md` 必须有当前版本的 `## [x.y.z]` 章节，否则打标签时 `ci_docs.py --strict` 会失败、Release 说明也生成不出来。

### 代码签名

- 固定证书：自签名 Code Signing，主体 `CN=JiaMCL (xzz678), O=JiaMC, C=CN`，RSA 3072 / SHA256，有效期至 2036-12-10
- 私钥绝不入库：`.pfx` 的 Base64 存在仓库 Secret `CODE_SIGN_PFX_BASE64`，口令存在 `CODE_SIGN_PASSWORD`
- CI：导入证书 → `signtool sign /fd SHA256 /tr http://timestamp.digicert.com` → `signtool verify /pa`，任一步失败断构建
- 自签名根不在系统信任库，CI 内把证书装进 `LocalMachine\Root` 与 `TrustedPublisher` 才能过 `verify /pa`；用户机器上仍会提示「未知发布者」，属预期
- 若误把密钥提交进仓库：先换发密钥，再 `git filter-repo` 清历史并强推——只删文件无效

---

## 6. 已知问题与坑（按危险程度排序）

1. **陶瓦公共节点会失效**：1.17.1 的修复是从 EasyTier 社区监测站动态取在线可中转节点，并合并陶瓦内置节点。监测站若也挂，表现是「一直正在连接房主」。改联机先看 `core/terracotta.py` 与日志里 `public.easytier.*` 的 Timeout。
2. **默认服务端是明文 HTTP**（`http://m.jiamc.cc:35164`）：token 在链路上裸奔，建议上 HTTPS。
3. **`server/api/config.php` 里是数据库占位口令**：部署 VPS 时要改成本机实际值，注意别把改好的版本提交回来。
4. **`ui/pages.py` 92KB、`instance_page.py` 67KB、`main_window.py` 63KB**：两个人同时改必然冲突，建议按页拆。
5. **`main.py` 的版本号是硬编码字符串**，不跟 `VERSION` 联动，发版别忘改。
6. **`upx=True` 但 CI runner 没有 UPX**：PyInstaller 打一条 warning 后跳过，产物偏大，别以为压缩生效。
7. **onefile 首启慢**：每次运行解压到临时目录，杀软扫描导致首启 3–8 秒，onefile 的固有代价。
8. **`JIAMCL_DOWNLOAD_THREADS` 开太大**（上限 128）会触发部分镜像限流，默认 64 是 PCL 的对齐值。
9. **`tools/` 下有 280+ 个一次性脚本**（`patch_*` / `bump_*` / `dbg_*` / `shot_*`），历史补丁，现在没有任何地方调用，别当生产代码看。
10. **音乐页与 AI 助手依赖非官方 / 免费接口**：失效时表现为「一直加载中」，不是死循环。
11. **极简页（`ui/minimal.py`）仍在**：1.14.0 只是从主路径移出，代码与切换入口都保留着，删之前先确认 `main_window` 的引用。

---

## 7. 接手第一步

```powershell
# 1. 装依赖并跑起来
python -m pip install -r requirements.txt
python main.py

# 2. 确认能联网：打开「版本」页，看清单能不能拉到

# 3. 确认能登录：微软登录走一遍 device code

# 4. 确认发版链路：改版本号 + 补 CHANGELOG → 推 main → 看 Actions 是否绿 → 打标签
```

## 8. 待办（按优先级）

- [ ] 默认服务端切 HTTPS
- [ ] 拆分 `ui/pages.py`、`ui/instance_page.py`
- [ ] `main.py` 版本号改为引用 `core.config.VERSION`
- [ ] 清理 `tools/` 下的一次性脚本（保留 `ci_*.py` 与 `test_*.py`）
- [ ] 关掉或安装 UPX，让 spec 与实际一致
- [ ] 音乐页 / 陶瓦节点做更明确的失效提示与超时
- [ ] 历史 Release（v1.8.4、v1.8.7）与 0.1.0-beta 的版本号倒挂问题收敛
