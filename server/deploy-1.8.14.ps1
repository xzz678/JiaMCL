# ============================================================
#  JiaMCL 1.8.14 线上版本信息发布
#  在 VPS（远程桌面）上运行：右键 →「使用 PowerShell 运行」
#  前置：把本机的 JiaMCL-1.8.14.exe 上传到 VPS 的 D:\gg\JiaMCL-1.8.14.exe
#  作用：写完 version.json（UTF-8 无 BOM，避免中文乱码）+ 线上核验
# ============================================================

$ErrorActionPreference = 'Stop'

$exe    = "D:\gg\JiaMCL-1.8.14.exe"        # 上传后的 exe
$webExe = "D:\gg\JiaMCL-1.8.14.exe"        # 对外直链目录（http://m.jiamc.cc:35164/JiaMCL-1.8.14.exe）
$ver    = "D:\gg\jiamc\version.json"       # 站点根里的 version.json
$verUrl = "http://m.jiamc.cc:35164/jiamc/version.json"
$exeUrl = "http://m.jiamc.cc:35164/JiaMCL-1.8.14.exe"

if (-not (Test-Path $exe)) {
    Write-Host "找不到 $exe" -ForegroundColor Red
    Write-Host "先用宝塔文件管理把 JiaMCL-1.8.14.exe 传到 D:\gg\，再跑本脚本。"
    exit 1
}

# 1) 确保 exe 在对外的目录里
$exeDir = Split-Path $webExe
New-Item -ItemType Directory -Force -Path $exeDir | Out-Null
if ($exe -ne $webExe) { Copy-Item -LiteralPath $exe -Destination $webExe -Force }

# 2) 写 version.json（无 BOM，中文不乱码）
$json = @'
{
  "version": "1.8.14",
  "notes": "1. QQ 音乐「我喜欢」修好：歌单字段名修正，实测同步 295 首\n2. 新增「歌单」入口：我喜欢 + 账号自建歌单，点开直接听\n3. 网易云同样支持「我喜欢」与账号歌单同步\n4. 极简窗口去掉白色顶栏与退出按钮，改为可拖动的无边框深色窗口\n5. 修复整合包启动后不加载 mod（游戏目录改为版本隔离目录）",
  "url": "http://m.jiamc.cc:35164/JiaMCL-1.8.14.exe",
  "force": false
}
'@

New-Item -ItemType Directory -Force -Path (Split-Path $ver) | Out-Null
[IO.File]::WriteAllText($ver, $json, (New-Object Text.UTF8Encoding $false))

Write-Host ("version.json 已写入: " + $ver) -ForegroundColor Green
Write-Host ("exe 大小: " + (Get-Item $webExe).Length)

# 3) 线上核验
Start-Sleep -Seconds 2
try {
    $r = Invoke-WebRequest $verUrl -UseBasicParsing -TimeoutSec 20
    Write-Host ("线上 version.json: HTTP " + $r.StatusCode)
    Write-Host $r.Content
} catch { Write-Host ("version.json 核验失败: " + $_.Exception.Message) -ForegroundColor Red }

try {
    $h = Invoke-WebRequest $exeUrl -Method Head -UseBasicParsing -TimeoutSec 30
    Write-Host ("线上 exe: HTTP " + $h.StatusCode + "  Content-Length=" + $h.Headers['Content-Length'])
} catch { Write-Host ("exe 核验失败: " + $_.Exception.Message) -ForegroundColor Red }

Write-Host "完成。客户端启动 2 秒后会自动比对，版本低于 1.8.14 的会弹更新提示。"
