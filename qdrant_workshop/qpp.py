"""Cheap deterministic Query Performance Prediction (QPP) signals for agent loops.

Reference: https://qdrant.tech/articles/predicting-weak-retrieval/
Flags likely weak retrieval before spending LLM or cross-encoder tokens.
"""
from dataclasses import asdict, dataclass
import math
import numpy as np


@dataclass(frozen=True)
class QPPReport:
    """Deterministic retrieval confidence snapshot for a single query."""

    top_score: float
    score_margin: float
    dense_variance: float
    dense_sparse_overlap: float
    weak_retrieval: bool
    reasons: tuple

    def to_dict(self):
        d = asdict(self)
        d["reasons"] = list(self.reasons)
        return d


def compute_qpp_signals(
    dense_hits,
    sparse_hits=None,
    fused_hits=None,
    min_top_score=0.35,
    min_dense_var=1e-4,
    min_overlap=0.10,
):
    """Score retrieval health from Qdrant point lists with zero LLM calls."""
    primary = list(dense_hits or [])
    if not primary:
        return QPPReport(
            top_score=0.0,
            score_margin=0.0,
            dense_variance=0.0,
            dense_sparse_overlap=0.0,
            weak_retrieval=True,
            reasons=("empty_dense_hits",),
        )

    scores = [float(p.score) for p in primary]
    top_score = scores[0]
    score_margin = (scores[0] - scores[1]) if len(scores) > 1 else scores[0]
    dense_variance = float(np.var(scores))

    reasons = []
    if top_score < min_top_score:
        reasons.append(f"low_top_score({top_score:.3f}<{min_top_score:.3f})")
    if len(scores) >= 3 and dense_variance < min_dense_var:
        reasons.append(f"flat_dense_variance({dense_variance:.6f}<{min_dense_var:.6f})")

    overlap = 1.0
    if sparse_hits is not None:
        dense_ids = {str(p.id) for p in primary}
        sparse_ids = {str(p.id) for p in sparse_hits}
        union = dense_ids | sparse_ids
        overlap = (len(dense_ids & sparse_ids) / len(union)) if union else 0.0
        if not sparse_ids:
            reasons.append("empty_sparse_hits")
        elif overlap < min_overlap:
            reasons.append(f"dense_sparse_divergence(jaccard={overlap:.2f}<{min_overlap:.2f})")

    if fused_hits is not None and not list(fused_hits):
        reasons.append("empty_fused_hits")

    for val in (top_score, score_margin, dense_variance, overlap):
        if not math.isfinite(val):
            raise ValueError("QPP inputs produced a non-finite metric")

    return QPPReport(
        top_score=top_score,
        score_margin=score_margin,
        dense_variance=dense_variance,
        dense_sparse_overlap=overlap,
        weak_retrieval=bool(reasons),
        reasons=tuple(reasons),
    )
