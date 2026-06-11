import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from functools import lru_cache
from typing import Optional, Union, Dict, Any
from pydantic import BaseModel, Field
from fastapi import FastAPI, APIRouter, HTTPException

# Pydantic models for validation
class TrafficInput(BaseModel):
    hour_of_day: Optional[int] = Field(None, ge=0, le=23)
    day_of_week: Optional[int] = Field(None, ge=0, le=6)
    is_weekend: Optional[int] = Field(None, ge=0, le=1)
    road_type: Optional[Union[str, int]] = "residential"
    weather: Optional[Union[str, int]] = "clear"
    historical_avg_speed_kmh: Optional[float] = Field(None, ge=0.0)
    is_peak_hour: Optional[int] = Field(None, ge=0, le=1)
    near_school_or_market: Optional[int] = Field(None, ge=0, le=1)

class TrafficResponse(BaseModel):
    level: str  # Low, Medium, High
    confidence: float
    penalty_minutes: int

class RoadHealthInput(BaseModel):
    road_age_years: Optional[float] = Field(None, ge=0.0)
    days_since_last_repair: Optional[float] = Field(None, ge=0.0)
    complaint_count_last_30d: Optional[int] = Field(None, ge=0)
    road_type: Optional[Union[str, int]] = "residential"
    locality_tier: Optional[int] = Field(None, ge=1, le=3)
    monsoon_exposure: Optional[float] = Field(None, ge=0.0, le=1.0)
    heavy_vehicle_count_daily: Optional[float] = Field(None, ge=0.0)

class RoadHealthResponse(BaseModel):
    condition_score: int
    back_comfort_score: int
    recommendation: str

# Helper mappings
ROAD_TYPE_MAP = {
    "primary": 0, "trunk": 0, "motorway": 0,
    "secondary": 1, "tertiary": 1,
    "residential": 2,
    "service": 3
}

WEATHER_MAP = {
    "clear": 0, "sunny": 0,
    "cloudy": 1, "foggy": 1,
    "light_rain": 2, "rainy": 2,
    "heavy_rain": 3, "stormy": 3
}

# LRU Cached loaders for startup speed and memory efficiency
@lru_cache(maxsize=1)
def load_traffic_models():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Models are saved at app/ml/saved_models/
    models_dir = os.path.abspath(os.path.join(current_dir, "..", "ml", "saved_models"))
    
    xgb_path = os.path.join(models_dir, "traffic_xgb.pkl")
    metadata_path = os.path.join(models_dir, "traffic_metadata.pkl")
    
    xgb_model = None
    metadata = {}
    
    if os.path.exists(xgb_path):
        try:
            xgb_model = joblib.load(xgb_path)
        except Exception as e:
            print(f"Error loading XGBoost traffic model: {e}")
            
    if os.path.exists(metadata_path):
        try:
            metadata = joblib.load(metadata_path)
        except Exception as e:
            print(f"Error loading traffic metadata: {e}")
            
    return xgb_model, metadata

@lru_cache(maxsize=1)
def load_pothole_models():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    models_dir = os.path.abspath(os.path.join(current_dir, "..", "ml", "saved_models"))
    
    rf_path = os.path.join(models_dir, "pothole_rf.pkl")
    scaler_path = os.path.join(models_dir, "pothole_scaler.pkl")
    
    rf_model = None
    scaler = None
    
    if os.path.exists(rf_path):
        try:
            rf_model = joblib.load(rf_path)
        except Exception as e:
            print(f"Error loading RandomForest pothole model: {e}")
            
    if os.path.exists(scaler_path):
        try:
            scaler = joblib.load(scaler_path)
        except Exception as e:
            print(f"Error loading pothole scaler: {e}")
            
    return rf_model, scaler

