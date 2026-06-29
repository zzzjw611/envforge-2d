# EnvForge-2D: Text-to-Playable Agent Environment Harness

EnvForge-2D converts natural-language task commands into playable 2D grid-world environments, validates solvability with a BFS planner, runs an agent plan, and verifies success through programmatic code-level objectives.

EnvForge-2D is a compact research engineering submission for General Intuition's "Infinite Environment Generation via an Agent Harness" challenge. It is not just a map generator: it is a small symbolic environment factory for agent evaluation, action-trace export, seed-based variation, and inspectable success labels.

## Why This Maps To The General Intuition Challenge

The challenge asks for systems that can generate environments useful for agent learning and evaluation. EnvForge-2D demonstrates that loop in a deliberately small 2D setting:

- A natural-language command becomes a structured `EnvironmentSpec`.
- The spec becomes a deterministic, seed-varied playable grid-world.
- A validator rejects unsolvable worlds instead of blindly accepting generated maps.
- A BFS planner solves over full engine state, including inventory, doors, objects, and dead/alive state.
- Programmatic objectives provide success labels that can act as reward signals.
- CLI runs can export replay/action traces and JSONL dataset-style records.
- Batch seed evaluation shows procedural variation, success rate, plan length, interactions, hazards, and difficulty metrics.

This is a local, inspectable harness for environment generation and agent evaluation. It is not a production training system, a learned simulator, or a 3D vision-based policy stack.

## Quickstart

```bash
cd envforge-2d
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -q
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

Fresh-clone notes:

- No external API key is required.
- Pygame is optional and is not installed by `requirements.txt`.
- `--no-render` is the reliable reviewer path and does not import or require Pygame.
- `--render` attempts a Pygame window only if Pygame is installed.

## Core Demo Commands

Dungeon key-door-lava:

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

Warehouse pickup:

```bash
python main.py "Create a warehouse where the agent must pick up a can from a table and bring it to the exit." --seed 7 --no-render
```

Compositional warehouse pickup with lava hazards:

```bash
python main.py "Create a warehouse with lava where the agent must pick up a can from a table and bring it to the exit." --seed 8 --no-render
```

Maze navigation:

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render
```

Each command prints a summary with parsed task metadata, objective type, required objects, seed, validation result, plan length, plan actions, and an ASCII map.

Shortened example:

```text
EnvForge-2D run summary
Original command: Create a dungeon with a key, locked door, lava, and an exit.
Parsed task: dungeon_key_door
Theme: dungeon
Objective type: key_door_exit
Required objects: start, exit, key, locked_door, lava
Seed used: 42
Attempts: 1
Validation result: valid
Plan length: 15

Summary JSON:
{
  "valid": true,
  "success": true,
  "plan_length": 15,
  "plan_actions": ["right", "pickup", "...", "unlock", "...", "right"]
}

ASCII map:
############
#........###
#A.K......D#
#......#~..#
#.......~..#
#......~...#
##.....~..E#
############
```

## Batch Seed Evaluation

Run one command across multiple seeds:

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42
```

The batch evaluator parses the command once, generates and validates one world per seed, and prints a compact table with:

- valid / success labels
- plan length
- pickup/unlock interaction count
- hazard count
- difficulty score
- regeneration attempts
- failure reason, if any
- success rate and average plan length/difficulty

Example shape:

```text
Seed   Valid   Success   Plan Length   Interactions  Hazards   Difficulty  Attempts   Failure Reason
1      yes     yes       12            2             4         0.344       1          -
42     yes     yes       15            2             4         0.355       1          -

Success rate: 6/6
Average plan length: 12.83
Average difficulty: 0.347
```

## Replay Export

Single-run replay export writes a JSON artifact with the generated world, ASCII map, objective, action sequence, per-step state trace, inventory, dead flag, final success label, plan length, failure reason, and metrics.

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render --save-replay --replay-path runs/latest.json
```

Replay files are useful for inspecting why a plan succeeded and for later conversion into small action-labeled rollout datasets.

## JSONL Export

