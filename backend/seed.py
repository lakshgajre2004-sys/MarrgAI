import os
import random
import datetime
from datetime import date as dt_date
from sqlalchemy import func
from app.database import SessionLocal, engine, Base
from app.models.road import RoadSegment, TrafficReading
from app.models.hazard import Pothole, ConstructionZone

def calculate_distance_m(lat1, lng1, lat2, lng2):
    """Calculates approximate distance between two coordinates in meters."""
    # 1 degree lat is ~111,000 meters; 1 degree lng is ~111,000 * cos(lat)
    # Bengaluru is around 12.97 lat, cos(12.97) ~ 0.974
    dy = (lat2 - lat1) * 111000.0
    dx = (lng2 - lng1) * 111000.0 * 0.974
    return (dx**2 + dy**2) ** 0.5

def seed_database():
    print("Verifying database schema...")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        # 1. Seed Road Segments (200 segments in Bengaluru)
        segments_count = db.query(RoadSegment).count()
        if segments_count == 0:
            print("Seeding 200 simulated road segments...")
            road_types = ["primary", "secondary", "residential", "service", "motorway"]
            names_by_type = {
                "primary": ["Outer Ring Road", "Sarjapur Road", "Old Madras Road", "Hosur Road", "Bannerghatta Road"],
                "secondary": ["100 Feet Road", "80 Feet Road", "19th Main Road", "27th Main Road", "Hennur Road"],
                "residential": ["Green Glen Layout Main", "BTM 2nd Stage 4th Cross", "Koramangala 4th Block 1st Main", "HSR Sector 2 12th Cross"],
                "service": ["Tech Park Service Road", "Silk Board Flyover Ramp", "Eco Space Lane", "RMZ Access Road"],
                "motorway": ["NICE Toll Expressway", "Electronics City Elevated Tollway", "Kempegowda Airport Expressway"]
            }

            segments_to_add = []
            
            # Bengaluru bounding coordinates roughly: Lat [12.90, 13.02], Lng [77.58, 77.76]
            random.seed(42)  # For deterministic generation
            for i in range(200):
                osm_id = 100000000 + i
                
                # Starting coordinate
                start_lat = random.uniform(12.90, 13.02)
                start_lng = random.uniform(77.58, 77.76)
                
                # End coordinate (close proximity: 200m to 1km)
                end_lat = start_lat + random.uniform(-0.006, 0.006)
                end_lng = start_lng + random.uniform(-0.006, 0.006)
                
                length_m = calculate_distance_m(start_lat, start_lng, end_lat, end_lng)
                road_type = random.choice(road_types)
                name = random.choice(names_by_type[road_type]) + f" (Segment {i+1})"
                
                # Speed limits
                speed_limit = 40
                if road_type == "motorway":
                    speed_limit = 80
                elif road_type == "primary":
                    speed_limit = 60
                elif road_type == "secondary":
                    speed_limit = 50
                elif road_type == "service":
                    speed_limit = 30
                    
                pothole_score = round(random.uniform(1.0, 5.0), 2)
                back_comfort_score = int(120 - 20 * pothole_score)
                back_comfort_score = max(0, min(100, back_comfort_score))
                
                wkt_geom = f"SRID=4326;LINESTRING({start_lng} {start_lat}, {end_lng} {end_lat})"
                
                seg = RoadSegment(
                    osm_id=osm_id,
                    geometry=wkt_geom,
                    length_m=length_m,
                    road_type=road_type,
                    name=name,
                    speed_limit_kmh=speed_limit,
                    pothole_score=pothole_score,
                    back_comfort_score=back_comfort_score,
                    last_ml_update=datetime.datetime.utcnow() - datetime.timedelta(hours=random.randint(1, 24))
                )
                segments_to_add.append(seg)
                
            db.bulk_save_objects(segments_to_add)
            db.commit()
            print(f"Road segments seeded: {len(segments_to_add)}")
        else:
            print(f"Road segments already seeded. Count: {segments_count}")

        # Refresh segments list from DB
        db_segments = db.query(RoadSegment).all()
        segment_ids = [s.id for s in db_segments]

        # 2. Seed 50 Potholes near actual Bengaluru hub locations
        potholes_count = db.query(Pothole).count()
        if potholes_count == 0:
            print("Seeding 50 potholes across major Bengaluru areas...")
            hubs = [
                {"name": "Silk Board area", "lat": 12.9170, "lng": 77.6229},
                {"name": "BTM 2nd Stage", "lat": 12.9166, "lng": 77.6101},
                {"name": "HSR Layout", "lat": 12.9116, "lng": 77.6389},
                {"name": "Koramangala 5th Block", "lat": 12.9352, "lng": 77.6245},
                {"name": "KR Puram bridge", "lat": 13.0082, "lng": 77.6940},
                {"name": "Whitefield Road", "lat": 12.9698, "lng": 77.7499},
                {"name": "Marathahalli", "lat": 12.9591, "lng": 77.6974}
            ]
            
            potholes_to_add = []
            descriptions = [
                "Deep crater in center lane, highly hazardous for two-wheelers",
                "Medium pothole on left shoulder near bus stop",
                "Severe road indentation causing speed bumps and congestion",
                "Water-logged indentation with sharp edges",
                "Crack and pit combination along the lane border"
            ]
            
            for i in range(50):
                hub = random.choice(hubs)
                # ± random offset (approx 200m to 800m)
                lat = hub["lat"] + random.uniform(-0.005, 0.005)
                lng = hub["lng"] + random.uniform(-0.005, 0.005)
                severity = random.randint(1, 5)
                verified = random.choice([True, False])
                verified_at = datetime.datetime.utcnow() - datetime.timedelta(days=random.randint(1, 15)) if verified else None
                
                # Match to nearest road segment in database to associate affected_segment_id
                nearest_segment_id = None
                min_dist = float("inf")
                for s in db_segments:
                    # Quick approximate centroid check
                    # (In production, use PostGIS ST_Distance)
                    # We can use simple distance math
                    # Geometries are LINESTRINGs. Let's just associate it with a random segment for mock simplicity
                    pass
                
                # To be robust, pick a random segment ID
                nearest_segment_id = random.choice(segment_ids)
                
                p = Pothole(
                    location=f"SRID=4326;POINT({lng} {lat})",
                    severity=severity,
                    description=random.choice(descriptions),
                    photo_url="",
                    reported_by=random.choice(["CitizenReporter", "NammaRider", "ORR_DailyCommuter", "anonymous"]),
                    reported_at=datetime.datetime.utcnow() - datetime.timedelta(days=random.randint(1, 30)),
                    verified=verified,
                    verified_at=verified_at,
                    is_active=True,
                    affected_segment_id=nearest_segment_id
                )
                potholes_to_add.append(p)
                
            db.bulk_save_objects(potholes_to_add)
            db.commit()
            print("Potholes seeded.")
        else:
            print("Potholes already seeded.")

        # 3. Seed 10 Construction Zones
        constructions_count = db.query(ConstructionZone).count()
        if constructions_count == 0:
            print("Seeding 10 construction zones...")
            
            # The 5 specific zones requested + 5 other realistic ones
            predefined_zones = [
                {"name": "Namma Metro Phase 2A work near Jayanagar", "lat": 12.9270, "lng": 77.5850, "radius": 300.0, "severity": "major", "desc": "Active metro station construction. Barricades blocking 2 lanes on each side."},
                {"name": "ORR flyover near Tin Factory", "lat": 13.0040, "lng": 77.6750, "radius": 500.0, "severity": "major", "desc": "Tin Factory railway bridge integration & Metro line crossing. Heavy delays expected."},
                {"name": "NICE Road toll plaza expansion", "lat": 12.8720, "lng": 77.5850, "radius": 200.0, "severity": "minor", "desc": "Laying asphalt overlay and installing smart toll lanes."},
                {"name": "Hebbal flyover maintenance", "lat": 13.0360, "lng": 77.5980, "radius": 150.0, "severity": "minor", "desc": "Structural joint replacement. Partial nighttime closures."},
                {"name": "Sarjapur Road widening", "lat": 12.9150, "lng": 77.6780, "radius": 400.0, "severity": "major", "desc": "Widening work, water line pipes laying. Road reduced to single lane."},
                # 5 additional zones
                {"name": "Silk Board Flyover Metro Integration", "lat": 12.9176, "lng": 77.6245, "radius": 300.0, "severity": "major", "desc": "Double decker flyover deck installation work."},
                {"name": "Koramangala 80ft Road Drainage Expansion", "lat": 12.9340, "lng": 77.6140, "radius": 100.0, "severity": "minor", "desc": "Smart City stormwater drain restoration."},
                {"name": "HSR Layout Sector 3 Underpass repair", "lat": 12.9100, "lng": 77.6350, "radius": 200.0, "severity": "road_closed", "desc": "Underpass flooded, cleaning silt and executing slab reinforcements. Road Closed."},
                {"name": "Bannerghatta Metro Pillar Construction", "lat": 12.8980, "lng": 77.5950, "radius": 250.0, "severity": "major", "desc": "Metro pillars casting in progress. Speed limits reduced."},
                {"name": "Whitefield ITPL Road resurfacing", "lat": 12.9841, "lng": 77.7285, "radius": 300.0, "severity": "minor", "desc": "Restoring road pavement after pipe laying work."}
            ]
            
            today = dt_date.today()
            for zone_data in predefined_zones:
                lat, lng = zone_data["lat"], zone_data["lng"]
                point_wkt = f"SRID=4326;POINT({lng} {lat})"
                
                # Pick affected segments randomly within the area (or simulate association)
                affected_segs = random.sample(segment_ids, k=random.randint(3, 8))
                
                # Start date was 5-15 days ago, end date is 2-6 months from today (60 to 180 days)
                start_date = today - datetime.timedelta(days=random.randint(5, 15))
                end_date = today + datetime.timedelta(days=random.randint(60, 180))
                
                cz = ConstructionZone(
                    name=zone_data["name"],
                    location=point_wkt,
                    affected_segment_ids=affected_segs,
                    radius_m=zone_data["radius"],
                    start_date=start_date,
                    end_date=end_date,
                    severity=zone_data["severity"],
                    description=zone_data["desc"],
                    is_active=True
                )
                db.add(cz)
            db.commit()
            print("Construction zones seeded.")
        else:
            print("Construction zones already seeded.")

        # 4. Seed 144,000 Traffic Readings (720 hourly logs per segment * 200 segments)
        traffic_count = db.query(TrafficReading).count()
        if traffic_count == 0:
            print("Generating 144,000 traffic reading rows (720 records per segment for 200 segments)...")
            
            now = datetime.datetime.utcnow()
            weathers = ["sunny", "cloudy", "rainy", "foggy"]
            weather_probs = [0.70, 0.15, 0.12, 0.03]
            
            # High performance seeding using bulk insert mappings
            readings_mappings = []
            
            total_records_inserted = 0
            
            # Loop segments (limit to 200 segments to avoid generating millions of rows)
            for segment in db_segments[:200]:
                segment_id = segment.id
                speed_limit = float(segment.speed_limit_kmh)
                
                # Pre-generate hourly records for past 30 days (720 hours)
                for hour_offset in range(720):
                    timestamp = now - datetime.timedelta(hours=hour_offset)
                    hour = timestamp.hour
                    day_of_week = timestamp.weekday()
                    is_weekend = day_of_week >= 5
                    
                    # Diurnal peak hours (morning 8-10am, evening 5-8pm)
                    is_peak = (8 <= hour <= 10) or (17 <= hour <= 20)
                    
                    # Bimodal Peak distributions
                    if not is_weekend:
                        # Weekday peaks
                        if is_peak:
                            congestion_level = random.choices(["High", "Medium", "Low"], weights=[0.60, 0.30, 0.10])[0]
                        else:
                            congestion_level = random.choices(["Low", "Medium", "High"], weights=[0.75, 0.20, 0.05])[0]
                    else:
                        # Weekend peaks
                        if is_peak:
                            congestion_level = random.choices(["Medium", "Low", "High"], weights=[0.50, 0.35, 0.15])[0]
                        else:
                            congestion_level = random.choices(["Low", "Medium", "High"], weights=[0.80, 0.15, 0.05])[0]
                    
                    # Calculate speed
                    if congestion_level == "High":
                        speed_mult = random.uniform(0.15, 0.40)
                    elif congestion_level == "Medium":
                        speed_mult = random.uniform(0.50, 0.75)
                    else: # Low congestion
                        speed_mult = random.uniform(0.85, 1.00)
                        
                    speed_kmh = max(5.0, round(speed_limit * speed_mult, 2))
                    weather = random.choices(weathers, weights=weather_probs)[0]
                    
                    reading_dict = {
                        "segment_id": segment_id,
                        "timestamp": timestamp,
                        "speed_kmh": speed_kmh,
                        "congestion_level": congestion_level,
                        "source": "historical",
                        "weather": weather
                    }
                    readings_mappings.append(reading_dict)
                    
                    # Bulk insert in chunks of 10,000 to manage memory efficiently
                    if len(readings_mappings) >= 10000:
                        db.bulk_insert_mappings(TrafficReading, readings_mappings)
                        db.commit()
                        total_records_inserted += len(readings_mappings)
                        readings_mappings = []
                        
            # Insert remaining records
            if readings_mappings:
                db.bulk_insert_mappings(TrafficReading, readings_mappings)
                db.commit()
                total_records_inserted += len(readings_mappings)
                
            print(f"Traffic readings seeded successfully. Total rows inserted: {total_records_inserted}")
        else:
            print(f"Traffic readings already seeded. Count: {traffic_count}")

        print("Database seeding processes executed successfully!")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()
