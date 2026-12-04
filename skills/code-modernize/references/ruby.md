# Ruby — read when the target is a Ruby project

RuboCop cops and their safety annotations change per release. Discover with `rubocop --show-cops` / `rubocop --explain COP` and docs.rubocop.org — never hardcode the cop list.

## Target

- `AllCops: TargetRubyVersion` in .rubocop.yml; if unset, RuboCop infers from the gemspec, `.ruby-version`, mise.toml, `.tool-versions`, or Gemfile.lock. Version-gated cops only fire at or above the target.

## Run

```sh
rubocop --diff        # preview; non-zero exit when a patch exists
rubocop -a            # safe autocorrect only
rubocop -A            # includes unsafe — behavior-relevant, INTENT + review + approval
rubocop -x            # layout only, never logic
```

- A safe cop can still have an unsafe autocorrect: adding `# frozen_string_literal: true` breaks `str << 'x'` (needs `+'x'`). `-a` skips unsafe autocorrects; `-A` applies them.
- `--changed[=REV]` limits a run to files git reports changed — use it for inline mode.
- Gradual adoption: `--auto-gen-config` writes .rubocop_todo.yml; `--disable-uncorrectable` adds todo comments for what could not be fixed.

## Verify

- Project test suite (rspec/minitest) + `rubocop` clean. Re-run to a fixed point.

## Manual pass

- Ruby release-note deprecations and Rails upgrade guides no cop covers; dependency swaps are judgment calls (`INTENT:` + approval).