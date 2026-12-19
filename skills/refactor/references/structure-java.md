# Java project structure — read when the target is a Java project and the layout is in question


This file instantiates the language-neutral structure rules in [structure.md](structure.md) for Java. Layer names, dependency direction, layout variants, and migration rules come from that file; read it first, then apply the package and JPMS spelling, the interface-port rules, and the executable gate below.

Java instantiates the layers as packages under `src/main/java/com/<org>/<service>/`, one package per layer per feature, with the composition root as the application class above `features/`. The fact that shapes everything is that a package name alone carries no boundary: the layering holds only while access modifiers, JPMS `exports`, or an ArchUnit rule make the forbidden edge a compile-time or test failure.

## Canonical layout

The `feature slice` variant in real Java paths, built by Maven `pom.xml` or Gradle `build.gradle`:

```
<service>/
├── pom.xml                          # or build.gradle; declares the build and test scope dependencies
├── src/
│   ├── main/
│   │   ├── java/
│   │   │   └── com/<org>/<service>/
│   │   │       ├── Application.java         # composition root: build adapters, wire usecases, start the server
│   │   │       ├── features/
│   │   │       │   └── cart/                # one package per bounded feature
│   │   │       │       ├── domain/
│   │   │       │       │   ├── Cart.java    # entity; framework-free
│   │   │       │       │   └── CartError.java
│   │   │       │       ├── port/
│   │   │       │       │   └── CartRepository.java   # outbound interface
│   │   │       │       ├── usecase/
│   │   │       │       │   └── CreateCartUseCase.java
│   │   │       │       └── adapter/
│   │   │       │           ├── inbound/
│   │   │       │           │   └── CartResource.java  # driving adapter: JAX-RS resource
│   │   │       │           └── outbound/
│   │   │       │               └── PostgresCartRepository.java  # driven adapter
│   │   │       └── shared/
│   │   │           ├── ErrorCatalog.java    # central error catalog
│   │   │           └── ApiResponse.java     # response envelope and cross-feature DTOs
│   │   └── resources/               # application.properties, migrations, non-code resources
│   └── test/
│       └── java/                    # tests mirror the main package path
└── module-info.java                 # only when the project uses JPMS
```

A feature package holds only what that feature owns. Code two features need moves to `shared/`, never to whichever feature needed it first.

Multi-module alternative: each feature becomes its own Maven or Gradle module under the reactor, and the dependency direction is declared in the build file rather than only in package names, so `usecase` module cannot declare a dependency on the `adapter.outbound` module. Example Maven module descriptor:

```xml
<dependency>
  <groupId>com.example</groupId>
  <artifactId>cart-usecase</artifactId>
  <version>${project.version}</version>
</dependency>
```

The `cart-usecase` module declares `cart-domain` and `cart-port` and nothing else. For the `flat layered`, `service-oriented`, and `domain packages at the root` trees, open `structure-variants.md`.

## Layer mapping

| Layer | Java package |
| --- | --- |
| `domain` | `com.<org>.<service>.features.<feature>.domain` |
| `port` | `com.<org>.<service>.features.<feature>.port` |
| `usecase` | `com.<org>.<service>.features.<feature>.usecase` |
| `driving adapter` | `com.<org>.<service>.features.<feature>.adapter.inbound` |
| `driven adapter` | `com.<org>.<service>.features.<feature>.adapter.outbound` |
| `composition root` | application class or Spring configuration class in `com.<org>.<service>` |
| `shared` | `com.<org>.<service>.shared` |

The package is the unit the gate reads, so a type in the wrong package is a violation even when its imports are legal.

## Visibility and encapsulation

Java's access modifiers are the first boundary, ordered `private` beats package-private beats `protected` beats `public`.

- Default package-private scope keeps a class visible only inside its own package. A `domain` class must not be touched from outside its package, so declare it with no modifier.
- A `public` type in a `domain` package leaks the domain into every other package and needs a deliberate reason. Usually the reason is that a `usecase` in another package needs the type, and that is what the `port` and `usecase` packages already provide.
- JPMS `module-info.java` gives a compile-time module boundary. A `requires` clause names what a module reads, and an `exports` clause makes a package part of the module's public surface. A `domain` package no other module may touch is simply not exported.

```java
module com.example.service {
    requires java.net.http;
    requires com.example.service.domain;
}
```

- A module that is not exported cannot be imported at compile time by any other module, so the forbidden edge fails the build rather than a review.
- Naming alone enforces nothing: the compiler does not read package names. Static analysis with ArchUnit replaces the need to rely on reviewers noticing a leak, and it runs in the same build as the tests.

## Ports and test doubles

Declare each port as an interface in `port/`, one interface per downstream, holding only the methods this feature calls. The interface carries no framework annotation, so `domain` and `port` stay framework-free.

```java
package com.example.service.features.cart.port;

import com.example.service.features.cart.domain.Cart;

public interface CartRepository {
    void save(Cart cart);
    Cart findById(String id);
}
```

