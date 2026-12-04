# Rust — read when the target is a Cargo project

Editions and clippy lints evolve per release. Discover lints at the clippy lint list (rust-lang.github.io/rust-clippy/master/) and edition changes at doc.rust-lang.org/edition-guide/ — never hardcode the roster.

## Target

- `edition` and `rust-version` (MSRV) in Cargo.toml; `cargo --version`, `rustc --version`. Clippy lints are gated by `rust-version`.

## Run

- Edition migration is two-step: `cargo fix --edition` (on the current edition, prepares code) → bump `edition` in Cargo.toml → `cargo fix --edition-idioms` (idiom lints). Needs a clean VCS or `--allow-dirty`/`--allow-staged`.
- `cargo clippy --fix --allow-dirty --allow-staged` applies machine-applicable suggestions only; `MaybeIncorrect` suggestions need manual review.
- `cargo fix --broken-code` edits code that already fails to compile, so the build gate cannot validate it — behavior-relevant: require `INTENT:` + diff review + approval, and only after understanding the breakage, never as a routine fix for compile errors.

## Verify

- `cargo build && cargo clippy --all-targets && cargo test`. Re-run to a fixed point.

## Manual pass

- Edition-guide idiom changes no fixer covers, deprecated std APIs, and dependency swaps are behavior-relevant (`INTENT:` + approval).