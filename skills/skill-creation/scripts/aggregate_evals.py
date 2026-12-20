#!/usr/bin/env python3
"""Aggregate per-eval assertion grading into a benchmark with skill deltas.

Usage:
  python3 scripts/aggregate_evals.py --workspace path/to/workspace [--iteration 1]

Reads the workspace layout the skill-creation procedure produces:

  iteration-N/eval-<name>/{with_skill,without_skill}/grading.json

Writes iteration-N/benchmark.json and prints the pass-rate delta between the
skill run and the baseline. Exit 0 when every grading file parses, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

CONFIGURATIONS = ("with_skill", "without_skill")


def load_grading(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    results = data.get("assertion_results", [])
    passed = sum(1 for r in results if r.get("passed"))
    return {
        "passed": passed,
        "failed": len(results) - passed,
        "total": len(results),
        "pass_rate": (passed / len(results)) if results else 0.0,
        "summary": data.get("summary", {}),
    }


def load_timing(path: Path) -> dict | None:
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "total_tokens": data.get("total_tokens"),
        "duration_ms": data.get("duration_ms"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--workspace", required=True, help="workspace directory holding iteration-N/")
    parser.add_argument("--iteration", type=int, default=1, help="iteration number to aggregate")
    args = parser.parse_args()

    iteration = Path(args.workspace) / f"iteration-{args.iteration}"
    if not iteration.is_dir():
        print(f"error: {iteration} not found", file=sys.stderr)
        return 1

    per_config: dict[str, list[dict]] = {c: [] for c in CONFIGURATIONS}
    problems = []
    for eval_dir in sorted(p for p in iteration.iterdir() if p.is_dir()):
        for config in CONFIGURATIONS:
            grading = eval_dir / config / "grading.json"
            if not grading.is_file():
                problems.append(f"missing {grading}")
                continue
            try:
                stats = load_grading(grading)
            except (json.JSONDecodeError, OSError) as exc:
                problems.append(f"unreadable {grading}: {exc}")
                continue
            timing = load_timing(eval_dir / config / "timing.json")
            per_config[config].append({"eval": eval_dir.name, **stats, "timing": timing})

    summary = {"run_summary": {}, "evals": {}}
    for config, rows in per_config.items():
        rates = [r["pass_rate"] for r in rows]
        tokens = [r["timing"]["total_tokens"] for r in rows if r["timing"] and r["timing"]["total_tokens"]]
        seconds = [
            r["timing"]["duration_ms"] / 1000 for r in rows if r["timing"] and r["timing"]["duration_ms"]
        ]
        summary["run_summary"][config] = {
            "evals": len(rows),
            "pass_rate": {
                "mean": round(statistics.mean(rates), 4) if rates else None,
                "stddev": round(statistics.pstdev(rates), 4) if len(rates) > 1 else None,
            },
            "tokens": {"mean": round(statistics.mean(tokens), 1) if tokens else None},
            "time_seconds": {"mean": round(statistics.mean(seconds), 1) if seconds else None},
        }
        summary["evals"][config] = {
            r["eval"]: {"pass_rate": r["pass_rate"], "passed": r["passed"], "total": r["total"]}
            for r in rows
        }

    with_rate = summary["run_summary"].get("with_skill", {}).get("pass_rate", {}).get("mean")
    without_rate = summary["run_summary"].get("without_skill", {}).get("pass_rate", {}).get("mean")
    if with_rate is not None and without_rate is not None:
        summary["run_summary"]["delta"] = {"pass_rate": round(with_rate - without_rate, 4)}
    else:
        summary["run_summary"]["delta"] = {"pass_rate": None}

    out = iteration / "benchmark.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"wrote {out}")
    for config in CONFIGURATIONS:
        stats = summary["run_summary"].get(config, {})
        rate = stats.get("pass_rate", {}).get("mean")
        print(f"  {config:15} evals={stats.get('evals', 0)} pass_rate={rate}")
    print(f"  delta pass_rate={summary['run_summary']['delta']['pass_rate']}")

    if problems:
        print("\nproblems:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
