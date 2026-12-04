# Java / JVM — read when the target is a Maven or Gradle project

OpenRewrite recipes and their distribution change across releases. Discover recipes at docs.openrewrite.org/recipes — never hardcode recipe names. Fetch the target JDK's release notes and run `jdeprscan` for what recipes leave behind.

## Target

- `maven.compiler.release` (or source/target), Gradle toolchain `languageVersion`; `java -version`.
- Composite per-LTS upgrade recipes (named for the target JDK, discovered in the catalog) each include the previous — run one LTS at a time for reviewable diffs.

## Run

```sh
# Maven, no build-file change. Preview (dryRun writes a patch, changes nothing):
mvn -U org.openrewrite.maven:rewrite-maven-plugin:dryRun \
  -Drewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-migrate-java:RELEASE \
  -Drewrite.activeRecipes=<recipe-from-catalog>
# Apply: replace the dryRun goal with run
```

- Gradle: apply the `org.openrewrite.rewrite` plugin, set `activeRecipe`, run `gradle rewriteRun`.
- Distribution/license gotcha: OpenRewrite artifacts may live in an authenticated repository rather than Maven Central, and some migrate recipes carry a source-available license, not Apache-2.0. Verify resolution and license before adding to a build; Maven Central may lag.
- Framework recipes live in their own modules (rewrite-spring for Spring Boot majors; javax→jakarta migration).

## Verify

- `mvn verify` / `gradle build` + tests. `jdeprscan --release <N>` finds deprecated-for-removal APIs the recipes missed; fix by hand or language-aware tooling.

## Manual pass

- JDK release-note removals and judgment migrations (dependency/framework majors) are behavior-relevant (`INTENT:` + approval).
- Kotlin has no comparable standalone fixer — use IDE inspections / detekt and the manual pass.