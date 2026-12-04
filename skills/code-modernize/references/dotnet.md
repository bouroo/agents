# C# / .NET — read when the target is a .NET project

Roslyn style (IDE####) and quality (CA####) rules grow per SDK. Discover at the Microsoft Learn code-style and quality rule indexes; `dotnet format --diagnostics <ID>` targets one rule.

## Target

- `TargetFramework` / `LangVersion` in the csproj; `dotnet --version`.
- `.editorconfig` sets rule severity; most modernization IDE rules sit at `suggestion`, so the default `warn` severity skips them. `EnforceCodeStyleInBuild` surfaces them at build.

## Run

```sh
dotnet format style --severity info        # IDE modernization rules
dotnet format analyzers --severity info    # CA + third-party analyzer fixes
dotnet format --verify-no-changes          # CI gate
```

- No built-in dry-run: run on a clean tree and read `git diff` before committing.
- Gotchas: IDE0028 collection expressions can change semantics (`new int[]{}` → `[]` uses a singleton); CA1822 mark-static breaks reflection/virtual dispatch. Fixes marked "needs review" are skipped — review the diff anyway.

## Verify

- `dotnet build && dotnet test`. Re-run to a fixed point.

## Manual pass

- .NET/C# "what's new" deprecations and framework migration guides no fixer covers; legacy .NET Framework → modern .NET is a judgment project (upgrade-assistant), not a sweep.