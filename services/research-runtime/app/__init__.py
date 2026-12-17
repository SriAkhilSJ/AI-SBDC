"""AI-SBDC V2 U1 walking-skeleton research runtime package.

Rationale: single modular-monolith Python process (FastAPI + LangGraph +
PostgreSQL) implementing the U1 contracts behind the approved Code Generation
plan. External provider/web/PDF boundaries are ports replaceable by
deterministic doubles in tests.
"""

__version__ = "0.1.0"
