# Descriptions — read when a skill's `description` needs to trigger on the right prompts

The `description` field carries the entire burden of triggering: at startup the agent loads only `name` and `description` for every skill, and reads the body only when the description says the task is relevant. This file owns the description procedure; `skill-creation` (SKILL.md §2, §8) owns the contract the description must satisfy.

## 1. How triggering works

Agents load skills progressively: metadata (~100 tokens) at startup, the body (<5000 tokens) on activation, references and scripts only when the task asks for them.

Two consequences shape the description:

- Agents consult skills for work that needs knowledge beyond their own — an unfamiliar API, a domain workflow, an uncommon format. A one-step request the agent can already handle never triggers a skill, however perfect the description.
- The description is compared against the user's intent, not against the skill's implementation. It must name the situation the user is in.

## 2. Writing the description

- Imperative: "Use this skill when…", not "This skill does…". The agent is deciding whether to act, so tell it when to act.
- User intent, not internals: describe what the user wants done, not how the skill works internally.
- Pushy: list the contexts where it applies, including where the user never names the domain — "even if they don't say 'CSV'".
- Concise: a short paragraph. The spec caps `description` at 1024 characters; every skill in the set pays for every other skill's description.
- Concrete triggers: real phrases a user would type. "run go fix / ruff / clippy" beats "modernize code".
- Boundaries: say what the skill does not cover, and point at the sibling that does. An over-broad description fires a skill whose instructions fight the ones already loaded.

Check the length before shipping: `python3 scripts/validate_skill.py <skill-dir>` fails the skill when the description leaves the 40..1024 range.

## 3. Eval queries

A trigger eval is a list of realistic prompts labeled with whether the skill should fire.

```json
{
  "queries": [
    { "query": "run go fix on this module and see what it changes", "should_trigger": true, "split": "train" },
    { "query": "add a retry to this HTTP client", "should_trigger": false, "split": "train" }
  ]
}
```

Aim for ~20 queries: 8-10 that should trigger, 8-10 that should not. Split them ~60% train / ~40% validation and keep the split fixed across iterations.

**Should-trigger queries** vary along four axes — phrasing (formal, casual, typos), explicitness (names the domain or not), detail (terse vs. file paths and backstory), complexity (one step vs. a multi-step chain where the relevant part is buried). The valuable ones are the ones where the connection is not obvious from the query alone.

**Should-not-trigger queries** should be near-misses: shared keywords, different need. "I need to update the formulas in my Excel budget spreadsheet" tests a CSV-analysis skill's precision far better than "what's the weather today". A keyword-free negative tests nothing.

Real prompts carry file paths, personal context ("my manager asked me to…"), column names, abbreviations, and typos. Generic prompts ("process this data") test nothing.

## 4. The optimization loop

1. Evaluate the current description on both splits.
2. Read train failures only — should-trigger misses mean the description is too narrow; should-not-trigger hits mean it is too broad. Never look at validation results while deciding what to change.
3. Revise for the general case: name the category the failed query represents, never its specific keywords. If several rounds stall, change the description's structure, not its wording.
4. Repeat until train passes or stops improving.
5. Pick the iteration with the best **validation** pass rate — the best description is often not the last one; a later one may have overfit the train split.
6. Five iterations is usually enough. If nothing improves, suspect the queries: too easy, too hard, or mislabeled.

## 5. Running the loop

`scripts/eval_triggers.py` runs the queries and reports the trigger rate per query:

```bash
# one skill, quick preset
python3 scripts/eval_triggers.py --skill code-modernize \
  --queries evals/trigger_queries.json --profile quick

# every skill, one shared wall-clock budget
python3 scripts/eval_triggers.py --all --skills-root ../skills \
  --profile quick --budget 1500 --cwd /path/to/scratch/repo
```

The command template (`--cmd`) must contain `{query}`; the script parses the client's transcript for a Skill call naming the skill, and stops the run the moment it sees one — the outcome is already known. Replace it with whatever your client provides: most clients expose a JSON or JSONL transcript, some a verbose log.

A query passes when its trigger rate is above the threshold (0.5 default) for a should-trigger query, and at or below it for a should-not-trigger query. Model behavior is nondeterministic, so run each query more than once.

Exit 0 when every query passes.

## 6. Keeping the sweep inside a time budget

A full sweep is slow because each run is a real agent session. Four levers, measured on this repo's client:

| Lever | Measured effect | What it costs |
| --- | --- | --- |
| Turn budget | one query: 8 turns 201s → 4 turns 42s | none — 4 turns still triggered 4 of 5 skills |
| Query count | the preset trims the set and keeps the positive/negative mix | fewer samples |
| Runs per query | 3 runs is the minimum for a rate above 0.5 | more client sessions |
| Concurrency | 6 clients at once: 50s wall | past 6 the backend degrades and runs come back empty — a degraded run scores as a miss |

Measured sweep times for all seven skills, `--profile quick`, 6 clients, `--budget 1200`:

| Profile | Queries × runs | Wall time (measured) |
| --- | --- | --- |
| `quick` | 8 × 3 | ~18 min for all seven skills |
| `standard` | 12 × 3 | ~27 min |
| `full` | every query × 3 | budget-bound |

`quick` is the one that fits a half-hour slot. `standard` lands just inside it; `full` needs `--budget` and reports what it could not finish.

The budget is shared fairly: each skill gets the remaining time divided by the skills still to run, so a slow skill cannot eat the whole sweep and leave the rest unmeasured. A query cut short by the budget is reported as incomplete, not as a failure.

Rules the script already enforces:

- Concurrency is capped across the whole sweep (`--jobs`), never nested per query. Nested pools multiply the load.
- `--budget` is a wall-clock cap shared across every skill. Work still in flight when it expires is dropped, and the affected query is reported as incomplete, not as a pass.
- `--profile` trims the query set and sets the run count: `quick` = 8 queries / 3 runs, `standard` = 12 / 3, `full` = every query / 3.
- Each skill runs in its own scratch repo, seeded with a small sample project. Without one the agent has no code to read, never classifies the work, and the skill never fires — a harness failure that reads as a description failure.

Pick the profile by the question. `quick` answers "does it still fire at all"; `full` answers "does it fire often enough" and needs the time. When a sweep must fit a fixed window, use `--all --budget` and read the incomplete queries as unknown, not as failures.

## 7. Reading the misses

A run that did not invoke the skill is evidence, not a failed test. The usual cause is not the wording: the agent read the code, saw the situation, and only then decided what kind of work it was. When that happens, the fix is to name the trigger the way the agent needed it — "use it even when the mess only shows up after reading the code" — because the trigger that needs the repo is the one the agent cannot recognize from the prompt alone.

A miss with no Skill call at all in the transcript is a different problem: the client was overloaded, or the turn budget ran out before the agent got there. Check the transcript before changing the description, or you will rewrite wording that was never the problem.

## 8. Applying the result

1. Write the winning description into the frontmatter.
2. Re-run `scripts/validate_skill.py` for the length limit.
3. Sanity-check with 5-10 fresh queries — positive and negative — that were never part of the optimization. Queries held out of both splits give the honest answer on whether the description generalizes.

## Gotchas

- A description that names only a tool never fires; describe the situation the user is in.
- A description that fires on everything gets ignored exactly like one that never fires.
- Two skills whose descriptions overlap both load, and their instructions fight. One skill, one trigger.
- Adding the words from a failed query is overfitting, not fixing: the next phrasing fails the same way.
