---
name: verification
description: >-
  Use before claiming any work is done, when a report or an agent claims completion, and when a
  working tree must be brought green — "is it done", "did the tests pass", "verify this", "check
  it works", "prove it". Two modes share one mechanism: judge a completion report, or run the
  project's own gates and read the outputs. Never trusts a summary, including its own. Use it even
  when the claim only looks doubtful after reading the code or the run output. A savings or
  speedup claim needs a measured baseline.
metadata:
  invocation: dual
  auto_scope: lite
---

# Verify Completion

Two entry modes share one mechanism: judge a completion report, or bring a working tree green. Both run checks and read outputs; neither trusts a summary, including your own.

## Invocation — lite on trigger, full on request

**Two paths.** On its own trigger this skill runs in lite scope: the smallest safe subset of its work — no behavior-changing action, no scope wider than the trigger implies, no check that mutates the repo or reaches outside it, no options question. Invoked by name it runs at full scope, after confirming its options.

| Option | Values | Lite (auto) | Full (manual) |
| --- | --- | --- | --- |
| Mode | judge a completion report · bring a working tree green | judge a report when one was given, else green | the mode the request names |
| Scope | the changed files · the named target · the whole project | the changed files | the whole project or the named target |
| Stakes | standard · high — a mutation probe plus one end-to-end path | standard | high |

- Auto path — the skill fires on its trigger: run the lite column, silently. Never ask, never widen scope, never take a full-scope value.
- Manual path — the user invoked this skill by name: ask once before doing anything, one message listing each option's values with the full-scope value marked recommended. Skip any option the request or the repo already answers.
- After the answer, restate the chosen options in one line and run the full path.

## 1. Claims, not facts

- Treat the report as a set of claims; believe nothing you did not observe.

## 2. Re-run every claimed check

- Run each claimed command yourself and read its output, never the summary of it.
- Use the commands the project declares in its manifests, task runner, and pipeline.

## 3. Gate pipeline, one batched pass

- Run format, lint, type check, security scan, tests, and the project's own committed pre-checks in one ordered pass, discovered from its manifests and pipeline.
- Note absent tooling only after checking those declarations; a silent skip is a false pass.
- Never auto-fix a security finding; report it and escalate.
- A security finding names what the code must satisfy, not only the scanner's rule id: map it to the OWASP ASVS requirement with the `review` skill's `references/security.md`, so the report says what has to be true rather than which tool complained.

## 4. Root-cause fixes only

- Apply the narrowest fix at the cause, then re-run that stage.
- Hard bound: three fix-and-reverify iterations on one issue, then report it blocked; never re-run past the cap.

## 5. Dial to stakes

- Static checks on every source change, runtime tests when the change runs, and one end-to-end path when it crosses a real boundary.
- For high-stakes changes, prove the check can fail with a mutation probe before trusting it.
- For user-facing changes, drive the real app through the project's existing driver (CLI, e2e harness) and capture artifact evidence — screenshot, recording, command output — for the feature the user named; green unit tests do not prove the requested behavior.
- Spend the majority of the token budget on verification, not creation (~70% in mature agent workflows); a thin verification pass is where subtle bugs ship.

## 6. Hunt the known frauds

- A check weakened or deleted to make the suite green.
- A step skipped but reported done.
- "All tests pass" with no command or output shown.
- Checks green on the wrong feature — the suite passes but the change does not do what the user asked.
- A savings, speedup, or simplification claim with no measured baseline behind it. The version that was never built has no baseline to compare against, so report the measured number and never a per-repo saving.
- Read `references/measured-impact.md` when a report needs a savings, speedup, or cost figure: it carries what a measurement needs, the noise band, and the reporting rules.

## 7. Batch or destructive operations

- Plan the operation, validate the plan against a source of truth, then execute.

## 8. Grade the output against assertions

When a skill under test ships `evals/evals.json`, each case carries assertions — verifiable statements about what the output should contain. Grade each one PASS or FAIL, and quote the output as evidence: a section titled "Summary" holding one vague sentence is a FAIL, not a PASS.

- Review the assertions themselves while grading: one that always passes inflates the score without proving anything, one that always fails is broken or too hard.
- For mechanical assertions use code, not judgment — a script is more reliable and reusable across iterations.
- Grade the without-skill baseline the same way; the delta is what the skill buys.
- The `skill-creation` skill's `scripts/aggregate_evals.py` reads the grading files and reports the per-configuration pass rate and the delta.

## 9. Verdict and report

- One verdict — VERIFIED / VERIFIED WITH CAVEATS / REFUTED — outcome first, with honest caveats.
- Report each stage in the fixed shape `stage | command | exit | result`, so the result is machine-scannable.

```markdown
| Stage | Command | Exit | Result |
| --- | --- | --- | --- |
| format | `make fmt` | 0 | pass |

## Verdict
VERIFIED | VERIFIED WITH CAVEATS | REFUTED - [one line]
Caveats: [each gap and its impact]
Skipped: [each stage not run, and why]
```


## 10. Gotchas

- Verifying by re-reading the diff only, instead of running the checks.
- Trusting a green result whose command you never saw.
- Accepting a summary in place of the output.
- Grading an assertion from the report's own claim rather than the output it describes.
