# EnvForge-2D: Text-to-Playable Agent Environment Harness

EnvForge-2D converts natural-language task commands into playable 2D grid-world environments, validates solvability, runs a BFS agent planner, and verifies success through programmatic objectives.

This is a compact research engineering harness for General Intuition's "Infinite Environment Generation via an Agent Harness" tech challenge. It is not a production training system; it is a working local demonstration of the core loop:

```text
text command -> EnvironmentSpec -> generated playable world -> solvability validation
-> agent planning -> programmatic success verification -> action trace output
```

## Why This Maps To The Challenge

EnvForge-2D is not just a map generator. It is a small environment factory for agent evaluation:

- Commands become code-defined task specs.
- Specs become deterministic, seed-varied grid-worlds.
- Worlds are checked for solvability before being accepted.
- Success is verified by programmatic objectives, not visual inspection.
- The CLI emits action traces that can be treated as small labeled rollouts.

This mirrors the challenge motivation around post-training environments, code-level objectives, verifiable reward signals, and repeatable environment generation.

## What This Is And Is Not

This project is a compact symbolic harness for reviewing the environment-generation loop. It is not a learned simulator, a production RL training stack, or a full natural-language grounding system. The parser is deterministic and rule-based by design, so the core demo can run locally without an API key.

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
- `--render` will attempt a Pygame window only if Pygame is installed.

Current test status:

```text
91 passed
```

## Demo Commands

Dungeon key-door-lava:

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

Warehouse pickup:

```bash
python main.py "Create a warehouse where the agent must pick up a can from a table and bring it to the exit." --seed 7 --no-render
```

Maze navigation:

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --print-map --no-render
```

Cave lava avoidance:

```bash
python main.py "Create a cave where the agent must avoid lava hazards and reach the exit." --seed 11 --no-render
```

## Batch Seed Evaluation

To demonstrate seed-based procedural variation, run one command across multiple seeds:

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42
```

The script parses the command once, generates and validates a world for each seed, and prints a compact table with validity, success, plan length, interaction count, hazard count, difficulty score, regeneration attempts, success rate, average successful plan length, and average difficulty. This is a lightweight way to inspect whether procedural variation still produces solvable agent tasks.

To export one labeled record per seed as JSONL:

```bash
python scripts/eval_seeds.py "Create a dungeon with a key, locked door, lava, and an exit." --seeds 1 2 3 4 5 42 --save-jsonl runs/dungeon_batch.jsonl
```

Each JSONL record includes the command, seed, parsed task metadata, success labels, plan actions, ASCII map, world size, and metrics when available.

## Difficulty Metrics

`harness/metrics.py` computes deterministic task signals for generated worlds, including layout counts, required object count, interaction count, normalized plan length, and a simple difficulty score. The score is capped between `0` and `1` and increases with plan length, hazards, locked doors, required interactions, and wall density. It is meant as an inspectable heuristic for comparing generated environments, not as a learned reward model.

## Example Output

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
  "objective_type": "key_door_exit",
  "seed_used": 42,
  "valid": true,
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

## Architecture

```text
Natural language command
-> Rule-based parser
-> EnvironmentSpec
-> Procedural generator
-> Solvability validator
-> BFS agent planner
-> Grid engine execution
-> Programmatic objective checker
-> Summary / replay trace / optional renderer
```

## Key Components

- `harness/parser.py`: deterministic rule-based parser from text commands to `EnvironmentSpec`.
- `harness/generator.py`: seeded procedural generator for compact 2D grid-worlds.
- `harness/validator.py`: solvability validator that calls the BFS planner and can regenerate worlds until solvable.
- `harness/agent.py`: BFS planner over full engine state, including position, inventory, doors, objects, and dead/alive state.
- `harness/engine.py`: deterministic grid-world transition system for movement, pickup, unlock, lava, and wait actions.
- `harness/objectives.py`: programmatic objective checks for task success and failure.
- `harness/metrics.py`: deterministic layout and task difficulty metrics used by replay export and batch seed evaluation.
- `harness/renderer.py`: optional Pygame renderer plus ASCII rendering.
- `harness/replay.py`: JSON replay/action trace exporter for generated worlds and executed plans.

## Programmatic Objectives

Supported objective types:

- `reach_exit`
- `collect_key_then_exit`
- `key_door_exit`
- `pickup_can_then_exit`
- `avoid_hazard_and_exit`

Each objective is evaluated against engine state. Dead states do not count as success.

In this harness, the objective result is the reward/success signal:

- `reach_exit`: success when the agent reaches an exit tile.
- `collect_key_then_exit`: success only after the key is in inventory and the agent reaches exit.
- `key_door_exit`: success only after key collection, door unlock, and exit arrival.
- `pickup_can_then_exit`: success only after can pickup and exit arrival.
- `avoid_hazard_and_exit`: success only if the agent reaches exit without entering lava/dead state.

This keeps labels programmatic and inspectable instead of relying on screenshots or human judgment.

## Solvability Validation

Generated worlds are checked by the BFS planner before being accepted. The validator returns a structured `ValidationResult` with:

- `valid`
- `success`
- `plan_length`
- `failure_reason`
- `seed_used`
- `attempts`

`generate_valid_world(...)` retries deterministic seed increments up to `--max-regens` and returns the first solvable world.

### Failure Detection

The validator also rejects unsolvable scenes instead of accepting every generated map. See `examples/unsolvable_blocked_exit.json` for a minimal blocked-exit case used by the tests. This matters because reliable environment generation requires rejecting invalid generated scenes before they become agent tasks or replay traces.

## Action Traces

The CLI prints `plan_actions` in the summary JSON. These are the BFS planner's accepted action sequence replayed through the same grid engine used by validation. A trace looks like:

```json
["right", "pickup", "right", "unlock", "right"]
```

For this submission, these are compact action-labeled traces rather than a large dataset. They are useful for debugging, reviewer inspection, and future replay dataset export.

To save a replay artifact:

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render --save-replay --replay-path runs/maze_summary.json
```

## Rendering

Terminal mode is the reliable default path:

```bash
python main.py "Create a maze where the agent must reach the exit." --seed 3 --no-render
```

Optional rendering:

```bash
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --render
```

Rendering uses Pygame only if installed. Pygame is not required for parsing, generation, validation, planning, CLI summaries, tests, or `--no-render`.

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
    test_agent.py
    test_engine.py
    test_objectives.py
    test_metrics.py
    test_renderer.py
    test_cli.py
    test_eval_seeds.py
    test_validator_failure_demo.py
```

## Limitations

- 2D grid-world only.
- Deterministic rule-based parser, not full natural language grounding.
- Symbolic BFS planner, not learned or vision-based control.
- Procedural layouts are intentionally simple and reviewer-readable.
- Renderer is demo-only and not required for core functionality.

## Future Work

- Richer task DSL.
- Optional LLM parser mode while keeping local deterministic fallback.
- More object interactions and multi-step tool use.
- JSONL replay dataset export.
- Curriculum generation across seeds and task families.
- 3D transfer path from validated 2D tasks.
- Reward model dataset hooks.

## Reviewer Note

Start here:

```bash
pytest -q
python main.py "Create a dungeon with a key, locked door, lava, and an exit." --seed 42 --no-render
```

That exercises the intended loop: parse, generate, validate, plan, verify, and print an action trace. Then run the warehouse command to confirm object pickup behavior:

```bash
python main.py "Create a warehouse where the agent must pick up a can from a table and bring it to the exit." --seed 7 --no-render
```
