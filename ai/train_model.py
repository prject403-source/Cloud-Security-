"""
train_model.py — Train Isolation Forest for Cloud Security Anomaly Detection

Pipeline:
  1. Load logs.csv
  2. Feature engineering (file_size_mb, location_encoded, action_encoded)
  3. Train IsolationForest (contamination=0.08)
  4. Save model + label encoders via joblib
  5. Print training summary with in-sample predictions
"""

import sys
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder

# ── Load dataset ──
print("=" * 60)
print(" Cloud Security AI — Model Training")
print("=" * 60)

try:
    df = pd.read_csv('logs.csv')
except FileNotFoundError:
    print("❌ logs.csv not found. Run generate_logs.py first.")
    sys.exit(1)

print(f"\n📊 Dataset loaded: {len(df)} records")
print(f"   Columns: {list(df.columns)}")
print(f"   Unique users: {df['user_id'].nunique()}")
print(f"   Unique locations: {df['location'].nunique()}")
print(f"   Unique actions: {df['action'].nunique()}")

# ── Feature engineering ──
print("\n🔧 Feature engineering...")

# 1) File size in MB (continuous feature — key anomaly signal)
df['file_size_mb'] = df['file_size'].astype(float) / (1024 * 1024)

# 2) Encode location (categorical → integer)
le_location = LabelEncoder()
df['location_encoded'] = le_location.fit_transform(df['location'].astype(str))

# 3) Encode action (categorical → integer)
le_action = LabelEncoder()
df['action_encoded'] = le_action.fit_transform(df['action'].astype(str))

# Feature matrix
feature_cols = ['file_size_mb', 'location_encoded', 'action_encoded']
X = df[feature_cols].values

print(f"   Features: {feature_cols}")
print(f"   Feature matrix shape: {X.shape}")
print(f"   file_size_mb — min: {X[:,0].min():.2f}, max: {X[:,0].max():.2f}, mean: {X[:,0].mean():.2f}")

# ── Location encoder mapping ──
print(f"\n📍 Location encoding:")
for cls, idx in zip(le_location.classes_, range(len(le_location.classes_))):
    print(f"     {cls} → {idx}")

# ── Action encoder mapping ──
print(f"\n🎯 Action encoding:")
for cls, idx in zip(le_action.classes_, range(len(le_action.classes_))):
    print(f"     {cls} → {idx}")

# ── Train Isolation Forest ──
print("\n🤖 Training Isolation Forest...")
print("   contamination=0.08 (expect ~8% flagged as anomalous)")
print("   n_estimators=200, random_state=42")

model = IsolationForest(
    n_estimators=200,
    contamination=0.08,
    max_samples='auto',
    random_state=42,
    n_jobs=-1,
)
model.fit(X)
print("   ✅ Model trained successfully!")

# ── In-sample predictions for validation ──
print("\n📈 In-sample validation:")
preds = model.predict(X)
scores = model.decision_function(X)

n_anomaly = (preds == -1).sum()
n_normal = (preds == 1).sum()
print(f"   Normal (1):    {n_normal} ({n_normal/len(preds)*100:.1f}%)")
print(f"   Anomaly (-1):  {n_anomaly} ({n_anomaly/len(preds)*100:.1f}%)")
print(f"   Score range:   [{scores.min():.4f}, {scores.max():.4f}]")

# ── Save artifacts ──
print("\n💾 Saving model artifacts...")
joblib.dump(model, 'model.pkl')
joblib.dump(le_location, 'le_location.pkl')
joblib.dump(le_action, 'le_action.pkl')

# Also save the feature columns list for reference
joblib.dump(feature_cols, 'feature_cols.pkl')

print("   ✅ model.pkl         — Isolation Forest model")
print("   ✅ le_location.pkl   — Location LabelEncoder")
print("   ✅ le_action.pkl     — Action LabelEncoder")
print("   ✅ feature_cols.pkl  — Feature column names")

# ── Quick sanity check ──
print("\n🧪 Quick sanity check:")

# Test 1: Normal log
normal_data = np.array([[5.0, le_location.transform(['us-east-1'])[0],
                          le_action.transform(['upload'])[0]]])
normal_pred = model.predict(normal_data)
print(f"   Normal log (5MB, us-east-1, upload): {normal_pred[0]} {'✅' if normal_pred[0] == 1 else '⚠️'}")

# Test 2: Anomalous log
anomaly_data = np.array([[8000.0, le_location.transform(['Unknown'])[0],
                           le_action.transform(['exfiltrate'])[0]]])
anomaly_pred = model.predict(anomaly_data)
print(f"   Anomaly (8GB, Unknown, exfiltrate):  {anomaly_pred[0]} {'✅' if anomaly_pred[0] == -1 else '⚠️'}")

print("\n" + "=" * 60)
print(" Training complete! Model ready for Django integration.")
print("=" * 60)