- A driven adapter implements the interface, and the compiler checks the signatures where the composition root passes the adapter to the usecase.
- Test doubles live under `src/test/java` mirroring the dot-separated package path of the class under test, for example `src/test/java/com/example/service/features/cart/usecase/CreateCartUseCaseTest.java`.
- Mockito extends the test class: `@ExtendWith(MockitoExtension.class)` with `@Mock CartRepository repository` and `@InjectMocks CreateCartUseCase useCase`.
- A hand-written double implements the port directly when the test needs stateful behaviour Mockito does not model well.
- Every port method gets a double. An uncalled method throws instead of returning `null`, so a missing test fails instead of passing silently.
- Errors live in one central package and are matched by exception type, never by message text. A message is presentation; a type is contract.

## Naming

| Item | Spelling |
| --- | --- |
| package | lowercase, no underscores (`features.cart.usecase`) |
| class | PascalCase (`CartRepository`) |
| interface | PascalCase, no `I` prefix (`CartRepository`, not `ICartRepository`) |
| method and field | camelCase (`findById`) |
| constant | `UPPER_SNAKE_CASE` (`MAX_LINE_ITEMS`) |
| class holding one operation | named for the operation (`CreateCartUseCase`) |
| outbound adapter | named for the downstream system it drives (`PostgresCartRepository`) |
| errors | one central package, discriminated by exception type |

An existing project's spelling wins over this table. Never introduce a second convention beside the one already there.

## Architecture gate

The gate has two parts, because the compiler answers only the question the module graph asks.

First, when JPMS is in use, `module-info.java` declares `requires` in one direction only, so a forbidden edge is a compile error:

```java
// src/main/java/module-info.java
module com.example.service {
    requires com.example.service.domain;
    requires com.example.service.adapter.outbound.postgres;
}
```

`com.example.service.domain` does not require `com.example.service.adapter.outbound.postgres`, so an import of a persistence type from `domain` fails at compile time. It says nothing about a `usecase` importing an adapter, and nothing about a project without modules.

Second, a runnable ArchUnit test in `src/test/java` covers both:

```java
package com.example.service.architecture;

import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.classes;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

@AnalyzeClasses(packages = "com.example.service", importOptions = ImportOption.DoNotIncludeTests.class)
class ArchitectureTest {

    @ArchTest
    static final ArchRule domain_is_framework_free =
        noClasses().that().resideInAPackage("..domain..")
            .should().dependOnClassesThat()
            .resideInAnyPackage("..adapter.outbound..", "org.springframework..");

    @ArchTest
    static final ArchRule usecase_does_not_reach_adapters =
        noClasses().that().resideInAPackage("..usecase..")
            .should().dependOnClassesThat().resideInAPackage("..adapter.outbound..");

    @ArchTest
    static final ArchRule domain_depends_only_on_itself =
        classes().that().resideInAPackage("..domain..")
            .should().onlyDependOnClassesThat()
            .resideInAnyPackage("..domain..", "java..");
}
```

`ImportOption.DoNotIncludeTests.class` exempts the test source set, so a test that wires both sides of the boundary is not reported as a violation.

The runner dependency, test scope only:

```xml
<dependency>
  <groupId>com.tngtech.archunit</groupId>
  <artifactId>archunit-junit5</artifactId>
  <version>1.3.0</version>
  <scope>test</scope>
</dependency>
```

## Gotchas

- A Spring `@Entity` or `@Service` annotation on a `domain` class pulls the framework into the domain. Persistence annotations belong on the outbound adapter's own persistence model, and the adapter maps it to the domain entity.
- A `public` domain class is reachable from any package, which erases the package boundary the layout claims. The package-private default keeps it.
- JPMS `requires` is not transitive by default, and that is the point: a module that requires the domain module must not re-export it with `requires transitive`, or everyone who requires that module sees the domain and the compile-time boundary disappears.
- JPMS makes a forbidden edge a build failure, but it also multiplies build time and module descriptor maintenance. Adopt it deliberately, not by default.
- Static analysis tools read bytecode. A violation introduced through reflection or a string-built class name is invisible to the rule.
- A wildcard package pattern such as `..domain..` matches any package with that segment, so a package named `domain` in a test fixture or an unrelated area is caught too. Narrow the root package passed to `@AnalyzeClasses`.
- An ArchUnit rule that passes on an empty class set proves nothing. Assert the class count, or the rule silently stops covering a package after a rename.

## Verification

| Command | What it proves |
| --- | --- |
| `./mvnw -q verify` | full build with the ArchUnit test in the test phase |
| `./gradlew build` | the same for a Gradle project |
| `./mvnw -q test -Dtest=*ArchitectureTest` | the architecture gate alone, fast enough for a pre-commit hook |
| `./gradlew test --tests '*ArchitectureTest'` | the same for a Gradle project |
| `./mvnw -q checkstyle:check` | the project's own static analysis, when Checkstyle is declared |
| `./mvnw -q spotless:check` | formatting drift, when Spotless is declared |

Run the gate command alone first: it names the offending class and line. A red full build with a green gate means the failure is elsewhere.

## Reference

- `structure.md` for the language-neutral layers, variants, and dependency rule.
- `structure-variants.md` for the four variant trees and the layout audit checklist.
- `structure-go.md`, `structure-rust.md`, `structure-typescript.md`, `structure-python.md` for the same layers in the other languages.