# Prediction functions
def predict_congestion(features_dict: Dict[str, Any]) -> Dict[str, Any]:
    # Set default values for missing keys
    now = datetime.now()
    hour = features_dict.get("hour_of_day")
    if hour is None:
        hour = now.hour
        
    dow = features_dict.get("day_of_week")
    if dow is None:
        dow = now.weekday()
        
    wk = features_dict.get("is_weekend")
    if wk is None:
        wk = 1 if dow >= 5 else 0
        
    rt = features_dict.get("road_type", "residential")
    if isinstance(rt, str):
        rt_encoded = ROAD_TYPE_MAP.get(rt.lower(), 2)
    else:
        rt_encoded = int(rt) if rt is not None else 2
        
    w = features_dict.get("weather", "clear")
    if isinstance(w, str):
        w_encoded = WEATHER_MAP.get(w.lower(), 0)
    else:
        w_encoded = int(w) if w is not None else 0
        
    hist_speed = features_dict.get("historical_avg_speed_kmh")
    if hist_speed is None:
        # Base speeds mapping
        base_speeds = {0: 50.0, 1: 35.0, 2: 25.0, 3: 15.0}
        hist_speed = base_speeds.get(rt_encoded, 30.0)
        
    pk = features_dict.get("is_peak_hour")
    if pk is None:
        pk = 1 if hour in [7, 8, 9, 17, 18, 19, 20] else 0
        
    ns = features_dict.get("near_school_or_market", 0)
    
    # Load model
    xgb_model, metadata = load_traffic_models()
    
    if xgb_model is not None:
        try:
            # Build DataFrame with features in correct order
            features = pd.DataFrame([{
                "hour_of_day": hour,
                "day_of_week": dow,
                "is_weekend": wk,
                "road_type": rt_encoded,
                "weather": w_encoded,
                "historical_avg_speed_kmh": hist_speed,
                "is_peak_hour": pk,
                "near_school_or_market": ns
            }])
            
            pred_class = int(xgb_model.predict(features)[0])
            probs = xgb_model.predict_proba(features)[0]
            confidence = float(probs[pred_class])
            
            levels = {0: "Low", 1: "Medium", 2: "High"}
            level = levels.get(pred_class, "Low")
        except Exception as e:
            print(f"Error during traffic inference, fallback to rules: {e}")
            level = "Low"
            confidence = 0.90
    else:
        # Rule-based fallback
        confidence = 0.85
        if pk == 1 and wk == 0:
            level = "High" if rt_encoded == 0 else "Medium"
        else:
            level = "Low"
            
        if w_encoded >= 2:  # light/heavy rain
            level = "High" if level == "Medium" else "Medium"
            
    # Calculate penalty minutes
    penalty_minutes = 0
    if level == "Medium":
        penalty_minutes = 5
    elif level == "High":
        penalty_minutes = 15
        
    return {
        "level": level,
        "confidence": confidence,
        "penalty_minutes": penalty_minutes
    }

