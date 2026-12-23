"""SOC-Bench: cross-platform, online, leakage-checked benchmark for pre-trip trip-end SOC forecasting."""
from .protocol import load_trips, evaluate, folds, check_no_leakage, FEATURES
from .metrics import score
from .tcqr import TCQR

__all__ = ["load_trips", "evaluate", "folds", "check_no_leakage", "FEATURES", "score", "TCQR"]
__version__ = "0.1.0"
