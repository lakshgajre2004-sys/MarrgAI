import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime

class TrafficPredictor:
    def __init__(self):
        self.model_dir = os.path.join(os.path.dirname(__file__), "saved_models")
        self.xgb_model_path = os.path.join(self.model_dir, "traffic_xgb.pkl")
        self.lstm_model_path = os.path.join(self.model_dir, "traffic_lstm.keras")
        self.encoder_path = os.path.join(self.model_dir, "label_encoders.pkl")
        
        self.xgb_model = None
        self.lstm_model = None
        self.encoders = None
        
        self.load_models()

    def load_models(self):
        # Load XGBoost model if exists
        if os.path.exists(self.xgb_model_path):
            try:
                self.xgb_model = joblib.load(self.xgb_model_path)
            except Exception as e:
                print(f"Error loading XGBoost model: {e}")
        
        # Load encoders
        if os.path.exists(self.encoder_path):
            try:
                self.encoders = joblib.load(self.encoder_path)
            except Exception as e:
                print(f"Error loading encoders: {e}")
                
        # Load LSTM model
        if os.path.exists(self.lstm_model_path):
            try:
                import tensorflow as tf
                self.lstm_model = tf.keras.models.load_model(self.lstm_model_path)
            except Exception as e:
                print(f"Error loading LSTM model: {e}")

    def predict_congestion(self, hour: int, day_of_week: int, is_weekend: int, road_type: str, weather_condition: str, historical_avg_speed: float) -> dict:
        """
        Predict congestion level (Low/Medium/High) using XGBoost model.
        Falls back to rule-based logic if model isn't trained yet.
        """
        # If we have encoders and XGBoost model, run prediction
        if self.xgb_model and self.encoders:
            try:
                # Encode categorical variables
                road_type_encoded = self.encoders.get("road_type", {}).get(road_type, 0)
                weather_encoded = self.encoders.get("weather_condition", {}).get(weather_condition, 0)
                
                features = pd.DataFrame([{
                    "hour_of_day": hour,
                    "day_of_week": day_of_week,
                    "is_weekend": is_weekend,
                    "road_type": road_type_encoded,
                    "weather_condition": weather_encoded,
                    "historical_avg_speed": historical_avg_speed
                }])
                
                pred_class = int(self.xgb_model.predict(features)[0])
                probs = self.xgb_model.predict_proba(features)[0]
                confidence = float(probs[pred_class])
                
                # Mapping predictions back to strings
                levels = {0: "Low", 1: "Medium", 2: "High"}
                return {
                    "congestion_level": levels.get(pred_class, "Low"),
                    "confidence": confidence,
                    "predicted_speed_kmh": historical_avg_speed * (1.0 - 0.35 * pred_class)
                }
            except Exception as e:
                print(f"Inference error, falling back to rule-based: {e}")

        # Rule-based fallback if model is not loaded/trained
        is_peak = (8 <= hour <= 10) or (17 <= hour <= 20)
        congestion_level = "Low"
        confidence = 0.95
        
        if is_peak:
            congestion_level = "High" if day_of_week < 5 else "Medium"
            confidence = 0.85
        elif 12 <= hour <= 14:
            congestion_level = "Medium"
            confidence = 0.75

        if weather_condition.lower() in ["rainy", "stormy"]:
            if congestion_level == "Low":
                congestion_level = "Medium"
            elif congestion_level == "Medium":
                congestion_level = "High"
            confidence = 0.80

        # Adjust speed based on congestion
        speed_factor = 1.0
        if congestion_level == "Medium":
            speed_factor = 0.65
        elif congestion_level == "High":
            speed_factor = 0.30
            
        predicted_speed = max(5.0, historical_avg_speed * speed_factor)

        return {
            "congestion_level": congestion_level,
            "confidence": confidence,
            "predicted_speed_kmh": round(predicted_speed, 1)
        }

    def forecast_speeds(self, recent_speeds: list) -> float:
        """
        Forecast speed 30-min ahead using LSTM model given last 6 speed readings (representing past 3 hours, 30m intervals).
        """
        if self.lstm_model and len(recent_speeds) >= 6:
            try:
                # Prepare sequence: shape (1, 6, 1)
                sequence = np.array(recent_speeds[-6:]).reshape(1, 6, 1)
                pred = self.lstm_model.predict(sequence, verbose=0)
                return float(pred[0][0])
            except Exception as e:
                print(f"LSTM prediction error: {e}")
                
        # Simple rolling average fallback
        if len(recent_speeds) > 0:
            return float(np.mean(recent_speeds[-3:]))
        return 30.0
