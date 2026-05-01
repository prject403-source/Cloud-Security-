"""
Utilities – AI model loading, anomaly prediction, hashing, blockchain interaction

INTEGRATION ARCHITECTURE:
  - Model loaded ONCE via lazy singleton (joblib)
  - Label encoders loaded ONCE alongside model
  - predict_anomalies() uses hybrid: trained model + rule-based boost
  - Unknown labels handled gracefully (no crashes)
  - bulk_update used in views for performance (no N+1)
"""
import os
import hashlib
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings

logger = logging.getLogger(__name__)

# =============================================
# AI / Isolation Forest — Trained Model
# =============================================

_model = None           # Lazy-loaded singleton
_le_location = None     # Location LabelEncoder
_le_action = None       # Action LabelEncoder
_loaded = False         # Ensures we only attempt loading once


def load_model():
    """
    Load the trained Isolation Forest model + label encoders from disk.
    Uses lazy singleton pattern — loads once, reuses forever.
    Returns (model, le_location, le_action) or (None, None, None).
    """
    global _model, _le_location, _le_action, _loaded

    if _loaded:
        return _model, _le_location, _le_action

    _loaded = True  # Mark as attempted even if it fails

    ai_dir = Path(settings.AI_MODEL_PATH).parent
    model_path = Path(settings.AI_MODEL_PATH)
    le_loc_path = ai_dir / 'le_location.pkl'
    le_act_path = ai_dir / 'le_action.pkl'

    # Check all required files exist
    missing = []
    if not model_path.exists():
        missing.append(str(model_path))
    if not le_loc_path.exists():
        missing.append(str(le_loc_path))
    if not le_act_path.exists():
        missing.append(str(le_act_path))

    if missing:
        logger.warning(f"AI model files missing: {missing}. Using rule-based fallback.")
        return None, None, None

    try:
        import joblib
        _model = joblib.load(str(model_path))
        _le_location = joblib.load(str(le_loc_path))
        _le_action = joblib.load(str(le_act_path))
        logger.info(f"Isolation Forest model loaded from {model_path}")
        logger.info(f"  Location classes: {list(_le_location.classes_)}")
        logger.info(f"  Action classes: {list(_le_action.classes_)}")
        return _model, _le_location, _le_action
    except Exception as e:
        logger.error(f"Failed to load AI model: {e}")
        _model = None
        _le_location = None
        _le_action = None
        return None, None, None


def _safe_encode(encoder, values, label_name=""):
    """
    Encode categorical values, handling unseen labels gracefully.
    Unseen labels get encoded as (max_known_index + 1).
    """
    known = set(encoder.classes_)
    result = np.zeros(len(values), dtype=int)

    for i, v in enumerate(values):
        v_str = str(v).strip()
        if v_str in known:
            result[i] = encoder.transform([v_str])[0]
        else:
            # Unseen label → assign a high index (signals "unknown" to model)
            result[i] = len(encoder.classes_)
            logger.debug(f"Unseen {label_name} label: '{v_str}' → encoded as {result[i]}")

    return result


def _rule_based_anomaly(row: dict) -> tuple[bool, float]:
    """
    Rule-based anomaly detection fallback + boost.
    Returns (is_anomaly, score) where score is 0.0–1.0.
    Used when model is unavailable, AND as a boost signal when model IS available.
    """
    score = 0.0
    size = row.get('file_size', 0)
    action = str(row.get('action', '')).lower().strip()
    location = str(row.get('location', '')).lower().strip()

    # ── File size rules ──
    if size > 500 * 1024 * 1024:        # > 500 MB
        score += 0.35
    if size > 1024 * 1024 * 1024:       # > 1 GB
        score += 0.25
    if size > 5 * 1024 * 1024 * 1024:   # > 5 GB
        score += 0.2

    # ── Suspicious actions ──
    suspicious_actions = {'delete', 'export', 'exfiltrate', 'mass_download', 'bulk_copy'}
    if action in suspicious_actions:
        score += 0.3

    # ── Suspicious locations ──
    suspicious_locations = {'unknown', 'tor', 'vpn', 'proxy', 'darknet', 'unresolved'}
    for loc_keyword in suspicious_locations:
        if loc_keyword in location:
            score += 0.25
            break  # Only count once

    return score > 0.5, round(min(score, 1.0), 4)


