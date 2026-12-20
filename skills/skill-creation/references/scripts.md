# Scripts — read when a skill bundles executable code the agent runs

Two shapes: a one-off command the agent already has, and a bundled script for logic the agent would otherwise reinvent each run. This file owns how a bundled script is written and referenced; `skill-creation` (SKILL.md §7) owns when to bundle one.

## 1. One-off commands first

When an installed tool already does the job, reference it directly — no `scripts/` directory. Pin the version so behavior holds over time, and state prerequisites in the body.

```bash
uvx ruff@0.8.0 check .        # isolated Python env, aggressive cache
npx eslint@9 --fix .          # ships with Node.js, downloads on demand
go run golang.org/x/tools/cmd/goimports@v0.28.0 .
bunx eslint@9 --fix .         # Bun's npx
deno run npm:eslint@9 -- --fix .
pipx run 'black==24.10.0' .
```

Pin versions. State the runtime requirement (and the `compatibility` frontmatter field when it is a runtime-level requirement) rather than assuming the agent's environment.

Move to a bundled script when the command grows complex enough that getting it right on the first try is doubtful — a tested script beats a long command line.

## 2. Referencing a bundled script

Use paths relative to the skill directory root — the agent resolves them from there.

```markdown
## Available scripts

- **`scripts/validate_skill.py`** — Validates a skill directory against the spec
- **`scripts/aggregate_evals.py`** — Aggregates eval grading into a benchmark

## Workflow

1. Validate the skill:
   ```bash
   python3 scripts/validate_skill.py <skill-dir>
   ```
```

List the scripts so the agent knows they exist. Same convention for `references/*.md` and `assets/`.

## 3. Self-contained scripts

A bundled script declares its own dependencies inline, so the agent runs it with one command — no manifest, no install step.

**Python** — PEP 723 inline metadata, run with `uv run`:

```python
# /// script
# dependencies = ["beautifulsoup4>=4.12,<5"]
# ///
from bs4 import BeautifulSoup
```

```bash
uv run scripts/extract.py
```

Pin with PEP 508 specifiers, set `requires-python`, and use `uv lock --script` for a reproducible lockfile.

**Deno** — `npm:`/`jsr:` specifiers make every script self-contained; run with `deno run scripts/extract.ts`. Packages with native addons may not work.

**Bun** — auto-installs missing packages when no `node_modules` exists up the tree; pin the version in the import path; run with `bun run scripts/extract.ts`.

**Ruby** — `bundler/inline` declares gems inline; run with `ruby scripts/extract.rb`. Pin versions; no lockfile exists.

## 4. Designing a script for agentic use

The agent reads stdout and stderr to decide what to do next. These choices make the difference between a script the agent uses and one it works around.

**Never block on input.** Agents run in non-interactive shells; a prompt for a value hangs forever. Take every input from flags, env, or stdin, and fail with guidance instead:

```
Error: --env is required. Options: development, staging, production.
Usage: python scripts/deploy.py --env staging --tag v1.2.3
```

**Document the interface in `--help`.** It is the primary way the agent learns the script:

```
Usage: scripts/process.py [OPTIONS] INPUT_FILE

Process input data and produce a summary report.

Options:
  --format FORMAT    Output format: json, csv, table (default: json)
  --output FILE      Write output to FILE instead of stdout
  --verbose          Print progress to stderr

Examples:
  scripts/process.py data.csv
  scripts/process.py --format csv --output report.csv data.csv
```

Keep it concise — this output enters the agent's context alongside everything else.

**Write error messages that shape the next attempt.** Say what went wrong, what was expected, what to try:

```
Error: --format must be one of: json, csv, table.
       Received: "xml"
```

**Prefer structured output.** JSON/CSV/TSV over free-form text; structured data is consumable by the agent and by `jq`, `cut`, `awk`, so the script composes into pipelines. Send data to stdout and diagnostics to stderr — the agent gets clean parseable output and still sees warnings.

**Also worth it:**

- *Idempotency* — the agent may retry; "create if not exists" beats "fail on duplicate".
- *Input constraints* — reject ambiguous input with a clear error instead of guessing; enums and closed sets.
- *Dry-run* — a `--dry-run` flag previews a destructive or stateful operation.
- *Exit codes* — distinct codes per failure type (not found, invalid arguments, auth failure), documented in `--help` so the agent knows what each means.
- *Safe defaults* — destructive operations take an explicit `--confirm`/`--force`.
- *Predictable output size* — harnesses truncate tool output past a threshold (often 10-30K chars), losing critical information. Default to a summary, support `--offset`, or require `--output FILE` for large results.

## 5. When to bundle a script

Compare execution traces across eval runs. If the agent independently rebuilds the same logic each time — parsing a format, building a chart, validating output — that logic is a script that should exist once, tested, in `scripts/`.

A script earns its place when it is reused across runs and its correctness matters. A one-off command with three flags does not need a file.

## 6. Verify the script

A bundled script is code an agent will run unattended: it needs its own check. Keep one runnable self-check beside it — an assert-based script or a small test file, no framework — and run it after every edit.

The bundled scripts in this skill follow that rule: `scripts/test_scripts.py` covers them.

```bash
python3 scripts/test_scripts.py
```

## Gotchas

- A script that prompts for input hangs the agent run.
- Help text written for a human, with the interface buried, makes the agent guess flags.
- stdout carrying diagnostics forces the agent to parse prose; keep the two streams separate.
- A script whose output grows unbounded gets truncated by the harness, and the missing tail is where the answer was.
- A script with no self-check is code nobody runs until the agent runs it for real.
