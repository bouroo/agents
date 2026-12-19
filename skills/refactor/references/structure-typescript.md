# TypeScript project structure — read when the target is a TypeScript project and the layout is in question


This file instantiates the language-neutral structure rules in [structure.md](structure.md) for TypeScript. Layer names, dependency direction, layout variants, and migration rules come from that file; read it first, then apply the workspace and package spelling, the interface-port rules, and the executable gate below.

TypeScript instantiates the layers as directories inside a package: `src/main.ts` is the composition root, and each feature under `src/features/` owns its `domain`, `ports`, `usecase`, and `adapters`. The fact that shapes everything is that the type system erases at runtime, so the layering holds only while `tsc` type-checks the boundary and a lint rule bans the forbidden import.

## Canonical layout

The `feature slice` variant in real TypeScript paths:

```
<service>/
├── package.json                     # exports field for a published library; scripts for lint, test, build
├── tsconfig.json                    # strict, isolatedModules, baseUrl plus paths aliases
├── src/
│   ├── main.ts                      # composition root: build adapters, wire usecases, start the server
│   ├── features/
│   │   └── cart/                    # one directory per bounded feature
│   │       ├── domain/
│   │       │   ├── cart.ts          # entity and value objects; framework-free
│   │       │   └── errors.ts        # domain errors for this feature
│   │       ├── ports/
│   │       │   ├── cart-repository.ts       # outbound interface the usecase calls
│   │       │   └── mock/
│   │       │       └── cart-repository.ts   # doubles beside the interface they implement
│   │       ├── usecase/
│   │       │   └── create-cart.ts           # one operation per file
│   │       └── adapters/
│   │           ├── inbound/
│   │           │   └── create-cart-route.ts # driving adapter: HTTP route handler
│   │           └── outbound/
│   │               └── postgres-cart-repository.ts  # driven adapter
│   └── shared/
│       ├── errors.ts                # error catalog discriminated by a union
│       └── dto.ts                   # cross-feature request and response DTOs
└── tests/
    └── create-cart.test.ts          # integration test wiring real adapters
```

`tsconfig.json` aliases keep imports short and stable: `@features/*` maps to `src/features/*`, `@shared/*` maps to `src/shared/*`. Mirror the same map in the bundler and the test runner.

Single-package alternative: every feature stays under one `src/`, and the framework layer (router, queue consumer entrypoint) sits at the root of `src/` beside `main.ts`. The dependency rule is unchanged. For the `flat layered`, `service-oriented`, and `domain packages at the root` trees, open `structure-variants.md`.

## Layer mapping

| Layer | TypeScript path |
| --- | --- |
| `domain` | `src/features/<feature>/domain` |
| `port` | `src/features/<feature>/ports` |
| `usecase` | `src/features/<feature>/usecase` |
| `driving adapter` | `src/features/<feature>/adapters/inbound` |
| `driven adapter` | `src/features/<feature>/adapters/outbound` |
| `composition root` | `src/main.ts` |
| `shared` | `src/shared` |

## Visibility and encapsulation

TypeScript has no runtime privacy: `private` is erased and every module export is reachable at run time. The boundary is enforced at build time and by lint, not by the language.

- `import type` marks a type-only import, so the emitter drops it entirely and no runtime edge is created. The `isolatedModules` compiler option makes the distinction explicit and rejects a type re-export written as a value.
- `baseUrl` plus `paths` in `tsconfig.json` give short stable imports, but `tsc` is not the only consumer: the bundler and the test runner need the same map, or the alias resolves at build time and fails under test.
- A barrel file `index.ts` that re-exports a directory is a convenience that hides the real edge from a lint rule. A rule that must see the edge either resolves the barrel to its sources or the project forbids the barrel inside the feature directories.
- A library published to npm exposes its public surface through the `exports` field of `package.json`, so a consumer cannot reach into `src/`. Without it, every path in the tarball is importable and no internal file is internal.
- The compiler is the only wall that holds. Anything the compiler does not see, the lint rule must see.

## Ports and test doubles

Declare each port as an `interface` in `ports/`, one per downstream, listing only the methods the feature calls. A narrowed port is cheap to fake; a wide one grows methods no flow uses.

- `export interface CartRepository { save(cart: Cart): Promise<void>; findById(id: CartId): Promise<Cart | null>; }`
- A driven adapter satisfies the interface structurally, with no `implements` keyword. A mismatched signature is reported where the adapter is passed to the usecase, at the composition root, which is the only place that names both sides.
- A result that carries either a value or an error is a discriminated union, and the error arm is plain data, not an `Error` instance, so it survives `JSON.stringify` across a process boundary: `type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };`
- Doubles come from the test runner: `vi.fn()` under Vitest, `jest.fn()` under Jest. Place them in a `mock` module beside the interface, and in `tests/` for integration doubles that wire several ports.
- Every port method gets a double, and an uncalled method throws instead of returning `undefined`. A silent `undefined` turns a missing test into a passing one.