def predict_road_health(features_dict: Dict[str, Any]) -> Dict[str, Any]:
    # Set default values for missing keys
    age = features_dict.get("road_age_years", 3.0)
    repair = features_dict.get("days_since_last_repair", 180.0)
    complaints = features_dict.get("complaint_count_last_30d", 2)
    
    rt = features_dict.get("road_type", "residential")
    if isinstance(rt, str):
        rt_encoded = ROAD_TYPE_MAP.get(rt.lower(), 2)
        if rt_encoded > 2:
            rt_encoded = 2  # model trained on 0, 1, 2
    else:
        rt_encoded = int(rt) if rt is not None else 2
        
    tier = features_dict.get("locality_tier", 2)
    monsoon = features_dict.get("monsoon_exposure", 0.3)
    heavy = features_dict.get("heavy_vehicle_count_daily", 500.0)
    
    # Load model
    rf_model, scaler = load_pothole_models()
    
    if rf_model is not None and scaler is not None:
        try:
            features = pd.DataFrame([{
                "road_age_years": age,
                "days_since_last_repair": repair,
                "complaint_count_last_30d": complaints,
                "road_type": rt_encoded,
                "locality_tier": tier,
                "monsoon_exposure": monsoon,
                "heavy_vehicle_count_daily": heavy
            }])
            
            features_scaled = scaler.transform(features)
            condition_score = int(rf_model.predict(features_scaled)[0])
        except Exception as e:
            print(f"Error during pothole inference, fallback to rules: {e}")
            condition_score = 3
    else:
        # Rule-based fallback
        score = 1.0
        score += (age / 15.0) * 1.5
        score += (complaints / 50.0) * 2.0
        if repair < 90:
            score = 1.2
        else:
            score += (repair / 1000.0) * 1.0
        if tier == 3:
            score += 0.8
        elif tier == 1:
            score -= 0.5
            
        condition_score = int(round(max(1.0, min(5.0, score))))
        
    # Derived comfort score
    back_comfort_score = int(round((6 - condition_score) * 20))
    back_comfort_score = max(0, min(100, back_comfort_score))
    
    # Recommendations
    recommendations = {
        1: "Road is in excellent condition. No maintenance required.",
        2: "Road is in good condition. Routine monitoring recommended.",
        3: "Moderate wear. Preventive maintenance should be scheduled.",
        4: "Poor condition with minor pothole hazards. Resurfacing recommended soon.",
        5: "Severe distress with critical pothole hazards. Immediate structural repairs required!"
    }
    recommendation = recommendations.get(condition_score, "Routine maintenance recommended.")
    
    return {
        "condition_score": condition_score,
        "back_comfort_score": back_comfort_score,
        "recommendation": recommendation
    }

# FastAPI App Setup for standalone run or routing import
app = FastAPI(title="SmartRoute ML Service Endpoint Integration")

@app.post("/predict/congestion", response_model=TrafficResponse)
def api_predict_congestion(request: TrafficInput):
    try:
        res = predict_congestion(request.dict(exclude_none=True))
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/predict/road-health", response_model=RoadHealthResponse)
def api_predict_road_health(request: RoadHealthInput):
    try:
        res = predict_road_health(request.dict(exclude_none=True))
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Maintain backward compatibility with the existing router imports
class MLService:
    def predict_segment_traffic(self, db, segment_id: int, timestamp: datetime, weather: Optional[str] = None) -> dict:
        from app.models.road import RoadSegment
        segment = db.query(RoadSegment).filter(RoadSegment.id == segment_id).first()
        
        features_dict = {}
        if segment:
            features_dict["road_type"] = segment.road_type or "residential"
            features_dict["historical_avg_speed_kmh"] = float(segment.speed_limit_kmh or 40.0)
            
        features_dict["hour_of_day"] = timestamp.hour
        features_dict["day_of_week"] = timestamp.weekday()
        features_dict["is_weekend"] = 1 if timestamp.weekday() >= 5 else 0
        if weather:
            features_dict["weather"] = weather
            
        res = predict_congestion(features_dict)
        
        # Calculate predicted speed based on level
        hist_speed = features_dict.get("historical_avg_speed_kmh", 40.0)
        level = res["level"]
        speed_factor = 1.0
        if level == "Medium":
            speed_factor = 0.65
        elif level == "High":
            speed_factor = 0.30
            
        return {
            "congestion_level": level,
            "confidence": res["confidence"],
            "predicted_speed_kmh": round(max(5.0, hist_speed * speed_factor), 1)
        }

    def predict_road_condition(self, road_age_years: float, complaint_count_30d: int, days_since_repair: float, road_type: str, locality_tier: int) -> dict:
        features_dict = {
            "road_age_years": road_age_years,
            "complaint_count_last_30d": complaint_count_30d,
            "days_since_last_repair": days_since_repair,
            "road_type": road_type,
            "locality_tier": locality_tier
        }
        res = predict_road_health(features_dict)
        return {
            "road_condition_score": res["condition_score"],
            "back_comfort_score": res["back_comfort_score"],
            "confidence": 0.90
        }
