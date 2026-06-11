from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.road import RoadSegment
from app.models.hazard import Pothole
from app.services.ml_service import MLService

router = APIRouter(prefix="/predict", tags=["Predictions"])

ml_service = MLService()

class TrafficPredictRequest(BaseModel):
    road_segment_id: int
    timestamp: datetime
    weather: Optional[str] = "sunny"

class TrafficPredictResponse(BaseModel):
    congestion_level: str  # Low / Medium / High
    confidence: float
    predicted_speed_kmh: float

class PotholePredictRequest(BaseModel):
    road_age_years: float
    complaint_count_30d: int
    days_since_repair: float
    road_type: str
    locality_tier: int  # 1, 2, or 3

class PotholePredictResponse(BaseModel):
    road_condition_score: int  # 1 to 5
    back_comfort_score: int  # 0 to 100
    confidence: float

class RoadHealthSegmentResponse(BaseModel):
    segment_id: int
    road_type: str
    condition_score: int
    back_comfort_score: int
    recommendation: str

@router.post("/traffic", response_model=TrafficPredictResponse)
def predict_traffic(request: TrafficPredictRequest, db: Session = Depends(get_db)):
    """
    Predicts traffic congestion level for a given road segment at a specific timestamp.
    """
    prediction = ml_service.predict_segment_traffic(
        db=db,
        segment_id=request.road_segment_id,
        timestamp=request.timestamp,
        weather=request.weather
    )
    return prediction

@router.post("/pothole", response_model=PotholePredictResponse)
def predict_pothole(request: PotholePredictRequest):
    """
    Direct endpoint to predict road condition using manual input parameters.
    """
    if request.locality_tier not in [1, 2, 3]:
        raise HTTPException(status_code=400, detail="Locality tier must be 1, 2, or 3.")
        
    prediction = ml_service.predict_road_condition(
        road_age_years=request.road_age_years,
        complaint_count_30d=request.complaint_count_30d,
        days_since_repair=request.days_since_repair,
        road_type=request.road_type,
        locality_tier=request.locality_tier
    )
    return prediction

@router.get("/road-health/{segment_id}", response_model=RoadHealthSegmentResponse)
def get_road_health_by_segment(segment_id: int, db: Session = Depends(get_db)):
    """
    Exposes road health scoring for a specific segment ID by querying database attributes
    and executing the ML prediction model.
    """
    segment = db.query(RoadSegment).filter(RoadSegment.id == segment_id).first()
    if not segment:
        raise HTTPException(status_code=404, detail=f"Road segment with ID {segment_id} not found.")

    # Derive features for the ML model deterministically from segment attributes
    osm_id = segment.osm_id or 0
    road_age_years = float((osm_id % 12) + 1)
    days_since_repair = float((osm_id % 730) + 30)
    
    # Count potholes associated with this segment in the database
    complaint_count_30d = db.query(Pothole).filter(
        Pothole.affected_segment_id == segment_id,
        Pothole.is_active == True
    ).count()
    
    road_type = segment.road_type or "residential"
    locality_tier = 1 if road_type in ["primary", "motorway", "trunk"] else (3 if (osm_id % 5 == 0) else 2)

    # Call ML prediction
    prediction = ml_service.predict_road_condition(
        road_age_years=road_age_years,
        complaint_count_30d=complaint_count_30d,
        days_since_repair=days_since_repair,
        road_type=road_type,
        locality_tier=locality_tier
    )

    # Map recommendation
    recommendations = {
        1: "Road is in excellent condition. No maintenance required.",
        2: "Road is in good condition. Routine monitoring recommended.",
        3: "Moderate wear. Preventive maintenance should be scheduled.",
        4: "Poor condition with minor pothole hazards. Resurfacing recommended soon.",
        5: "Severe distress with critical pothole hazards. Immediate structural repairs required!"
    }
    recommendation = recommendations.get(prediction["road_condition_score"], "Routine maintenance recommended.")

    return {
        "segment_id": segment_id,
        "road_type": road_type,
        "condition_score": prediction["road_condition_score"],
        "back_comfort_score": prediction["back_comfort_score"],
        "recommendation": recommendation
    }
