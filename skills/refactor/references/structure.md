# Structure path — where code belongs, and how to move it there

Read this when the refactor target is layout: a file in the wrong place, a module that mixes layers, a dependency that points the wrong way, or a project that needs one of four layout variants. The layer vocabulary, the dependency direction, and the four variants are language-neutral; each per-language file spells them for one ecosystem and names the executable gate that enforces them.

The load-bearing rule is the dependency direction. Every other rule follows from it.

## 0. When this path applies

- Deciding the directory for a new type, port, usecase, or adapter, or for a file that moved.
- Splitting a module that holds two layers, or pulling a layer out of a package.
- Auditing an existing layout, or migrating it to one of the four variants.
- Writing the gate that keeps the layering true as the project grows.

Out of scope: dependency upgrades, performance tuning, API documentation, deployment pipelines.

## 1. Dependency direction

- `composition root` -> `driving adapter` -> `usecase` -> `port` <- `driven adapter`.
- `usecase` -> `domain`; `port` -> `domain`.
- `domain` imports nothing internal: no framework, no ORM, no cache client, no SDK.
- `driven adapter` -> `port` and -> `domain`.

```mermaid
graph TD
  CR["composition root"] --> DA["driving adapter"]
  CR --> DDA["driven adapter"]
  DA --> UC["usecase"]
  UC --> P["port"]
  UC --> D["domain"]
  P --> D
  DDA --> D
  DDA -.->|satisfies| P
```

A solid arrow is an import. The dotted arrow is structural satisfaction: the driven adapter implements the interface the port declares without importing it as a type dependency. Prohibited edges:

- Any edge pointing out of `domain`.
- `usecase` importing a concrete `driven adapter`.
- `driven adapter` importing `usecase`.
- Business logic inside a `driving adapter`.
- A `driven adapter` returning transport-level errors instead of `domain` errors.

## 2. The layers

| Layer | What it owns | May depend on |
| --- | --- | --- |
| `domain` | Entities, value objects, domain errors. Framework-free. | Nothing internal. |
| `port` | Outbound interfaces the core depends on. | `domain` |
| `usecase` | Business logic, one operation per file. | `domain`, `port` |
| `driving adapter` | Inbound edge: HTTP handler, CLI command, consumer. | `usecase` |
| `driven adapter` | Outbound implementation of a `port`: database, cache, HTTP client, SDK. | `port`, `domain` |
| `composition root` | The single place that constructs concrete adapters and wires them. | Everything. |
| `shared` | Cross-feature DTOs, error catalog, response envelope. | `domain` only when it holds no domain types of its own. |

Nothing depends on the `composition root`; it is the top of the graph. A project has exactly one.

## 3. Canonical layout

The tree below is the `feature slice` variant in language-neutral names. Directories in another language use that language's separator and spelling, so the tree is a shape, not a literal path; open the per-language file before creating files.

```
<service>/
├── main                     # composition root: build adapters, wire usecases, start driving edges
├── <feature>/               # one directory per bounded feature
│   ├── domain/              # entities, value objects, domain errors; no framework
│   ├── port/                # outbound interfaces this feature calls
│   │   └── mock/            # doubles owned next to the interface they implement
│   ├── usecase/             # business logic, one file per operation
│   └── adapter/
│       ├── driving/         # inbound edge: HTTP handler, CLI command, consumer
│       └── driven/          # outbound implementation: database, cache, HTTP client, SDK
├── shared/                  # cross-feature DTOs, error catalog, response envelope
└── config/                  # runtime configuration files
```

A feature directory holds only what that feature owns. Shared code moves to `shared/`, never to whichever feature needed it first.

## 4. Layout variants

Four variants, exactly these names. Pick one, then apply the dependency rule inside it.

| Variant | Shape | Use it when |
| --- | --- | --- |
| `feature slice` (hexagonal) | One directory per bounded feature, each owning `domain`, `port`, `usecase`, and its driving adapter. | A new service, or a service whose features change independently. |
| `flat layered` | One directory per technical layer across the whole project. | An existing project already grouped by layer and churning little. |
| `service-oriented` | A registry of per-area services, one handler layer, adapter directories per downstream system. | A job runner or orchestrator with per-area services. |
| `domain packages at the root` | Library module with no transport layer; the consumer supplies the adapters. | A library other projects import. |

Decision procedure, in order:

1. The project already has a layout: keep it. Fix only the violations in code you touch.
2. The project is new and is a service: `feature slice`.
3. The project is new and is a library: `domain packages at the root`.
4. The project is one file or one command: no layout at all.

A project never mixes two variants. Two shapes in one tree is mid-migration, and the migration rules below govern it. The four annotated trees, the layout audit checklist, and the cross-language enforcement principles are in [structure-variants.md](structure-variants.md) — open it when choosing a variant or auditing an existing project.

## 5. Placing code

Run in order; each step closes before the next.

