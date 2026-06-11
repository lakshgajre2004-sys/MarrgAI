from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from shapely.wkb import loads
from app.database import get_db
from app.models.log import RouteLog
from app.services.graph_service import graph_service

router = APIRouter(prefix="/route", tags=["Routing"])

class Coordinate(BaseModel):
    lat: float
    lng: float

class RouteRequest(BaseModel):
    origin: Coordinate
    destination: Coordinate
    mode: str  # fastest / smoothest / safest
    departure_time: Optional[str] = None  # ISO format string

class RouteResponseItem(BaseModel):
    route_id: str
    label: str
    mode: str
    geometry: List[List[float]]
    distance_km: float
    estimated_time_min: int
    road_health_score: int
    pothole_count: int
    construction_blocks: int
    congestion_level: str
    segment_colors: List[str]

class RouteResponse(BaseModel):
    routes: List[RouteResponseItem]

class RouteHistoryItem(BaseModel):
    id: int
    session_id: str
    origin: Coordinate
    destination: Coordinate
    mode_selected: str
    route_geometry: List[List[float]]
    distance_km: float
    estimated_time: float
    requested_at: datetime

@router.post("/find", response_model=RouteResponse)
def find_route(request: RouteRequest, db: Session = Depends(get_db)):
    """
    Computes primary and alternate routes between origin and destination coordinates
    considering requested mode (Fastest, Smoothest, Safest) and hazard factors.
    """
    origin_dict = {"lat": request.origin.lat, "lng": request.origin.lng}
    destination_dict = {"lat": request.destination.lat, "lng": request.destination.lng}
    
    if request.mode.lower() not in ["fastest", "smoothest", "safest"]:
        raise HTTPException(status_code=400, detail="Invalid routing mode. Choose 'fastest', 'smoothest', or 'safest'.")

    result = graph_service.find_routes(
        db=db,
        origin=origin_dict,
        destination=destination_dict,
        mode=request.mode.lower(),
        departure_time=request.departure_time
    )
    
    if not result or not result.get("routes"):
        raise HTTPException(status_code=404, detail="No route found between coordinates.")
        
    return result

@router.get("/history", response_model=List[RouteHistoryItem])
def get_route_history(db: Session = Depends(get_db)):
    """
    Retrieves the history of route queries logged in the system.
    """
    logs = db.query(RouteLog).order_by(RouteLog.requested_at.desc()).limit(100).all()
    history = []
    for log in logs:
        try:
            orig_pt = loads(bytes(log.origin.data))
            dest_pt = loads(bytes(log.destination.data))
            route_line = loads(bytes(log.route_geometry.data))
            
            history.append({
                "id": log.id,
                "session_id": str(log.session_id),
                "origin": {"lat": orig_pt.y, "lng": orig_pt.x},
                "destination": {"lat": dest_pt.y, "lng": dest_pt.x},
                "mode_selected": log.mode_selected,
                "route_geometry": [[lat, lng] for lng, lat in list(route_line.coords)],
                "distance_km": log.distance_km,
                "estimated_time": log.estimated_time,
                "requested_at": log.requested_at
            })
        except Exception as e:
            print(f"Error parsing history log ID {log.id}: {e}")
            
    return history
