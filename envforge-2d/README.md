# EnvForge-2D

EnvForge-2D is a research engineering submission skeleton for General Intuition's "Infinite Environment Generation via an Agent Harness" tech challenge.

The project goal is to turn a natural language command into a structured 2D grid-world task, validate that the task is solvable, run an agent through it, verify success programmatically, and save replay/action traces for review.

This repository is intentionally a clean scaffold. It defines the architecture, file layout, interfaces, examples, and test boundaries before implementing the full generation and agent logic.

## Quickstart

```bash
cd envforge-2d
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py --help
pytest
```

## Placeholder CLI

The current CLI is a placeholder that shows the intended command surface:

```bash
python main.py "make a maze with a key, locked door, and goal"
python main.py "create a lava cave where the agent must avoid hazards" --seed 42
python main.py --example examples/key_door.json
```

Future versions will run the full pipeline:

1. Parse text into a structured `EnvironmentSpec`.
2. Generate a seed-based 2D grid-world.
3. Validate solvability.
4. Run an agent policy.
5. Verify objective completion.
6. Save replay and action traces under `runs/`.

## Project Intent

EnvForge-2D is designed to be easy for reviewers to understand quickly:

- Small Python modules with one clear responsibility each.
- Typed schemas for environment specs, grids, objectives, actions, and traces.
- Deterministic seeds for repeatable procedural variation.
- Programmatic objectives instead of visual-only success checks.
- Replay artifacts suitable for debugging and evaluation.

## Current Status

This scaffold does not implement full generation, validation, planning, or rendering logic yet. It avoids external LLM API dependencies and does not include 3D, Unity, or game-engine integration.