Batch seed evaluation can also export one dataset-style JSON object per seed:

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42 --save-jsonl runs/dungeon_batch.jsonl
```

Each JSONL record includes:

- `original_command`
- `seed`
- `theme`
- `task_type`
- `objective_type`
- `valid`
- `success`
- `plan_length`
- `attempts`
- `failure_reason`
- `plan_actions`
- `world_size`
- `ascii_map`
- `metrics`

`runs/*.jsonl` is ignored by git so reviewers can generate local batch artifacts freely.

## Difficulty Metrics

`harness/metrics.py` computes deterministic environment/task signals:

- grid width and height
- wall, empty, lava/hazard, locked-door, and open-door counts
- object count and required object count
- interaction count from plan actions such as `pickup` and `unlock`
- plan length and normalized plan length
- difficulty score

The difficulty score is simple and capped between `0` and `1`. It increases with plan length, hazards, locked doors, pickup/unlock interactions, and wall density. It is an inspectable heuristic for comparing generated tasks, not a learned reward model.

## Supported Tasks

Supported objective types:

- `reach_exit`
- `collect_key_then_exit`
- `key_door_exit`
- `pickup_can_then_exit`
- `avoid_hazard_and_exit`

Supported task families:

- maze navigation
- dungeon key-door-lava
- warehouse pickup
- warehouse pickup with lava hazards
- cave lava avoidance

Programmatic objectives are the success/reward signal. Dead states never count as success. For example, `key_door_exit` requires key collection, door unlock, and reaching the exit; `pickup_can_then_exit` requires can pickup and exit arrival.

The validator also demonstrates failure detection. `examples/unsolvable_blocked_exit.json` is a deliberately blocked world used by tests to show that invalid or unsolvable scenes are rejected.

## Architecture Diagram

```text
Natural language command
-> Rule-based parser
-> EnvironmentSpec
-> Procedural generator
-> Generated 2D GridWorld
-> Solvability validator
-> BFS agent planner over full engine state
-> Grid engine execution
-> Programmatic objective checker
-> CLI summary / replay JSON / batch JSONL / optional renderer
```

Key modules:

- `harness/parser.py`: deterministic local parser from text commands to `EnvironmentSpec`.
- `harness/generator.py`: seeded procedural generator for compact 2D grid-worlds.
- `harness/validator.py`: solvability validator that calls the BFS planner and can regenerate worlds until solvable.
- `harness/agent.py`: BFS planner over position, inventory, door state, object positions, and dead/alive state.
- `harness/engine.py`: deterministic transition system for movement, pickup, unlock, lava, and wait actions.
- `harness/objectives.py`: programmatic success/failure checks.
- `harness/metrics.py`: deterministic layout and task difficulty metrics.
- `harness/replay.py`: replay/action trace JSON export.
- `harness/renderer.py`: optional Pygame renderer; not required for core functionality.
- `scripts/eval_seeds.py`: batch seed evaluation and JSONL export.

## Project Structure

```text
envforge-2d/
  README.md
  PROJECT_SPEC.md
  main.py
  requirements.txt
  harness/
    __init__.py
    parser.py
    schemas.py
    generator.py
    validator.py
    agent.py
    engine.py
    objectives.py
    metrics.py
    renderer.py
    replay.py
    utils.py
  scripts/
    eval_seeds.py
  examples/
    maze.json
    key_door.json
    lava_cave.json
    warehouse_pickup.json
    unsolvable_blocked_exit.json
  runs/
    .gitkeep
  tests/
    test_parser.py
    test_generator.py
    test_validator.py
    test_validator_failure_demo.py
    test_agent.py
    test_engine.py
    test_objectives.py
    test_metrics.py
    test_renderer.py
    test_replay.py
    test_cli.py
    test_eval_seeds.py
```

## Tests

Run:

```bash
pytest -q
```

Current verified status:

```text
92 passed
```

The tests cover parser inference, deterministic generation, engine transitions, objective success/failure, BFS planning, solvability validation and failure rejection, replay export, difficulty metrics, CLI behavior, renderer safety, and batch JSONL export.

## Limitations

- 2D symbolic grid-world only.
- Deterministic rule-based parser, not full natural-language grounding.
- BFS symbolic planner, not learned policy control.
- No vision-based perception.
- Procedural layouts are intentionally simple and reviewer-readable.
- Difficulty score is a transparent heuristic, not a calibrated benchmark.
- Optional renderer is demo-only and Pygame is not required.
- This is a compact harness for demonstrating the environment-generation loop, not a production RL training system.

## Future Work

- Richer task DSL and compositional constraints.
- Optional LLM parser mode with deterministic fallback.
- More object interactions and multi-step tool use.
- Larger JSONL replay dataset export.
- Curriculum generation across seeds, objectives, and difficulty bands.
- Hooks for reward-model or preference-data construction.
- 3D transfer path from validated 2D symbolic tasks.

## What To Run First

For the fastest review, run:

```bash
pytest -q
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
python main.py "Create a warehouse with lava where the agent must pick up a can from a table and bring it to the exit." --seed 8 --no-render
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42
```

Then generate replay and JSONL artifacts:

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render --save-replay --replay-path runs/latest.json
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42 --save-jsonl runs/dungeon_batch.jsonl
```
