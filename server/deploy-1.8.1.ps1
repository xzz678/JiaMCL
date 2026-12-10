# 在服务器（远程桌面里）的 PowerShell 窗口里运行：
# 1) 先把 JiaMCL-1.8.1.exe 放到 D:\gg\ （宝塔文件管理上传，或复制过去）
# 2) 再右键「用 PowerShell 运行」本脚本，或直接粘贴内容
# 3) 脚本会写 version.json 并做线上核验

$exe   = "D:\gg\JiaMCL-1.8.1.exe"
$ver   = "D:\gg\jiamc\version.json"
$verUrl = "http://m.jiamc.cc:35164/jiamc/version.json"

if (-not (Test-Path $exe)) {
    Write-Host "找不到 $exe —— 先把 exe 上传到 D:\gg\ 再跑。"
    exit 1
}

$json = @'
{
  "version": "1.8.1",
  "notes": "1. 右下角音乐浮标与 QQ 音乐 / 网易云播放同步：进度环、暂停/继续、右键下一首都通用\n2. QQ 音乐新增「我喜欢」歌单：列表点心形收藏，可随时打开查看\n3. 灵动视效加强：背景渐变/光斑/反光更明显，卡片改为半透磨砂玻璃 + 白色光边\n4. 网易云页完整功能 + 我喜欢同步 + 登录后不再显示扫码卡\n5. AI 助手可直接操作启动器",
  "url": "http://m.jiamc.cc:35164/JiaMCL-1.8.1.exe",
  "force": false
}
'@

New-Item -ItemType Directory -Force (Split-Path $ver) | Out-Null
[IO.File]::WriteAllText($ver, $json, (New-Object Text.UTF8Encoding $false))

Write-Host "version.json 已写入（UTF-8 无 BOM）"
Write-Host ("exe 大小: " + (Get-Item $exe).Length)

Start-Sleep -Seconds 2
try {
    $r = Invoke-WebRequest $verUrl -UseBasicParsing -TimeoutSec 20
    Write-Host ("线上 version.json: HTTP " + $r.StatusCode)
    Write-Host $r.Content
} catch { Write-Host ("线上核验失败: " + $_.Exception.Message) }

try {
    $h = Invoke-WebRequest "http://m.jiamc.cc:35164/JiaMCL-1.8.1.exe" -Method Head -UseBasicParsing -TimeoutSec 20
    Write-Host ("线上 exe: HTTP " + $h.StatusCode + "  Content-Length=" + $h.Headers['Content-Length'])
} catch { Write-Host ("exe 核验失败: " + $_.Exception.Message) }
