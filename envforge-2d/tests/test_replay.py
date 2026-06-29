import json

from harness.generator import generate_world
from harness.parser import parse_command
from harness.replay import build_replay_payload, save_replay
from harness.validator import validate_world


def test_save_replay_writes_full_action_trace_json(tmp_path):
    command = "Create a dungeon with a key, locked door, lava, and an exit."
    spec = parse_command(command)
    world = generate_world(spec, seed=42)
    result = validate_world(world)
    replay_path = tmp_path / "replay.json"

    saved_path = save_replay(
        replay_path,
        command=command,
        spec=spec,
        world=world,
        validation_result=result,
        actions=result.metadata["plan_actions"],
    )
    payload = json.loads(saved_path.read_text(encoding="utf-8"))

    assert saved_path == replay_path
    assert payload["original_command"] == command
    assert payload["seed_used"] == 42
    assert payload["theme"] == "dungeon"
    assert payload["task_type"] == "dungeon_key_door"
    assert payload["objective_type"] == "key_door_exit"
    assert payload["required_objects"] == ["start", "exit", "key", "locked_door", "lava"]
    assert payload["ascii_map"]
    assert payload["world_size"] == [12, 8]
    assert payload["plan_actions"] == result.metadata["plan_actions"]
    assert payload["plan_length"] == result.plan_length
    assert payload["success"] is True
    assert payload["success"] == payload["final_success"]
    assert payload["final_success"] is True
    assert payload["failure_reason"] is None
    assert payload["metrics"]["plan_length"] == result.plan_length
    assert payload["metrics"]["difficulty_score"] >= 0
    assert payload["metrics"]["interaction_count"] >= 1
    assert len(payload["trace"]) == result.plan_length + 1
    assert payload["trace"][0]["agent_position"] == list(world.start)
    assert {"step_index", "action", "agent_position", "inventory", "dead"} <= set(payload["trace"][0])


def test_build_replay_payload_tracks_inventory_and_dead_flag():
    command = "Create a warehouse where the agent must pick up a can from a table and bring it to the exit."
    spec = parse_command(command)
    world = generate_world(spec, seed=7)
    result = validate_world(world)

    payload = build_replay_payload(
        command=command,
        spec=spec,
        world=world,
        validation_result=result,
        actions=result.metadata["plan_actions"],
    )

    inventories = [step["inventory"] for step in payload["trace"]]

    assert any("can" in inventory for inventory in inventories)
    assert all(step["dead"] is False for step in payload["trace"])
    assert payload["trace"][-1]["step_count"] == payload["plan_length"]
