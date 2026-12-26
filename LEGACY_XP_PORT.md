# 旧系统（XP ~ 8.1）适配可行性与移植方案

> 目标：让 JiaMCL 能在 Windows XP SP3 / 7 SP1 / 8.1 上**真实启动**。本文是现状扫描结论 + 移植清单，不是已出包的说明。

## 一、结论（先说硬限制）

- 当前 1.8.43 基于 **PySide6 6.12 / Qt6 + Python 3.14**。Qt 6.12 官方只支持 **Win10 1809 及以上**，PySide6 要求 Python ≥ 3.10；这套包在 XP / 7 / 8.1 上双击不会启动，属于运行时不兼容，改界面参数救不回来。
- **XP 没有官方 Python 和 Qt**：只能走民间工具链——R-YaTian 打包的 Python 3.7.17 WinXP 版 + `pyqt5-winxp`（Qt 5.15 垫片重打包，32 位，YY-Thunks / VC-LTL 垫片把新版 API 映射到 XP）。
- **本机（Win11，仅装了 Python 3.12 / 3.14）装不了 XP 解释器和 32 位 winxp 轮子，也没有 XP / 7 / 8.1 虚拟机**，因此无法在这里产出并验证「XP 真实可启动」的 exe。现在直接打出的包仍是 Qt6 / 3.14，到旧系统必失败。
- 也就是说：**XP 特供版不是重新打包，而是一次 Qt5 降级移植**，且必须在旧系统真机或 VM 里回归验证。

## 二、目标运行时分档

| 系统 | Python 运行时 | Qt 绑定 | 架构 |
| --- | --- | --- | --- |
| Windows XP SP3 | 3.7.17 民间 XP 补丁版（R-YaTian） | `pyqt5-winxp` 5.15.x（Qt5.15 重打包） | 32 位 |
| Windows 7 SP1 | 3.8（最后官方支持 Win7 的 Python 线） | PyQt5 5.15.11 | 32 / 64 位 |
| Windows 8.1 | 3.8 / 3.10 | PyQt5 5.15.11 | 32 / 64 位 |

> Qt 5.15 官方支持 Win7 / 8.1 / 10 / 11，32 与 64 位都有 wheel；Qt 6 不再支持 32 位和 Win10 以下系统。

## 三、必须做的移植工作

### 1. 绑定替换（PySide6 → PyQt5 / PySide2）

代码里共有 **286 处** `from PySide6...` 导入，集中在 `ui/` 与少量 `core/skin.py`、`core/skins_lib.py`。统一走一个兼容导入层，而不是逐文件改包名：

- 信号 / 槽：PySide6 `Signal` / `Slot` ↔ PyQt5 `pyqtSignal` / `pyqtSlot`。
- 枚举：多数同名（`Qt.Key_A`、`Qt.AlignCenter`）；个别需补作用域，按 Qt5 文档逐个对齐。
- 连接语法 `obj.signal.connect(...)` 两边一致，基本不用改。
- `QApplication`、`QWidget`、布局、绘图类两边同名同构。

### 2. 多媒体层重写（最难，阻塞 XP 版出功能）

以下文件用的是 **Qt6 的 `QAudioOutput + QMediaPlayer`**，Qt5 没有 `QAudioOutput`：

- `ui/music.py`
- `ui/music_native.py`
- `ui/immersive.py`

Qt5 对应做法是 `QMediaPlayer` + `QMediaService` / 音量控制接口，播放状态枚举名称也有差异。XP / 32 位版建议先把**在线音乐播放、沉浸式全屏**降级或禁用，只保留纯界面，避免在多媒体适配里卡住主流程。

### 3. 特性裁剪 / 降级（XP / 32 位）

- 音乐在线播放、沉浸式全屏：XP 版先降级为占位或关闭。
- 毛玻璃、模糊、阴影、透明等特效控件（`QGraphicsBlurEffect` / `QGraphicsDropShadowEffect` / `QGraphicsOpacityEffect`）Qt5 都有，可保留，按 Qt5 效果能力呈现。
- 高 DPI 策略按 Qt5 能力设置，不再用 Qt6 的 DPI 接口。

### 4. 依赖锁版本（3.7 / 3.8 可用线）

- PyQt5 5.15.11（XP 目标改用 `pyqt5-winxp`）
- Pillow 锁到 9.5.x（3.7 最后可用线；当前 requirements 里的 Pillow 10 不支持 3.7）
- qrcode：纯 Python，3.7 可用
- 去掉 Python 3.10+ 语法与 Pillow 10 调用

### 5. 打包

- 用对应旧解释器（3.7 / 3.8）+ 对应旧版 PyInstaller（5.x）出 32 位 onefile。
- XP 目标必须在 XP 工具链环境里构建；Win7 / 8.1 目标可用 3.8 + PyQt5 构建。

## 四、代码现状扫描结果（已核对）

- **客户端 `core/` / `ui/` 未发现** `match/case`、海象运算符 `:=`、`X | None` 联合类型、内置泛型注解（`list[int]` 等），语法层面基本可降到 3.7。
- `server/relay/relay_server.py` 里的 `list[int]` / `dict` 注解属于服务端，不进客户端包，不影响 XP 客户端。
- `core/` 第三方依赖为空，只用到标准库（json / os / re / shutil / zipfile / pathlib / urllib / ctypes / http.server / secrets / datetime / subprocess / tarfile / hashlib / base64 / uuid / threading 等），这些在 3.7 都存在。
- QtMultimedia 引用集中在上面列出的 3 个音乐 / 沉浸文件；其余特效控件 Qt5 可保留。
- `core/memory.py` 的 `ctypes` 调 `NtSetSystemInformation` 是 Win 专用逻辑，XP 上 API 行为需单独验证，不属于 Python 兼容问题。

## 五、验证缺口（必须补齐才算「真实可启动」）

1. 必须在 **XP SP3 / Win7 SP1 / Win8.1** 真机或 VM 里走完整流程：首启 → 登录 / 选账号 → 选版本 → 启动游戏。
2. 本机只能保证在当前 Win11 + Qt6 下编译运行；旧系统首启、DPI、字体、32 位内存占用都要旧环境回归。
3. 音乐 / 多媒体在 XP 上是否出声，取决于 Qt5 多媒体后端在旧系统的可用性，需实测。

## 六、要真正出包，需要满足其一

- **提供一台 Win7 / 8.1（或 XP）虚拟机或真机**，在里面装对应 Python + Qt5 工具链，我按上面清单移植并在该环境构建、回归；
- **或允许本机安装 Python 3.8 + PyQt5 5.15.11**，先出一个能在本机冒烟的 Qt5 版（目标 Win7 / 8.1）；XP 仍必须用 winxp 工具链单独构建和验证，无法靠这个包覆盖。

## 七、不建议的做法

- 直接把现 Qt6 / 3.14 exe 改名「XP 特供版」：在旧系统无法启动，属于伪兼容。
- 用兼容模式 / 注册表假象绕过：缺的是 Qt6 运行库和系统 API，兼容模式无法补齐。
