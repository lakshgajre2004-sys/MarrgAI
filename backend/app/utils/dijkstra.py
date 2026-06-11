import networkx as nx
import numpy as np
from sqlalchemy.orm import Session
from app.utils.weight_calculator import calculate_edge_weight, calculate_travel_time

def find_routes_dijkstra(
    G: nx.MultiDiGraph,
    db: Session,
    source: tuple,
    target: tuple,
    mode: str,
    traffic_lookup: dict,
    pothole_lookup: dict,
    construction_lookup: dict
) -> dict:
    """
    Computes primary and alternate routes using a custom weighted Dijkstra.
    Returns a dictionary with list of routes containing segment metadata, geometry, and cost.
    """
    # 1. Update edge weights dynamically based on routing mode
    for u, v, k, data in G.edges(keys=True, data=True):
        length = data["length"]
        speed_limit = data["speed_limit"]
        road_type = data["road_type"]
        seg_id = data["id"]
        
        weight = calculate_edge_weight(
            length_m=length,
            speed_limit_kmh=speed_limit,
            road_type=road_type,
            segment_id=seg_id,
            traffic_lookup=traffic_lookup,
            pothole_lookup=pothole_lookup,
            construction_lookup=construction_lookup,
            mode=mode
        )
        G[u][v][k]["weight"] = weight

    routes_data = []

    try:
        # Compute primary path
        primary_path = nx.shortest_path(G, source, target, weight="weight")
        primary_route = format_route_path(G, db, primary_path, mode, traffic_lookup, pothole_lookup, construction_lookup)
        primary_route["route_id"] = "r1"
        primary_route["label"] = "Recommended"
        routes_data.append(primary_route)

        # Compute alternate path by applying a penalty to the primary path edges
        penalized_edges = []
        for i in range(len(primary_path) - 1):
            u, v = primary_path[i], primary_path[i+1]
            for k in G[u][v]:
                original_weight = G[u][v][k]["weight"]
                # 1.8x penalty to force a distinct route
                G[u][v][k]["weight"] = original_weight * 1.8
                penalized_edges.append((u, v, k, original_weight))

        try:
            alternate_path = nx.shortest_path(G, source, target, weight="weight")
            if alternate_path != primary_path:
                alternate_route = format_route_path(G, db, alternate_path, mode, traffic_lookup, pothole_lookup, construction_lookup)
                alternate_route["route_id"] = "r2"
                alternate_route["label"] = "Alternate"
                routes_data.append(alternate_route)
        except nx.NetworkXNoPath:
            pass  # No alternate path found
        except Exception:
            pass

        # Restore original weights
        for u, v, k, original_weight in penalized_edges:
            G[u][v][k]["weight"] = original_weight

    except nx.NetworkXNoPath:
        return {"routes": []}
    except Exception as e:
        print(f"Error in pathfinding: {e}")
        return {"routes": []}

    return {"routes": routes_data}


def format_route_path(
    G: nx.MultiDiGraph,
    db: Session,
    path: list,
    mode: str,
    traffic_lookup: dict,
    pothole_lookup: dict,
    construction_lookup: dict
) -> dict:
    """
    Format the path nodes list into route metadata, including distances, times, health scores, and segment coloring.
    """
    geometry = []
    total_distance_m = 0.0
    total_time_min = 0.0
    pothole_count = 0
    construction_blocks = 0
    segment_colors = []
    pothole_score_sum = 0
    segment_count = 0
    congestion_levels = []

    for i in range(len(path) - 1):
        u, v = path[i], path[i+1]
        keys = list(G[u][v].keys())
        data = G[u][v][keys[0]]
        
        seg_id = data["id"]
        length = data["length"]
        speed_limit = data["speed_limit"]
        edge_geom = data["geometry"]
        
        total_distance_m += length
        segment_count += 1

        # Base travel time
        travel_time = calculate_travel_time(length, speed_limit)
        
        # Congestion checks (default 0 = Low)
        congestion_level = traffic_lookup.get(seg_id, 0)
        congestion_levels.append(congestion_level)
        
        # Add congestion delay
        if congestion_level == 1:
            travel_time += 3.0
        elif congestion_level == 2:
            travel_time += 8.0
            
        total_time_min += travel_time

        # Potholes count & severity
        pothole_severity = pothole_lookup.get(seg_id, 1)
        if pothole_severity > 1:
            pothole_count += 1
            pothole_score_sum += pothole_severity
        else:
            pothole_score_sum += 1

        # Construction blocks
        is_construction = construction_lookup.get(seg_id, False)
        if is_construction:
            construction_blocks += 1

        # Append coordinate geometry points
        if len(geometry) > 0 and len(edge_geom) > 0:
            geometry.extend(edge_geom[1:])
        else:
            geometry.extend(edge_geom)

        # Color segments: orange for construction, brown for severe potholes, green/yellow/red for traffic
        if is_construction:
            segment_colors.append("orange")
        elif pothole_severity >= 4:
            segment_colors.append("brown")
        else:
            if congestion_level == 2:
                segment_colors.append("red")
            elif congestion_level == 1:
                segment_colors.append("yellow")
            else:
                segment_colors.append("green")

    # Average road health score
    avg_pothole_score = pothole_score_sum / max(1, segment_count)
    road_health_score = int(120 - 20 * avg_pothole_score)
    road_health_score = max(10, min(100, road_health_score))
    
    if construction_blocks > 0:
        road_health_score = max(5, road_health_score - (construction_blocks * 5))

    # Overall congestion rating
    avg_congestion = np.mean(congestion_levels) if congestion_levels else 0.0
    overall_congestion = "Low"
    if avg_congestion >= 1.5:
        overall_congestion = "High"
    elif avg_congestion >= 0.5:
        overall_congestion = "Medium"

    return {
        "mode": mode,
        "geometry": geometry,
        "distance_km": round(total_distance_m / 1000.0, 2),
        "estimated_time_min": int(round(total_time_min)),
        "road_health_score": road_health_score,
        "pothole_count": pothole_count,
        "construction_blocks": construction_blocks,
        "congestion_level": overall_congestion,
        "segment_colors": segment_colors
    }
