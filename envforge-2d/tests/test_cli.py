import subprocess
import sys
import json

import main


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py", *args],
        check=False,
        capture_output=True,
        text=True,
    )


def test_cli_smoke_dungeon_key_door_lava_command():
    result = run_cli(
        "Create a dungeon with a key, locked door, lava, and an exit.",
        "--seed",
        "42",
        "--no-render",
    )

    assert result.returncode == 0
    assert "Theme: dungeon" in result.stdout
    assert "Objective type: key_door_exit" in result.stdout
    assert "Validation result: valid" in result.stdout


def test_cli_smoke_warehouse_pickup_command():
    result = run_cli(
        "Create a warehouse where the agent must pick up a can from a table and bring it to the exit.",
        "--seed",
        "7",
        "--no-render",
    )

    assert result.returncode == 0
    assert "Theme: warehouse" in result.stdout
    assert "Objective type: pickup_can_then_exit" in result.stdout
    assert "Validation result: valid" in result.stdout


def test_cli_supports_seed():
    result = run_cli(
        "Create a maze where the agent must reach the exit.",
        "--seed",
        "3",
        "--print-map",
        "--no-render",
    )

    assert result.returncode == 0
    assert "Seed used: 3" in result.stdout
    assert '"seed_used": 3' in result.stdout


def test_cli_supports_no_render():
    result = run_cli(
        "Create a maze where the agent must reach the exit.",
        "--seed",
        "3",
        "--no-render",
    )

    assert result.returncode == 0
    assert "Renderer output:" not in result.stdout
    assert "Renderer unavailable:" not in result.stdout


def test_cli_output_includes_validation_result_and_plan_length():
    result = run_cli(
        "Create a dungeon with a key, locked door, lava, and an exit.",
        "--seed",
        "42",
        "--no-render",
    )

    assert result.returncode == 0
    assert "Validation result: valid" in result.stdout
    assert "Plan length:" in result.stdout
    assert '"plan_length":' in result.stdout


def test_cli_exits_successfully_for_valid_command():
    result = run_cli(
        "Create a warehouse where the agent must pick up a can from a table and bring it to the exit.",
        "--seed",
        "7",
        "--no-render",
    )

    assert result.returncode == 0
    assert "ASCII map:" in result.stdout


def test_cli_save_replay_writes_summary_json(tmp_path):
    replay_path = tmp_path / "summary.json"

    result = run_cli(
        "Create a maze where the agent must reach the exit.",
        "--seed",
        "3",
        "--no-render",
        "--save-replay",
        "--replay-path",
        str(replay_path),
    )

    assert result.returncode == 0
    assert replay_path.exists()
    payload = json.loads(replay_path.read_text(encoding="utf-8"))
    assert payload["final_success"] is True
    assert payload["plan_actions"]
    assert len(payload["trace"]) == payload["plan_length"] + 1
    assert "Replay saved:" in result.stdout


def test_cli_no_render_does_not_import_renderer(monkeypatch, capsys):
    sys.modules.pop("harness.renderer", None)

    exit_code = main.main([
        "Create a maze where the agent must reach the exit.",
        "--seed",
        "3",
        "--no-render",
    ])

    assert exit_code == 0
    assert "harness.renderer" not in sys.modules
    assert "Validation result: valid" in capsys.readouterr().out
