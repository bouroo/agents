# JavaScript / TypeScript — read when the target is a JS/TS project

ESLint rule sets, plugin presets, and framework codemods change every release. Discover with `npx eslint --print-config <file>`, the typescript-eslint rules index (fixable / suggestion / type-checked flags), and the framework's upgrade guide. Use the linter the project already configures (ESLint or Biome) — never introduce a second.

## Target

- tsconfig `target`/`lib`, package.json `engines`, and the framework major version gate what is safe. Current ESLint is flat-config (`eslint.config.{js,mjs,cjs}`, ESM or CommonJS per package `type`); the legacy `.eslintrc` format was removed.
- Modern idioms can break the target: `.at()` types its result as `T | undefined`, so a chained access fails `--strict` on an older target/lib. Check target/engines before applying.

## Run

```sh
npx eslint . --fix-dry-run     # preview
npx eslint . --fix             # apply safe fixes
npx eslint . --fix --fix-type suggestion   # suggestions are behavior-relevant — review
```

- Biome equivalent: `biome check --write .` (`--unsafe` for unsafe fixes).
- typescript-eslint typed linting (`parserOptions.projectService`) catches what syntax cannot (floating promises).
- unicorn preset (`recommended` / `unopinionated`) supplies modern-idiom rules; most are autofixable.
- Framework codemods: `npx @next/codemod <transform> <path>` (`--dry`/`--print`); `npx codemod <registry-transform>` (e.g. `react/19/replace-reactdom-render`); jscodeshift `-t transform --parser=tsx --dry --print`. Pin exact versions — `@latest` makes reruns non-reproducible.
- Order: framework codemods → team transforms → `eslint --fix` (lint assumes the final shape). Monorepo: migrate leaf packages first.

## Verify

- `npx tsc --noEmit`, project tests + build. Re-run fixers to a fixed point.

## Manual pass

- Framework major migration guides and removed APIs no codemod covers; JS→TS (ts-migrate) is a judgment project, not a sweep — its `any`s and suppressions are the next work list.