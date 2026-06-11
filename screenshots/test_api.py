import urllib.request
import json

url = "http://localhost:8000/api/route/find"
payload = {
    "origin": {"lat": 12.917, "lng": 77.6229},
    "destination": {"lat": 12.9716, "lng": 77.5946},
    "mode": "fastest"
}

req = urllib.request.Request(
    url,
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"},
    method="POST"
)

try:
    resp = urllib.request.urlopen(req, timeout=60)
    data = json.loads(resp.read())
    routes = data.get("routes", [])
    print(f"SUCCESS - Routes: {len(routes)}")
    for r in routes:
        print(f"  [{r.get('route_id')}] {r.get('label')}")
        print(f"    Distance: {r.get('distance_km')} km")
        print(f"    Time: {r.get('estimated_time_min')} min")
        print(f"    Health: {r.get('road_health_score')}")
        print(f"    Potholes: {r.get('pothole_count')}")
        print(f"    Construction: {r.get('construction_blocks')}")
        geom = r.get("geometry", [])
        print(f"    Geometry: {len(geom)} points")
        colors = r.get("segment_colors", [])
        print(f"    Segment colors: {len(colors)} segments")
except Exception as e:
    print(f"ERROR: {e}")

# Also test CORS preflight
print("\n--- CORS preflight test ---")
req2 = urllib.request.Request(url, method="OPTIONS")
req2.add_header("Origin", "http://localhost:3000")
req2.add_header("Access-Control-Request-Method", "POST")
req2.add_header("Access-Control-Request-Headers", "content-type")
try:
    resp2 = urllib.request.urlopen(req2, timeout=10)
    print(f"OPTIONS status: {resp2.status}")
    print(f"CORS headers: {dict(resp2.headers)}")
except Exception as e:
    print(f"OPTIONS error: {e}")
