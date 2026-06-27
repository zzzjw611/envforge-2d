"""Small utility helpers shared across the EnvForge-2D harness."""

from __future__ import annotations

import random
import uuid


def make_run_id(prefix: str = "run") -> str:
    """Create a short unique run identifier."""

    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def seeded_rng(seed: int | None) -> random.Random:
    """Create a local deterministic random number generator."""

    return random.Random(seed)

