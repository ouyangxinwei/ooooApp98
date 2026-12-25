<#
focus_window.ps1 —— 录制前把目标窗口最大化并置顶（TopMost），不最小化、不关闭其他窗口。
适配 gdigrab 只能采集桌面、无法按标题抓窗的环境。
用法：powershell -File focus_window.ps1 -TitlePrefix "Five-Minute"
#>
param([string]$TitlePrefix = "Five-Minute")

Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WinFocus2 {
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumWindowsProc cb, IntPtr lp);
  public delegate bool EnumWindowsProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint flags);
  public static IntPtr Find(string prefix) {
    IntPtr found = IntPtr.Zero;
    EnumWindows((h, l) => {
      if (!IsWindowVisible(h)) return true;
      var sb = new StringBuilder(256); GetWindowText(h, sb, 256);
      if (sb.ToString().StartsWith(prefix)) { found = h; return false; }
      return true;
    }, IntPtr.Zero);
    return found;
  }
}
"@

$target = [WinFocus2]::Find($TitlePrefix)
if ($target -eq [IntPtr]::Zero) { Write-Error "未找到标题前缀为 $TitlePrefix 的窗口"; exit 1 }

$HWND_TOPMOST = [IntPtr]-1
$SWP_NOMOVE = 0x0002; $SWP_NOSIZE = 0x0001; $SWP_SHOWWINDOW = 0x0040
[WinFocus2]::ShowWindow($target, 3) | Out-Null            # SW_MAXIMIZE
Start-Sleep -Milliseconds 500
[WinFocus2]::SetWindowPos($target, $HWND_TOPMOST, 0, 0, 0, 0, $SWP_NOMOVE -bor $SWP_NOSIZE -bor $SWP_SHOWWINDOW) | Out-Null
[WinFocus2]::BringWindowToTop($target) | Out-Null
Start-Sleep -Milliseconds 800
Write-Output "target=$target topmost=maximized"
