---
name: review
description: Use when a change is written and someone must decide whether it merges — a diff must be judged for correctness, safety, tests, security, and structure, reported by severity with one verdict. Read-only; trusts the author's evidence (re-running claims is the verify skill).
metadata:
  invocation: dual
  auto_scope: lite
---

# Review a Change

Review the current changes by severity and end at one verdict. This pass is read-only and trusts the author's evidence; adversarial re-running is the verify skill's job.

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

## 2. Rubric — one read pass over the diff plus touched neighbors

- Correctness and spec parity: off-by-one, null and edge handling, races, leaks — and behavior matching the request, not merely passing checks.
- Safety and error handling: none swallowed, no branching on error strings.
- Tests: happy, error, and boundary paths, asserting behavior rather than implementation details.
- Security: input validation, authorization, and no logged or committed secrets.
- Performance: flag only with measurement or a clear algorithmic concern. A diff that adds a lock, a copy, a query per row, or a wider critical section without a measurement is a finding on its own.
- Readability and consistency with the surrounding convention.
- Simplicity: flag only where you can name what it buys.
- Structure and reuse: duplicated logic that will drift, and a module needing "and" to describe itself.

## 3. AI-residue tells

- Placeholder bodies, stubs, and swallowed errors.
- Comments that restate the code, and prose that says nothing about this project.
- A workaround with a justifying comment — a timer hack or "temporary" fix the next agent will copy as the pattern.
- Unrequested markdown inventing a rationale or promoting a one-off correction to a permanent rule.

## 4. Severity

- MUST FIX (correctness bugs, security holes, data loss, broken builds) blocks merge.
- SHOULD FIX (missing tests, material maintainability gaps) earns its place by naming the concrete harm.
- NIT (style, optional) and SUGGESTION (an optional alternative) never block.
- Every finding carries a location and a suggested resolution.

## 5. Chase only correctness

- A reviewer asked to find problems always finds something, so report the full list and block only on MUST FIX.
- Pursuing every NIT manufactures over-engineering, so treat NIT and SUGGESTION as optional by definition.
- A finding that recurs across reviews wants a lint rule or API change, not another comment; the check outlives the reviewer's attention.

## 6. Verdict

- One verdict — APPROVE / REQUEST CHANGES / BLOCKED — with a one-line justification, in this fixed template.

```
### MUST FIX
- [ ] [file:line] issue -> suggested resolution
### SHOULD FIX
- [ ] [file:line] issue -> suggested resolution
### NIT
- [ ] [file:line] nit
### SUGGESTION
- [ ] [file:line] optional idea

## Verdict
APPROVE | REQUEST CHANGES | BLOCKED - one-line justification
```

## 7. Gotchas

- Reviewing from the author's reasoning instead of the diff.
- Findings without a location or a resolution.
- Style findings blocking a merge.
