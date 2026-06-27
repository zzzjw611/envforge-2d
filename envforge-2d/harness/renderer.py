"""Rendering interfaces for generated worlds and replay states."""

from __future__ import annotations

from harness.schemas import GridWorld


class AsciiRenderer:
    """Render grid-world layouts as plain text."""

    def render_world(self, world: GridWorld) -> str:
        """Render the current static world grid as ASCII text."""

        return "\n".join("".join(row) for row in world.grid)

