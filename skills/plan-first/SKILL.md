---
name: plan-first
description: >-
  Use when a task needs a plan before any change — scope is ambiguous, an action is irreversible
  or outward-facing, or the user asked for a plan, a spec, a design, or "how should we approach
  this". Interviews the user, writes the plan artifact with a check per step, and holds the
  stop-for-approval gate. Use it even when the ambiguity only shows up after reading the repo.
  Not for trivial one-file work.
metadata:
  invocation: dual
  auto_scope: lite
---

# Plan First

Use this before any change when scope is ambiguous, an action is irreversible or outward-facing, or a plan was requested. The output is one plan artifact and a stop for approval, never code yet.

## Invocation — lite on trigger, full on request

**Two paths.** On its own trigger this skill runs in lite scope: the smallest safe subset of its work — no behavior-changing action, no scope wider than the trigger implies, no check that mutates the repo or reaches outside it, no options question. Invoked by name it runs at full scope, after confirming its options.

| Option | Values | Lite (auto) | Full (manual) |
| --- | --- | --- | --- |
| Scope | what the plan must cover — goal, files, systems | the ask as stated | the ask plus what only the user can settle |
| Depth | design only · design plus ordered steps and a check per step | design plus ordered steps | design plus ordered steps and a check per item |
| Plan artifact | in the chat · a file in the repo (path) | in the chat | a file in the repo when the repo keeps plans |

- Auto path — the skill fires on its trigger: run the lite column, silently. Never ask, never widen scope, never take a full-scope value.
- Manual path — the user invoked this skill by name: ask once before doing anything, one message listing each option's values with the full-scope value marked recommended. Skip any option the request or the repo already answers.
- After the answer, restate the chosen options in one line and run the full path.

## 1. Interview first

- Full path: ask one question at a time, each carrying your recommended answer, until you could write the spec without guessing. Lite path: infer what the repo answers and write the assumptions into the artifact instead of asking.
- Prefer a choice between concrete options over an open question, because a menu is easier to answer than a blank page.
- Skip questions the repo already answers: read the code, the manifests, and the history first.
- Stop interviewing when more answers cannot change the plan.

## 2. Write the plan artifact

- Goal, restated in one or two sentences, with completion criteria.
- Context: the files and systems the work touches.
- Approach: the design before the code — the entities touched, where the change fits, and the ordered steps — so generation translates an agreed shape, not a guess.
- Constraints: what must not change, plus the limits on scope and environment.
- Done-when: each item named with the check that confirms it.
- A performance goal names the metric, the workload, and the number — `p99 latency at 500 rps` is checkable, `make it faster` is not.
- A change that crosses a trust boundary names the OWASP ASVS requirements it must satisfy — the `review` skill's `references/security.md` maps the diff shape to them — and each becomes a done-when item with its own check.
- Exactly one recommendation, not a menu of approaches.
- For parallel work, the units, each unit's owned files, and each unit's done check.

```markdown
# [Goal]

## Completion criteria
- [ ] [criterion] -> check: [command or observation]

## Context

[files, systems, and the code the change touches]

## Approach

[the shape before the code: entities, where the change fits, ordered steps]

## Constraints

[what must not change; scope and environment limits]

## Done-when
| Item | Check | Pass signal |
| --- | --- | --- |
| [item] | [command or observation] | [what proves it passed] |

## Parallel units (only when work fans out)
| Unit | Owned files | Done check |
| --- | --- | --- |
| [unit] | [files] | [check] |

## Authorization needed
- [ ] [outward or irreversible step] -> quote user's words
```

## 3. Validate the plan

- Every done-when item names a check that can come back pass or fail; an item no check can confirm goes back to the user as a question.
- Every irreversible or outward step is marked for explicit authorization before it runs.
- A step whose source cannot be located is either researched or asked about, never inferred.
- Parallel or automated work needs a proven inner loop first: one edit-and-check cycle green on a representative change, because scaling a faulty loop multiplies repair cost.

## 4. Stop for approval

- Approval is the user's words; a clean tree or a green build authorizes nothing.
- Name the outward and irreversible steps that need those words before the artifact, not after the approval.
- After approval, implement in a fresh context from the plan, not from the conversation that wrote it.

## 5. After implementation

- Review the diff against this plan: every requirement implemented, every listed edge case checked.
- Report only gaps that affect correctness; a plan review is not a style hunt.
- The plan is a maintained record, not a throwaway: a behavior correction updates the plan before the code, a refactor syncs the plan after, and the next iteration starts from it.

## 6. Gotchas

- A plan that only restates the ask adds nothing; it must resolve what the ask left implicit.
- A done-when item with no check cannot be verified and does not belong in the plan.
- Asking questions the repo already answers wastes the scarcest input to the loop.
- A plan written before the code exists cannot name the checks; say what each step's check will be, and let the implementation fill in the command.
