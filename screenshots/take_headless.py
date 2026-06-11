import subprocess
import os
import time

chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
screenshot_path = r"C:\Users\Laksh\MargAI\smartroute\screenshots\headless.png"

if os.path.exists(screenshot_path):
    os.remove(screenshot_path)

cmd = [
    chrome_path,
    "--headless",
    "--disable-gpu",
    "--no-sandbox",
    "--window-size=1920,1080",
    "--virtual-time-budget=10000",
    f"--screenshot={screenshot_path}",
    "http://localhost:3000"
]

print(f"Running command: {' '.join(cmd)}")
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
stdout, stderr = proc.communicate()

print(f"Return code: {proc.returncode}")
print(f"Stdout: {stdout.decode()}")
print(f"Stderr: {stderr.decode()}")

if os.path.exists(screenshot_path):
    print(f"Success! Screenshot created at: {screenshot_path}")
else:
    print("Failed to create screenshot.")
