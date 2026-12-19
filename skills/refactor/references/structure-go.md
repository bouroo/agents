# Go project structure — read when the target is a Go module and the layout is in question


This file instantiates the language-neutral structure rules in [structure.md](structure.md) for Go. Layer names, dependency direction, layout variants, and migration rules come from that file; read it first, then apply the package and module spelling, the interface-satisfaction rules, and the executable gate below.

Go instantiates the layers as packages: one directory per layer, one package per directory, and the module path decides what may be imported. Two Go facts shape every rule below — `internal/` visibility is enforced by the compiler against the module path, and interface satisfaction is implicit, so a driven adapter implements a port without naming it.

## Canonical layout

The `feature slice` variant in real Go paths. Module `example.com/cart`, one feature `cart`.

```
cart/
├── go.mod                              # module example.com/cart; internal/ is scoped to it
├── go.sum
├── cmd/
│   └── cart/
│       └── main.go                     # composition root: build adapters, wire usecases, serve
├── internal/
│   ├── features/
│   │   └── cart/                       # one directory per bounded feature
│   │       ├── domain/
│   │       │   ├── cart.go             # entity
│   │       │   ├── item.go             # value object
│   │       │   └── errors.go           # domain errors
│   │       ├── port/
│   │       │   ├── repository.go       # one downstream system per file
│   │       │   └── mock/
│   │       │       └── repository_mock.go   # generated double
│   │       ├── usecase/
│   │       │   ├── create_cart.go      # one operation per file
│   │       │   └── create_cart_test.go
│   │       └── handler/
│   │           └── handler.go          # driving adapter: HTTP, CLI, or consumer
│   ├── infrastructure/
│   │   ├── postgres/                   # driven adapter for port.CartRepository
│   │   │   ├── adapter.go              # constructor and compile-time assertion
│   │   │   └── save_cart.go            # one file per operation
│   │   ├── config/                     # the one config loader
│   │   └── transport/                  # router, middleware, serialization
│   ├── shared/                         # cross-feature DTOs, error catalog, response envelope
│   └── archguard/
│       └── layering_test.go            # executable gate over the import graph
├── pkg/                                # convention only; stays empty until a second module imports it
├── api/                                # published contract: OpenAPI or protobuf consumed outside
├── migrations/                         # versioned SQL
├── config/                             # runtime configuration files
├── Dockerfile
├── Makefile
└── .golangci.yml
```

A single-binary service puts `main.go` at the module root instead of `cmd/<service>/main.go`; nothing else changes. `pkg/` is a naming convention, not a language rule: leave it absent or empty until a second module imports one of its packages.

## Layer mapping

| Layer | Go package |
| --- | --- |
| `domain` | `internal/features/<feature>/domain` |
| `port` | `internal/features/<feature>/port` |
| `usecase` | `internal/features/<feature>/usecase` |
| `driving adapter` | `internal/features/<feature>/handler` |
| `driven adapter` | `internal/infrastructure/<system>` |
| `composition root` | `main.go` or `cmd/<service>/main.go` |
| `shared` | `internal/shared` |

In the `flat layered` variant, already grouped by layer across the module, the packages are `internal/domain`, `internal/usecase`, `internal/port`, and `internal/adapter/in/<transport>` for driving adapters with `internal/adapter/out/<system>` for driven ones; the composition root stays in `main.go`. Read the existing tree before adding a package, and never create the feature-slice paths beside a flat `internal/usecase`. The `service-oriented` and `domain packages at the root` variants are drawn in `structure-variants.md`.

## Visibility and encapsulation

`internal/` is importable only from packages rooted at its parent directory. With `internal/` at the module root, every package in the module may import it and no other module may; a package another module must import cannot live in `internal/` at all. Move it to a non-`internal` directory and the move is a permanent public API decision.

`pkg/` is a convention, not a rule. The compiler applies no restriction there, and every package placed in it is a compatibility promise to unknown consumers.

Go has no private packages. Encapsulation comes from which packages exist: two types that must share unexported state belong in one package, and a boundary you want to enforce becomes a package boundary, not a folder with a modifier.

Interface satisfaction is implicit. A driven adapter never imports the port it implements to be usable; the composition root passes the concrete type where the interface is expected. The compile-time assertion `var _ port.CartRepository = (*CartRepository)(nil)` belongs in the adapter package — in `adapter.go` for a build-time check, or in a `_test.go` file when the adapter package should not import the port at all — and never in `port/`, which must not know its implementations.

