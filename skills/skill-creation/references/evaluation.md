# Evaluation — read when a skill needs evidence that it produces good output

A skill that looks right is the least trustworthy signal. This file owns the evidence: test cases, a with/without comparison, assertions, and the iteration loop. `skill-creation` (SKILL.md §8) owns when to run it.

## 1. Test cases

Each case is a prompt, an expected output, optional input files, and — after the first round — assertions. Store them in `evals/evals.json` inside the skill directory:

```json
{
  "skill_name": "code-modernize",
  "evals": [
    {
      "id": 1,
      "prompt": "this go service still uses ioutil everywhere — modernize it and tell me what changed",
      "expected_output": "A diff replacing ioutil with os/io, with the changed files listed and the commands run.",
      "files": ["evals/files/service.go"],
      "assertions": [
        "The diff contains no ioutil import",
        "The report names the command that produced the diff",
        "The report lists every changed file"
      ]
    }
  ]
}
```

Start with 2-3 cases; expand once the first round shows what "good" means. Vary phrasing, formality, and detail. Include one boundary case — a malformed input, an ambiguous request, an instruction the skill could read two ways. Real prompts carry paths, names, and personal context; "process this" tests nothing.

## 2. Workspace layout

Each pass through the loop gets its own directory:

```
my-skill/evals/evals.json
my-skill-workspace/
  iteration-1/
    eval-<case-name>/
      with_skill/    outputs/  timing.json  grading.json
      without_skill/ outputs/  timing.json  grading.json
    benchmark.json
```

`evals/evals.json` is the only file authored by hand; the rest is produced by the runs.

## 3. Runs

Every case runs twice: once with the skill, once without it (or against the previous version). Each run starts from a clean context — a fresh subagent or session — so the agent follows only what `SKILL.md` says.

Give the run: the skill path (or none for the baseline), the prompt, the input files, and an output directory.

**Improving an existing skill:** snapshot the current version before editing (`cp -r <skill-dir> <workspace>/skill-snapshot/`), point the baseline at the snapshot, and save to `old_skill/outputs/` instead of `without_skill/`.

**Timing:** record token count and duration per run in `timing.json`:

```json
{ "total_tokens": 84852, "duration_ms": 23332 }
```

Some harnesses report these in the task-completion notification and nowhere else; save them when they arrive.

## 4. Assertions

Write assertions after the first round of outputs — until then you do not know what good looks like.

Good: `"The output file is valid JSON"`, `"The report names at least 3 recommendations"`, `"The chart has labeled axes"`.
Weak: `"The output is good"`, `"The output says 'Total Revenue: $X'"` (brittle — correct output worded differently fails).

Some qualities — voice, design, whether the output feels right — cannot be decomposed into pass/fail. Those belong to human review, not assertions.

## 5. Grading

Grade each assertion PASS or FAIL with concrete evidence quoting the output. A PASS needs proof: a section titled "Summary" holding one vague sentence is a FAIL.

```json
{
  "assertion_results": [
    { "text": "The diff contains no ioutil import", "passed": true, "evidence": "grep -c ioutil service.go -> 0" },
    { "text": "The report lists every changed file", "passed": false, "evidence": "Only service.go listed; client.go missing" }
  ],
  "summary": { "passed": 1, "failed": 1, "total": 2, "pass_rate": 0.5 }
}
```

Use code for mechanical checks — scripts are more reliable than judgment and reusable across iterations. Reserve LLM judgment for assertions code cannot check.

Review the assertions themselves while grading: one that always passes inflates the score without proving the skill's value; one that always fails is broken, too hard, or checking the wrong thing.

**Blind comparison:** when comparing two versions, present both outputs to a judge without revealing which is which. It scores organization, formatting, usability, and polish on its own rubric — free of the bias toward the version the judge expects to be better.

## 6. Aggregation

`scripts/aggregate_evals.py` reads the workspace and writes `benchmark.json`:

```bash
python3 scripts/aggregate_evals.py --workspace my-skill-workspace --iteration 1
```

It reports the per-configuration pass rate and the delta the skill buys:

```json
{
  "run_summary": {
    "with_skill":    { "pass_rate": { "mean": 0.83 } },
    "without_skill": { "pass_rate": { "mean": 0.33 } },
    "delta":         { "pass_rate": 0.50 }
  }
}
```

The delta is the trade: a skill that adds 13 seconds and 50 points of pass rate is worth it; one that doubles tokens for 2 points is not.

Standard deviation only means something with multiple runs per eval. In early iterations, read the raw pass counts and the delta.

## 7. Reading the pattern

- **Always passes in both configurations** — the model does it without the skill. Remove it; it flatters the score.
- **Always fails in both** — the assertion is broken, the case is too hard, or it checks the wrong thing. Fix it before the next iteration.
- **Passes with, fails without** — this is where the skill earns its place. Read why: which instruction or script made the difference.
- **Inconsistent across runs** (high stddev) — the skill's instruction is ambiguous enough that the model reads it differently each time. Add an example or sharpen the wording.
- **A slow outlier** — read the transcript for the bottleneck.

## 8. Human review

Assertions only check what you thought to check. Review the actual outputs beside the grades and record specific feedback per case:

```json
{ "eval-modernize-go": "Diff dropped the license header comment; ask the fixer to preserve it." }
```

"The diff dropped the license header" is actionable. "Looks bad" is not. Focus the next iteration on the cases with real complaints.

## 9. The loop

1. Give the failed assertions, the human feedback, the transcripts, and the current `SKILL.md` to an LLM and ask for proposed changes — it connects the signals faster than a human can.
2. Review and apply. Generalize from the feedback; the skill serves prompts beyond the test set. Keep it lean: if pass rates plateau under more rules, remove instructions and see if the results hold.
3. Rerun every case into `iteration-<N+1>/`, grade, aggregate, review with a human. Repeat.

Stop when the results satisfy you, the feedback comes back empty, or consecutive iterations stop improving.

## Gotchas

- Grading from the summary instead of the output — the summary is the thing under test.
- An assertion that needs a specific phrase grades wording, not behavior.
- A skill with no baseline cannot be shown to add anything; the without-skill run is the whole point.
- Timing claims need the same discipline as any measurement: the number or nothing.
