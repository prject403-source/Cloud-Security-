"""
Utilities for AI model loading, anomaly prediction, and hashing.
"""

import hashlib
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings

from .blockchain_service import add_block, ensure_genesis_block, verify_chain_integrity
from .models import BlockchainLog

logger = logging.getLogger(__name__)

_model = None
_le_location = None
_le_action = None
_loaded = False


def load_model():
    """
    Load the trained Isolation Forest model + label encoders from disk.
    Uses lazy singleton pattern and returns (model, le_location, le_action)
    or (None, None, None) when unavailable.
    """
    global _model, _le_location, _le_action, _loaded

    if _loaded:
        return _model, _le_location, _le_action

    _loaded = True

    ai_dir = Path(settings.AI_MODEL_PATH).parent
    model_path = Path(settings.AI_MODEL_PATH)
    le_loc_path = ai_dir / "le_location.pkl"
    le_act_path = ai_dir / "le_action.pkl"

    missing = []
    if not model_path.exists():
        missing.append(str(model_path))
    if not le_loc_path.exists():
        missing.append(str(le_loc_path))
    if not le_act_path.exists():
        missing.append(str(le_act_path))

    if missing:
        logger.warning("AI model files missing: %s. Using rule-based fallback.", missing)
        return None, None, None

    try:
        import joblib

        _model = joblib.load(str(model_path))
        _le_location = joblib.load(str(le_loc_path))
        _le_action = joblib.load(str(le_act_path))
        logger.info("Isolation Forest model loaded from %s", model_path)
        return _model, _le_location, _le_action
    except Exception as exc:
        logger.error("Failed to load AI model: %s", exc)
        _model = None
        _le_location = None
        _le_action = None
        return None, None, None


def _safe_encode(encoder, values, label_name=""):
    """Encode categorical values and map unseen labels to a new index."""
    known = set(encoder.classes_)
    result = np.zeros(len(values), dtype=int)

    for idx, value in enumerate(values):
        value_str = str(value).strip()
        if value_str in known:
            result[idx] = encoder.transform([value_str])[0]
        else:
            result[idx] = len(encoder.classes_)
            logger.debug("Unseen %s label: '%s' -> encoded as %s", label_name, value_str, result[idx])

    return result


def _rule_based_anomaly(row: dict) -> tuple[bool, float]:
    """Rule-based anomaly fallback + boost signal."""
    score = 0.0
    size = row.get("file_size", 0)
    action = str(row.get("action", "")).lower().strip()
    location = str(row.get("location", "")).lower().strip()

    if size > 500 * 1024 * 1024:
        score += 0.35
    if size > 1024 * 1024 * 1024:
        score += 0.25
    if size > 5 * 1024 * 1024 * 1024:
        score += 0.2

    suspicious_actions = {"delete", "export", "exfiltrate", "mass_download", "bulk_copy"}
    if action in suspicious_actions:
        score += 0.3

    suspicious_locations = {"unknown", "tor", "vpn", "proxy", "darknet", "unresolved"}
    for keyword in suspicious_locations:
        if keyword in location:
            score += 0.25
            break

    return score > 0.5, round(min(score, 1.0), 4)


def predict_anomalies(logs_df: pd.DataFrame) -> pd.DataFrame:
    """Run anomaly detection and append anomaly + anomaly_score columns."""
    model, le_location, le_action = load_model()
    df = logs_df.copy()

    if model is not None and le_location is not None and le_action is not None:
        try:
            df["file_size_mb"] = df["file_size"].astype(float) / (1024 * 1024)
            df["location_encoded"] = _safe_encode(le_location, df["location"].values, "location")
            df["action_encoded"] = _safe_encode(le_action, df["action"].values, "action")

            x_data = df[["file_size_mb", "location_encoded", "action_encoded"]].values
            predictions = model.predict(x_data)
            scores = model.decision_function(x_data)

            min_score, max_score = scores.min(), scores.max()
            if max_score > min_score:
                normalized = 1 - (scores - min_score) / (max_score - min_score)
            else:
                normalized = np.full(len(scores), 0.5)

            df["anomaly"] = predictions == -1
            df["anomaly_score"] = np.round(normalized, 4)

            for idx in range(len(df)):
                row_dict = {
                    "file_size": df.iloc[idx].get("file_size", 0),
                    "action": df.iloc[idx].get("action", ""),
                    "location": df.iloc[idx].get("location", ""),
                }
                rule_anomaly, rule_score = _rule_based_anomaly(row_dict)
                if rule_anomaly and not df.iloc[idx]["anomaly"]:
                    df.iloc[idx, df.columns.get_loc("anomaly")] = True
                    df.iloc[idx, df.columns.get_loc("anomaly_score")] = max(
                        float(df.iloc[idx]["anomaly_score"]),
                        rule_score,
                    )

            logger.info("AI detection complete: %s anomalies out of %s logs", df["anomaly"].sum(), len(df))
            return df
        except Exception as exc:
            logger.error("Model prediction failed: %s. Falling back to rules.", exc)

    logger.info("Using rule-based anomaly detection (no trained model).")
    rule_results = df.apply(lambda row: _rule_based_anomaly(row.to_dict()), axis=1)
    df["anomaly"] = rule_results.apply(lambda item: item[0])
    df["anomaly_score"] = rule_results.apply(lambda item: item[1])
    return df


def generate_sha256(log_obj) -> str:
    """Generate a deterministic SHA-256 hash for a MigrationLog instance."""
    raw = (
        f"{log_obj.actor_id}|{log_obj.file_size}|{log_obj.location}|"
        f"{log_obj.timestamp.isoformat()}|{log_obj.action}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def is_blockchain_connected() -> bool:
    """Internal simulated blockchain is always available when DB is available."""
    return True


def blockchain_integrity_status() -> bool:
    """Return chain linkage integrity status."""
    return verify_chain_integrity()


def store_hash_on_blockchain(hash_value: str) -> dict:
    """
    Backward-compatible helper for older integrations/tests.
    """
    block, created = add_block(hash_value)
    return {
        "success": True,
        "tx_hash": block.transaction_id,
        "on_chain": True,
        "created": created,
    }


def get_hashes_from_blockchain() -> list[str]:
    """
    Backward-compatible helper for older integrations/tests.
    """
    ensure_genesis_block()
    return list(BlockchainLog.objects.order_by("block_number").values_list("hash_value", flat=True))
