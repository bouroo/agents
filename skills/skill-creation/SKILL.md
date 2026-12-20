---
name: skill-creation
description: >-
  Use when creating a new skill or revising an existing one — a repeated workflow is about to be
  captured, "turn this into a skill", "this skill keeps missing something", or a skill's
  description needs to trigger on the right prompts. Authors the skill from real expertise,
  validates it against the spec, optimizes its description against trigger evals, and grades its
  output with assertions. Use it even when the gap only shows up after a real run.
metadata:
  invocation: dual
  auto_scope: lite
---

# Author a Skill

A skill captures a repeated workflow so its procedure loads only when the trigger holds. Author it from real expertise and refine it with real runs, not from general model knowledge.

## Invocation — lite on trigger, full on request

**Two paths.** On its own trigger this skill runs in lite scope: the smallest safe subset of its work — no behavior-changing action, no scope wider than the trigger implies, no check that mutates the repo or reaches outside it, no options question. Invoked by name it runs at full scope, after confirming its options.

| Option | Values | Lite (auto) | Full (manual) |
| --- | --- | --- | --- |
| Action | create a new skill · revise an existing one | revise when a target is named, otherwise create | create or revise, as the request says |
| Target | the skill name or path | the skill the request names | the skill the request names |
| Depth | contract only · contract plus description optimization · contract plus evaluation | contract only | the depth the request names |

- Auto path — the skill fires on its trigger: run the lite column, silently. Never ask, never widen scope, never take a full-scope value.
- Manual path — the user invoked this skill by name: ask once before doing anything, one message listing each option's values with the full-scope value marked recommended. Skip any option the request or the repo already answers.
- After the answer, restate the chosen options in one line and run the full path.

## 1. Start from real expertise

- Extract from a hands-on task: the steps that worked, the corrections made, the input and output formats, and the context provided.
- Or synthesize from project artifacts: runbooks, API specs, review comments, version history, incident write-ups — your schemas and failure modes, not a generic article.
- Route a correction before capturing it: an API change that makes the mistake unexpressible, then a lint/type/test check, then a skill line — prose is the smallest, least reproducible layer, for judgment only.
- Read execution traces, not just outputs. Wasted steps mean the instruction was vague, or did not apply, or offered options with no default.

## 2. Frontmatter contract

- `name` is lowercase with hyphens, matches its directory, and is short.
- `description` states what the skill does and when to use it, in the user's terms, with trigger phrases a user would actually say. Cap 1024 chars; the spec holds the limit, the agent spends the tokens.
- `metadata.invocation` and `metadata.auto_scope` declare how the skill runs: `auto`/`full` applies silently on its trigger; `dual`/`lite` applies lite on its trigger and full when invoked by name.
- A skill with an outward or irreversible effect — pushing, posting, publishing, spending — runs `dual` and asks for the user's own words before the effect.
- The body states the skill's boundary: read-only, or exactly what it may mutate.

```markdown
---
name: <lowercase-hyphen-name>
description: >-
  <what it does and when to use it, with the trigger phrases a user would say>
metadata:
  invocation: auto | dual
  auto_scope: full | lite
---
```

A colon inside an unquoted description breaks the YAML — `description: Use when: ...` is a parse error. Use a block scalar (`>-`) for any description that carries a colon or a quote.

## 3. Body budget

- Keep core instructions in the body, under 500 lines and ~5000 tokens; move detail to `references/` files, each with an explicit load condition ("read X when Y"), never a bare "see references/".
- Keep references one level deep and focused: one topic per file.

## 4. Write for the agent

- Per line, ask: would the agent get this wrong without it? If no, cut it.
- One coherent unit: too narrow forces several skills to load with conflicting instructions; too broad will not trigger precisely.
- Calibrate prescriptiveness: freedom with an explanation where variation is fine, exact steps where fragility matters, defaults over menus, procedures over declarations.
- Give the agent what it lacks: gotchas for facts that defy reasonable assumptions, with each correction you made recorded here.
- Templates for every structured artifact: concrete structures pattern-match better than prose descriptions of a format.
- Checklists for ordered multi-step work, and a validation loop: do the work, run the check, fix, repeat until it passes.

## 5. Verify the skill

```bash
python3 scripts/validate_skill.py <skill-dir>
```

Checks the frontmatter contract, the body budget, and that every referenced file resolves. Read `references/scripts.md` when the skill needs to bundle executable code — it owns how a bundled script is written, referenced, and self-checked.

```markdown
- [ ] `name` matches its directory: short, lowercase, hyphenated
- [ ] `description` states what and when, with real trigger phrases, <= 1024 chars
- [ ] `metadata.invocation` and `metadata.auto_scope` set: `auto`/`full` for silent craft, `dual`/`lite` for a skill with options
- [ ] One coherent unit: it does not need a sibling skill to make sense
- [ ] Every line survives "would the agent get this wrong without it?"
- [ ] Body under 500 lines; detail moved to references/ with an explicit load condition
- [ ] A template for every structured artifact it produces
- [ ] The boundary stated: read-only, or exactly what it may mutate; an outward effect waits for the user's words
- [ ] No number, saving, or speedup asserted that the skill did not measure
- [ ] Gotchas only for facts that defy reasonable assumptions
- [ ] `scripts/validate_skill.py` passes on the finished skill
```

## 6. Optimize the description

Read `references/descriptions.md` when the description must trigger reliably on the right prompts and stop firing on the rest. It owns the eval-query design, the train/validation split, and the loop that revises the description.

The short form: write ~20 realistic queries labeled should-trigger and should-not-trigger, split them 60/40, measure the trigger rate, and revise from train failures only. `scripts/eval_triggers.py` runs them — `--all --budget 1200 --profile quick` sweeps every skill inside a 20-minute cap.

## 7. Evaluate the output

Read `references/evaluation.md` when a skill needs evidence that it produces good output. It owns test cases, the with/without comparison, assertions, grading, and the iteration loop.

The short form: run each case twice — with the skill and without — grade the assertions with concrete evidence, and read the transcripts for what to change. `scripts/aggregate_evals.py` turns the grading into a benchmark and the delta the skill buys.

## 8. In this setup

- Skills live at `skills/<name>/SKILL.md`; keep the set small, because a repeated workflow earns a skill and a one-off stays a prompt.
- A skill that ships a script ships its self-check beside it (`scripts/test_scripts.py`).

## Gotchas

- A trigger that overlaps another skill's trigger loads both, and their instructions fight — one skill, one trigger.
- A description that names only a tool never fires; describe the intent the user brings.
- A skill that fires on every prompt gets ignored the same as one that never fires — narrow the description, not the body.
- An exhaustive skill hurts more than it helps: the agent pursues instructions that do not apply to the task in front of it.
- A gotcha the agent cannot recognize the trigger for stays in the body, not in a reference file.
