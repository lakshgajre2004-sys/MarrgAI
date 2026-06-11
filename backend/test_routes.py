import urllib.request
import json
import time

URL = "http://localhost:8000/api/route/find"
HEADERS = {"Content-Type": "application/json"}

ORIGIN = {"lat": 12.9170, "lng": 77.6229}      # Silk Board
DESTINATION = {"lat": 12.9716, "lng": 77.5946}  # Indiranagar

def test_mode(mode):
    payload = json.dumps({
        "origin": ORIGIN,
        "destination": DESTINATION,
        "mode": mode
    }).encode()
    req = urllib.request.Request(URL, data=payload, headers=HEADERS, method="POST")
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            elapsed = time.time() - t0
            data = json.loads(resp.read())
            routes = data.get("routes", [])
            print(f"=== MODE: {mode.upper()} ===")
            print(f"  Response time : {elapsed:.2f}s")
            print(f"  Routes found  : {len(routes)}")
            for r in routes:
                geom = r.get("geometry", [])
                rid = r.get("route_id", "?")
                label = r.get("label", "?")
                print(f"  [{rid}] {label}")
                print(f"    Distance     : {r.get('distance_km')} km")
                print(f"    Est. Time    : {r.get('estimated_time_min')} min")
                print(f"    Congestion   : {r.get('congestion_level')}")
                print(f"    Road Health  : {r.get('road_health_score')}")
                print(f"    Potholes     : {r.get('pothole_count')}")
                print(f"    Construction : {r.get('construction_blocks')}")
                print(f"    Geometry pts : {len(geom)}")
                if geom:
                    print(f"    First coord  : {geom[0]}")
                    print(f"    Last coord   : {geom[-1]}")
    except Exception as e:
        print(f"ERROR ({mode}): {e}")
    print()

if __name__ == "__main__":
    print("SmartRoute Bengaluru - End-to-End Routing Test")
    print(f"Origin     : Silk Board  {ORIGIN}")
    print(f"Destination: Indiranagar {DESTINATION}")
    print("-" * 50)
    for mode in ["fastest", "smoothest", "safest"]:
        test_mode(mode)
