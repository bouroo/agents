# Layout variants, audit checklist, enforcement — read when choosing a layout variant or auditing an existing project

Four layout variants, stated in language-neutral layer names: `domain`, `port`, `usecase`,
`handler` (driving adapter), `adapter` (driven adapter), `shared`, `service`. Each language
file in this directory shows how to instantiate these same variants in its own toolchain.
The dependency direction that every variant obeys is in [structure.md](structure.md).

---

## Variant 1 - feature slice

The default for a new service. Each feature owns its whole vertical slice, so one feature
can be read, changed, and tested end to end inside one directory.

```
<service>/
├── main                      # composition root: config -> adapters -> usecases -> handlers
├── internal/                 # private to this module
│   ├── features/
│   │   └── <feature>/
│   │       ├── domain/       # entities, value objects, domain errors; framework-free
│   │       ├── port/         # outbound interfaces this feature consumes, plus port/mock/
│   │       ├── usecase/      # business logic, one file per operation
│   │       └── handler/      # driving adapter: parse -> call usecase -> respond
│   ├── infrastructure/       # driven adapters and shared technical plumbing
│   │   ├── config/           # the one config loader
│   │   ├── transport/        # router, middleware, serialization
│   │   └── <system>/         # one directory per downstream system
│   ├── shared/               # cross-feature DTOs, error catalog, response envelope
│   └── archguard/            # executable architecture gate
├── config/                   # runtime configuration files
├── docs/
└── build, container, task files
```

Dependency direction inside one slice:

```mermaid
graph LR
  H["features/f/handler"] --> U["features/f/usecase"]
  U --> D["features/f/domain"]
  U --> P["features/f/port (interfaces)"]
  P --> D
  A["infrastructure/system (implementation)"] -.->|satisfies| P
```

A solid arrow is an import; a dotted arrow is an interface satisfied by the implementation
that does not import the consumer. `port` holds interfaces only, and the concrete adapter
lives under `infrastructure/`, so the core never names a concrete transport.

A feature directory holds only what that feature owns. Code needed by several features goes
to `shared`, never into whichever feature happened to need it first; a feature that reaches
across into a sibling feature has found a shared concern, not a private dependency.

---

## Variant 2 - flat layered

Fits an existing project that is already grouped by technical layer across the whole
project and churns little. Converting it to feature slices buys nothing when the layers
move together anyway.

```
<service>/
├── main                      # composition root
├── internal/
│   ├── domain/               # entities and value objects for the whole service
│   ├── usecase/              # business logic
│   │   └── <feature>/        # optional grouping inside the layer
│   ├── port/                 # outbound interfaces, plus port/mock/
│   ├── adapter/
│   │   ├── in/<transport>/   # driving adapters
│   │   └── out/<system>/     # driven adapters
│   ├── platform/             # database, broker, serializer clients
│   ├── shared/               # cross-feature DTOs, error catalog, envelope
│   └── archguard/            # executable architecture gate
├── config/
└── docs/
```

The usecase layer may still group by feature internally, one directory per feature. That is
the cheapest way to grow this shape without abandoning the layer grouping.

---

## Variant 3 - service-oriented

Fits a job runner or an orchestrator: a registry of per-area services, one handler layer,
and a set of adapters, one per downstream system.

```
<service>/
├── main                      # boots infra, then adapters, then services, then the handler
├── service/
│   ├── service              # registry: constructs every area service from the dependency struct
│   ├── deps                 # dependency struct: ports, clock, logger, config
│   ├── <area>/              # business logic, one directory per area
│   └── mock/                # service doubles
├── handler/                  # driving adapters
│   └── handler
├── port/                     # outbound interfaces
│   └── mock/
├── adapter/                  # driven adapters, one directory per system
│   ├── adapter              # builds every adapter from config
│   └── <system>/
├── model/                    # row and payload shapes
├── infra/                    # config, database, broker, HTTP client
└── config/
```

The registry takes one dependency struct rather than a long argument list, so adding a
dependency touches one type instead of every constructor. A `mock/` directory sits next to
the package that owns the interface, at every level.

---

## Variant 4 - domain packages at the root

Fits a library module: no transport layer, no composition root, no private namespace. A
consumer supplies the adapters.

```
<module>/
├── <domain>/
│   ├── <domain>              # entities and value objects
│   ├── ports                 # the interfaces a consumer implements
│   ├── service               # the use cases over those ports
│   └── <domain>_test         # tests next to the code they test
├── <other-domain>/
├── README
└── module manifest
```

