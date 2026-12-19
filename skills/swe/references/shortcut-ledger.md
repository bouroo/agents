# Shortcut Ledger — read when the task is to find, list, or audit the deliberate shortcuts left in a repo

A `shortcut:` marker (skills/swe/SKILL.md §3) names a deferral: what was simplified, the ceiling it holds to, and the trigger that revisits it. This file harvests those markers into one ledger so a deferral cannot quietly become permanent. Read-only: it reports, it never edits.

## 1. Scan

Grep the comment markers, skipping `.git` and the paths the repo's own ignore files exclude — dependencies, build output, caches, in any stack:

```bash
git grep --no-index --exclude-standard -nE '(#|//|/\*|<!--|;) ?(shortcut|ponytail):'
```

`--exclude-standard` honors the root `.gitignore`. A nested ignore file inside a subdirectory is not read, so a path excluded only there still matches — drop it by hand when the row set includes it.

Add the stack's other comment prefixes when it uses them (`--` for SQL, `%` for LaTeX). A repo that names its own marker greps that word instead.

Two filters keep prose out of the ledger:

- The comment prefix anchors the match, so a line that merely mentions the convention stays out.
- A hit that is not a deferral — a note about a keyboard shortcut, a license header — is not a row.

## 2. One row per marker

Group the rows by file, one line each:

`<file>:<line> — <what was simplified>. Ceiling: <the limit named>. Upgrade: <the trigger to revisit>.`

Pull the ceiling and the trigger straight from the comment; do not infer them. The marker convention is `shortcut: <ceiling>, <when to upgrade>` — one form everywhere.

## 3. Flag the rot

A marker that names no upgrade path rots silently — the deferral outlives the reason it was made. Tag it `no-trigger` and list those rows first: a marker without a trigger is the one most likely to be copied onward as the pattern.

## 4. Output

```
shortcut ledger

src/parser/legacy.py:42 — accepts the v1 payload shape. Ceiling: v1 payloads under 10k rows. Upgrade: v1 clients reach zero.
src/export/csv.py:88 — builds the whole file in memory. Ceiling: files under 10MB. Upgrade: a customer exports over 10MB. no-trigger

2 markers, 1 no trigger.
```

The tag sits at the end of the row, bare and without brackets, so the rows stay greppable.

Owner per row comes from `git blame -L<line>,<line>`.

Nothing found: `No shortcut debt. Clean ledger.`

## 5. Boundaries

- Read-only. It changes no code and no marker.
- Persisting the ledger is a separate, explicit step: ask first, then write the file (`SHORTCUT-DEBT.md`).
- A marker is a decision, not a defect. The ledger reports it; only the expected load crossing the ceiling makes it a finding, and that call belongs to the `review` skill.