1. **Pick the variant** with the decision procedure above, and read existing code in that variant before writing any.
2. **Create the feature directory** at the location the variant puts it, with the layer directories the feature needs.
3. **`domain` first**: entities, value objects, domain errors. No framework import. This is the source of truth for the feature's shapes.
4. **`port`s**: outbound interfaces, narrow, declaring only the methods this feature calls. A port with methods no flow uses grows without a caller and is expensive to fake.
5. **`usecase`**: one operation per file. Depend on `domain` and `port` only, and return domain errors, never transport errors.
6. **Test doubles next to the port**: a `mock` package beside the interface that owns it, covering every port method.
7. **`driven adapter`**: implement the `port` in the adapter directory, own the wire and storage details, and map every failure onto a domain error.
8. **`driving adapter`**: bind and validate input, call the `usecase`, return the shared response envelope. No business logic, no direct adapter call.
9. **Wire** the new adapter and route in the `composition root`, the only place that imports both sides.
10. **Verify** with the commands and the gate named in the per-language file, and re-run the gate until it exits 0. Bound the loop at 3 fix-rerun cycles: if the same violation class survives 3 cycles, stop, report the violation list and your hypothesis, and hand back. When the gate reports a violation class (e.g. `usecase` importing an adapter), fix every instance in the feature you touched and list the instances outside it — one file fixed while its twins remain in the same feature is not done. The done report carries the gate's exit code observed after the last edit, not a remembered run.

## 6. Moving code into place

A move is a refactor only when observable behavior stays frozen: the public surface, the wire format, and the runtime behavior stay the same, and only the location changes.

- Move the smallest unit that holds the violation — one file or one type — and keep the diff reviewable.
- Before changing an exported symbol, find every caller in the whole project and update it in the same change. No compatibility aliases and no duplicated packages left behind.
- Fix a violation only in the code you touch. A wrong layout everywhere is fixed feature by feature, not in one sweeping change.
- The project keeps its current layout until it is migrated as a whole. New features follow the existing variant until the migration lands.
- Migrate feature by feature, and delete the emptied directories in the same change.
- A file promoted to `shared/` becomes everyone's dependency. Promote after a second real caller, never on a guess.

## 7. Naming

These rules are language-neutral; the per-language file gives the spelling each language requires.

- One operation per file in `usecase/`.
- One downstream per port file.
- Mocks live in a `mock` package next to the port that owns them, never in a central test tree.
- The error catalog is central and discriminated by type or identity, never by message text.
- A `driven adapter` is named after the system it drives, not after the layer it sits in.
- Per-language conventions live in the per-language files. When an existing project spells something differently, that spelling wins; do not introduce a second convention beside it.

## 8. Enforcement

Layout rules that exist only in prose rot. Make the rule executable.

- The gate must parse the import graph, not match text, and must exempt test files.
- It reports the file and the line of every violation, not just the count.
- It asserts the rules that matter: `domain` imports no framework, `usecase` imports no adapter, adapter imports no `usecase`.

One gate per language, using the ecosystem's own mechanism:

| Language | Gate | Reference file | What it covers |
| --- | --- | --- | --- |
| Go | import-graph test over `go/parser` in an `internal/archguard` package | [structure-go.md](structure-go.md) | Package and module layout, `internal/` visibility, interface satisfaction, `go/parser` gate. |
| Rust | Cargo's own crate dependency DAG, plus a test over `cargo metadata` | [structure-rust.md](structure-rust.md) | Crate and module layout, trait-based ports, workspace dependencies, `cargo metadata` gate. |
| TypeScript | `dependency-cruiser` or `eslint-plugin-boundaries` forbidden-import rules | [structure-typescript.md](structure-typescript.md) | Workspace and package layout, interface ports, path aliases, boundary-rule gate. |
| Java | ArchUnit rules over packages, plus JPMS `module-info.java` where modules are used | [structure-java.md](structure-java.md) | Package layout, interface ports, JPMS modules, ArchUnit gate. |
| Python | `import-linter` contracts, plus a pytest test over the AST | [structure-python.md](structure-python.md) | Package layout, `Protocol` ports, import style, `import-linter` gate. |

The second gate worth having is the consumer-port proof: a test hands each flow a double that implements only the methods that flow calls. The proof is that the build compiles. If a constructor grows back to a wide interface, or a flow starts calling a method the double does not implement, the build fails there instead of in production.

## 9. Gotchas

- Compiler visibility is not architecture: a package the compiler lets you import can still be a forbidden edge, so the gate enforces what `internal/` cannot.
- A port in the wrong package is a dependency: declaring the interface in `usecase` pulls every adapter toward the core. The port belongs in `port`.
- Implicit satisfaction hides a broken port until wiring. Go, Rust, TypeScript, and Python `Protocol` all satisfy structurally, so a test double that compiles at the construction site is the proof.
- An empty layer directory invites code. Create a layer when a feature needs it, not to complete the picture.
- Code promoted to `shared/` becomes everyone's dependency. Promote after a second real caller, never on a guess.
- Tests are exempt from the import gate because they wire both sides of a boundary. Exempting a production file for the same reason defeats the gate.
