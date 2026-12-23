# coder-agents

A lean shared setup for autonomous coding agents — agnostic of programming languages, agent frameworks, and host tools. One entry point ([`AGENTS.md`](AGENTS.md)) carries the working loop and four decision-point gates; seven skills load on demand.

## How it works

- **One source of truth.** `AGENTS.md` holds the doctrine: intake, the work loop, checks, parallelism, memory discipline, sessions, unattended runs. Host-specific files (e.g. `CLAUDE.md`) just point at it.
- **Four forced lines at decision points.** `ASK:` before the first edit, `INTENT:` before a behavior-changing edit, `AUTH:` before any outward/irreversible effect, `OWED:` closing every report.
- **Skills load on demand.** Names and triggers live in the entry point; bodies load only when the trigger holds, so procedures stay out of the always-loaded context. `swe` applies automatically and silently; the rest run in lite scope on their trigger and ask for their options when invoked by name.
- **Scope precedence.** Organization → project → personal: the closest instruction file wins on conflict.

## Methodology

Every request runs the same loop, with the four gates forced at their decision points:

```mermaid
flowchart TD
    REQ["Request"] --> ASK["ASK: pin goal / context / constraints / done-when"]
    ASK --> CLS{"§1 Intake — classify"}
    CLS -->|question| ANS["Diagnose & answer; change nothing"]
    CLS -->|trivial| TRV["Do it + one obvious check"]
    CLS -->|"ambiguous / irreversible / plan asked"| PLN["plan-first: interview → plan artifact → stop for approval"]
    CLS -->|task| DEF["Define done as a named check"]
    PLN -->|approved| DEF
    DEF --> EVD["Gather evidence from primary sources"]
    EVD --> REC["Commit to one recommendation"]
    REC --> INT["INTENT: code does X / check expects Y / spec says Z"]
    INT --> EDT["Smallest correct change (swe craft applies)"]
    EDT --> AUT{"Outward / irreversible effect?"}
    AUT -->|yes| ATH["AUTH: quote the user's authorization — else stop and ask"]
    AUT -->|no| VER["verification: run checks, read outputs (§3)"]
    ATH --> VER
    VER -->|"fail — bounded, ≤ 3 cycles"| EDT
    VER -->|pass| REV["review: diff vs spec, one verdict"]
    REV --> OWD["OWED: outcome first, caveats, every skipped step named"]
    ANS --> OWD
    TRV --> OWD
```

`refactor`, `skill-creation`, and `code-modernize` load on their own triggers: behavior-frozen restructuring (including speeding up a measured hot path without breaking public interfaces, and moving code to the layer it belongs in), capturing a repeated workflow as a skill, and modernizing code in any popular language through the ecosystem's own fixers.

## Architecture

One repo is the source of truth; the installer symlinks it into each host, and skill bodies load only when a trigger holds:

```mermaid
flowchart LR
    subgraph repo["this repo — one source of truth"]
        AG["AGENTS.md<br/>doctrine + four gates"]
        SK["skills/<br/>seven on-demand skills"]
    end
    INST["scripts/install.sh<br/>HOSTS table"]
    AG -->|"symlink, renamed per host"| INST
    SK -->|whole-dir symlink| INST
    INST --> H1["claude · ~/.claude"]
    INST --> H2["gemini · ~/.gemini"]
    INST --> H3["kilo · ~/.config/kilo"]
    INST --> H4["codex · qwen · opencode · …"]
    H1 & H2 & H3 & H4 -->|trigger holds| LOAD["skill body loads on demand"]
```

## Repository layout

```
AGENTS.md                  # the entry point (doctrine)
CLAUDE.md                  # pointer: @AGENTS.md
skills/                    # on-demand skills, one directory each
  plan-first/  verification/  review/  refactor/  skill-creation/  swe/  code-modernize/
  refactor/references/     # deep procedure loaded on demand (performance, structure)
  review/references/       # OWASP ASVS checklist for the security pass
  swe/references/          # performance catalog, shortcut ledger
  verification/references/ # measured-impact rules
  skill-creation/references/  # description, evaluation, and script procedures
  skill-creation/scripts/   # validator, trigger eval, eval aggregator (+ self-check)
  */evals/                 # trigger queries and output evals per skill
scripts/install.sh         # host-aware installer (the only host-specific code)
.claude-plugin/            # Claude Code plugin + marketplace manifests
.cursor-plugin/            # Cursor plugin + marketplace manifests
.minimax-plugin/           # MiniMax plugin manifest
gemini-extension.json      # Gemini CLI extension manifest
```

## Skills

