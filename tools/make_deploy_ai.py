"""生成服务端 AI 部署脚本（base64 内嵌文件，避免中文/编码问题）。"""
import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = ROOT / "server" / "api"

files = {
    "ai.php": API / "ai.php",
    "ai_config.php": API / "ai_config.php",
    "ai_ping.php": API / "ai_ping.php",
    "version.json": ROOT / "server" / "version.json",
}

blocks = []
for name, p in files.items():
    b64 = base64.b64encode(p.read_bytes()).decode()
    blocks.append("$%s_b64 = @'\n%s\n'@" % (name.replace(".", "_"), b64))

script = """# JiaMCL AI proxy deployer (writes files into the site dir, UTF-8 no BOM)
param([string]$Target = 'D:\\gg\\jiamc')
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Target)) { Write-Output "[X] target dir not found: $Target"; exit 1 }

%s

function Write-B64($b64, $name) {
    $path = Join-Path $Target $name
    $bytes = [Convert]::FromBase64String($b64)
    [IO.File]::WriteAllBytes($path, $bytes)
    Write-Output ("[OK] " + $path + "  (" + $bytes.Length + " bytes)")
}

Write-B64 $ai_php_b64 'ai.php'
Write-B64 $ai_config_php_b64 'ai_config.php'
Write-B64 $ai_ping_php_b64 'ai_ping.php'

$vjSrc = Join-Path $Target 'version.json'
$vjNew = Join-Path $Target 'version.new.json'
Write-B64 $version_json_b64 'version.new.json'
if (Test-Path -LiteralPath $vjSrc) {
    Copy-Item -LiteralPath $vjSrc -Destination (Join-Path $Target 'version.json.bak') -Force
    Write-Output '[OK] backup version.json -> version.json.bak'
}
Move-Item -LiteralPath $vjNew -Destination $vjSrc -Force
Write-Output '[OK] version.json updated to 1.6.6'

Write-Output ''
Write-Output 'Now edit ai_config.php and set AI_KEY (one time).'
Write-Output ('Path: ' + (Join-Path $Target 'ai_config.php'))
""" % "\n".join(blocks)

p = ROOT / "server" / "deploy-ai.ps1"
p.write_text(script, "utf-8-sig", newline="\r\n")
print("写入", p, p.stat().st_size, "字节")