The module defines the ports and the service that drives them; it never imports an adapter,
because at build time the adapter does not exist. A consumer writes the adapter, satisfies
the port, and wires the service itself.

---

## Choosing a variant

Decide in this order and stop at the first match.

1. The project already has a layout: keep it. Audit it against the dependency rule, and fix
   only the violations in code you touch; never reshuffle the whole repository.
2. The project is new and is a service: feature slice (variant 1).
3. The project is new and is a library: domain packages at the root (variant 4).
4. The project is one file or one command: no layout at all. Directories are a cost.

Never mix two variants inside one project. A project showing both `features/<feature>/` and
a flat `usecase/` is mid-migration, not a hybrid to copy; finish the migration or state the
end state before adding code.

---

## Layout audit checklist

Run this against an existing project before changing anything. Each item is a yes/no
question, and every "no" is a work item.

1. Is there exactly one composition root, and is any other place constructing collaborators?
2. Does any `domain` package import a framework, an ORM, a cache client, or an SDK?
3. Does any `usecase` import a concrete adapter instead of a `port` interface?
4. Does any driven `adapter` import a `usecase` (the forbidden reverse edge)?
5. Does a `handler` hold business logic, or call a driven adapter directly?
6. Is there a shared error catalog, and does code discriminate by error identity or a
   discriminated type rather than by message text?
7. Is every error wrapped with context on the way out, and is none swallowed?
8. Are config values read through one loader, with no hardcoded endpoint, credential, or
   timeout anywhere in the code?
9. Do the test doubles cover every `port` method, and does calling an uncalled method fail
   loudly instead of returning a zero value?
10. Is there an executable architecture gate, or is the layering only a prose rule?
11. Does the project use one layout variant, or does it show two?
12. Do the tests sit next to the code they test, in the same layer and module?

Fix the violations in the code you touch. A layout that is wrong everywhere gets fixed
feature by feature, not in one sweeping commit.

---

## Enforcement principles

These rules hold in every language, and each language file shows the concrete tool.

- A rule that lives only in prose rots; the layout survives only when a gate runs on every
  change.
- The gate must parse the import graph, not match text. A file that merely mentions a
  forbidden package in a comment or a string must not trip it.
- Test files are exempt from the import rules, because test code wires doubles and may name
  both sides of a boundary it is testing.
- A failure reports file and line, so the reader is not left hunting for the offending
  import.
- Ban the import path or module path, not the directory name alone; a directory named
  `adapter` inside a feature is innocent, the dependency edge is not.
- Assert the rules that matter: `domain` imports no framework, `usecase` imports no
  adapter, a driven adapter imports no `usecase`.

A port also has a compile-time proof, not just a gate. A test hands the flow a double that
implements only the methods the flow calls. If the interface grows a method and the flow
starts calling it, that call reaches an unimplemented endpoint and fails at build time,
before the gate or the test suite ever runs.

| language | gate | parses |
| --- | --- | --- |
| Go | import-graph `go/parser`, per rule in [structure-go.md](structure-go.md) | every package's import list, resolved from the module root |
| Rust | Cargo's crate dependency DAG, inspected through `cargo metadata`, per [structure-rust.md](structure-rust.md) | the resolved dependency graph between crates and modules |
| TypeScript | `dependency-cruiser` or `eslint-plugin-boundaries` forbidden-import rules, per [structure-typescript.md](structure-typescript.md) | the module resolution graph, including type-only imports |
| Java | ArchUnit package rules plus the JPMS graph in `module-info.java`, per [structure-java.md](structure-java.md) | package dependencies from bytecode, and module requires edges |
| Python | `import-linter` contracts served by a pytest test over the AST, per [structure-python.md](structure-python.md) | import statements and their resolved module paths |

Each gate is runnable as written in the language file it names; adapt the layer paths to the
variant that project chose.

---

## Reference

- [structure.md](structure.md) - the dependency rule, the layers, and the layout decision.
- [structure-go.md](structure-go.md) - Go instantiation, module layout, and the Go gate.
- [structure-rust.md](structure-rust.md) - Rust instantiation, crate and module layout, and the Rust gate.
- [structure-typescript.md](structure-typescript.md) - TypeScript instantiation, module layout, and the TypeScript gate.
- [structure-java.md](structure-java.md) - Java instantiation, package and JPMS layout, and the Java gate.
- [structure-python.md](structure-python.md) - Python instantiation, package layout, and the Python gate.
