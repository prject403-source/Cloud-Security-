"""Initial per-user demo data bootstrap for first login experience."""

from datetime import timedelta
import random

import pandas as pd
from django.db import transaction
from django.utils import timezone

from .blockchain_service import add_block, ensure_genesis_block
from .models import MigrationLog
from .utils import generate_sha256, predict_anomalies


def _build_seed_rows(username: str, count: int = 48):
    now = timezone.now()
    rng = random.Random(username)

    locations = [
        "us-east-1",
        "eu-west-1",
        "ap-south-1",
        "us-west-2",
        "vpn-gateway",
        "unknown-node",
    ]
    actions = ["migrate", "sync", "backup", "archive", "export", "delete"]

    rows = []
    for i in range(count):
        action = actions[rng.randrange(len(actions))]
        location = locations[rng.randrange(len(locations))]

        # Inject periodic suspicious patterns for realistic non-zero dashboards.
        if i % 11 == 0:
            action = "export"
            location = "vpn-gateway"
        elif i % 17 == 0:
            action = "delete"
            location = "unknown-node"

        file_size = rng.randint(10_000, 120_000_000)
        if action in {"export", "delete"} and i % 3 == 0:
            file_size = rng.randint(700_000_000, 2_000_000_000)

        rows.append(
            {
                "actor_id": f"{username}_actor_{(i % 6) + 1}",
                "file_size": file_size,
                "location": location,
                "timestamp": now - timedelta(minutes=(count - i) * 15),
                "action": action,
            }
        )

    return rows


@transaction.atomic
def ensure_user_bootstrap(user) -> bool:
    """
    Ensure each user has initial logs + analysis + blockchain visibility.
    Returns True only when data was newly seeded.
    """
    if MigrationLog.objects.filter(user=user).exists():
        return False

    ensure_genesis_block()

    seed_rows = _build_seed_rows(user.username)
    new_logs = []

    for row in seed_rows:
        log = MigrationLog(
            user=user,
            actor_id=row["actor_id"],
            file_size=row["file_size"],
            location=row["location"],
            timestamp=row["timestamp"],
            action=row["action"],
        )
        log.hash_value = generate_sha256(log)
        new_logs.append(log)

    MigrationLog.objects.bulk_create(new_logs)

    logs_qs = MigrationLog.objects.filter(user=user)
    rows = list(logs_qs.values("id", "actor_id", "file_size", "location", "timestamp", "action"))
    df = pd.DataFrame(rows).rename(columns={"actor_id": "user_id"})
    detected = predict_anomalies(df)

    logs_by_id = {log.id: log for log in logs_qs}
    logs_to_update = []

    for _, row in detected.iterrows():
        log = logs_by_id[row["id"]]
        log.anomaly = bool(row["anomaly"])
        log.anomaly_score = float(row["anomaly_score"])
        # Keep hash deterministic from log content and push block into chain.
        log.hash_value = generate_sha256(log)
        add_block(log.hash_value)
        logs_to_update.append(log)

    MigrationLog.objects.bulk_update(
        logs_to_update,
        fields=["anomaly", "anomaly_score", "hash_value"],
        batch_size=500,
    )

    return True
