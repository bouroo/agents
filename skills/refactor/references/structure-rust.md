# Rust project structure — read when the target is a Cargo project and the layout is in question

This file instantiates the language-neutral structure rules in [structure.md](structure.md) for Rust. Layer names, dependency direction, layout variants, and migration rules come from that file; read it first, then apply the crate and module spelling, the trait port rules, and the executable gate below.

## Canonical layout

Cargo has no package-level visibility, so the layer split is expressed as modules inside a crate and, where the compile-time boundary is wanted, as separate workspace members. The tree is the `feature slice` variant: one crate per bounded feature, one module per layer, one file per operation.

```
<workspace>/
├── Cargo.toml                      # [workspace] members and shared dependency versions
├── crates/
│   ├── domain/                     # optional extracted member: zero dependencies
│   │   ├── Cargo.toml              # [dependencies] stays empty
│   │   └── src/lib.rs
│   ├── shared/                     # cross-feature DTOs, error catalog, response envelope
│   │   └── src/lib.rs
│   └── cart/                       # one crate per bounded feature
│       ├── Cargo.toml              # crate manifest: dependencies, dev-dependencies
│       ├── src/
│       │   ├── lib.rs              # crate root: declares modules, exposes the public surface
│       │   ├── domain/
│       │   │   ├── mod.rs          # module root, not a type
│       │   │   ├── cart.rs         # Cart entity
│       │   │   ├── money.rs        # Money value object
│       │   │   └── error.rs        # domain errors as enum variants
│       │   ├── ports/
│       │   │   ├── mod.rs
│       │   │   └── cart_repository.rs   # one trait per downstream system
│       │   ├── usecase/
│       │   │   ├── mod.rs
│       │   │   └── create_cart.rs       # one operation per file
│       │   ├── adapters/
│       │   │   ├── mod.rs
│       │   │   ├── inbound/
│       │   │   │   └── http.rs          # driving adapter: HTTP handler
│       │   │   └── postgres.rs          # driven adapter: implements CartRepository
│       │   └── bin/
│       │       └── cart.rs              # composition root: build adapters, wire usecases, serve
│       └── tests/
│           └── architecture.rs          # the gate over cargo metadata
```

`src/bin/<service>.rs` is a separate binary target in the same crate: Cargo compiles it against the crate's library, so `main` can construct adapters that the layers never name. When the service grows a second entry point, keep both binaries in `src/bin/` and move wiring into a function the binaries call.

Single-crate alternative: the same layers as modules in one crate, with `crate::` paths instead of inter-crate dependencies and `pub(crate)` on the items each layer must share. Visibility alone then carries the dependency rule, and the rule is enforced by review rather than by the compiler. See [structure-variants.md](structure-variants.md) for the other three variants and their audit checklist.

## Layer mapping

| Layer | Rust location |
| --- | --- |
| `domain` | `crates/<service>/src/domain`, or a `domain` crate when the boundary must be a compile error |
| `port` | `crates/<service>/src/ports` |
| `usecase` | `crates/<service>/src/usecase` |
| `driving adapter` | `crates/<service>/src/adapters/inbound`, or the HTTP handler module when the feature owns one edge |
| `driven adapter` | `crates/<service>/src/adapters/<system>` |
| `composition root` | `crates/<service>/src/bin/<service>.rs`, or `src/main.rs` for a single binary |
| `shared` | the `shared` crate in the workspace |

The module path is the layer name; never invent a synonym for it in a path, a comment, or a test name.

## Visibility and encapsulation

Rust has no `internal/` directory. Visibility keywords and module privacy do the same job, and Cargo completes it at crate granularity.

- `pub` exposes an item to every crate that depends on this one. Use it only for the surface the composition root and other features actually call.
- `pub(crate)` exposes an item to the whole crate and to nothing outside it. This is the workhorse: a `usecase` constructor, a `port` trait, a `domain` entity are all `pub(crate)` unless another crate needs them.
- `pub(super)` exposes an item to the parent module only. Use it for a helper shared by two sibling modules and by nothing else.
- No keyword leaves the item visible only inside its own module, which is the default and the right choice for helpers.
- A module boundary is private by default: `mod domain;` in `lib.rs` makes `domain` reachable from inside the crate and invisible to dependents. `pub mod domain;` opens every `pub` item in it, so choose the module's visibility before its items'.
- Module privacy is the only encapsulation a crate has, and the compiler enforces it exhaustively. There is no runtime reflection escape hatch, so a `pub(crate)` item cannot be reached from another crate by any means.
- A workspace adds a second, stronger boundary: Cargo refuses a dependency cycle between crates. Extracting `domain` into its own crate therefore turns the rule "`domain` imports nothing internal" into a compile error, because any import back into `usecase` would close a cycle. This is why the extracted crate is the recommended shape for a service that will live for years.
- Traits are nominal in Rust: an implementation is written as `impl CartRepository for PostgresCartRepository`, which requires the trait in scope, so the adapter imports `port`. That import is the permitted `driven adapter` -> `port` edge, and it is the only way the adapter and the core meet. The core never imports an adapter, because it holds `Arc<dyn CartRepository>` or a generic bound instead of a concrete type.

