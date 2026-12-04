# Python — read when the target is a Python project

Ruff reimplements pyupgrade under the `UP` prefix; the rule set and default target rot across releases. Discover with `ruff rule <CODE>` and the rules index (docs.astral.sh/ruff/rules); fetch the target interpreter's "What's New" for deprecations.

## Target

- `requires-python` in pyproject.toml is the runtime floor. Ruff's `target-version` (pyproject `[tool.ruff]` / ruff.toml) gates UP rewrites; it infers from `requires-python`, else falls back to a default that may exceed your runtime — set it explicitly.
- `ruff check --show-settings <file>` shows the resolved config and active rules.

## Run

```sh
ruff check --select UP,F401 --diff .   # preview; F401 drops imports orphaned by UP rewrites
ruff check --select UP,F401 --fix .    # apply safe fixes
ruff check --fix --unsafe-fixes .      # behavior-relevant — INTENT + review + approval first
```

- Safe by default; `--unsafe-fixes` can change runtime behavior or drop comments (e.g. `%`-format → f-string). `--show-fixes` lists what was applied.
- `ruff format` is formatting, not modernization — keep it a separate commit.
- Django: `django-upgrade --target-version X.Y` rewrites deprecations; it does not recurse — pipe `git ls-files '*.py'` into it; `--check` writes nothing. Some fixers alter models: test for pending migrations.
- Python 2→3: `2to3`/lib2to3 were removed from recent Python — run that step on an older interpreter that still ships it, then Ruff.
- Custom/pattern rewrites no rule covers: LibCST codemods preserve formatting and comments.

## Verify

- Project tests + type check (mypy/pyright); `ruff check` clean. Re-run to a fixed point.

## Manual pass

- Release-note deprecations and removed stdlib modules no fixer covers; naive→aware datetime and dependency swaps are judgment calls (`INTENT:` + approval).