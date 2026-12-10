# ============================================================
#  部署后自检 → 通过则断开远程桌面 → 让本机睡眠
#  在本机（这台电脑）运行，不是 VPS
#  用法：右键「使用 PowerShell 运行」
# ============================================================

$ErrorActionPreference = 'Stop'

$base = Read-Host "服务端地址（回车默认 http://m.jiamc.cc:35164）"
if ([string]::IsNullOrWhiteSpace($base)) { $base = "http://m.jiamc.cc:35164" }
$base = $base.TrimEnd('/')

Write-Host "`n[1/3] 检查 version.json ..." -ForegroundColor Cyan
$verOk = $false
try {
    $v = Invoke-RestMethod "$base/version.json" -TimeoutSec 12
    Write-Host ("  版本 " + $v.version + "  OK") -ForegroundColor Green
    $verOk = $true
} catch {
    Write-Host "  失败：$($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n[2/3] 检查 api/ping.php ..." -ForegroundColor Cyan
$apiOk = $false
try {
    $r = Invoke-RestMethod "$base/api/ping.php" -TimeoutSec 12
    if ($r.ok) {
        Write-Host ("  PHP " + $r.php + "  数据库 OK") -ForegroundColor Green
        $apiOk = $true
    } else {
        Write-Host ("  PHP " + $r.php + "  数据库失败：" + $r.db) -ForegroundColor Red
    }
} catch {
    Write-Host "  失败：$($_.Exception.Message)" -ForegroundColor Red
}

Write-Host "`n[3/3] 注册/登录接口 ..." -ForegroundColor Cyan
if ($apiOk) {
    $rand = -join ((48..57) + (97..122) | Get-Random -Count 6 | ForEach-Object { [char]$_ })
    $u = "test_$rand"
    try {
        $reg = Invoke-RestMethod "$base/api/register.php" -Method Post -ContentType 'application/json' `
               -Body (@{username=$u; password='123456'; email=''} | ConvertTo-Json) -TimeoutSec 12
        if ($reg.ok) {
            Write-Host "  注册 $u 成功" -ForegroundColor Green
            $me = Invoke-RestMethod "$base/api/me.php" -Headers @{ Authorization = "Bearer $($reg.token)" } -TimeoutSec 12
            if ($me.ok) { Write-Host ("  token 校验通过：" + $me.user.username) -ForegroundColor Green }
        } else {
            Write-Host ("  注册失败：" + $reg.error) -ForegroundColor Red
        }
    } catch { Write-Host "  接口异常：$($_.Exception.Message)" -ForegroundColor Red }
}

if (-not ($verOk -and $apiOk)) {
    Write-Host "`n自检没全过，先不睡眠。修好后再跑一次本脚本。" -ForegroundColor Yellow
    exit
}

Write-Host "`n全部通过：断开远程桌面 → 本机睡眠" -ForegroundColor Green
Get-Process mstsc -ErrorAction SilentlyContinue | ForEach-Object { $_.CloseMainWindow() | Out-Null }
Start-Sleep -Seconds 3
Start-Process rundll32.exe 'powrprof.dll,SetSuspendState 0,1,0' -WindowStyle Hidden
