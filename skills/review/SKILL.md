---
name: review
description: >-
  Use when a change is written and someone must decide whether it merges — "review this diff",
  "review my PR", "is this ready to merge", "check this before I ship". Judges correctness,
  safety, load, security, tests, performance, leanness, and structure, reported by severity with
  one verdict. Read-only, and it trusts the author's evidence; re-running those claims is the
  verification skill's job.
metadata:
  invocation: dual
  auto_scope: lite
---

# Review a Change

Review the current changes by severity and end at one verdict. This pass is read-only and trusts the author's evidence; adversarial re-running is the verification skill's job.

## Invocation — lite on trigger, full on request

**Two paths.** On its own trigger this skill runs in lite scope: the smallest safe subset of its work — no behavior-changing action, no scope wider than the trigger implies, no check that mutates the repo or reaches outside it, no options question. Invoked by name it runs at full scope, after confirming its options.

| Option | Values | Lite (auto) | Full (manual) |
| --- | --- | --- | --- |
| Scope | the working tree · staged only · a branch against a base · named paths | the working tree | a branch against a base, or named paths |
| Base | the ref a branch is diffed against | the upstream merge base | the ref the user names |
| Depth | the full rubric · correctness and security only | correctness and security only | the full rubric |

- Auto path — the skill fires on its trigger: run the lite column, silently. Never ask, never widen scope, never take a full-scope value.
- Manual path — the user invoked this skill by name: ask once before doing anything, one message listing each option's values with the full-scope value marked recommended. Skip any option the request or the repo already answers.
- After the answer, restate the chosen options in one line and run the full path.

## 1. Read-only pass

- Review the current changes; a clean tree with nothing to diff means report there is nothing to review and stop.
- Never fabricate a diff to review.
- A reviewer that watched the work being written rationalizes it. When the harness can spawn a reviewer with no conversation context, that reviewer produces the findings; otherwise the report states that the review was not independent.

## 2. Rubric — one read pass over the diff plus touched neighbors

Order by what hurts first: correct, safe, holds under load, tested, fast, lean. Lean comes last because it never outranks a defect, but it still counts — every line someone must read, test, and maintain later is a cost.

- Correctness and spec parity: off-by-one, null and edge handling, races, leaks — and behavior matching the request, not merely passing checks. At every limit, try the values just below and just above it, and check the result against the rule the code itself follows.
- Safety and error handling: none swallowed, no branching on error strings, writes in the right order, no data lost on a failed step.
- Load: fine for one user, wrong for many — check-then-write races, per-process state that must be shared, memory or lists that only grow, a query per item, O(n²) on big input.
- Security: input validation, authorization, and no logged or committed secrets. Read `references/security.md` when the diff crosses a trust boundary — it maps the diff to the chapters of the latest OWASP ASVS release, the requirement id a finding cites, and the level that sets its severity.
- Tests: happy, error, and boundary paths, asserting behavior rather than implementation details; risky new logic with no test that fails when it breaks.
- Performance: flag only with measurement or a clear algorithmic concern. A diff that adds a lock, a copy, a query per row, or a wider critical section without a measurement is a finding on its own.
- Lean: code that should not exist or should be smaller — dead code, unused options, speculative features; a helper the repo already has; a stdlib or platform feature a dependency duplicates; an abstraction with one implementation; near-copies that must change together; one function doing several unrelated jobs. Split by job, never by line count. Flag only where you can name what the smaller code buys.
- Structure and reuse: duplicated logic that will drift, and a module needing "and" to describe itself.
- Readability and consistency with the surrounding convention.

## 3. AI-residue tells

- Placeholder bodies, stubs, and swallowed errors.
- Comments that restate the code, and prose that says nothing about this project.
- A workaround with a justifying comment — a timer hack or "temporary" fix the next agent will copy as the pattern.
- Unrequested markdown inventing a rationale or promoting a one-off correction to a permanent rule.

## 4. Severity

- MUST FIX (correctness bugs, security holes, data loss, broken builds) blocks merge.
- SHOULD FIX (missing tests, material maintainability gaps) earns its place by naming the concrete harm.
- NIT (style, optional) and SUGGESTION (an optional alternative) never block.
- A security finding names the requirement it breaks — `ASVS V1.2.4` — so a reader can check it against the standard. The level in the standard sets the severity: an L1 breach is MUST FIX, an L2 breach is MUST FIX when the application targets L2 or above and SHOULD FIX otherwise, an L3 breach is SHOULD FIX unless the application targets L3. When the repo states no level, say so in the report and judge the L1 requirement.
- Every finding carries a location, a concrete case — this input or situation leads to this wrong result — and the smallest resolution. No case, no finding.
- No style taste, no "consider", no vague worries.
- A deliberate deferral marked `shortcut: <ceiling>, <when to upgrade>` is a decision, not a finding — unless the expected load already crosses the ceiling.

## 5. Chase only correctness

- A reviewer asked to find problems always finds something, so report the full list and block only on MUST FIX.
- Pursuing every NIT manufactures over-engineering, so treat NIT and SUGGESTION as optional by definition.
- A lean finding proposes the smallest fix, and a fix that deletes code beats one that adds a layer.
- A finding that recurs across reviews wants a lint rule or API change, not another comment; the check outlives the reviewer's attention.

## 6. Verdict

- One verdict — APPROVE / REQUEST CHANGES / BLOCKED — with a one-line justification, in this fixed template.
- Number the findings across all groups, so the user can say "fix 2 and 5".

```
### MUST FIX
1. [file:line] issue -> suggested resolution
### SHOULD FIX
2. [file:line] issue -> suggested resolution
### NIT
3. [file:line] nit
### SUGGESTION
4. [file:line] optional idea

## Verdict
APPROVE | REQUEST CHANGES | BLOCKED - one-line justification
Not checked: [what you could not read, run, or confirm]
```

## 7. Gotchas

- Reviewing from the author's reasoning instead of the diff.
- Findings without a location or a resolution.
- Style findings blocking a merge.
- A finding the diff does not show — verify it against the code before reporting it; a wrong finding costs more trust than a missed one.
- Grading the author's evidence rather than the diff: re-running claimed checks is the verification skill's job, and a claim you cannot see is not a finding.
