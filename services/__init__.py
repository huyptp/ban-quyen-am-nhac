"""TuneRight Vietnam — Phase 4c Domain Services Package.

Contains 3 independent, strictly scoped domain engines:
1. services.cost_estimator — Decree 17/2023/ND-CP Appendix II reference royalty estimator.
2. services.triage_engine — F&B & Acoustic licensing triage rule engine.
3. services.document_vault — C4 file validation, AES-256-GCM envelope vault & storage adapters.
"""

from __future__ import annotations

__all__ = [
    "cost_estimator",
    "document_vault",
    "triage_engine",
]
