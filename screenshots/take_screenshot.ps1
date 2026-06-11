# Minimize all windows to clear the screen
(New-Object -ComObject Shell.Application).MinimizeAll()
Start-Sleep -Seconds 2

# Start Brave with the URL (in case it wasn't open or to make sure it loads)
Start-Process brave "http://localhost:3000"
Start-Sleep -Seconds 6

# Bring Brave to foreground and maximize it
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Win32 {
    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    public static extern bool SetForegroundWindow(IntPtr hWnd);
    
    [DllImport("user32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    public static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
}
"@

# Filter specifically for the brave process running the SmartRoute app
$proc = Get-Process | Where-Object {$_.ProcessName -eq "brave" -and $_.MainWindowTitle -like "*SmartRoute*"}
if ($proc) {
    Write-Host "Found Brave SmartRoute process: $($proc[0].Id)"
    $hwnd = $proc[0].MainWindowHandle
    # 9 = Restore, 3 = Maximize
    [Win32]::ShowWindow($hwnd, 9)
    [Win32]::SetForegroundWindow($hwnd)
    [Win32]::ShowWindow($hwnd, 3)
    Start-Sleep -Seconds 3
} else {
    Write-Host "SmartRoute Brave window not found, trying general brave process with main window"
    $proc = Get-Process -Name "brave" | Where-Object {$_.MainWindowTitle -ne ""}
    if ($proc) {
        $hwnd = $proc[0].MainWindowHandle
        [Win32]::ShowWindow($hwnd, 9)
        [Win32]::SetForegroundWindow($hwnd)
        [Win32]::ShowWindow($hwnd, 3)
        Start-Sleep -Seconds 3
    }
}

# Take screenshot
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$screen = [System.Windows.Forms.Screen]::PrimaryScreen
$bounds = $screen.Bounds
$bitmap = New-Object System.Drawing.Bitmap($bounds.Width, $bounds.Height)
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
$bitmap.Save("C:\Users\Laksh\MargAI\smartroute\screenshots\current.png", [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bitmap.Dispose()

Write-Host "Screenshot taken successfully."