## Ports and test doubles

Declare the port as a narrow interface in `port/`, with only the methods the feature calls, and one downstream system per file. The `mock/` package sits next to the interface that owns it, never in a central test tree. Place `//go:generate mockgen -source=<file>.go -destination=mock/<file>_mock.go -package=mock` above the interface declaration. `//go:generate` runs in the directory of the package that declares the directive, so `-destination=mock/repository_mock.go` is relative to the port directory, not to the module root; a path written from the module root lands in the wrong place and the compile fails on a package that does not exist.

A hand-written fake is a struct with one function field per method, so a test sets only the methods it exercises and the rest fail loudly. A nil field must panic with the method name, or call `t.Fatalf` through an injected `testing.TB`; it must never return a zero value, which turns an uncalled method into a silent pass. Every port method needs a double, and the consumer-port proof is the compile: a flow handed a double that lacks a method the flow calls does not build.

## Naming

| Item | Spelling |
| --- | --- |
| Feature directory | lowercase, underscores, no hyphens and no camelCase: `internal/features/cart_checkout` |
| Versioned API | a separate feature directory, `internal/features/cart_v2`, never a suffix inside one package |
| Usecase file | one operation per file: `create_cart.go` |
| Handler file | `handler.go` inside a feature directory; `<subject>_handler.go` in a flat handler directory |
| Port file | one downstream per file: `port/repository.go`, `port/payment_gateway.go` |
| Mock package | `mock/` next to the port; `mocks/` when the project already spells it that way |
| Hand-written fake | `mockCartRepo`, lower camel inside its package, exported only when another package constructs it |
| Config | one file plus one loader package: `internal/infrastructure/config/config.go` |
| Adapter file | `adapter.go` plus one file per operation: `update_cart.go` |
| Assertion | `var _ port.CartRepository = (*CartRepository)(nil)` |

The error catalog is central, in `internal/shared`, and every error is discriminated with `errors.Is` or a typed error, never by message text. When an existing project spells something differently, that spelling wins; never introduce a second convention beside it.

## Architecture gate

The gate is a test in `internal/archguard/` that parses imports with `go/parser` and `go/token`, walks the module's production files, exempts `_test.go`, and bans by import path suffix so a file that mentions an adapter in a comment does not trip it. It reports file and line for every offender. Both blocks below are one file, `internal/archguard/layering_test.go`, package `archguard_test`.

The first block resolves the module root by walking up from the test's own directory until `go.mod` is found, then bans a driven adapter inside every production file under `internal/usecase`. The banned fragment is split across two literals so the gate cannot match its own source when it is compiled into the tree it inspects.

```go
package archguard_test

import (
	"bufio"
	"go/parser"
	"go/token"
	"io/fs"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

// moduleRoot walks up from the test working directory to the directory holding go.mod.
func moduleRoot(t *testing.T) string {
	t.Helper()
	dir, err := os.Getwd()
	if err != nil {
		t.Fatalf("getwd: %v", err)
	}
	for {
		if _, err := os.Stat(filepath.Join(dir, "go.mod")); err == nil {
			return dir
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			t.Fatal("no go.mod above the test directory")
		}
		dir = parent
	}
}

// modulePath reads the module directive, which prefixes every internal import.
func modulePath(t *testing.T, root string) string {
	t.Helper()
	f, err := os.Open(filepath.Join(root, "go.mod"))
	if err != nil {
		t.Fatalf("open go.mod: %v", err)
	}
	defer f.Close()
	scan := bufio.NewScanner(f)
	for scan.Scan() {
		line := strings.TrimSpace(scan.Text())
		if rest, ok := strings.CutPrefix(line, "module "); ok {
			return strings.Trim(strings.TrimSpace(rest), `"`)
		}
	}
	if err := scan.Err(); err != nil {
		t.Fatalf("read go.mod: %v", err)
	}
	t.Fatal("go.mod has no module directive")
	return ""
}

