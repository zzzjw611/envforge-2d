"""Evaluate one EnvForge-2D command across multiple procedural seeds."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from harness.parser import parse_command  # noqa: E402
from harness.validator import generate_valid_world  # noqa: E402


@dataclass(frozen=True)
class SeedEvaluation:
    """Compact result row for one seed."""

    seed: int
    valid: bool
    success: bool
    plan_length: int | None
    attempts: int | None
    failure_reason: str | None


def evaluate_seeds(
    command: str,
    seeds: list[int],
    max_regens: int = 20,
) -> list[SeedEvaluation]:
    """Generate and validate one environment per seed."""

    spec = parse_command(command)
    rows: list[SeedEvaluation] = []

    for seed in seeds:
        _, result = generate_valid_world(spec, seed=seed, max_attempts=max_regens)
        rows.append(
            SeedEvaluation(
                seed=seed,
                valid=result.valid,
                success=result.success,
                plan_length=result.plan_length,
                attempts=result.attempts,
                failure_reason=result.failure_reason,
            )
        )

    return rows


def format_evaluation(command: str, rows: list[SeedEvaluation]) -> str:
    """Return a reviewer-friendly fixed-width evaluation table."""

    lines = [
        "Batch seed evaluation",
        f"Command: {command}",
        "",
        f"{'Seed':<6} {'Valid':<7} {'Success':<9} {'Plan Length':<13} {'Attempts':<10} Failure Reason",
    ]

    successful_lengths: list[int] = []
    for row in rows:
        if row.success and row.plan_length is not None:
            successful_lengths.append(row.plan_length)

        lines.append(
            f"{row.seed:<6} "
            f"{_yes_no(row.valid):<7} "
            f"{_yes_no(row.success):<9} "
            f"{_display_value(row.plan_length):<13} "
            f"{_display_value(row.attempts):<10} "
            f"{row.failure_reason or '-'}"
        )

    lines.extend(
        [
            "",
            f"Success rate: {len(successful_lengths)}/{len(rows)}",
            f"Average plan length: {_average_plan_length(successful_lengths)}",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Build the batch seed evaluation CLI parser."""

    parser = argparse.ArgumentParser(
        description="Evaluate one EnvForge-2D command across multiple seeds.",
    )
    parser.add_argument("command", help="Natural-language environment command.")
    parser.add_argument(
        "--seeds",
        nargs="+",
        type=int,
        required=True,
        help="One or more integer seeds to evaluate.",
    )
    parser.add_argument(
        "--max-regens",
        type=int,
        default=20,
        help="Maximum deterministic regeneration attempts per seed.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run batch seed evaluation from the command line."""

    parser = build_parser()
    args = parser.parse_args(argv)

    rows = evaluate_seeds(
        command=args.command,
        seeds=args.seeds,
        max_regens=args.max_regens,
    )
    print(format_evaluation(args.command, rows))
    return 0


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _display_value(value: int | None) -> str:
    return str(value) if value is not None else "-"


def _average_plan_length(lengths: list[int]) -> str:
    if not lengths:
        return "-"
    return f"{mean(lengths):.2f}"


if __name__ == "__main__":
    raise SystemExit(main())
