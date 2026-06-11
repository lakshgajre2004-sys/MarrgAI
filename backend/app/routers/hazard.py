from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.hazard_service import HazardService

router = APIRouter(prefix="/hazards", tags=["Hazards"])

hazard_service = HazardService()

class PotholeReportRequest(BaseModel):
    lat: float
    lng: float
    severity: int
    description: Optional[str] = ""
    photo_url: Optional[str] = ""  # Base64 string or image URL
    reported_by: Optional[str] = "Citizen"

class ConstructionCreateRequest(BaseModel):
    name: str
    lat: float
    lng: float
    radius_m: Optional[float] = 50.0
    start_date: datetime
    end_date: datetime
    severity: str  # minor, major, road_closed
    description: Optional[str] = ""

# Response Models
class PotholeResponse(BaseModel):
    id: int
    lat: float
    lng: float
    severity: int
    description: Optional[str]
    photo_url: Optional[str]
    reported_by: Optional[str]
    reported_at: Optional[str]
    verified: bool
    verified_at: Optional[str]

class ConstructionResponse(BaseModel):
    id: int
    name: str
    lat: float
    lng: float
    radius_m: float
    start_date: str
    end_date: str
    severity: str
    description: Optional[str]
    affected_segment_ids: Optional[List[int]]
    is_active: bool

class ActiveHazardsResponse(BaseModel):
    potholes: List[PotholeResponse]
    construction_zones: List[ConstructionResponse]

@router.post("/report", response_model=PotholeResponse)
def report_pothole(request: PotholeReportRequest, db: Session = Depends(get_db)):
    """
    Submits a user/community report of a pothole, storing coordinates, severity, and photo.
    """
    if not (1 <= request.severity <= 5):
        raise HTTPException(status_code=400, detail="Severity must be between 1 and 5.")
        
    pothole = hazard_service.report_pothole(
        db=db,
        lat=request.lat,
        lng=request.lng,
        severity=request.severity,
        description=request.description,
        photo_url=request.photo_url,
        reported_by=request.reported_by
    )
    
    # Parse coordinates to return response
    from shapely.wkb import loads
    point = loads(bytes(pothole.location.data))
    
    return {
        "id": pothole.id,
        "lat": point.y,
        "lng": point.x,
        "severity": pothole.severity,
        "description": pothole.description,
        "photo_url": pothole.photo_url,
        "reported_by": pothole.reported_by,
        "reported_at": pothole.reported_at.isoformat() if pothole.reported_at else None,
        "verified": pothole.verified,
        "verified_at": pothole.verified_at.isoformat() if pothole.verified_at else None
    }

@router.post("/construction", response_model=ConstructionResponse)
def add_construction_zone(request: ConstructionCreateRequest, db: Session = Depends(get_db)):
    """
    Adds a construction zone (Admin API), mapping affected segment IDs within a buffer.
    """
    if request.severity not in ["minor", "major", "road_closed"]:
        raise HTTPException(status_code=400, detail="Invalid severity. Choose minor, major, or road_closed.")
        
    cz = hazard_service.create_construction_zone(
        db=db,
        name=request.name,
        lat=request.lat,
        lng=request.lng,
        radius_m=request.radius_m,
        start_date=request.start_date,
        end_date=request.end_date,
        severity=request.severity,
        description=request.description
    )
    
    from shapely.wkb import loads
    point = loads(bytes(cz.location.data))
    
    return {
        "id": cz.id,
        "name": cz.name,
        "lat": point.y,
        "lng": point.x,
        "radius_m": cz.radius_m,
        "start_date": cz.start_date.isoformat(),
        "end_date": cz.end_date.isoformat(),
        "severity": cz.severity,
        "description": cz.description,
        "affected_segment_ids": cz.affected_segment_ids,
        "is_active": cz.is_active
    }

@router.get("/active", response_model=ActiveHazardsResponse)
def get_active_hazards(bounds: Optional[str] = None, db: Session = Depends(get_db)):
    """
    Returns all active construction zones and potholes in the current map viewport bounding box (lat1,lng1,lat2,lng2).
    """
    return hazard_service.get_active_hazards_in_bounds(db, bounds)

@router.put("/potholes/{pothole_id}/verify", response_model=PotholeResponse)
def verify_pothole(pothole_id: int, db: Session = Depends(get_db)):
    """
    Verifies a pothole report (mark as verified).
    """
    p = hazard_service.verify_pothole(db, pothole_id)
    if not p:
        raise HTTPException(status_code=404, detail="Pothole report not found.")
        
    from shapely.wkb import loads
    point = loads(bytes(p.location.data))
    
    return {
        "id": p.id,
        "lat": point.y,
        "lng": point.x,
        "severity": p.severity,
        "description": p.description,
        "photo_url": p.photo_url,
        "reported_by": p.reported_by,
        "reported_at": p.reported_at.isoformat() if p.reported_at else None,
        "verified": p.verified,
        "verified_at": p.verified_at.isoformat() if p.verified_at else None
    }
