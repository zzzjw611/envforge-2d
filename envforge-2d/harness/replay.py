"""Replay serialization interfaces."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from harness.schemas import ReplayTrace


class ReplayWriter:
    """Persist replay traces and action logs to disk."""

    def write_json(self, trace: ReplayTrace, out_dir: Path) -> Path:
        """Write a replay trace as JSON and return the output path."""

        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"{trace.run_id}.json"
        path.write_text(json.dumps(asdict(trace), indent=2), encoding="utf-8")
        return path