def predict_anomalies(logs_df: pd.DataFrame) -> pd.DataFrame:
    """
    Run anomaly detection on a DataFrame of logs.
    Adds 'anomaly' (bool) and 'anomaly_score' (float) columns.

    HYBRID APPROACH:
      1. If trained model available → use IsolationForest predictions
      2. Rule-based boost → catch single-signal anomalies the model misses
         (e.g., suspicious action from normal location with normal file size)
      3. If no model → pure rule-based fallback
    """
    model, le_location, le_action = load_model()

    df = logs_df.copy()

    if model is not None and le_location is not None and le_action is not None:
        # ── Trained model path ──
        try:
            # Feature engineering (must match training!)
            df['file_size_mb'] = df['file_size'].astype(float) / (1024 * 1024)
            df['location_encoded'] = _safe_encode(le_location, df['location'].values, 'location')
            df['action_encoded'] = _safe_encode(le_action, df['action'].values, 'action')

            feature_cols = ['file_size_mb', 'location_encoded', 'action_encoded']
            X = df[feature_cols].values

            # Model predictions
            preds = model.predict(X)          # 1 = normal, -1 = anomaly
            scores = model.decision_function(X)

            # Normalize scores to 0–1 (higher = more suspicious)
            min_s, max_s = scores.min(), scores.max()
            if max_s > min_s:
                normalized_scores = 1 - (scores - min_s) / (max_s - min_s)
            else:
                normalized_scores = np.full(len(scores), 0.5)

            df['anomaly'] = preds == -1
            df['anomaly_score'] = np.round(normalized_scores, 4)

            # ── Rule-based BOOST ──
            # Catch anomalies the model misses (suspicious action/location alone)
            for idx in range(len(df)):
                row_dict = {
                    'file_size': df.iloc[idx].get('file_size', 0),
                    'action': df.iloc[idx].get('action', ''),
                    'location': df.iloc[idx].get('location', ''),
                }
                rule_anomaly, rule_score = _rule_based_anomaly(row_dict)

                if rule_anomaly and not df.iloc[idx]['anomaly']:
                    # Rule says anomaly but model says normal → boost
                    df.iloc[idx, df.columns.get_loc('anomaly')] = True
                    # Blend scores: take the higher one
                    df.iloc[idx, df.columns.get_loc('anomaly_score')] = max(
                        float(df.iloc[idx]['anomaly_score']),
                        rule_score
                    )

            logger.info(f"AI detection complete: {df['anomaly'].sum()} anomalies out of {len(df)} logs")
            return df

        except Exception as e:
            logger.error(f"Model prediction failed: {e}. Falling back to rules.")

    # ── Pure rule-based fallback ──
    logger.info("Using rule-based anomaly detection (no trained model).")
    results = df.apply(lambda row: _rule_based_anomaly(row.to_dict()), axis=1)
    df['anomaly'] = results.apply(lambda x: x[0])
    df['anomaly_score'] = results.apply(lambda x: x[1])
    return df


# =============================================
# Hashing
# =============================================

def generate_sha256(log_obj) -> str:
    """Generate a deterministic SHA-256 hash for a MigrationLog instance."""
    raw = f"{log_obj.user_id}|{log_obj.file_size}|{log_obj.location}|{log_obj.timestamp}|{log_obj.action}"
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


# =============================================
# Blockchain (Web3.py + Ganache)
# =============================================

# Minimal ABI for LogStorage contract
LOG_STORAGE_ABI = [
    {
        "inputs": [{"internalType": "string", "name": "hash", "type": "string"}],
        "name": "storeHash",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "getLogs",
        "outputs": [{"internalType": "string[]", "name": "", "type": "string[]"}],
        "stateMutability": "view",
        "type": "function"
    }
]


def _get_web3():
    """Return a connected Web3 instance or None."""
    try:
        from web3 import Web3
        w3 = Web3(Web3.HTTPProvider(settings.GANACHE_URL))
        if w3.is_connected():
            return w3
    except Exception as e:
        logger.warning(f"Web3 connection failed: {e}")
    return None


def _get_contract(w3):
    """Return the LogStorage contract instance or None."""
    addr = getattr(settings, 'CONTRACT_ADDRESS', '')
    if not addr:
        return None
    try:
        from web3 import Web3
        return w3.eth.contract(
            address=Web3.to_checksum_address(addr),
            abi=LOG_STORAGE_ABI
        )
    except Exception as e:
        logger.warning(f"Contract init failed: {e}")
        return None


def store_hash_on_blockchain(hash_value: str) -> dict:
    """
    Attempt to store a hash on the Ganache blockchain via smart contract.
    Returns {'success': bool, 'tx_hash': str|None, 'on_chain': bool}
    """
    w3 = _get_web3()
    if w3 is None:
        return {'success': False, 'tx_hash': None, 'on_chain': False}

    contract = _get_contract(w3)
    if contract is None:
        return {'success': False, 'tx_hash': None, 'on_chain': False}

    try:
        account = w3.eth.accounts[0]
        tx = contract.functions.storeHash(hash_value).transact({'from': account})
        receipt = w3.eth.wait_for_transaction_receipt(tx)
        tx_hash = receipt['transactionHash'].hex()
        logger.info(f"Hash stored on blockchain. TX: {tx_hash}")
        return {'success': True, 'tx_hash': tx_hash, 'on_chain': True}
    except Exception as e:
        logger.error(f"Blockchain store failed: {e}")
        return {'success': False, 'tx_hash': None, 'on_chain': False}


def get_hashes_from_blockchain() -> list:
    """
    Retrieve all hashes from the LogStorage smart contract.
    Returns a list of hash strings, or empty list on failure.
    """
    w3 = _get_web3()
    if w3 is None:
        return []
    contract = _get_contract(w3)
    if contract is None:
        return []
    try:
        return contract.functions.getLogs().call()
    except Exception as e:
        logger.error(f"Blockchain get failed: {e}")
        return []


def is_blockchain_connected() -> bool:
    """Check if Ganache is reachable."""
    return _get_web3() is not None
