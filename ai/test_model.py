"""
test_model.py — Validate the trained Isolation Forest model

Tests:
  1. Normal logs    → prediction should be 1 (normal)
  2. Large files    → prediction should be -1 (anomaly)
  3. Bad locations  → prediction should be -1 (anomaly)
  4. Bad actions    → prediction should be -1 (anomaly)
  5. Combo anomaly  → prediction should be -1 (anomaly)
  6. Random noise   → prediction should be -1 (anomaly)
  7. Edge cases     → boundary values
"""

import sys
import joblib
import numpy as np
import pandas as pd

# ── Load model artifacts ──
print("=" * 60)
print(" Cloud Security AI — Model Testing")
print("=" * 60)

try:
    model = joblib.load('model.pkl')
    le_location = joblib.load('le_location.pkl')
    le_action = joblib.load('le_action.pkl')
    print("✅ Model and encoders loaded successfully.\n")
except FileNotFoundError as e:
    print(f"❌ {e}. Run train_model.py first.")
    sys.exit(1)

# ── Helper ──
def encode_and_predict(file_size_mb, location, action, desc=""):
    """Encode features, predict, and display result."""
    # Handle unknown labels gracefully
    try:
        loc_enc = le_location.transform([location])[0]
    except ValueError:
        # Unknown location — use a high index to signal "unseen"
        loc_enc = len(le_location.classes_)

    try:
        act_enc = le_action.transform([action])[0]
    except ValueError:
        act_enc = len(le_action.classes_)

    X = np.array([[file_size_mb, loc_enc, act_enc]])
    pred = model.predict(X)[0]
    score = model.decision_function(X)[0]
    label = "NORMAL" if pred == 1 else "ANOMALY"
    icon = "✅" if pred == 1 else "🚨"

    print(f"  {icon} [{label:7s}] {desc}")
    print(f"      file_size={file_size_mb:.1f}MB, location={location}, action={action}")
    print(f"      prediction={pred}, score={score:.4f}\n")
    return pred, score


# ── Test Suite ──
passed = 0
failed = 0

def check(pred, expected, test_name):
    global passed, failed
    if pred == expected:
        passed += 1
    else:
        failed += 1
        print(f"  ⚠️  UNEXPECTED: {test_name} — got {pred}, expected {expected}\n")


print("─" * 60)
print("TEST 1: Normal logs (should be 1 = normal)")
print("─" * 60)

p, _ = encode_and_predict(5.0, 'us-east-1', 'upload', 'Small upload in US East')
check(p, 1, 'Normal upload')

p, _ = encode_and_predict(10.0, 'eu-west-1', 'download', 'Medium download in EU West')
check(p, 1, 'Normal download')

p, _ = encode_and_predict(2.0, 'India', 'backup', 'Small backup in India')
check(p, 1, 'Normal backup')

p, _ = encode_and_predict(20.0, 'ap-south-1', 'sync', 'Sync in AP South')
check(p, 1, 'Normal sync')


print("─" * 60)
print("TEST 2: Large file transfers (should be -1 = anomaly)")
print("─" * 60)

p, _ = encode_and_predict(8000.0, 'us-east-1', 'upload', '8GB upload — massive file')
check(p, -1, 'Large file')

p, _ = encode_and_predict(5000.0, 'eu-central-1', 'download', '5GB download')
check(p, -1, 'Very large download')


print("─" * 60)
print("TEST 3: Suspicious locations (should be -1 = anomaly)")
print("─" * 60)

p, _ = encode_and_predict(100.0, 'Unknown', 'upload', '100MB from Unknown')
check(p, -1, 'Unknown location')

p, _ = encode_and_predict(50.0, 'tor-exit-node', 'download', '50MB from Tor')
check(p, -1, 'Tor location')

p, _ = encode_and_predict(200.0, 'vpn-anonymous', 'copy', '200MB from VPN')
check(p, -1, 'VPN location')


print("─" * 60)
print("TEST 4: Suspicious actions (should be -1 = anomaly)")
print("─" * 60)

p, _ = encode_and_predict(100.0, 'us-east-1', 'exfiltrate', '100MB exfiltrate from US')
check(p, -1, 'Exfiltrate action')

p, _ = encode_and_predict(500.0, 'eu-west-1', 'mass_download', '500MB mass download')
check(p, -1, 'Mass download action')


print("─" * 60)
print("TEST 5: Combination anomalies (should definitely be -1)")
print("─" * 60)

p, _ = encode_and_predict(9500.0, 'tor-exit-node', 'exfiltrate', '9.5GB from Tor + exfiltrate')
check(p, -1, 'Combo anomaly')

p, _ = encode_and_predict(7000.0, 'Unknown', 'mass_download', '7GB from Unknown + mass_download')
check(p, -1, 'Combo anomaly 2')


print("─" * 60)
print("TEST 6: Random noise / extreme values")
print("─" * 60)

p, _ = encode_and_predict(50000.0, 'darknet-relay', 'bulk_copy', '50TB extreme')
check(p, -1, 'Extreme values')


print("─" * 60)
print("TEST 7: Boundary / edge cases")
print("─" * 60)

p, _ = encode_and_predict(0.001, 'us-east-1', 'read', '1KB normal read — tiny file')
check(p, 1, 'Tiny normal file')

p, _ = encode_and_predict(48.0, 'ca-central-1', 'move', '48MB move — just under threshold')
check(p, 1, 'Normal size move')


# ── Summary ──
print("=" * 60)
total = passed + failed
print(f" Results: {passed}/{total} passed, {failed}/{total} failed")
if failed == 0:
    print(" 🎉 ALL TESTS PASSED — Model is working correctly!")
else:
    print(f" ⚠️  {failed} test(s) had unexpected results (model may still be usable)")
print("=" * 60)
