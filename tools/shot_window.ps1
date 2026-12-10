Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PW {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint flags);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  public struct RECT { public int L, T, R, B; }
}
"@
$p = Get-Process -Name JiaMCL | Where-Object { $_.MainWindowTitle } | Select-Object -First 1
$h = $p.MainWindowHandle
$r = New-Object PW+RECT
[PW]::GetWindowRect($h, [ref]$r) | Out-Null
$w = $r.R - $r.L; $ht = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $ht
$g = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $g.GetHdc()
[PW]::PrintWindow($h, $hdc, 2) | Out-Null
$g.ReleaseHdc($hdc)
$base = 'C:\Users\zhang\Doubao\chats\2026-12-06\new-chat-1\JiaMCL\tools\preview'
$bmp.Save("$base\run_132.png", [System.Drawing.Imaging.ImageFormat]::Png)
$crop = $bmp.Clone((New-Object System.Drawing.Rectangle 0,0,[Math]::Min(360,$w),[Math]::Min(170,$ht)), $bmp.PixelFormat)
$crop.Save("$base\run_132_corner.png", [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
"saved $w x $ht"