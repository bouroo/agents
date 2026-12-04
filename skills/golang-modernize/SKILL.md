---
name: golang-modernize
description: Use when modernizing Go code to current language and stdlib idioms — "modernize this Go code", "run go fix", "upgrade to Go 1.X", old-style patterns (interface{}, 3-clause loops, sort.Slice), or a deprecation warning. Toolchain-driven, so it stays fresh across Go releases. Not for structural refactors or behavior-changing features (→ refactor skill).
---

# Modernize Go Code

The toolchain owns the catalog; this skill owns only the procedure. Never hardcode or recall analyzer lists, version tables, or before/after pairs — they rot every release (Go 1.27 renamed `waitgroup` to `waitgroupgo` and dropped `fmtappendf`). Discover fixers with `go tool fix help`; fetch `https://go.dev/doc/go1.X` for the target version's release notes. That delegation is what keeps this skill fresh as Go updates.

## 1. Modes

- **Inline** (developer is working on something else): modernize only the file or feature in scope. Note other opportunities with their benefit and let the developer schedule them — a broad sweep buries their change under unreviewable churn.
- **Full sweep** (explicit request, CI, or after a Go toolchain upgrade — the recommended cadence): whole module, from a clean git state or an isolated worktree, so the diff contains only tool edits.

## 2. Establish the target

- Read the `go` directive in `go.mod`/`go.work`, and run `go version`.
- Fixers are gated by the file's effective Go version — the `go` directive in `go.mod` or a `//go:build go1.X` constraint on the file: at `go 1.21` the `rangeint` fixer (Go 1.22) never fires. Bump the directive before targeting newer features. A bump is behavior-relevant: get approval, and first read the release notes' GODEBUG, ports, and removed-API sections — Go 1.27+ fails the build on removed GODEBUG keys pinned to old values (e.g. `asynctimerchan=1` in `go.mod` or `//go:debug`).
- Toolchain ≥ 1.26: use `go fix`. Older toolchain, or fixers newer than the toolchain's frozen copy: use the standalone modernize command below.

## 3. Run the fixers

```sh
go tool fix help              # discover the roster — never assume names
go tool fix help <name>       # one fixer's full documentation
go fix -diff ./...            # preview as a unified diff
go fix ./...                  # apply silently; skips generated files
```

- Standalone, for fixers added since the toolchain froze (continuously updated, larger roster, but "not an officially supported interface" — review its diff harder):
  `go run golang.org/x/tools/go/analysis/passes/modernize/cmd/modernize@latest -fix ./...`
  There is no `go modernize` subcommand, and the old `gopls/internal/...` path is pre-publication.
  `@latest` inherits x/tools' own minimum Go, which can exceed the project's toolchain: `GOTOOLCHAIN=local` refuses the run, `auto` silently downloads a newer toolchain. Check with `go list -m -json golang.org/x/tools@latest` (`GoVersion` field); pin an older x/tools version or upgrade the toolchain.
- Re-run until a fixed point — one fix can enable another; twice is usually enough. Conflicting-fix warnings also mean re-run.
- Split the review burden by analyzer: `go fix -any ./...` then `go fix -any=false ./...`. `-NAME` / `-NAME=false` flags are the only suppression knobs; there is no per-file ignore.
- One run analyzes one build configuration. Repeat for each GOOS/GOARCH/build-tag variant the project ships.
- Generated files are skipped by design — fix the generator, not its output.
- CI surface: golangci-lint's `modernize` linter and gopls diagnostics report the same opportunities without applying them.

## 4. Verify

- Run `go build ./... && go vet ./... && go test ./...`. `go fix` removes unused imports in a final pass, but semantic conflicts between independent fixes can leave unused local variables (a compile error) and redundant residue (`m := 0` left above `m = max(a, b)`) — tidy these in review.
- Fixers can orphan helper functions (e.g. `newInt`-style pointer wrappers once `newexpr` rewrites their calls): delete the now-unused ones unless they are stable published API — `go run golang.org/x/tools/cmd/deadcode@latest ./...` finds them.
- Go 1.27+ `go test` runs the `stdversion` vet check by default: stdlib symbols newer than the file's effective Go version fail. Bump the directive or revert the suggestion; never ignore the hit.
- Read the diff for lost comments: a loop replaced by a call discards the comments inside it. Restore the ones that carry intent.
- Behavior must be unchanged. A fix that changes behavior is a tool bug — revert that hunk and report it upstream.

## 5. Manual pass — what no fixer covers

`go fix` reporting nothing does not mean the code is modern: coverage is partial and curated. Some rewrites are deliberately excluded because they can change behavior (nil-vs-empty slice semantics, benchmark distortion) — never hand-apply an excluded rewrite.

- Fetch the target version's release notes and walk deprecations the tool has no fixer for: crypto API migrations, stdlib absorbing popular `x/` and third-party packages, `net/http` field replacements.
- Judgment-call migrations (third-party logger → `slog`, `encoding/json` v2 semantics, dependency swaps) are behavior-relevant: state the `INTENT:` line, verify against real payloads and tests, get approval — not a mechanical sweep.
- Renames and deprecated-API replacements go through language-aware tooling (gopls rename), not grep/sed sweeps that miss call sites.
- Prioritize: safety and correctness (loop-variable copies, `math/rand/v2`, `os.Root` for user-supplied paths, `govulncheck`, deprecated crypto) → readability (`any`, `min`/`max`, `slices`/`maps`, range-over-int) → gradual (slog, iterators, tooling/PGO).
- For your own deprecated APIs, annotate the replacement wrapper with `//go:fix inline` — `go fix` then migrates every call site automatically.

## 6. Report

- Hand over the diff plus evidence (commands and their output), opportunities noted but not applied, and every skipped step named.