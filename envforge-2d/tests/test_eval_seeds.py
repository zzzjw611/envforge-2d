import json
import subprocess
import sys


def test_eval_seeds_prints_batch_table():
    result = subprocess.run(
        [
            sys.executable,
            "scripts/eval_seeds.py",
            "Create a dungeon with a key, locked door, lava, and an exit.",
            "--seeds",
            "1",
            "2",
            "42",
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "Batch seed evaluation" in result.stdout
    assert "Command: Create a dungeon with a key, locked door, lava, and an exit." in result.stdout
    assert "Seed" in result.stdout
    assert "Valid" in result.stdout
    assert "Success" in result.stdout
    assert "Plan Length" in result.stdout
    assert "Interactions" in result.stdout
    assert "Hazards" in result.stdout
    assert "Difficulty" in result.stdout
    assert "Attempts" in result.stdout
    assert "Failure Reason" in result.stdout
    assert "1" in result.stdout
    assert "2" in result.stdout
    assert "42" in result.stdout
    assert "Success rate:" in result.stdout
    assert "Average plan length:" in result.stdout
    assert "Average difficulty:" in result.stdout


def test_eval_seeds_can_save_jsonl(tmp_path):
    output_path = tmp_path / "batch.jsonl"

    result = subprocess.run(
        [
            sys.executable,
            "scripts/eval_seeds.py",
            "Create a dungeon with a key, locked door, lava, and an exit.",
            "--seeds",
            "1",
            "2",
            "--save-jsonl",
            str(output_path),
        ],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert f"JSONL saved: {output_path} (2 records)" in result.stdout

    records = [
        json.loads(line)
        for line in output_path.read_text(encoding="utf-8").splitlines()
    ]

    assert len(records) == 2
    assert [record["seed"] for record in records] == [1, 2]
    assert all(record["original_command"].startswith("Create a dungeon") for record in records)
    assert all(record["objective_type"] == "key_door_exit" for record in records)
    assert all(record["valid"] is True for record in records)
    assert all(record["success"] is True for record in records)
    assert all(record["plan_length"] > 0 for record in records)
    assert all(record["attempts"] >= 1 for record in records)
    assert all(record["failure_reason"] is None for record in records)
    assert all(record["plan_actions"] for record in records)
    assert all(record["world_size"] == [12, 8] for record in records)
    assert all("ASCII map" not in record for record in records)
    assert all(record["ascii_map"] for record in records)
    assert all("metrics" in record for record in records)
