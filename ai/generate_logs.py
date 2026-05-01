"""
generate_logs.py — Cloud Security Log Dataset Generator
Generates 1200+ realistic cloud migration logs with injected anomalies.

Anomaly types:
  1. Extremely high file_size (data exfiltration)
  2. Unknown/suspicious locations (tor, vpn, proxy)
  3. High-frequency bursts from a single user (rapid activity)
  4. Suspicious actions (exfiltrate, mass_download, bulk_copy)
  5. Combination anomalies (large file + suspicious location + bad action)
"""

import random
import csv
from datetime import datetime, timedelta

# ── Seed for reproducibility ──
random.seed(42)

# ── Constants ──
NUM_RECORDS = 1200
ANOMALY_COUNT_HIGH_SIZE = 60      # ~5%  extreme file sizes
ANOMALY_COUNT_BAD_LOCATION = 40   # ~3.3% unknown/tor/vpn
ANOMALY_COUNT_BAD_ACTION = 35     # ~2.9% exfiltrate/mass_download
ANOMALY_COUNT_COMBO = 25          # ~2%  multi-signal anomalies
ANOMALY_COUNT_BURST = 20          # ~1.7% rapid activity bursts

# ── Normal value pools ──
NORMAL_LOCATIONS = [
    'us-east-1', 'us-west-2', 'eu-west-1', 'eu-central-1',
    'ap-south-1', 'ap-southeast-1', 'ca-central-1', 'sa-east-1',
    'India', 'USA', 'UK', 'Germany', 'Canada', 'Japan', 'Australia',
]

SUSPICIOUS_LOCATIONS = [
    'Unknown', 'tor-exit-node', 'vpn-anonymous', 'proxy-chain',
    'darknet-relay', 'unresolved-ip',
]

NORMAL_ACTIONS = [
    'upload', 'download', 'migrate', 'sync', 'backup', 'restore',
    'read', 'write', 'copy', 'move',
]

SUSPICIOUS_ACTIONS = [
    'exfiltrate', 'mass_download', 'bulk_copy', 'delete', 'export',
]

USER_IDS = [f'user_{i:03d}' for i in range(1, 51)]  # 50 users

# ── Generate base normal records ──
start_time = datetime(2025, 1, 1, 0, 0, 0)
records = []

for i in range(NUM_RECORDS):
    ts = start_time + timedelta(
        minutes=random.randint(0, 525600),  # random minute in a year
    )
    records.append({
        'user_id': random.choice(USER_IDS),
        'file_size': random.randint(1024, 50 * 1024 * 1024),  # 1 KB to 50 MB
        'location': random.choice(NORMAL_LOCATIONS),
        'timestamp': ts.strftime('%Y-%m-%dT%H:%M:%SZ'),
        'action': random.choice(NORMAL_ACTIONS),
    })

# ── Inject anomaly type 1: Extremely high file sizes ──
indices_used = set()
for idx in random.sample(range(NUM_RECORDS), ANOMALY_COUNT_HIGH_SIZE):
    records[idx]['file_size'] = random.randint(
        500 * 1024 * 1024,           # 500 MB
        10 * 1024 * 1024 * 1024,     # 10 GB
    )
    indices_used.add(idx)

# ── Inject anomaly type 2: Suspicious locations ──
available = [i for i in range(NUM_RECORDS) if i not in indices_used]
for idx in random.sample(available, ANOMALY_COUNT_BAD_LOCATION):
    records[idx]['location'] = random.choice(SUSPICIOUS_LOCATIONS)
    indices_used.add(idx)

# ── Inject anomaly type 3: Suspicious actions ──
available = [i for i in range(NUM_RECORDS) if i not in indices_used]
for idx in random.sample(available, ANOMALY_COUNT_BAD_ACTION):
    records[idx]['action'] = random.choice(SUSPICIOUS_ACTIONS)
    indices_used.add(idx)

# ── Inject anomaly type 4: Combination (large file + bad location + bad action) ──
available = [i for i in range(NUM_RECORDS) if i not in indices_used]
for idx in random.sample(available, ANOMALY_COUNT_COMBO):
    records[idx]['file_size'] = random.randint(1024 * 1024 * 1024, 5 * 1024 * 1024 * 1024)
    records[idx]['location'] = random.choice(SUSPICIOUS_LOCATIONS)
    records[idx]['action'] = random.choice(SUSPICIOUS_ACTIONS)
    indices_used.add(idx)

# ── Inject anomaly type 5: Burst activity (same user, rapid timestamps) ──
available = [i for i in range(NUM_RECORDS) if i not in indices_used]
burst_indices = random.sample(available, ANOMALY_COUNT_BURST)
burst_user = 'user_999'
burst_time = datetime(2025, 6, 15, 3, 0, 0)  # 3 AM — unusual hour
for j, idx in enumerate(burst_indices):
    records[idx]['user_id'] = burst_user
    records[idx]['timestamp'] = (burst_time + timedelta(seconds=j * 5)).strftime('%Y-%m-%dT%H:%M:%SZ')
    records[idx]['file_size'] = random.randint(100 * 1024 * 1024, 2 * 1024 * 1024 * 1024)
    records[idx]['action'] = random.choice(['mass_download', 'bulk_copy', 'exfiltrate'])
    records[idx]['location'] = random.choice(SUSPICIOUS_LOCATIONS + ['Unknown'])
    indices_used.add(idx)

# ── Sort by timestamp for realism ──
records.sort(key=lambda r: r['timestamp'])

# ── Write CSV ──
fieldnames = ['user_id', 'file_size', 'location', 'timestamp', 'action']
with open('logs.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(records)

# ── Summary ──
total_anomalies = len(indices_used)
print(f"✅ Dataset created: logs.csv")
print(f"   Total records:     {NUM_RECORDS}")
print(f"   Injected anomalies: {total_anomalies} ({total_anomalies/NUM_RECORDS*100:.1f}%)")
print(f"   Anomaly breakdown:")
print(f"     High file_size:   {ANOMALY_COUNT_HIGH_SIZE}")
print(f"     Bad location:     {ANOMALY_COUNT_BAD_LOCATION}")
print(f"     Bad action:       {ANOMALY_COUNT_BAD_ACTION}")
print(f"     Combo (multi):    {ANOMALY_COUNT_COMBO}")
print(f"     Burst activity:   {ANOMALY_COUNT_BURST}")
