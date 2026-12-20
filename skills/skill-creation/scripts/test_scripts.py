#!/usr/bin/env python3
"""Self-check for the skill-creation scripts. Stdlib only, no framework.

Run: python3 scripts/test_scripts.py
Exit 0 when every assertion holds, 1 otherwise.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from aggregate_evals import load_grading  # noqa: E402
from validate_skill import check_skill, parse_frontmatter  # noqa: E402

GOOD_SKILL = """---
name: demo-skill
description: Use when the task needs the demo procedure — a long enough description to pass the length floor.
metadata:
  invocation: dual
  auto_scope: lite
---

# Demo

Body text.
"""


def test_frontmatter_parsing() -> None:
    meta, body = parse_frontmatter(GOOD_SKILL)
    assert meta["name"] == "demo-skill", meta
    assert meta["metadata"]["invocation"] == "dual", meta
    assert meta["metadata"]["auto_scope"] == "lite", meta
    assert "demo procedure" in meta["description"], meta
    assert "# Demo" in body, body


def test_block_scalar_description() -> None:
    text = """---
name: block-skill
description: >
  A description that spans
  two lines with a block scalar.
metadata:
  invocation: auto
  auto_scope: full
---

Body.
"""
    meta, _ = parse_frontmatter(text)
    assert "two lines" in meta["description"], meta
    assert "\n" not in meta["description"], meta


def test_frontmatter_errors_are_reported() -> None:
    for bad in ["no frontmatter here", "---\nname: x\n", "---\nnot a key line\n---\n"]:
        try:
            parse_frontmatter(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected a FrontmatterError for {bad!r}")


def test_cross_skill_reference_resolves() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        owner = root / "plan-first"
        owner.mkdir()
        (owner / "scripts").mkdir()
        (owner / "scripts" / "run.py").write_text("print('x')\n", encoding="utf-8")
        other = root / "verification"
        other.mkdir()
        (other / "SKILL.md").write_text(
            GOOD_SKILL.replace("name: demo-skill", "name: verification")
            + "\nThe `plan-first` skill's `scripts/run.py` does the work.\n",
            encoding="utf-8",
        )
        results = dict((name, ok) for name, ok, _ in check_skill(other))
        assert results["referenced files resolve"], results


def test_validate_skill_detects_defects() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        good = root / "demo-skill"
        good.mkdir()
        (good / "SKILL.md").write_text(GOOD_SKILL, encoding="utf-8")
        results = dict((name, ok) for name, ok, _ in check_skill(good))
        assert results["name matches directory"], results
        assert results["description length"], results
        assert results["invocation matches scope"], results

        bad = root / "demo-skill-bad"
        bad.mkdir()
        (bad / "SKILL.md").write_text(
            GOOD_SKILL.replace("name: demo-skill", "name: Wrong-Name")
            + "\nSee references/missing.md for details.\n",
            encoding="utf-8",
        )
        results = dict((name, ok) for name, ok, _ in check_skill(bad))
        assert not results["name matches directory"], results
        assert not results["name format"], results
        assert not results["referenced files resolve"], results


def test_trigger_parser_survives_odd_events() -> None:
    from eval_triggers import _invoked_skill_names

    lines = [
        '{"type":"system","subtype":"init"}',
        '{"type":"assistant","message":"not a dict"}',
        '{"type":"assistant","message":{"content":"not a list"}}',
        '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"plan"}}]}}',
        "not json at all",
    ]
    names, saw = _invoked_skill_names("\n".join(lines))
    assert saw, saw
    assert names == ["plan"], names


def test_profile_trimming_keeps_the_mix() -> None:
    import eval_triggers as et

    queries = [
        {"query": f"p{i}", "should_trigger": True} for i in range(13)
    ] + [{"query": f"n{i}", "should_trigger": False} for i in range(13)]

    class Args:
        profile = "quick"
        runs = 0

    trimmed, runs = et.apply_profile(queries, Args())
    assert len(trimmed) == 8, len(trimmed)
    assert runs == 3, runs
    positives = sum(1 for q in trimmed if q["should_trigger"])
    assert positives == 4, positives

    Args.profile = "full"
    trimmed, runs = et.apply_profile(queries, Args())
    assert len(trimmed) == 26, len(trimmed)
    assert runs == 3, runs

    Args.runs = 5
    _, runs = et.apply_profile(queries, Args())
    assert runs == 5, runs


def test_aggregate_reads_grading() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "grading.json"
        path.write_text(
            json.dumps(
                {
                    "assertion_results": [
                        {"text": "a", "passed": True, "evidence": "x"},
                        {"text": "b", "passed": False, "evidence": "y"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        stats = load_grading(path)
        assert stats["passed"] == 1, stats
        assert stats["total"] == 2, stats
        assert stats["pass_rate"] == 0.5, stats


def test_aggregate_cli_end_to_end() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        iteration = root / "iteration-1"
        for config, rate in (("with_skill", 1.0), ("without_skill", 0.0)):
            grading = iteration / "eval-demo" / config / "grading.json"
            grading.parent.mkdir(parents=True, exist_ok=True)
            grading.write_text(
                json.dumps(
                    {
                        "assertion_results": [
                            {"text": "a", "passed": rate == 1.0, "evidence": "x"}
                        ]
                    }
                ),
                encoding="utf-8",
            )
        proc = subprocess.run(
            [sys.executable, str(HERE / "aggregate_evals.py"), "--workspace", str(root), "--iteration", "1"],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr
        benchmark = json.loads((iteration / "benchmark.json").read_text(encoding="utf-8"))
        assert benchmark["run_summary"]["delta"]["pass_rate"] == 1.0, benchmark
        assert benchmark["evals"]["with_skill"]["eval-demo"]["pass_rate"] == 1.0, benchmark


def test_eval_triggers_requires_fields() -> None:
    proc = subprocess.run(
        [sys.executable, str(HERE / "eval_triggers.py"), "--skill", "s", "--queries", "/nonexistent.json"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0, proc.stdout


def main() -> int:
    tests = [value for name, value in sorted(globals().items()) if name.startswith("test_")]
    failed = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as exc:
            failed += 1
            print(f"FAIL  {test.__name__}: {exc}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
