import urllib.request
import json

try:
    with urllib.request.urlopen("http://localhost:9222/json") as resp:
        data = json.loads(resp.read())
        print(json.dumps(data, indent=2))
except Exception as e:
    print(f"Error connecting to Chrome DevTools: {e}")
