import os
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import StandardScaler

def generate_pothole_data(num_samples=500):
    np.random.seed(42)
    
    # Feature generation
    # road_age_years: 1-15
    road_age_years = np.random.uniform(1.0, 15.0, size=num_samples)
    # days_since_last_repair: 0-1000
    days_since_last_repair = np.random.uniform(0, 1000, size=num_samples)
    # complaint_count_last_30d: 0-50
    complaint_count_last_30d = np.random.randint(0, 51, size=num_samples)
    # road_type: primary=0, secondary=1, residential=2
    road_type = np.random.randint(0, 3, size=num_samples)
    # locality_tier: 1 (central/IT corridor), 2 (mid), 3 (outskirts)
    locality_tier = np.random.randint(1, 4, size=num_samples)
    # monsoon_exposure: 0-1 float
    monsoon_exposure = np.random.uniform(0.0, 1.0, size=num_samples)
    # heavy_vehicle_count_daily: 0-5000
    heavy_vehicle_count_daily = np.random.uniform(0, 5000, size=num_samples)
    
    # Calculate target: road_condition_score (1-5)
    road_condition_score = np.zeros(num_samples, dtype=int)
    
    for i in range(num_samples):
        age = road_age_years[i]
        repair = days_since_last_repair[i]
        complaints = complaint_count_last_30d[i]
        rt = road_type[i]
        tier = locality_tier[i]
        monsoon = monsoon_exposure[i]
        heavy = heavy_vehicle_count_daily[i]
        
        # Base severity score starts at 1.0 (excellent)
        score = 1.0
        
        # 1. Age and complaints correlation
        # Roads with high complaint_count and old age: High severity
        score += (age / 15.0) * 1.5
        score += (complaints / 50.0) * 2.0
        
        # 2. Repair adjustment
        # Recently repaired roads: Low severity regardless of age
        if repair < 90:
            score = 1.2 + np.random.uniform(-0.2, 0.2)
        else:
            score += (repair / 1000.0) * 1.0
            
        # 3. Locality Adjustments
        # Residential roads in outskirts (locality_tier=3): higher pothole scores
        # Roads near IT parks (locality_tier=1): better maintained
        if tier == 3:
            score += 0.8
        elif tier == 1:
            score -= 0.5
            
        # 4. Road type adjustments
        if rt == 2:  # residential
            score += 0.3
        elif rt == 0:  # primary
            score -= 0.3
            
        # 5. Monsoon and vehicle wear
        score += monsoon * 0.7
        score += (heavy / 5000.0) * 0.8
        
        # Add random noise
        score += np.random.normal(0, 0.35)
        
        # Clip score between 1 and 5
        score_clipped = int(round(max(1.0, min(5.0, score))))
        road_condition_score[i] = score_clipped
        
    df = pd.DataFrame({
        "road_age_years": road_age_years,
        "days_since_last_repair": days_since_last_repair,
        "complaint_count_last_30d": complaint_count_last_30d,
        "road_type": road_type,
        "locality_tier": locality_tier,
        "monsoon_exposure": monsoon_exposure,
        "heavy_vehicle_count_daily": heavy_vehicle_count_daily,
        "road_condition_score": road_condition_score
    })
    
    return df

def train_and_save():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    saved_models_dir = os.path.join(current_dir, "saved_models")
    os.makedirs(saved_models_dir, exist_ok=True)
    
    print("Generating synthetic pothole dataset (500 segments)...")
    df = generate_pothole_data(500)
    
    features = [
        "road_age_years",
        "days_since_last_repair",
        "complaint_count_last_30d",
        "road_type",
        "locality_tier",
        "monsoon_exposure",
        "heavy_vehicle_count_daily"
    ]
    
    X = df[features]
    y = df["road_condition_score"]
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Scale continuous features
    # continuous features to scale: road_age_years, days_since_last_repair, complaint_count_last_30d, monsoon_exposure, heavy_vehicle_count_daily
    # Let's scale all features for simplicity and consistency
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Save scaler
    scaler_path = os.path.join(saved_models_dir, "pothole_scaler.pkl")
    joblib.dump(scaler, scaler_path)
    print(f"Scaler saved to: {scaler_path}")
    
    print("\n--- Training RandomForest Pothole Classifier ---")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        random_state=42,
        class_weight="balanced"
    )
    model.fit(X_train_scaled, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    print(f"\nAccuracy: {acc:.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    
    # Save RF model
    model_path = os.path.join(saved_models_dir, "pothole_rf.pkl")
    joblib.dump(model, model_path)
    print(f"RandomForest model saved to: {model_path}")
    
    # Calculate SHAP values for top 5 features
    try:
        import shap
        # Explain predictions on scaled test data
        # To avoid index warnings, pass as DataFrame or numpy array
        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X_test_scaled)
        
        # Handle SHAP multi-class format differences across shap versions
        if isinstance(shap_values, list):
            # List of arrays (one per class), shape (N_test, num_features)
            mean_abs_shaps = np.mean([np.abs(sv).mean(axis=0) for sv in shap_values], axis=0)
        elif isinstance(shap_values, np.ndarray) and len(shap_values.shape) == 3:
            # Array of shape (N_test, num_features, num_classes)
            mean_abs_shaps = np.mean(np.abs(shap_values), axis=(0, 2))
        else:
            mean_abs_shaps = np.abs(shap_values).mean(axis=0)
            
        shap_importances = sorted(zip(features, mean_abs_shaps), key=lambda x: x[1], reverse=True)
        print("\nTop 5 features by SHAP value:")
        for name, val in shap_importances[:5]:
            print(f"  {name}: {val:.4f}")
            
    except Exception as e:
        print(f"\nError calculating SHAP values: {e}")
        
    # Confirm files exist
    assert os.path.exists(model_path), "Pothole RF model file not created!"
    assert os.path.exists(scaler_path), "Pothole scaler file not created!"
    print("RandomForest pothole model trained and verified successfully.")

if __name__ == "__main__":
    train_and_save()
