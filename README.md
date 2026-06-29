# EnvForge-2D: Text-to-Playable Agent Environment Harness

EnvForge-2D is a compact 2D agent harness that converts natural-language task commands into playable grid-world environments, validates solvability, runs an agent planner, verifies success with programmatic objectives, and exports action traces.

This project was built for General Intuition’s **Infinite Environment Generation via an Agent Harness** research tech challenge.

---

## What this is

EnvForge-2D is not just a map generator.

It implements the full loop:

```text
Text command
  -> EnvironmentSpec
  -> Procedural 2D world generation
  -> Solvability validation
  -> BFS agent planning
  -> Grid-world engine execution
  -> Programmatic objective verification
  -> Replay / action trace export
  -> Batch seed evaluation
```

The goal is to demonstrate a small but runnable version of an environment-generation pipeline for agent training and evaluation.

---

## Why this maps to the challenge

The challenge asks for an agent harness that can construct environments from text commands and allow an agent to maneuver through those environments.

EnvForge-2D demonstrates this in a tractable 2D setting:

* **Text-based commands** are parsed into structured environment specs.
* **Playable environments** are generated in a custom 2D grid-world engine.
* **Agents maneuver through environments** using a BFS state-space planner.
* **Code-level objectives** verify success without relying on visual judgment.
* **Replay traces** capture state/action/success signals.
* **Batch seed evaluation** shows that the same task can generate many environment variants.
* **Difficulty metrics and JSONL export** provide hooks for dataset-style evaluation.

This is intentionally a 2D symbolic/grid-world harness, not a 3D vision-based controller.

---

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
pytest -q
```

Expected test result:

```text
92 passed
```

Run a basic demo:

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

---

## Core demo commands

### 1. Dungeon: key + locked door + lava + exit

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

Expected behavior:

* Generates a dungeon-style grid.
* Places agent, key, locked door, lava, and exit.
* Agent collects the key, unlocks the door, avoids lava, and reaches the exit.
* Programmatic success is verified.

Example output includes:

```text
Parsed task: dungeon_key_door
Objective type: key_door_exit
Validation result: valid
Plan length: 15
success: true
```

---

### 2. Warehouse: pick up can and bring it to exit

```bash
python main.py "Create a warehouse where the agent must pick up a can from a table and bring it to the exit." --seed 7 --no-render
```

Expected behavior:

* Generates a warehouse environment.
* Places table, can, agent, and exit.
* Agent picks up the can and reaches the exit.
* Success is checked through code-level state.

---

### 3. Compositional task: warehouse pickup with lava hazards

```bash
python main.py "Create a warehouse with lava where the agent must pick up a can from a table and bring it to the exit." --seed 8 --no-render
```

Expected behavior:

* Combines warehouse pickup with hazard avoidance.
* Places table, can, exit, agent, and lava.
* Agent must pick up the can and reach the exit without dying.

Example output includes:

```text
Parsed task: warehouse_pickup_hazard
Objective type: pickup_can_then_exit
Required objects: start, exit, can, lava, table
Validation result: valid
success: true
```

---

### 4. Maze navigation

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render
```

Expected behavior:

* Generates a maze-like environment.
* Agent plans a path to the exit.
* Success is verified by checking final agent position.

---

## Batch seed evaluation

To demonstrate seed-based procedural variation:

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42
```

Example output:

```text
Batch seed evaluation
Command: Create a dungeon with a key, locked door, lava, and an exit.

Seed   Valid   Success   Plan Length   Interactions  Hazards   Difficulty  Attempts   Failure Reason
1      yes     yes       12            2             4         0.344       1          -
2      yes     yes       12            2             4         0.344       1          -
3      yes     yes       15            2             4         0.355       1          -
4      yes     yes       12            2             4         0.344       1          -
5      yes     yes       11            2             4         0.340       1          -
42     yes     yes       15            2             4         0.355       1          -

Success rate: 6/6
Average plan length: 12.83
Average difficulty: 0.347
```

This shows that one text command can produce multiple validated environment instances.

---

## Replay export

A single run can export a replay JSON with the generated world, action plan, per-step state, and final success label.

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render --save-replay --replay-path runs/latest.json
```

Replay output includes:

* original command
* seed
* task type
* objective type
* ASCII map
* world grid
* plan actions
* per-step agent position
* inventory state
* door state
* dead flag
* final success label
* plan length
* difficulty metrics

