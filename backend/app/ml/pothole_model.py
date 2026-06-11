import os
import joblib
import pandas as pd
from datetime import datetime

class PotholeClassifier:
    def __init__(self):
        self.model_dir = os.path.join(os.path.dirname(__file__), "saved_models")
        self.rf_model_path = os.path.join(self.model_dir, "pothole_rf.pkl")
        self.encoder_path = os.path.join(self.model_dir, "pothole_encoders.pkl")
        
        self.rf_model = None
        self.encoders = None
        
        self.load_models()

    def load_models(self):
        if os.path.exists(self.rf_model_path):
            try:
                self.rf_model = joblib.load(self.rf_model_path)
            except Exception as e:
                print(f"Error loading RandomForest pothole model: {e}")
                
        if os.path.exists(self.encoder_path):
            try:
                self.encoders = joblib.load(self.encoder_path)
            except Exception as e:
                print(f"Error loading pothole encoders: {e}")

    def predict_road_condition(self, road_age_years: float, complaint_count_30d: int, days_since_repair: float, road_type: str, locality_tier: int) -> dict:
        """
        Predict road condition score (1 to 5, where 5 is worst) using RandomForest.
        Also calculates back comfort score = inverse of road_condition_score (0-100).
        """
        if self.rf_model and self.encoders:
            try:
                # Encode road_type
                road_type_encoded = self.encoders.get("road_type", {}).get(road_type, 0)
                
                features = pd.DataFrame([{
                    "road_age": road_age_years,
                    "complaint_count_30d": complaint_count_30d,
                    "days_since_repair": days_since_repair,
                    "road_type": road_type_encoded,
                    "locality_tier": locality_tier
                }])
                
                predicted_score = int(self.rf_model.predict(features)[0])
                probs = self.rf_model.predict_proba(features)[0]
                confidence = float(probs[predicted_score - 1])  # 1-indexed mapping
                
                # Back comfort score (1 -> 100, 2 -> 80, 3 -> 60, 4 -> 40, 5 -> 20)
                back_comfort_score = int(120 - 20 * predicted_score)
                back_comfort_score = max(0, min(100, back_comfort_score))
                
                return {
                    "road_condition_score": predicted_score,
                    "back_comfort_score": back_comfort_score,
                    "confidence": confidence
                }
            except Exception as e:
                print(f"Pothole inference error, using rules: {e}")

        # Rule-based fallback
        # Pothole severity increases with road age, complaint counts, and long time since repair
        score_base = 1.0
        
        # Age effect
        score_base += min(2.0, road_age_years * 0.25)
        # Complaints effect
        score_base += min(2.0, complaint_count_30d * 0.4)
        # Repair effect
        score_base += min(1.5, (days_since_repair / 365.0) * 0.5)
        
        # Locality adjustments (Lower tier local roads tend to have more potholes)
        if locality_tier == 3:
            score_base += 0.5
        elif locality_tier == 1:
            score_base -= 0.3
            
        predicted_score = int(round(max(1.0, min(5.0, score_base))))
        
        # Back comfort score (1=100%, 5=20%)
        back_comfort_score = int(120 - 20 * predicted_score)
        back_comfort_score = max(0, min(100, back_comfort_score))

        return {
            "road_condition_score": predicted_score,
            "back_comfort_score": back_comfort_score,
            "confidence": 0.90
        }
