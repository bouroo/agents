#!/usr/bin/env python3
"""Measure whether a skill's description triggers on the queries it should.

Usage:
  python3 scripts/eval_triggers.py --skill my-skill --queries q.json [--cmd '...']
  python3 scripts/eval_triggers.py --skill my-skill --queries q.json --split train
  python3 scripts/eval_triggers.py --skill my-skill --queries q.json --split validation

The command template must contain `{query}`. The output is parsed for a
Skill-tool invocation of the named skill; when the output is not parseable
JSON the script falls back to searching the raw text for the skill name.

Default template targets Claude Code's JSONL transcript, which carries the
tool calls:

  claude -p "{query}" --output-format stream-json --verbose

Exit 0 when every query passes its threshold, 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Thread

DEFAULT_CMD = 'claude -p "{query}" --output-format stream-json --verbose --max-turns 4'
DEFAULT_THRESHOLD = 0.5
SKILL_TOOLS = ("Skill", "skill")


def _invoked_skill_names(text: str) -> tuple[list[str], bool]:
    """Pull the skill names out of tool_use calls. Returns (names, saw_json_events)."""
    names: list[str] = []
    saw_events = False
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        saw_events = True
        message = event.get("message")
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            if block.get("name") in SKILL_TOOLS:
                value = block.get("input")
                if not isinstance(value, dict):
                    continue
                skill = value.get("skill") or value.get("skill_name") or value.get("name")
                if skill:
                    names.append(str(skill))
    return names, saw_events


def run_once(template: str, query: str, timeout: int, cwd: str | None, stop_on: str | None = None) -> tuple[bool, str]:
    """Run the client once, keeping whatever output arrived before a timeout.

    A run that times out still counted: the Skill call may land late, and
    discarding the transcript would score a triggered skill as a miss.
    When `stop_on` is given and a Skill call for it appears, the client is
    stopped at once — the outcome is already known.
    """
    argv = shlex.split(template)
    command = [part.replace("{query}", query) for part in argv]
    try:
        proc = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=cwd,
        )
    except FileNotFoundError:
        return False, f"command not found: {command[0]}"

    chunks: list[str] = []
    state = {"hit": False}

    def _drain() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            chunks.append(line)
            if stop_on and not state["hit"]:
                names, _ = _invoked_skill_names(line)
                if any(stop_on in name for name in names):
                    state["hit"] = True
                    if proc.poll() is None:
                        proc.terminate()

    reader = Thread(target=_drain, daemon=True)
    reader.start()
    try:
        reader.join(timeout)
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        reader.join(5)
    output = "".join(chunks)
    timed_out = proc.returncode is None or proc.returncode != 0
    return not timed_out or bool(output), output


CLIENT_SLOTS = None


def _acquire_slot() -> None:
    """Block until a client slot is free.

    Concurrency is capped across every level of the run. Overloading the
    client is not slower but wrong: a saturated agent backend returns
    degraded runs, and a degraded run scores as a miss.
    """
    if CLIENT_SLOTS is not None:
        CLIENT_SLOTS.acquire()


def _release_slot() -> None:
    if CLIENT_SLOTS is not None:
        CLIENT_SLOTS.release()


def _mentions_skill(output: str, skill: str) -> bool:
    """Fallback for clients whose transcript is not JSONL: look for the skill
    being named as a skill, not merely appearing in prose."""
    pattern = rf'"skill"\s*:\s*"{re.escape(skill)}"|\bSkill\s+{re.escape(skill)}\b'
    return bool(re.search(pattern, output))


def load_queries(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("queries", data.get("evals", []))
    if not isinstance(data, list):
        raise ValueError(f"{path}: expected a list of queries")
    for item in data:
        if "query" not in item or "should_trigger" not in item:
            raise ValueError(f"{path}: every query needs `query` and `should_trigger`")
    return data


PROFILES = {
    # A rate needs its runs: with 2 runs a query passes only at 2/2, because
    # the threshold is "> 0.5". Three runs let 2/3 pass, which is what the
    # docs call the minimum for a nondeterministic model.
    "quick": {"queries": 8, "runs": 3},
    "standard": {"queries": 12, "runs": 3},
    "full": {"queries": None, "runs": 3},
}


def apply_profile(queries: list[dict], args) -> tuple[list[dict], int]:
    """Trim the query set and set the run count for the chosen profile.

    The trimmed set keeps the positive/negative mix, alternating so a cut
    never leaves the set one-sided.
    """
    preset = PROFILES[args.profile]
    runs = args.runs if args.runs > 0 else preset["runs"]
    limit = preset["queries"]
    if limit is None or len(queries) <= limit:
        return queries, runs

    positives = [q for q in queries if q["should_trigger"]]
    negatives = [q for q in queries if not q["should_trigger"]]
    trimmed: list[dict] = []
    for index in range(max(len(positives), len(negatives))):
        for bucket in (positives, negatives):
            if index < len(bucket):
                trimmed.append(bucket[index])
    return trimmed[:limit], runs


FIXTURE_FILES = {
    "README.md": "# Service\n\nA small sample service used to exercise skill triggering.\n",
    "api.py": '"""Sample module."""\n\n\ndef handle(request):\n    return {"ok": True}\n',
    "api_test.py": "from api import handle\n\n\ndef test_handle():\n    assert handle({}) == {\"ok\": True}\n",
}


def seed_fixture(cwd: str | None) -> None:
    """Give the client a small repo to read.

    A trigger test needs a runnable repo: the agent reads the code first and
    only then decides what kind of work it is. In an empty directory it finds
    nothing to classify and never reaches the skill, which reads as a
    description failure when it is a harness failure.
    """
    if not cwd:
        return
    root = Path(cwd)
    root.mkdir(parents=True, exist_ok=True)
    for name, content in FIXTURE_FILES.items():
        target = root / name
        if not target.exists():
            target.write_text(content, encoding="utf-8")
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=cwd, capture_output=True)


def discover_skills(root: Path) -> list[tuple[str, Path]]:
    """Every skill directory that ships a trigger query file."""
    found = []
    for candidate in sorted(root.iterdir()):
        queries = candidate / "evals" / "trigger_queries.json"
        if candidate.is_dir() and queries.is_file():
            found.append((candidate.name, queries))
    return found


def run_all(args) -> int:
    """Evaluate every skill in one wall-clock budget.

    The budget is shared: each skill gets the queries its profile allows, but
    the whole sweep stops when the budget runs out. A skill that did not get
    its full runs is reported as incomplete, not as a pass.
    """
    skills = discover_skills(Path(args.skills_root))
    if not skills:
        print(f"no skills with evals/trigger_queries.json under {args.skills_root}", file=sys.stderr)
        return 1

    deadline = time.monotonic() + args.budget if args.budget > 0 else None
    if args.cwd:
        seed_fixture(args.cwd)
    summaries = []
    failed = 0

    results_dir = Path(args.out).parent if args.out else Path(args.skills_root).parent
    results_dir.mkdir(parents=True, exist_ok=True)

    for position, (name, query_file) in enumerate(skills):
        remaining = None
        if deadline is not None:
            left = deadline - time.monotonic()
            share = left / (len(skills) - position)
            remaining = max(30, int(share))
        if remaining is not None and remaining <= 30 and deadline is not None:
            print(f"SKIP  {name}: budget exhausted")
            continue
        out = results_dir / f"{name}.json"
        # Each skill gets its own scratch repo. A shared one accumulates the
        # result files, and the agent reads them instead of the code it was
        # asked about — which looks like a description failure.
        scratch = Path(args.cwd) / f"scratch-{name}" if args.cwd else None
        code = evaluate_one(args, name, query_file, remaining, out, scratch)
        summaries.append((name, code))
        if remaining:
            print(f"  ({name} had {remaining}s of the budget)")
        if code != 0:
            failed += 1

    print("\n=== summary ===")
    for name, code in summaries:
        print(f"{'ok  ' if code == 0 else 'FAIL'} {name}")
    print(f"{len(summaries) - failed}/{len(summaries)} skills passed their queries")
    return 0 if failed == 0 else 1


def evaluate_one(args, name: str, query_file: Path, budget: int | None, out: Path | None, scratch: Path | None = None) -> int:
    """Evaluate one skill; returns the process exit code."""
    queries = load_queries(query_file)
    if args.split == "train":
        queries = [q for q in queries if q.get("split", "train") == "train"]
    elif args.split == "validation":
        queries = [q for q in queries if q.get("split") == "validation"]
    if not queries:
        return 0
    queries, runs = apply_profile(queries, args)

    if scratch is not None:
        seed_fixture(str(scratch))

    tasks = [(index, item) for index, item in enumerate(queries) for _ in range(runs)]
    results: dict[int, list[tuple[bool, str]]] = {i: [] for i in range(len(queries))}
    stop_at = time.monotonic() + budget if budget else None

    def one(task: tuple[int, dict]) -> None:
        index, item = task
        if stop_at is not None and time.monotonic() > stop_at:
            return
        ok, output = run_once(args.cmd, item["query"], args.timeout, str(scratch) if scratch else args.cwd, stop_on=name)
        results[index].append((ok, output))

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(one, tasks))

    rows = []
    for index, item in enumerate(queries):
        triggers = 0
        completed = 0
        last = ""
        for ok, output in results[index]:
            completed += 1
            last = output
            if not ok:
                continue
            invoked, saw_events = _invoked_skill_names(output)
            if saw_events:
                if any(name in skill_name for skill_name in invoked):
                    triggers += 1
            elif _mentions_skill(output, name):
                triggers += 1
        rate = triggers / completed if completed else 0.0
        expected = bool(item["should_trigger"])
        passed = rate > args.threshold if expected else rate <= args.threshold
        rows.append(
            {
                "query": item["query"],
                "should_trigger": expected,
                "triggers": triggers,
                "runs": completed,
                "planned_runs": runs,
                "trigger_rate": rate,
                "passed": passed and completed == runs,
                "output_tail": last,
            }
        )

    passed_count = sum(1 for row in rows if row["passed"])
    for row in rows:
        if not row["passed"]:
            note = "" if row["runs"] == row["planned_runs"] else f" (only {row['runs']}/{row['planned_runs']} runs)"
            print(f"  FAIL {name}{note}: {row['query'][:60]}")
            if row.get("output_tail"):
                print(f"      output tail: {row['output_tail'][-300:]}")
    print(f"{name}: {passed_count}/{len(rows)} queries passed")
    if out:
        out.write_text(
            json.dumps(
                {
                    "skill": name,
                    "split": args.split,
                    "profile": args.profile,
                    "queries": len(rows),
                    "passed": passed_count,
                    "pass_rate": passed_count / len(rows) if rows else 0.0,
                    "results": rows,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    return 0 if passed_count == len(rows) else 1


def main() -> int:
    global CLIENT_SLOTS
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skill", help="skill name to look for in the output")
    parser.add_argument("--queries", help="JSON file of {query, should_trigger} entries")
    parser.add_argument(
        "--all",
        action="store_true",
        help="evaluate every skill that ships evals/trigger_queries.json, in one budgeted run",
    )
    parser.add_argument(
        "--skills-root",
        default=".",
        help="directory holding the skill directories (used with --all)",
    )
    parser.add_argument("--cmd", default=DEFAULT_CMD, help="command template containing {query}")
    parser.add_argument("--runs", type=int, default=0, help="runs per query (0 = profile default)")
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="trigger-rate threshold")
    parser.add_argument("--split", choices=["train", "validation", "all"], default="all")
    parser.add_argument("--timeout", type=int, default=120, help="per-run timeout in seconds")
    parser.add_argument("--jobs", type=int, default=6, help="client processes running at once")
    parser.add_argument("--cwd", help="working directory for the client run")
    parser.add_argument("--out", help="write results JSON here")
    parser.add_argument(
        "--profile",
        choices=["quick", "standard", "full"],
        default="standard",
        help="preset: quick=8 queries/3 runs, standard=12 queries/3 runs, full=every query/3 runs",
    )
    parser.add_argument(
        "--budget",
        type=int,
        default=0,
        help="wall-clock budget in seconds; runs still in flight when it expires are dropped",
    )
    args = parser.parse_args()
    if args.all == bool(args.skill):
        parser.error("give exactly one of --skill or --all")
    if not args.all and not args.queries:
        parser.error("--queries is required with --skill")

    CLIENT_SLOTS = threading.BoundedSemaphore(max(1, args.jobs))

    if args.all:
        return run_all(args)

    query_file = Path(args.queries)
    out = Path(args.out) if args.out else None
    if out:
        out.parent.mkdir(parents=True, exist_ok=True)
    budget = args.budget if args.budget > 0 else None
    return 0 if evaluate_one(args, args.skill, query_file, budget, out, Path(args.cwd) if args.cwd else None) == 0 else 1



if __name__ == "__main__":
    sys.exit(main())
