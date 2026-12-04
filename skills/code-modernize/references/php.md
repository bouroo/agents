# PHP — read when the target is a Composer project

Rector rules, sets, and levels change per release. Discover at getrector.com/documentation (rules, sets, levels) — never hardcode the rule list. `vendor/bin/rector` offers to generate rector.php.

## Target

- `require.php` in composer.json is the floor; Rector reads it and will not add features beyond that version. `php -v` for the runtime.

## Run

- rector.php: `RectorConfig::configure()->withPaths([...])` plus either `->withPhpSets()` (all PHP sets up to the composer version) or `->withPhpLevel(N)` (incremental: N rules — raise by one, review a small diff, merge, repeat). `LevelSetList::UP_TO_PHP_<ver>` / `SetList::PHP_<ver>`; prepared sets `deadCode` / `codeQuality` / `typeDeclarations`.

```sh
vendor/bin/rector process --dry-run   # preview; exit 1 when it would change a file (CI gate)
vendor/bin/rector process             # apply
vendor/bin/rector process --clear-cache   # when a rule change is not picked up
```

- `--composer-based` runs only sets bound to installed package versions; framework sets cover Symfony/Laravel/PHPUnit/Doctrine upgrades.

## Verify

- Project tests + PHPStan; re-run `rector process --dry-run` to a fixed point.

## Manual pass

- PHP release-note deprecations/removals and judgment migrations no rule covers (`INTENT:` + approval).