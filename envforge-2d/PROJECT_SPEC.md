# PROJECT_SPEC: EnvForge-2D

## Overview

EnvForge-2D is a modular Python harness for generating and evaluating playable 2D grid-world environments from natural language commands.

The intended end-to-end flow is:

```text
Natural language command
  -> parser
  -> structured environment spec
  -> procedural generator
  -> grid-world environment
  -> solvability validator
  -> agent rollout
  -> objective verification
  -> replay/action trace artifacts
```

The initial implementation is a project skeleton. It establishes interfaces, responsibilities, example specs, and test boundaries before adding full algorithms.

## Goals

- Accept a user command such as "make a maze with a locked door and key."
- Convert that command into a structured environment specification.
- Generate a playable 2D grid-world from the specification and seed.
- Validate that the generated task is solvable.
- Run an agent through the environment.
- Verify success using programmatic objectives.
- Save replay and action traces for later inspection.
- Keep the implementation local, deterministic, and easy to run.

## Non-Goals

- No external LLM API dependency in the core project.
- No 3D engine, Unity, Unreal, or browser game runtime.
- No photorealistic rendering.
- No large training loop or learned policy requirement.
- No cloud service requirement.
- No hidden evaluator-specific assumptions.

## Architecture

### `main.py`

Owns the command-line interface. The current version is a placeholder that accepts a natural language command, optional example file, seed, and output directory. Future versions will call the full harness pipeline.

### `harness/parser.py`

Converts natural language commands or JSON examples into an `EnvironmentSpec`. The first full implementation can use deterministic heuristics and local rules. External LLM calls are intentionally out of scope.

### `harness/schemas.py`

Defines shared dataclasses and type aliases for specs, generated environments, objects, objectives, agent actions, validation results, and replay traces.

### `harness/generator.py`

Turns an `EnvironmentSpec` and seed into a concrete grid-world layout. Future generation should support procedural variation while preserving required objects and objectives.

### `harness/validator.py`

Checks whether a generated environment is playable and solvable. Future logic should include reachability checks, objective feasibility, and basic layout sanity checks.

### `harness/agent.py`

Defines the agent interface and future baseline policies. The first complete version should include a deterministic shortest-path or breadth-first-search baseline for grid tasks.

### `harness/engine.py`

Applies actions to environment state. It owns movement rules, collision checks, item pickup, door unlocking, hazard interactions, terminal states, and step limits.

### `harness/objectives.py`

Evaluates whether programmatic objectives have been satisfied. Examples include reaching a goal tile, collecting an item, unlocking a door, avoiding hazards, or completing a pickup/dropoff task.

### `harness/renderer.py`

Converts grid-world state or replay frames into human-readable output. The first implementation can be ASCII rendering; image rendering is optional future work.

### `harness/replay.py`

Serializes rollout data, actions, states, seeds, specs, validation results, and objective outcomes to `runs/`.

### `harness/utils.py`

Shared helpers for seeds, IDs, filesystem paths, and small validation utilities.

## Data Model

Core schema concepts:

- `EnvironmentSpec`: declarative task request derived from text or JSON.
- `GridWorld`: generated grid, dimensions, entities, start state, and metadata.
- `Objective`: programmatic success condition.
- `Action`: discrete agent command such as up, down, left, right, wait, pickup, use, or drop.
- `ValidationResult`: solvability and issue report.
- `ReplayTrace`: serialized rollout with actions, states, rewards, and outcome.

## Example Environments

The `examples/` directory contains small JSON specs that communicate expected scope:

- `maze.json`: navigation through walls to a goal.
- `key_door.json`: collect a key, unlock a door, reach a goal.
- `lava_cave.json`: navigate around hazards.
- `warehouse_pickup.json`: pick up and deliver an item.

## Evaluation Alignment

### Creativity

EnvForge-2D is designed around text-to-environment generation, deterministic procedural variation, solvability validation, programmatic success criteria, and replay/action trace logging.

### Clarity

The project is split into narrow modules with docstrings, typed interfaces, example specs, and tests for each major responsibility. Reviewers should be able to understand the intended system quickly.

### Working Output

The scaffold includes a runnable CLI placeholder and pytest suite. Future milestones should make these commands produce generated environments and replay artifacts locally:

```bash
python main.py "generate a lava cave with a key and exit" --seed 7
python main.py --example examples/warehouse_pickup.json --out runs/
pytest
```

## Implementation Milestones

1. Complete deterministic parser rules for common environment motifs.
2. Implement grid generation for the example environment families.
3. Add reachability and objective-aware solvability validation.
4. Implement a baseline search agent.
5. Add engine state transitions and terminal outcome handling.
6. Save replay traces as JSON and render ASCII summaries.
7. Expand tests from interface checks to behavioral coverage.