| Skill | Trigger |
| --- | --- |
| `plan-first` | Scope is ambiguous, an action is irreversible or outward-facing, or a plan was requested. Interviews the user, writes the plan artifact, stops for approval. |
| `verification` | Before claiming work done, or judging any completion claim. Two modes — judge a completion report, or bring a working tree green — always by running checks and reading outputs. A security finding names what the code must satisfy, not the scanner's rule id. |
| `review` | A diff is written and someone must decide whether it merges. Read-only judgment by severity, one verdict; a security finding names the OWASP ASVS requirement it breaks, and the level in the standard sets the severity; trusts the author's evidence (re-running claims is `verification`). |
| `refactor` | Behavior-preserving restructuring of correct-but-unclear, unsafe, or slow code; performance work only after correctness is proven. Also covers finding the bottleneck behind a slow path (telemetry → profile → trace → benchmark → load test), speeding up a measured hot path without breaking public interfaces (profile, freeze the surface, replay recorded calls, swap reversibly), and moving code to the layer it belongs in (dependency direction, layout variants, executable gate). Not for new features. |
| `skill-creation` | Creating a new skill or revising an existing one after real runs expose gaps. |
| `swe` | Craft best practices for writing/reviewing/refactoring code in any language: clarity, errors, security, resources, concurrency, tests, idiom currency, and unslopping AI-generated code/text/UI. Carries the performance technique catalog (allocations, layout, concurrency, I/O) applied to a measured hot path. |
| `code-modernize` | Modernizing code to current idioms in any popular language — "run go fix / ruff / clippy / clang-tidy / rubocop / rector / OpenRewrite", a language-version upgrade, old-style patterns, deprecation warnings. Toolchain-driven, so it stays fresh across releases. Not for structural refactors. |

Two invocation modes, declared per skill in `metadata.invocation`:

| Mode | Behavior |
| --- | --- |
| `auto` + `full` | The skill applies on its trigger, silently — `swe` is the only one. |
| `dual` + `lite` | On its trigger the skill runs in lite scope: the smallest safe subset of its work, no questions. Invoked by name it confirms its options and runs at full scope. |

Lite scope means: no behavior-changing action, no scope wider than the trigger, no check that mutates the repo or reaches outside it.

## Install

### Script (any supported host)

```sh
git clone https://github.com/bouroo/agents.git
cd agents
./scripts/install.sh detect     # show compatible tools found on this machine
./scripts/install.sh install    # install into every detected tool
```

The installer symlinks `AGENTS.md` (renamed per host) and the whole `skills/` directory into the host's config dir, so `git pull` in this repo updates every tool — new skills included. If a host's `skills/` holds foreign entries, per-skill links are used instead so nothing is shadowed (new skills then need an install re-run). Real files are never clobbered.

| Command | Effect |
| --- | --- |
| `detect` | List detected tools |
| `list` | List every supported tool |
| `install [<code>...]` | Install (default: all detected tools) |
| `uninstall [<code>...]` | Remove installed symlinks (real files need `--force`) |
| `status` | State of every artifact on every tool |

Options: `--all` (include undetected tools), `--copy` (copy instead of symlink), `--force` (replace foreign links / refresh copies), `--dry-run`.

Supported hosts: `gemini`, `codex`, `claude`, `qwen`, `opencode`, `kilo`, `openclaw`, `hermes`, `pi`, `omp`, `minimax` (Antigravity shares the Gemini config dir). Adding a harness is one line in the script's `HOSTS` table.

### Plugin / extension

- **Claude Code:** `/plugin marketplace add bouroo/agents`, then `/plugin install coder-agents@bouroo-agents`
- **Gemini CLI:** `gemini extensions install https://github.com/bouroo/agents`
- **Cursor / MiniMax:** manifests ship in `.cursor-plugin/` and `.minimax-plugin/`

## Skill checks

The skills carry their own checks, so a change to one is verifiable before it ships:

```sh
python3 skills/skill-creation/scripts/validate_skill.py skills/*/   # spec + repo contract
python3 skills/skill-creation/scripts/test_scripts.py               # script self-check
```

Trigger behavior is measured, not asserted. Each skill ships `evals/trigger_queries.json` (labeled should-trigger and should-not-trigger prompts, split into train and validation) and `evals/evals.json` (prompts with expected output and assertions). `skills/skill-creation/scripts/eval_triggers.py` runs the queries against a live client and reports the trigger rate; `skills/skill-creation/scripts/aggregate_evals.py` turns per-case grading into a benchmark and the delta the skill buys.

```sh
# every skill, one wall-clock budget, ~18 min for the quick profile
python3 skills/skill-creation/scripts/eval_triggers.py --all --skills-root skills \
  --profile quick --budget 900 --cwd /tmp/scratch

# one skill
python3 skills/skill-creation/scripts/eval_triggers.py --skill review \
  --queries skills/review/evals/trigger_queries.json --profile quick
```

`--profile` is `quick` (8 queries × 3 runs), `standard` (12 × 3), or `full` (every query × 3). `--budget` caps the wall clock; queries still running when it expires are reported as incomplete rather than as failures.

## License

[Apache-2.0](LICENSE.md)
