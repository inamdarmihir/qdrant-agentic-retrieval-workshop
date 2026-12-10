"""Qdrant retrieval engineering toolkit: preflight checks, QPP signals, and evaluation helpers."""
from .evals import ndcg, oracle_ceiling, paired_interval, run_sweep, validate_queries
from .preflight import Finding, preflight_hybrid_search
from .qpp import QPPReport, compute_qpp_signals

__version__ = "0.1.0"

__all__ = [
    "Finding",
    "QPPReport",
    "compute_qpp_signals",
    "ndcg",
    "oracle_ceiling",
    "paired_interval",
    "preflight_hybrid_search",
    "run_sweep",
    "validate_queries",
    "__version__",
]
