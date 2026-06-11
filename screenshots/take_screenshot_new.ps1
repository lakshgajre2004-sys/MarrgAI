# C# definitions for Win32 API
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

$wshell = New-Object -ComObject WScript.Shell

# Find Brave process with SmartRoute in the title
$proc = Get-Process | Where-Object {$_.ProcessName -eq "brave" -and $_.MainWindowTitle -like "*SmartRoute*"}

if ($proc) {
    Write-Host "Found Brave SmartRoute process: $($proc[0].Id)"
    $hwnd = $proc[0].MainWindowHandle
    
    # Restore and Maximize the window
    [Win32]::ShowWindow($hwnd, 9) # Restore
    Start-Sleep -Milliseconds 500
    [Win32]::ShowWindow($hwnd, 3) # Maximize
    Start-Sleep -Milliseconds 500
    
    # Activate window
    $success = $wshell.AppActivate($proc[0].Id)
    Write-Host "AppActivate by ID status: $success"
    
    # If focus is not active, try activating by title
    if (-not $success) {
        $success = $wshell.AppActivate("SmartRoute")
        Write-Host "AppActivate by title status: $success"
    }
    
    Start-Sleep -Seconds 1
    
    # Refresh page to trigger route search with fixed CORS
    Write-Host "Refreshing page..."
    $wshell.SendKeys("{F5}")
    
    # Wait for reload and route drawing animation (5 seconds)
    Write-Host "Waiting 8 seconds for page reload and route rendering..."
    Start-Sleep -Seconds 8
} else {
    Write-Host "SmartRoute Brave window not found. Launching a new Brave window..."
    Start-Process brave "http://localhost:3000"
    Start-Sleep -Seconds 10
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

Write-Host "Screenshot taken successfully and saved to C:\Users\Laksh\MargAI\smartroute\screenshots\current.png"
