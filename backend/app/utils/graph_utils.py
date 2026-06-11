import networkx as nx
from shapely.wkb import loads
from sqlalchemy.orm import Session
from app.models.road import RoadSegment

def build_graph_from_db(db: Session) -> nx.MultiDiGraph:
    """
    Queries all road segments from the database, parses their geometries,
    and returns a networkx.MultiDiGraph for pathfinding.
    """
    segments = db.query(RoadSegment).all()
    G = nx.MultiDiGraph()
    
    print(f"Building NetworkX graph from {len(segments)} segments...")
    
    for seg in segments:
        # Load the Shapely geometry from the GeoAlchemy2 WKB element
        geom = loads(bytes(seg.geometry.data))
        coords = list(geom.coords)
        
        if len(coords) < 2:
            continue
            
        # Coordinates in GeoAlchemy2/PostGIS are (longitude, latitude)
        # We define node coordinates as (lat, lng) to match Google Maps style
        start_node = (round(coords[0][1], 6), round(coords[0][0], 6))
        end_node = (round(coords[-1][1], 6), round(coords[-1][0], 6))
        
        # Geometry coords as a list of [lat, lng] for rendering polylines on the map
        lat_lng_geometry = [[round(lat, 6), round(lng, 6)] for lng, lat in coords]
        
        # Add edge to the graph
        G.add_edge(
            start_node,
            end_node,
            id=seg.id,
            osm_id=seg.osm_id,
            length=seg.length_m,
            road_type=seg.road_type,
            speed_limit=seg.speed_limit_kmh,
            geometry=lat_lng_geometry
        )
        
        # Ensure node attributes are set (coordinates)
        G.nodes[start_node]["lat"] = start_node[0]
        G.nodes[start_node]["lng"] = start_node[1]
        G.nodes[end_node]["lat"] = end_node[0]
        G.nodes[end_node]["lng"] = end_node[1]
        
    print(f"Graph loaded successfully with {G.number_of_nodes()} nodes and {G.number_of_edges()} edges.")
    return G

def find_nearest_node_db(db: Session, lat: float, lng: float, G: nx.MultiDiGraph) -> tuple:
    """
    Finds the nearest node in the NetworkX graph to the given lat/lng coordinate
    using a fast distance metric on existing nodes.
    """
    best_node = None
    min_dist = float("inf")
    
    # Simple search or KDTree. Since G is loaded in memory:
    for node in G.nodes():
        node_lat, node_lng = node
        dist = (lat - node_lat) ** 2 + (lng - node_lng) ** 2
        if dist < min_dist:
            min_dist = dist
            best_node = node
            
    return best_node
