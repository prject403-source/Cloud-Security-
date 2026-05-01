"""
ml_model.py — AI Anomaly Detection Module
Thin wrapper that re-exports from utils.py to avoid code duplication.
The actual model loading and prediction logic lives in utils.py.
"""

from .utils import load_model as _load_model_impl, predict_anomalies  # noqa: F401


def load_model():
    """
    Load the Isolation Forest model from disk.
    Returns the model object, or None if unavailable.
    """
    model, _, _ = _load_model_impl()
    return model


def predict_anomaly(X):
    """
    Run anomaly prediction on feature array X.
    Returns (predictions, scores) tuple, or (None, None) if model not loaded.
    - predictions: array of 1 (normal) or -1 (anomaly)
    - scores: array of decision_function values
    """
    model, _, _ = _load_model_impl()
    if model is None:
        return None, None

    try:
        predictions = model.predict(X)
        scores = model.decision_function(X)
        return predictions, scores
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f"Model prediction failed: {e}")
        return None, None