## Ports and test doubles

Declare a port as a trait and nothing else: no struct, no constructor, no default implementation. One trait per downstream system, one module per trait, methods only for the calls the feature makes. `CartRepository` declares `save(&self, cart: &Cart) -> Result<(), DomainError>` and `find(&self, id: CartId) -> Result<Option<Cart>, DomainError>` when those are the only two calls the feature makes.

Two doubling strategies, both legitimate, chosen by where the double lives:

- Unit tests inside the crate use `#[cfg_attr(test, mockall::automock)]` on the trait, then `MockCartRepository` with `.expect_save().times(1)`. `mockall` generates the double from the trait, so the double cannot drift from the interface.
- Integration or cross-crate tests keep a hand-written fake in `tests/`, because `#[cfg(test)]` does not reach another crate's test binary. The fake implements every trait method; methods the flow under test does not call return `unimplemented!()` or panic with a message, never a default value. An unexpected call must fail loudly, because a silent `Ok(())` hides a flow that grew a dependency the test never checked.

Keep the trait object-safe when the composition root injects it as `Arc<dyn CartRepository>`. Return `Result`, not `async fn`, if the trait must stay object-safe: `async fn` in a trait is stable since Rust 1.75 but is not dyn-compatible without boxing. A trait whose callers are all generic over it avoids the restriction.

## Naming

| Item | Rule |
| --- | --- |
| crate name | `snake_case`, matching the directory name: `crates/cart` is package `cart` |
| module name | `snake_case`, matching the directory or file name: `domain`, `ports`, `create_cart` |
| trait name | `PascalCase`, no `Trait` suffix, named for the capability: `CartRepository`, never `ICartRepository` or `CartRepositoryTrait` |
| type name | `PascalCase`: `Cart`, `CartId`, `DomainError` |
| usecase file | `snake_case`, named for the operation: `create_cart.rs` holds `create_cart` |
| driven adapter module | named for the system it drives: `adapters/postgres.rs`, `adapters/redis.rs` |
| error type | one enum in the `domain` error module, discriminated by variant and matched with `match` |

Match on the error enum variant, never on `to_string()` output: a message is a presentation detail and changes without notice.

When an existing project spells a name differently, that spelling wins for the code you touch, and a second convention is never introduced beside it.

## Architecture gate

Two parts. The manifest is the primary gate, the test is the part that reports a violation with a path and a name.

**Part one: the manifest.** `domain` lives in its own crate whose `Cargo.toml` declares no dependencies at all:

```toml
[package]
name = "domain"
version = "0.1.0"
edition = "2021"

[dependencies]
```

A `use serde::Serialize;` inside that crate then fails with `unresolved import serde`, because no dependency is in scope. The manifest, not a lint and not a convention, enforces the direction: a framework can enter `domain` only by an edit to this file, which is a reviewable one-line diff.

**Part two: the runnable test.** Put it in `crates/<service>/tests/architecture.rs`; it shells out to `cargo metadata --format-version 1 --no-deps` and asserts on the parsed dependency list of each workspace member. The JSON it reads has this shape:

```json
{
  "packages": [
    {
      "name": "domain",
      "version": "0.1.0",
      "id": "path+file:///workspace/crates/domain#0.1.0",
      "manifest_path": "/workspace/crates/domain/Cargo.toml",
      "dependencies": []
    },
    {
      "name": "cart",
      "version": "0.1.0",
      "id": "path+file:///workspace/crates/cart#0.1.0",
      "manifest_path": "/workspace/crates/cart/Cargo.toml",
      "dependencies": [
        { "name": "serde", "req": "^1", "kind": null, "optional": false }
      ]
    }
  ],
  "workspace_members": [
    "path+file:///workspace/crates/domain#0.1.0",
    "path+file:///workspace/crates/cart#0.1.0"
  ],
  "workspace_root": "/workspace",
  "resolve": null
}
```

`--no-deps` keeps `resolve` at `null` and lists only workspace members in `packages`, which is what the gate wants: third-party crates are irrelevant here. The test needs `serde_json` as a dev-dependency of the service crate.

