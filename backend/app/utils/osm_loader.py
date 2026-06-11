import os
import re
import osmnx as ox
import networkx as nx
from shapely.geometry import LineString
from sqlalchemy import select
from app.database import SessionLocal, engine
from app.models.road import RoadSegment

CACHE_FILE = "bengaluru_drive.graphml"

def clean_maxspeed(maxspeed_val):
    """Clean OSM maxspeed values which can be list, string, or number."""
    if not maxspeed_val:
        return 40  # Default speed limit in Bengaluru
    
    if isinstance(maxspeed_val, list):
        maxspeed_val = maxspeed_val[0]
        
    speed_str = str(maxspeed_val)
    match = re.search(r'\d+', speed_str)
    if match:
        return int(match.group())
    return 40

def clean_road_type(highway_val):
    """Clean OSM highway values which can be a list or a string."""
    if not highway_val:
        return "residential"
    if isinstance(highway_val, list):
        return highway_val[0]
    return str(highway_val)

def load_osm_graph(place_name="Bengaluru, India", force_download=False):
    """
    Downloads OSM graph and saves it to local GraphML file.
    If the file exists, it loads from cache.
    """
    if os.path.exists(CACHE_FILE) and not force_download:
        print(f"Loading road network from local cache: {CACHE_FILE}")
        try:
            G = ox.load_graphml(CACHE_FILE)
            return G
        except Exception as e:
            print(f"Failed to load cache: {e}. Re-downloading...")
            
    print("Downloading drive road network for central/south-east Bengaluru (Koramangala, HSR Layout, Silk Board, Indiranagar) via OSMnx...")
    # Center around midpoint between Silk Board and Indiranagar
    G = ox.graph_from_point((12.945, 77.632), dist=6000, network_type="drive")
    
    print(f"Saving graph to local cache: {CACHE_FILE}")
    ox.save_graphml(G, CACHE_FILE)
    return G

def save_graph_to_database(G):
    """
    Extracts edges from the NetworkX graph and writes them to PostgreSQL.
    """
    db = SessionLocal()
    try:
        # Check if segments already exist to avoid duplication
        existing_count = db.query(RoadSegment).count()
        if existing_count > 0:
            print(f"Database already contains {existing_count} road segments. Skipping database import.")
            return
            
        print("Importing road segments to database...")
        segments_to_add = []
        
        # In a directed graph, edges are defined by (u, v, key, data)
        for u, v, k, data in G.edges(keys=True, data=True):
            osm_id = data.get("osmid")
            if isinstance(osm_id, list):
                osm_id = osm_id[0]
            elif osm_id is None:
                osm_id = int(u) * 1000 + int(v)  # Fallback synthetic ID
                
            length = float(data.get("length", 10.0))
            road_type = clean_road_type(data.get("highway", "residential"))
            speed_limit = clean_maxspeed(data.get("maxspeed", None))
            
            # Geometry of the road segment
            geom = data.get("geometry")
            if geom is None:
                # If geometry doesn't exist, create a straight LineString between the two nodes
                u_x, u_y = G.nodes[u]["x"], G.nodes[u]["y"]
                v_x, v_y = G.nodes[v]["x"], G.nodes[v]["y"]
                geom = LineString([(u_x, u_y), (v_x, v_y)])
                
            # WKT representation to insert into PostGIS
            # PostGIS expects longitude first (X), latitude second (Y)
            wkt_geom = geom.wkt
            
            road_segment = RoadSegment(
                osm_id=osm_id,
                geometry=f"SRID=4326;{wkt_geom}",
                length_m=length,
                road_type=road_type,
                speed_limit_kmh=speed_limit
            )
            segments_to_add.append(road_segment)
            
            if len(segments_to_add) >= 1000:
                db.bulk_save_objects(segments_to_add)
                db.commit()
                segments_to_add = []
                
        if segments_to_add:
            db.bulk_save_objects(segments_to_add)
            db.commit()
            
        print(f"Successfully loaded {db.query(RoadSegment).count()} road segments into database.")
    except Exception as e:
        db.rollback()
        print(f"Error saving graph to database: {e}")
        raise e
    finally:
        db.close()

def main():
    G = load_osm_graph()
    save_graph_to_database(G)

if __name__ == "__main__":
    main()