## Naming

| Item | Spelling |
| --- | --- |
| directories | kebab-case, lowercase |
| module file | kebab-case (`create-cart.ts`) |
| class or type-only module file | PascalCase when the project already uses it |
| interface | PascalCase, no `I` prefix (`CartRepository`) |
| one-operation file | named for the operation (`create-cart.ts`) |
| outbound adapter file | named for the system it drives (`outbound/postgres-cart-repository.ts`) |
| errors | one central module, a discriminated union matched by an `exhaustiveness` check with `never` |

Errors are matched by the union tag, never by message text. A message is presentation; a tag is contract.

An existing project's spelling wins over this table. Never introduce a second convention beside the one already there.

## Architecture gate

The gate has two parts, because the compiler answers only one question.

The type-checker is the compiler gate. `tsc --noEmit` fails when the composition root passes an adapter whose shape does not satisfy the port:

```ts
// src/main.ts
import { createCart } from './features/cart/usecase/create-cart.js';
import { PostgresCartRepository } from './features/cart/adapters/outbound/postgres-cart-repository.js';

const repository = new PostgresCartRepository(pool);
const useCreateCart = createCart(repository); // type error when the adapter does not satisfy CartRepository
```

It does not fail when a `usecase` imports a concrete adapter that happens to fit the port, and it does not fail when `domain` imports a framework. A forbidden import needs a linter over the import graph.

`dependency-cruiser` in the repository root, with path aliases resolved through the project `tsconfig`:

```js
// .dependency-cruiser.cjs
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: 'no-outbound-adapter-from-core',
      severity: 'error',
      comment: 'usecase and domain never import a driven adapter',
      from: { path: '^src/features/[^/]+/(domain|usecase)/' },
      to: { path: '^src/features/[^/]+/adapters/outbound/' },
    },
    {
      name: 'domain-imports-nothing-internal',
      severity: 'error',
      comment: 'domain is the sink of internal dependencies',
      from: { path: '^src/features/[^/]+/domain/' },
      to: { pathNot: '^src/features/[^/]+/domain/' },
    },
    {
      name: 'no-circular',
      severity: 'error',
      from: {},
      to: { circular: true },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    tsConfig: { fileName: 'tsconfig.json' },
    tsPreCompilationDeps: true,
    exclude: { path: '(\\.test\\.ts$|\\.spec\\.ts$)' },
  },
};
```

Run it over `src` on every change:

```
npx depcruise --config .dependency-cruiser.cjs src
```

`tsConfig.fileName` is what resolves the `paths` aliases, and `doNotFollow` keeps `node_modules` out of the graph; without both, alias imports appear unresolved and the rules miss them. Test files are excluded because a test wires both sides of the boundary it checks.

`eslint-plugin-boundaries` with an element-type map is the alternative when the project already runs ESLint boundary rules; pick one gate, not two overlapping ones.

## Gotchas

- Types erase at runtime, so a boundary violation written only in types is invisible in the emitted JavaScript unless the lint step enforces the edge.
- A barrel `index.ts` hides the real import edge: a forbidden-import rule passes while the code still couples.
- `any` erases the type at the boundary and turns the compiler gate off. Use `unknown` plus a narrowing check.
- A `type` alias holding a union of object literal types discriminates better than an `interface`, which cannot express the union directly.
- Two modules that import each other compile under `tsc` in some configurations and fail at run time; a circularity rule is the gate.
- `strict` must be on, or the null checks the domain relies on are not enforced.
- `skipLibCheck` hides errors inside dependencies; never use it to silence a boundary failure.
- A path alias that works under `tsc` fails under a test runner that does not read `tsconfig` paths; the runner needs its own map.

## Verification

| Command | What it proves |
| --- | --- |
| `npx tsc --noEmit` | the type-checker gate: every port is satisfied at the composition root |
| `npm run lint` | the boundary rule: no forbidden import edge, no cycle |
| `npx depcruise --config .dependency-cruiser.cjs src` | the import graph itself, file and line per violation |
| `npm test` | behaviour of the usecases against port doubles |
| `npm run build` | the emit succeeds and the bundled output starts |

## Reference

- `structure.md` for the language-neutral layers, variants, and dependency rule.
- `structure-variants.md` for the four variant trees and the layout audit checklist.
- `structure-go.md`, `structure-rust.md`, `structure-java.md`, `structure-python.md` for the same layers in the other languages.
