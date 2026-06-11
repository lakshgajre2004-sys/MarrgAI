def calculate_travel_time(length_m: float, speed_limit_kmh: float) -> float:
    """Calculates free-flow travel time in minutes."""
    speed_limit_kmh = max(10.0, speed_limit_kmh or 40.0)  # Avoid division by zero
    travel_time_hours = (length_m / 1000.0) / speed_limit_kmh
    return travel_time_hours * 60.0

def get_congestion_penalty(congestion_level: int) -> float:
    """
    Returns congestion penalty in minutes.
    congestion_level: 0=Low, 1=Medium, 2=High
    """
    if congestion_level == 1:
        return 3.0
    elif congestion_level == 2:
        return 8.0
    return 0.0

def calculate_edge_weight(
    length_m: float,
    speed_limit_kmh: float,
    road_type: str,
    segment_id: int,
    traffic_lookup: dict,
    pothole_lookup: dict,
    construction_lookup: dict,
    mode: str
) -> float:
    """
    Calculates the edge weight (cost) for pathfinding based on the mode:
    
    FASTEST mode:
      edge_weight = travel_time_minutes + (congestion_penalty * 2)
      
    SMOOTHEST mode:
      edge_weight = travel_time_minutes + (road_condition_score * 1.5) + (congestion_penalty * 0.5)
      
    SAFEST mode:
      edge_weight = travel_time_minutes + (congestion_penalty * 2) + (road_condition_score * 2) + (construction_penalty * 10)
    """
    # 1. Base travel time (minutes)
    travel_time = calculate_travel_time(length_m, speed_limit_kmh)
    
    # 2. Get congestion level (default to 0=Low)
    congestion_level = traffic_lookup.get(segment_id, 0)
    congestion_penalty = get_congestion_penalty(congestion_level)
    
    # 3. Get road condition/pothole score (1-5, default to 1=Perfect)
    road_condition = pothole_lookup.get(segment_id, 1)
    
    # 4. Get active construction status (default to 0=None)
    is_construction = construction_lookup.get(segment_id, False)
    construction_penalty = 1.0 if is_construction else 0.0
    
    # Apply weight mode formulas
    mode = mode.lower()
    if mode == "fastest":
        weight = travel_time + (congestion_penalty * 2.0)
    elif mode == "smoothest":
        weight = travel_time + (road_condition * 1.5) + (congestion_penalty * 0.5)
    elif mode == "safest":
        weight = travel_time + (congestion_penalty * 2.0) + (road_condition * 2.0) + (construction_penalty * 10.0)
    else:
        # Default fallback
        weight = travel_time
        
    return float(weight)
