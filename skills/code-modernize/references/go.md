# Go — read when the target is a Go module

The toolchain owns the catalog. Discover fixers with `go tool fix help`; fetch `https://go.dev/doc/go1.X` for the target version's release notes.

## Target

- Read the `go` directive in `go.mod`/`go.work`, and run `go version`.
- Fixers are gated by the file's effective Go version — the `go` directive or a `//go:build go1.X` constraint: a fixer newer than the target never fires. Bump the directive before targeting newer features. A bump is behavior-relevant: get approval, and first read the release notes' GODEBUG, ports, and removed-API sections — a bump can fail the build on removed GODEBUG keys pinned to old values in `go.mod` or `//go:debug`.
- Recent toolchains ship `go fix`. On an older toolchain, or for fixers newer than the toolchain's frozen copy, use the standalone modernize command below.

## Run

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
- Split the review burden by analyzer: `go fix -any ./...` then `go fix -any=false ./...`. `-NAME` / `-NAME=false` flags are the only suppression knobs; there is no per-file ignore.
- CI surface: golangci-lint's `modernize` linter and gopls diagnostics report the same opportunities without applying them.

## Verify

- `go build ./... && go vet ./... && go test ./...`. `go fix` removes unused imports in a final pass, but semantic conflicts between independent fixes can leave unused local variables (a compile error) and redundant residue (`m := 0` left above `m = max(a, b)`) — tidy these in review.
- Fixers can orphan helper functions (e.g. pointer-wrapper helpers once a `newexpr`-style fixer rewrites their calls): delete the now-unused ones unless they are stable published API — `go run golang.org/x/tools/cmd/deadcode@latest ./...` finds them.
- Recent `go test` runs the `stdversion` vet check by default: stdlib symbols newer than the file's effective Go version fail. Bump the directive or revert the suggestion; never ignore the hit.

## Manual pass

- Walk release-note deprecations the tool has no fixer for: crypto API migrations, stdlib absorbing popular `x/` and third-party packages, `net/http` field replacements.
- Judgment-call migrations (third-party logger swap, JSON library semantics, dependency swaps) are behavior-relevant: `INTENT:` line, verify against real payloads and tests, approval.
- Renames go through gopls rename, not grep/sed.
- Prioritize: safety/correctness (deprecated crypto, path traversal, loop-variable capture) → readability (modern syntax, stdlib helpers) → gradual (logging, iterators, tooling).
- For your own deprecated APIs, annotate the replacement wrapper with `//go:fix inline` — `go fix` then migrates every call site automatically.