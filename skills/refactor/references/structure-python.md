# Python project structure — read when the target is a Python project and the layout is in question


This file instantiates the language-neutral structure rules in [structure.md](structure.md) for Python. Layer names, dependency direction, layout variants, and migration rules come from that file; read it first, then apply the package spelling, the `Protocol` port rules, and the executable gate below.

Python instantiates the layers as packages inside one installed distribution: `src/<package>/main.py` is the composition root, and each feature under `src/<package>/features/` owns its `domain`, `ports`, `usecases`, and `adapters`. Two Python facts shape every rule below: the import system honours no underscore privacy, and `typing.Protocol` matches structurally, so a driven adapter satisfies a port without inheriting it, and only the type checker notices a wrong signature.

## Canonical layout

The `feature slice` variant in real Python paths. Distribution name `cart`, one feature `cart`.

```
<service>/
|-- pyproject.toml                  # build backend, dependencies, tool config, import-linter contracts
|-- src/
|   |-- <package>/
|   |   |-- __init__.py             # package marker; exports nothing by default
|   |   |-- py.typed                # PEP 561 marker: the distribution ships its type information
|   |   |-- main.py                 # composition root: build adapters, wire usecases, start the server
|   |   |-- features/
|   |   |   |-- <feature>/          # one directory per bounded feature
|   |   |   |   |-- domain/
|   |   |   |   |   |-- cart.py     # entity and value objects; framework-free
|   |   |   |   |   |-- errors.py   # domain errors for this feature
|   |   |   |   |-- ports/
|   |   |   |   |   |-- cart_repository.py   # one outbound interface per downstream system
|   |   |   |   |-- usecases/
|   |   |   |   |   |-- create_cart.py       # one operation per module
|   |   |   |   |-- adapters/
|   |   |   |   |   |-- inbound/
|   |   |   |   |   |   |-- create_cart_router.py  # driving adapter: FastAPI router
|   |   |   |   |   |-- outbound/
|   |   |   |   |   |       |-- postgres_cart_repository.py  # driven adapter
|   |   |   |-- shared/
|   |   |   |       |-- errors.py       # error catalog discriminated by exception type
|   |   |   |       |-- dto.py          # cross-feature request and response DTOs
|-- tests/
|   |-- features/
|   |   |-- cart/
|   |   |   |-- usecases/
|   |   |   |   |-- test_create_cart.py    # unit test with a hand-written port double
|   |   |   |-- adapters/
|   |   |   |       |-- test_postgres_cart_repository.py  # adapter test against a real dependency
```

Inside the package there is no extra nesting: every layer directory sits directly under the feature directory, so the import path states the layer. The `src/` layout keeps the installed package distinct from the repository root, so an import of `<package>` resolves the installed distribution and cannot pick up a same-named local directory by accident. A flat layout, with the package directory at the repository root instead of under `src/`, is the alternative; the other three variants are drawn in `structure-variants.md`.

## Layer mapping

| Layer | Python module |
| --- | --- |
| `domain` | `src/<package>/features/<feature>/domain` |
| `port` | `src/<package>/features/<feature>/ports` |
| `usecase` | `src/<package>/features/<feature>/usecases` |
| `driving adapter` | `src/<package>/features/<feature>/adapters/inbound` |
| `driven adapter` | `src/<package>/features/<feature>/adapters/outbound` |
| `composition root` | `src/<package>/main.py` |
| `shared` | `src/<package>/shared` |

## Visibility and encapsulation

Python has no private package boundary. A single underscore is a naming convention, and the import system ignores it entirely, so the boundary is the set of modules a module imports, not a modifier on the module.

- A relative import, `from ..ports.cart_repository import CartRepositoryPort`, keeps the coupling inside the package tree.
- An absolute import, `from src.<package>.features.cart.ports.cart_repository import CartRepositoryPort`, hard-codes the source layout above the package. Import the installed package name, `<package>.features...`, never a path under `src/`, or every module breaks when the layout moves.
- `__all__` declares what a module offers a wildcard import. A module with no `__all__` hands `from module import *` every public name it binds, so a re-export becomes accidental API.
- A `__init__.py` that re-exports its submodules turns every package import into an import of all of them, which is the common source of an import cycle. Keep `__init__.py` empty or export one name.
- `if TYPE_CHECKING:` guards an import that exists only for the type checker. The dependency is visible to `mypy` and absent from the runtime import graph, the Python equivalent of `import type`.
- A driven adapter inherits the protocol explicitly, `class PostgresCartRepository(CartRepositoryPort):`, so the contract is checked by the type checker at class creation rather than at the call site.
- A port declares no framework type. Its method signatures mention only `domain` types and the standard library, which is what keeps `domain` and `port` packages framework-free.

## Ports and test doubles

Declare each port as a `typing.Protocol` in `ports/`, one per downstream system, with only the methods the feature calls. A narrowed port is cheap to fake; a wide one grows methods no flow uses.

```python
from typing import Protocol

from ..domain.cart import Cart, CartId


class CartRepositoryPort(Protocol):
    def save(self, cart: Cart) -> None: ...
    def find_by_id(self, cart_id: CartId) -> Cart | None: ...
```

A class satisfies the protocol structurally: right method names and right signatures, no inheritance required. `@runtime_checkable` allows an `isinstance` check, but it compares method names only, never signatures, so the type checker still owns the contract.