// assertNoImport parses each production file under dir and reports every banned import.
func assertNoImport(t *testing.T, dir string, banned func(path string) bool) {
	t.Helper()
	fset := token.NewFileSet()
	checked := 0
	err := filepath.WalkDir(dir, func(path string, d fs.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}
		if d.IsDir() || !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") {
			return nil
		}
		file, perr := parser.ParseFile(fset, path, nil, parser.ImportsOnly)
		if perr != nil {
			return perr
		}
		checked++
		for _, spec := range file.Imports {
			importPath, uerr := strconv.Unquote(spec.Path.Value)
			if uerr != nil {
				return uerr
			}
			if banned(importPath) {
				pos := fset.Position(spec.Pos())
				t.Errorf("%s:%d imports %s, which this layer must not reach", pos.Filename, pos.Line, importPath)
			}
		}
		return nil
	})
	if err != nil {
		t.Fatalf("walk %s: %v", dir, err)
	}
	if checked == 0 {
		t.Fatalf("no production Go files under %s", dir)
	}
}

func TestUsecaseImportsNoDrivenAdapter(t *testing.T) {
	root := moduleRoot(t)
	module := modulePath(t, root)
	// Split across two literals so this file cannot match its own ban.
	driven := "/internal/" + "infrastructure"
	assertNoImport(t, filepath.Join(root, "internal", "usecase"), func(p string) bool {
		if !strings.HasPrefix(p, module+"/") {
			return false
		}
		rel := strings.TrimPrefix(p, module)
		return rel == driven || strings.HasPrefix(rel, driven+"/")
	})
}
```

The second block bans the framework edges out of `domain`, one test per rule that matters. Driven adapters importing a usecase is the same walk with the suffix inverted, over `internal/infrastructure`.

```go
func TestDomainImportsNoFramework(t *testing.T) {
	root := moduleRoot(t)
	frameworks := []string{
		"net/http",
		"database/sql",
		"gorm.io/",
		"github.com/jackc/pgx/",
		"github.com/redis/",
	}
	domains, err := filepath.Glob(filepath.Join(root, "internal", "features", "*", "domain"))
	if err != nil {
		t.Fatalf("glob domain packages: %v", err)
	}
	if len(domains) == 0 {
		t.Skip("no internal/features/*/domain packages yet")
	}
	for _, dir := range domains {
		assertNoImport(t, dir, func(p string) bool {
			for _, framework := range frameworks {
				if strings.HasPrefix(p, framework) {
					return true
				}
			}
			return false
		})
	}
}
```

## Gotchas

- `internal/` is protected by the module path, not by the directory name. Every package in the module may import it, and moving a package out of `internal/` later is a breaking change for anyone who adopted the path.
- `internal/shared` must not import a feature's `domain`, and a feature's `domain` must not import `internal/shared` when that package holds domain types. Either edge is an import cycle, which is a compile error in Go, not a lint warning; the fix is to move the type down, not to add an alias.
- `go build ./...` ignores `_test.go` files, so a gate violation surfaces only under `go test ./...`. Run both; a build-only pipeline proves nothing about layering.
- `//go:generate` resolves `-destination` against the declaring package directory. A path written from the module root silently creates a stray directory, and the generated mock is then in a package the test cannot import.
- `pkg/` is a public compatibility promise even though the compiler does not protect it. Deleting or renaming a package there breaks downstream modules.
- A gate that walks one subdirectory needs no module path; ban the module-relative prefix, such as `/internal/infrastructure`, rather than the module path, and the same test keeps working when the module is renamed or vendored.

## Verification

Each command answers one question; all of them run on every change.

- `go build ./...` — every production package compiles, and the composition root still wires up.
- `go vet ./...` — no suspicious construct compiles by accident, including a lost `errors.Is` comparison.
- `go test ./...` — the architecture gate runs here, plus the usecase tests against their doubles.
- `gofmt -l .` — prints nothing; any path printed is a file that will fail review.
- `golangci-lint run` — the project's own linter, run when a `.golangci.yml` exists at the module root.

## Reference

- `structure.md` — the language-neutral layers, dependency direction, variants, and naming rules.
- `structure-variants.md` — the four variant trees and the layout audit checklist.
- `structure-rust.md` — crates, traits, and the `cargo metadata` gate.
- `structure-typescript.md` — workspace packages, interface ports, and the boundary-rule gate.
- `structure-java.md` — packages, interface ports, JPMS, and ArchUnit rules.
- `structure-python.md` — packages, `Protocol` ports, and the `import-linter` gate.
