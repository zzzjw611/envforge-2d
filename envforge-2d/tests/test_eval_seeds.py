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
