import os
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from sklearn.utils.class_weight import compute_sample_weight

def generate_traffic_data(num_samples=5000):
    np.random.seed(42)
    
    # Feature options
    # hour_of_day: 0-23
    hour_of_day = np.random.randint(0, 24, size=num_samples)
    # day_of_week: 0-6 (0=Monday)
    day_of_week = np.random.randint(0, 7, size=num_samples)
    # is_weekend: 0 or 1
    is_weekend = (day_of_week >= 5).astype(int)
    # road_type: encode as int — primary=0, secondary=1, residential=2, service=3
    road_type = np.random.randint(0, 4, size=num_samples)
    # weather: clear=0, cloudy=1, light_rain=2, heavy_rain=3
    weather = np.random.randint(0, 4, size=num_samples)
    # is_peak_hour: 1 if hour in [7,8,9,17,18,19,20], else 0
    is_peak_hour = np.isin(hour_of_day, [7, 8, 9, 17, 18, 19, 20]).astype(int)
    # near_school_or_market: 0 or 1
    near_school_or_market = np.random.binomial(1, 0.2, size=num_samples)
    
    # Base speeds for Bengaluru road types: primary=50, secondary=35, residential=25, service=15
    base_speeds = np.array([50.0, 35.0, 25.0, 15.0])
    base_speed = base_speeds[road_type]
    
    # Vary speed based on hour and noise
    speed_var = np.ones(num_samples)
    peak_mask = (is_peak_hour == 1) & (is_weekend == 0)
    speed_var[peak_mask] *= np.random.uniform(0.5, 0.7, size=np.sum(peak_mask))
    off_peak_mask = ~peak_mask
    speed_var[off_peak_mask] *= np.random.uniform(0.85, 1.15, size=np.sum(off_peak_mask))
    
    historical_avg_speed_kmh = base_speed * speed_var + np.random.normal(0, 1.0, size=num_samples)
    historical_avg_speed_kmh = np.maximum(5.0, historical_avg_speed_kmh)
    
    # Congestion level generation based on Bengaluru rules
    congestion_level = np.zeros(num_samples, dtype=int)
    
    for i in range(num_samples):
        h = hour_of_day[i]
        dow = day_of_week[i]
        wk = is_weekend[i]
        rt = road_type[i]
        w = weather[i]
        pk = is_peak_hour[i]
        ns = near_school_or_market[i]
        
        # Base probability/score
        score = 0.1
        
        # Road type adjustment
        if rt == 0:  # primary
            score += 0.25
        elif rt == 1:  # secondary
            score += 0.15
        elif rt == 3:  # service
            score += 0.10
        else:  # residential
            score += 0.05
            
        # Peak Hour adjustments
        if pk == 1:
            if wk == 0:  # Mon-Fri
                if rt == 0:  # Morning/Evening peak on primary roads
                    score += 0.55
                elif rt == 1:
                    score += 0.40
                elif rt == 3:
                    score += 0.30
                else:  # residential
                    score += 0.10  # rarely High
            else:  # Weekend peak
                score += 0.20
                
        # Evening peak everywhere
        if wk == 0 and 17 <= h <= 20:
            score += 0.15
            
        # Midnight-5am: Low congestion
        if h in [23, 0, 1, 2, 3, 4, 5]:
            score -= 0.35
            
        # Rainy weather: +1 congestion
        if w == 2:  # light_rain
            score += 0.15
        elif w == 3:  # heavy_rain
            score += 0.35
            
        # Near school or market
        if ns == 1 and 8 <= h <= 18:
            score += 0.15
            
        # Weekends congestion is 40% lower
        if wk == 1:
            score *= 0.60
            
        # Bin into classes
        if score < 0.22:
            congestion_level[i] = 0  # Low
        elif score < 0.55:
            congestion_level[i] = 1  # Medium
        else:
            congestion_level[i] = 2  # High
            
        # Hard constraint: residential roads rarely high
        if rt == 2 and congestion_level[i] == 2:
            if np.random.rand() > 0.10:
                congestion_level[i] = 1

    df = pd.DataFrame({
        "hour_of_day": hour_of_day,
        "day_of_week": day_of_week,
        "is_weekend": is_weekend,
        "road_type": road_type,
        "weather": weather,
        "historical_avg_speed_kmh": historical_avg_speed_kmh,
        "is_peak_hour": is_peak_hour,
        "near_school_or_market": near_school_or_market,
        "congestion_level": congestion_level
    })
    
    return df

