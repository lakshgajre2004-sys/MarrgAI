import subprocess
import os
import time

chrome_paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Users\Laksh\AppData\Local\Google\Chrome\Application\chrome.exe"
]

found_path = None
for path in chrome_paths:
    if os.path.exists(path):
        found_path = path
        break

if not found_path:
    print("Chrome not found in standard paths!")
else:
    print(f"Found Chrome at: {found_path}")
    # Start Chrome with remote debugging
    cmd = [
        found_path,
        "--remote-debugging-port=9222",
        "--headless",
        "--disable-gpu",
        "--no-sandbox"
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    time.sleep(2)
    # Check if process is still running
    if proc.poll() is None:
        print("Chrome started successfully with remote debugging on port 9222!")
    else:
        out, err = proc.communicate()
        print(f"Chrome failed to start. Return code: {proc.returncode}")
        print(f"Stdout: {out.decode()}")
        print(f"Stderr: {err.decode()}")