Generated replay files under `runs/` are ignored by git.

---

## JSONL batch export

Batch evaluation can also export dataset-style JSONL records.

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42 --save-jsonl runs/dungeon_batch.jsonl
```

Each JSONL line contains one environment run:

* command
* seed
* task type
* objective type
* valid / success labels
* plan length
* plan actions
* ASCII map
* world size
* difficulty metrics

This is a small prototype of programmatically labeled environment data.

---

## Supported objectives

EnvForge-2D currently supports:

| Objective               | Description                                                  |
| ----------------------- | ------------------------------------------------------------ |
| `reach_exit`            | Agent must reach the exit.                                   |
| `collect_key_then_exit` | Agent must collect a key before reaching the exit.           |
| `key_door_exit`         | Agent must collect a key, unlock a door, and reach the exit. |
| `pickup_can_then_exit`  | Agent must pick up a can and bring it to the exit.           |
| `avoid_hazard_and_exit` | Agent must avoid hazards and reach the exit.                 |

---

## Architecture

```text
Natural language command
  |
  v
Rule-based parser
  |
  v
EnvironmentSpec
  |
  v
Procedural generator
  |
  v
2D grid-world engine
  |
  v
Solvability validator
  |
  v
BFS agent planner
  |
  v
Programmatic objective checker
  |
  v
Summary output / replay JSON / batch JSONL
```

---

## Key modules

| File                    | Role                                                                               |
| ----------------------- | ---------------------------------------------------------------------------------- |
| `harness/parser.py`     | Converts natural-language commands into structured specs.                          |
| `harness/generator.py`  | Generates deterministic 2D grid-world environments from specs and seeds.           |
| `harness/engine.py`     | Implements movement, collision, pickup, unlock, lava death, and state transitions. |
| `harness/agent.py`      | Runs BFS over engine states to find valid action plans.                            |
| `harness/objectives.py` | Defines programmatic success/failure conditions.                                   |
| `harness/validator.py`  | Validates whether generated worlds are solvable.                                   |
| `harness/replay.py`     | Exports replay/action traces.                                                      |
| `harness/metrics.py`    | Computes environment difficulty metrics.                                           |
| `scripts/eval_seeds.py` | Runs batch seed evaluation and optional JSONL export.                              |

---

## Project structure

```text
envforge-2d/
  main.py
  requirements.txt
  README.md
  PROJECT_SPEC.md

  harness/
    parser.py
    generator.py
    engine.py
    agent.py
    objectives.py
    validator.py
    replay.py
    metrics.py
    renderer.py
    schemas.py

  scripts/
    eval_seeds.py

  examples/
    maze.json
    key_door.json
    lava_cave.json
    warehouse_pickup.json
    unsolvable_blocked_exit.json

  tests/
    test_agent.py
    test_cli.py
    test_engine.py
    test_eval_seeds.py
    test_generator.py
    test_metrics.py
    test_objectives.py
    test_parser.py
    test_replay.py
    test_validator.py
```

---

## Rendering

The core system runs in terminal mode with `--no-render`.

An optional Pygame renderer is included for visual playback, but Pygame is not required for the main demos or tests.

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --render
```

---

## Failure detection

The validator can reject unsolvable environments. For example, a blocked exit or unreachable objective is marked invalid instead of being accepted blindly.

This matters because reliable environment generation requires both:

1. generating scenes, and
2. rejecting scenes that do not support the intended objective.

---

## Limitations

* This is a 2D symbolic/grid-world harness, not a 3D simulator.
* The parser is deterministic and rule-based, not a full natural-language grounding model.
* The agent is a symbolic BFS planner, not a vision-based policy.
* The physics are intentionally simple: movement, walls, lava, pickup, unlock, and exit.
* Generated environments are small and designed for clarity over visual richness.
* JSONL export is a lightweight dataset artifact, not a full training pipeline.

---

## Future work

Possible extensions:

* richer environment DSL
* optional LLM-based parser
* more compositional object interactions
* curriculum generation based on difficulty metrics
* larger world generation
* partial observability
* moving hazards
* multi-room layouts
* richer replay dataset export
* 3D transfer path
* reward model training hooks

---

## What to run first

```bash
pytest -q
```

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42
```

These commands show the core loop: text command, generated environment, agent plan, programmatic success, and batch seed evaluation.