def train_and_save():
    # Setup directory paths
    current_dir = os.path.dirname(os.path.abspath(__file__))
    saved_models_dir = os.path.join(current_dir, "saved_models")
    os.makedirs(saved_models_dir, exist_ok=True)
    
    print("Generating synthetic traffic dataset (5000 samples)...")
    df = generate_traffic_data(5000)
    
    features = [
        "hour_of_day",
        "day_of_week",
        "is_weekend",
        "road_type",
        "weather",
        "historical_avg_speed_kmh",
        "is_peak_hour",
        "near_school_or_market"
    ]
    
    X = df[features]
    y = df["congestion_level"]
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Calculate sample weights to balance classes
    sample_weights = compute_sample_weight(class_weight="balanced", y=y_train)
    
    print("\n--- Training XGBoost Traffic Classifier ---")
    try:
        model = xgb.XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            use_label_encoder=False,
            random_state=42,
            eval_metric="mlogloss"
        )
    except TypeError:
        # Fallback if use_label_encoder parameter is unsupported in newer versions
        model = xgb.XGBClassifier(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            random_state=42,
            eval_metric="mlogloss"
        )
        
    model.fit(X_train, y_train, sample_weight=sample_weights)
    
    # Evaluate
    y_pred = model.predict(X_test)
    print("\nClassification Report (XGBoost):")
    print(classification_report(y_test, y_pred, target_names=["Low", "Medium", "High"]))
    
    # Plot feature importances
    plt.figure(figsize=(10, 6))
    importances = model.feature_importances_
    indices = np.argsort(importances)
    plt.title("XGBoost Feature Importances")
    plt.barh(range(len(indices)), importances[indices], color="skyblue", align="center")
    plt.yticks(range(len(indices)), [features[i] for i in indices])
    plt.xlabel("Relative Importance")
    plt.tight_layout()
    
    # Save chart
    chart_path = os.path.join(current_dir, "feature_importance.png")
    plt.savefig(chart_path)
    plt.savefig("feature_importance.png")  # Save copy in Cwd as well
    plt.close()
    print(f"Feature importance bar chart saved to: {chart_path}")
    
    # Save model
    xgb_model_path = os.path.join(saved_models_dir, "traffic_xgb.pkl")
    joblib.dump(model, xgb_model_path)
    print(f"XGBoost model saved to: {xgb_model_path}")
    
    # Save label encoder (weather and road maps) + feature list
    metadata = {
        "features": features,
        "road_type_map": {"primary": 0, "secondary": 1, "residential": 2, "service": 3},
        "weather_map": {"clear": 0, "cloudy": 1, "light_rain": 2, "heavy_rain": 3},
        "congestion_map": {0: "Low", 1: "Medium", 2: "High"}
    }
    metadata_path = os.path.join(saved_models_dir, "traffic_metadata.pkl")
    joblib.dump(metadata, metadata_path)
    print(f"Metadata and features list saved to: {metadata_path}")
    
    # --- LSTM Part ---
    print("\n--- Training LSTM Time-Series Classifier ---")
    # Reshape data into sequences of 6 timesteps -> predict congestion at t+1
    # We create sliding windows of 6 timesteps
    X_seq = []
    y_seq = []
    
    X_values = X.values
    y_values = y.values
    
    for i in range(len(X_values) - 6):
        X_seq.append(X_values[i : i + 6])
        y_seq.append(y_values[i + 6])
        
    X_seq = np.array(X_seq)
    y_seq = np.array(y_seq)
    
    # Split
    X_train_l, X_test_l, y_train_l, y_test_l = train_test_split(
        X_seq, y_seq, test_size=0.2, random_state=42, stratify=y_seq
    )
    
    # Convert targets to one-hot encoding
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dropout, Dense
    from tensorflow.keras.utils import to_categorical
    
    y_train_l_oh = to_categorical(y_train_l, num_classes=3)
    y_test_l_oh = to_categorical(y_test_l, num_classes=3)
    
    # Build Keras LSTM
    lstm_model = Sequential([
        LSTM(64, return_sequences=True, input_shape=(6, len(features))),
        Dropout(0.2),
        LSTM(32, return_sequences=False),
        Dense(3, activation="softmax")
    ])
    
    lstm_model.compile(
        optimizer="adam",
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )
    
    # Fit
    lstm_model.fit(
        X_train_l,
        y_train_l_oh,
        epochs=20,
        batch_size=32,
        validation_data=(X_test_l, y_test_l_oh),
        verbose=1
    )
    
    # Evaluate
    loss, accuracy = lstm_model.evaluate(X_test_l, y_test_l_oh, verbose=0)
    print(f"LSTM Test Loss: {loss:.4f}, Accuracy: {accuracy:.4f}")
    
    # Save LSTM model
    lstm_model_path = os.path.join(saved_models_dir, "traffic_lstm.h5")
    lstm_model.save(lstm_model_path)
    print(f"LSTM model saved to: {lstm_model_path}")
    
    # Confirm both files exist
    assert os.path.exists(xgb_model_path), "XGBoost model file not created!"
    assert os.path.exists(lstm_model_path), "LSTM model file not created!"
    assert os.path.exists(metadata_path), "Metadata file not created!"
    print("All models trained and verified successfully.")

if __name__ == "__main__":
    train_and_save()