```rust
use std::env;
use std::process::Command;

use serde_json::Value;

fn cargo_metadata() -> Value {
    let cargo = env::var("CARGO").unwrap_or_else(|_| String::from("cargo"));
    let output = Command::new(cargo)
        .args(["metadata", "--format-version", "1", "--no-deps"])
        .current_dir(env!("CARGO_MANIFEST_DIR"))
        .output()
        .expect("cargo metadata must run");
    assert!(
        output.status.success(),
        "cargo metadata exited with {}",
        output.status
    );
    serde_json::from_slice(&output.stdout).expect("cargo metadata must emit JSON")
}

#[test]
fn domain_crate_declares_no_dependencies() {
    let metadata = cargo_metadata();
    let members: Vec<&str> = metadata["workspace_members"]
        .as_array()
        .expect("workspace_members is an array")
        .iter()
        .map(|id| id.as_str().expect("workspace member id is a string"))
        .collect();

    let mut checked = 0;
    for package in metadata["packages"]
        .as_array()
        .expect("packages is an array")
    {
        let id = package["id"].as_str().expect("package id is a string");
        let name = package["name"].as_str().expect("package name is a string");
        if name != "domain" || !members.contains(&id) {
            continue;
        }
        checked += 1;
        let dependencies = package["dependencies"]
            .as_array()
            .expect("dependencies is an array");
        assert!(
            dependencies.is_empty(),
            "domain must declare no dependencies, found {}",
            dependencies.len()
        );
    }
    assert_eq!(checked, 1, "expected one workspace member named domain");
}
```

The test fails the build the moment the crate that must stay framework-free declares one dependency, and it names the crate. It reads the dependency graph Cargo already resolved instead of scanning source text, so a re-export or an alias cannot slip past it.

Single-crate fallback: the same assertion runs over the crate's own `cargo metadata` `packages[0].dependencies` list instead of over workspace members, asserting that the list contains none of the framework crates the domain layer must avoid.

## Gotchas

- `pub(crate)` is crate-wide, not module-wide: marking a helper `pub(crate)` leaks it to every module in the crate. Choose the keyword per item, and drop to no keyword whenever one module is the only caller.
- `pub use` re-exports widen the public surface silently. A `pub use crate::adapters::postgres::PostgresCartRepository;` in `lib.rs` publishes the adapter from the crate root and quietly breaks the boundary the module split was meant to hold. Treat every re-export as a design decision, and re-export only the vocabulary the composition root needs.
- The orphan rule requires either the trait or the type to be local to the crate. A port trait defined in the same crate as its adapter is local, so implementing it for a foreign database type is legal; implementing a third-party trait for a third-party type is not. This is why a port must belong to the project, not to the vendor SDK.
- `async fn` in a trait needs Rust 1.75 or later. Before that, use the `async-trait` crate, which boxes the returned future and changes the object-safety story: with `async-trait`, `dyn` dispatch works, but every call allocates.
- `#[derive]` on a domain type can pull a framework into `domain`: `#[derive(Serialize)]` expands to code that references `serde`, so the attribute is the dependency. Derive from the standard library freely, and treat every third-party derive in `domain` as an import edge.
- A workspace with many crates multiplies compile time and makes every change to `shared` ripple through all of them. Split a crate out only when the boundary earns it, and keep `shared` small.

## Verification

Run from the workspace root; each command proves the thing named beside it.

- `cargo build --workspace` — every crate and binary target compiles, so no layer imports a symbol another crate does not expose.
- `cargo clippy --workspace --all-targets -- -D warnings` — lints are errors, including unused and unreachable code that usually marks a dead layer edge.
- `cargo test --workspace` — unit tests, integration tests, and the `cargo metadata` gate in `tests/architecture.rs` all run here.
- `cargo fmt --all -- --check` — formatting is settled, so the diff shows only semantic change.
- `cargo metadata --format-version 1` — inspect the resolved dependency graph the gate reads, crate by crate, when a boundary is in doubt.

## Reference

- [structure.md](structure.md) — the language-neutral layers, dependency direction, variants, and migration rules.
- [structure-variants.md](structure-variants.md) — the four annotated variant trees and the layout audit checklist.
- [structure-go.md](structure-go.md) — the Go instantiation: package layout, `internal/` visibility, import-graph gate.
- [structure-typescript.md](structure-typescript.md) — the TypeScript instantiation: workspace packages, boundary rules.
- [structure-java.md](structure-java.md) — the Java instantiation: packages, JPMS, ArchUnit.
- [structure-python.md](structure-python.md) — the Python instantiation: packages, `Protocol` ports, `import-linter`.