Test doubles are hand-written classes that implement the protocol methods the test needs, placed in `tests/` next to the test that uses them, never beside the port in the production tree.

```python
class FakeCartRepository:
    def __init__(self) -> None:
        self.saved: list[Cart] = []

    def save(self, cart: Cart) -> None:
        self.saved.append(cart)

    def find_by_id(self, cart_id: CartId) -> Cart:
        raise AssertionError("find_by_id not expected in this test")
```

An uncalled method raises instead of returning `None`: a silent `None` turns a missing test into a passing one. `unittest.mock.create_autospec` builds a double from the protocol class and derives each signature from it, so a changed port method breaks the double once, at the point the mock is created.

## Naming

| Item | Spelling |
| --- | --- |
| package and module | `snake_case`, matching the directory: `cart_checkout` |
| class | `PascalCase`: `Cart`, `CreateCart` |
| protocol | `PascalCase` with a `Port` suffix: `CartRepositoryPort` |
| function and variable | `snake_case` |
| one-operation module | named for the operation: `create_cart.py` |
| outbound adapter module | named for the system it drives: `outbound/postgres_cart_repository.py` |
| errors | one central module, a discriminated exception type carrying a dedicated error code |

Errors are matched on the exception type and the error code field, never on message text. A message is presentation; the type is contract.

An existing project's spelling wins over this table. Never introduce a second convention beside the one already there.

## Architecture gate

The gate has two parts, because the type checker answers only one question.

The type checker gate: `mypy src` fails when the composition root passes a concrete adapter whose method signature does not satisfy the port.

```python
# src/<package>/main.py
from <package>.features.cart.adapters.outbound.postgres_cart_repository import (
    PostgresCartRepository,
)
from <package>.features.cart.usecases.create_cart import create_cart

repository = PostgresCartRepository(pool)
use_case = create_cart(repository)  # error when the adapter does not satisfy CartRepositoryPort
```

It does not forbid the import itself: a `usecase` that imports a concrete adapter still type-checks as long as the signatures line up. The forbidden edge needs a gate over the import graph.

`import-linter` reads its contracts from `pyproject.toml`. `root_package` is the installed package, contract module names are relative to it, and `include_external_packages = false` keeps third-party libraries out of the graph.

```toml
[tool.importlinter]
root_package = "cart"
include_external_packages = false

[[tool.importlinter.contracts]]
name = "layers"
type = "layers"
layers = [
    "features.cart.adapters.inbound",
    "features.cart.usecases",
    "features.cart.ports",
    "features.cart.domain",
]

[[tool.importlinter.contracts]]
name = "usecases import no adapter"
type = "forbidden"
source_modules = ["features.cart.usecases"]
forbidden_modules = [
    "features.cart.adapters.outbound",
    "features.cart.adapters.inbound",
]

[[tool.importlinter.contracts]]
name = "domain imports nothing internal"
type = "forbidden"
source_modules = ["features.cart.domain"]
forbidden_modules = ["features.cart.adapters", "features.cart.usecases", "shared"]
```

`lint-imports` runs the contracts and reports the importer and the imported module for every violation.

When a project will not take the dependency, the same check is a pytest test that parses the package with `ast`:

```python
import ast
from pathlib import Path

PACKAGE = Path("src/cart")


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            prefix = "." * node.level
            modules.append(prefix + (node.module or ""))
        elif isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
    return modules


def test_usecases_import_no_adapter() -> None:
    for path in (PACKAGE / "features").glob("*/usecases/*.py"):
        for module in imported_modules(path):
            assert ".adapters." not in module, f"{path}: {module}"
```

## Gotchas

- An import executes only when its module is imported. A forbidden edge can sit in the tree unexecuted and fail later, at the moment something first imports that path, often inside a test.
- A circular import between two modules raises `ImportError` at import time. A function-local import works around it and hides the coupling; remove the cycle instead.
- `from module import name` binds the name at import time. Rebinding `name` in `module` later does not change the already-bound reference; a module-level `from x import y` in a cyclic pair is the classic failure.
- A `__init__.py` that re-exports submodules turns a package import into an import of every module it re-exports, and a cycle through it surfaces as a confusing `ImportError`.
- `typing.Protocol` matches structurally: a class with the right method names satisfies the port with no inheritance, so a wrong signature is caught only by the type checker, and at run time a `runtime_checkable` check inspects names only.
- `Any` erases the check at a boundary. `object` plus an explicit narrowing check is the stricter alternative.
- A runtime framework decorator on a `usecase` function binds the framework into the core. Decorators that register routes or consume messages belong on the inbound adapter.
- `pytest` imports `conftest.py` for every test in its tree, so a helper placed there is available everywhere and can quietly become a global dependency.

## Verification

| Command | What it proves |
| --- | --- |
| `mypy src` | the type-checker gate: every protocol is satisfied where it is passed |
| `lint-imports` | the import graph: no forbidden edge, no layer inversion |
| `pytest` | behaviour of the usecases against port doubles, and the adapters |
| `ruff check .` | lint rules, including unused imports and import order |
| `ruff format --check .` | formatting is applied, when the project uses Ruff |
| `python -m build` | the distribution packages and the installed package imports |

## Reference

- `structure.md` for the language-neutral layers, variants, and dependency rule.
- `structure-variants.md` for the four variant trees and the layout audit checklist.
- `structure-go.md`, `structure-rust.md`, `structure-typescript.md`, `structure-java.md` for the same layers in the other languages.
