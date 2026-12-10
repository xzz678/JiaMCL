# 贡献与协作规范

## 分支与提交

- 主分支 `main`，始终保持可构建、可发布
- 功能改动走 `feat/xxx`，修 bug 走 `fix/xxx`，文档走 `docs/xxx`
- 合并方式用 **Squash merge**，保证 `main` 上一条提交对应一件事

### 提交信息格式

采用 Conventional Commits，一句话说清「做了什么」，不要写「update」「修改一下」。

```
<type>(<scope>): <subject>
```

| type | 用于 |
| --- | --- |
| `feat` | 新功能（用户能感知） |
| `fix` | 修 bug |
| `perf` | 性能、体积、启动速度 |
| `refactor` | 不改行为的重构 |
| `ui` | 仅界面 / 样式调整 |
| `build` | 打包配置、spec、依赖版本 |
| `ci` | GitHub Actions |
| `docs` | 文档 |
| `chore` | 杂项 |

`scope` 用模块名：`launch`、`auth`、`mods`、`music`、`theme`、`pages` 等。

示例：

```
feat(netplay): e4mc 按实例版本选择 mods 目录
fix(auth): 微软登录令牌续期失败导致 401
perf(build): 关闭 UPX 避免 CI 空跑压缩
docs(handover): 补充 1.8.4 版本号不一致说明
```

### 不要提交的东西

`.gitignore` 已经拦住：`dist/`、`build/`、`*.exe`、`*.log`、`__pycache__/`、`crash_frames/`。
**不要把本地打出来的 exe 提交到仓库**，也不要上传到 Release——Release 只认 CI 产物。

---

## Issue 规范

- 应用内入口优先：崩溃弹窗「提交议题」或「设置 → 关于 → 问题反馈」，会自动生成脱敏报告（版本 / 系统 / 账号类型 / 日志尾部，令牌与用户名路径自动打码）并跳转到对应表单
- 手动提 Issue 前先用关键词搜一下有没有重复
- 选对模板：`Bug 报告` / `功能建议`，两者都不合适的选空白（已关闭，请选模板）
- Bug 报告必须包含：版本号（界面左下角或设置页可见）、Windows 版本、复现步骤、报错截图或日志
- 日志位置：`%APPDATA%\JiaMCL\logs\`
- 涉及启动失败的，附上 `logs/latest.log` 与崩溃弹窗内容

一个 Issue 只讲一件事。混在一起的会被要求拆开。

---

## 发版流程

云端构建，本地不参与。

```powershell
# 1. 确认工作区干净，在 main 上
git checkout main
git pull

# 2. 改版本号（三处都要改！）
#    core/config.py  ->  VERSION = "0.2.1"
#    main.py         ->  SetCurrentProcessExplicitAppUserModelID("JiaMCL.0.2.1")
#    CHANGELOG.md    ->  新增 [0.2.1] - YYYY-MM-DD 小节

# 3. 提交并推送
git add -A
git commit -m "chore(release): 0.2.1"
git push origin main

# 4. 等 main 上 CI 变绿（Artifact 能下到 JiaMCL-0.2.1.exe）

# 5. 打标签触发发布
git tag v0.2.1
git push origin v0.2.1

# 6. CI 会校验 tag == VERSION 与 CHANGELOG 章节，然后自动建 Release（说明取自 CHANGELOG）并上传 exe + sha256
#    校验失败会直接红，说明第 2 步漏改了
```

发布后同步 `server/version.json`，老用户才会收到更新提示。**这一步 CI 已自动化**：Release 发出后，Actions 会用 `tools/ci_sync_version.py` 从 CHANGELOG 取 notes 更新 `version` / `url` / `notes`，并以 `github-actions[bot]` 名义提交回 `main`，盯一眼那次提交即可。本地手动改时格式如下：

```json
{
  "version": "0.2.1",
  "notes": "1. xxx\n2. xxx",
  "url": "https://github.com/xzz678/JiaMCL/releases/download/v0.2.1/JiaMCL-0.2.1.exe",
  "force": false
}
```

### 回滚

产物有问题就删 Release 与 tag，改完重新走一遍。**不要**手动往 Release 里传本地 exe。

---

## 密钥与凭据（硬性规定）

签名证书、口令、API Key、token 一律**不得进入仓库**，包括提交历史。

正确流程：

1. 密钥文件（`*.pfx` / `*.p12` / `*.jks` / `*.keystore` / `*.pem`）只存在本地或网盘，**放在仓库目录之外**
2. 转成 Base64 存入仓库 `Settings → Secrets and variables → Actions`，命名统一用大写下划线（如 `CODE_SIGN_PFX_BASE64`）
3. CI 里在 `RUNNER_TEMP` 还原临时文件，用完即弃，不要 `echo` 内容，不要打进 artifact
4. `.gitignore` 已兜底 `*.pfx` / `*.p12` / `*.key`

**如果不小心提交了**：先撤销/换发该密钥（公开即视为泄露），再用 `git filter-repo` 或 BFG 清理历史并强制推送。只删文件不留痕是无效的，历史里照样能取到。

公开的 `.cer`（只含公钥）可以提交，也可以挂到 Release 方便用户手动信任。

---

## 代码约定

- 提交前本地自查：`ruff check . && python tools/test_issue.py && python tools/ci_docs.py`（CI 上同款，配置在 `ruff.toml`，只挡真错误不卡风格）
- 网络请求一律放 `ui/workers.py` 的后台任务里，不要在 UI 线程直接 `urlopen`
- `core/` 不 import PySide6，保持可测试
- 新增配置项要写进 `core/config.py` 的 `DEFAULTS`，老用户升级时才不会 KeyError
- 字符串一律 UTF-8 保存。历史上有文件被按 GBK 读写过一次，留下了乱码注释，别再犯
- 改 `core/launch.py` 或 `core/install.py` 后必须实机启动一次验证，CI 只能保证打得出来，保不了能进游戏