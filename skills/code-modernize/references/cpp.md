# C / C++ — read when the target is a C/C++ project with a compile database

clang-tidy's `modernize-*` group grows per LLVM release and reaches newer standards than older docs imply. Discover with `--list-checks`, never a recalled list.

## Target

- `-std=c++XX` in the build flags (CMake `CMAKE_CXX_STANDARD`). clang-tidy does not bump the standard — set it first; checks suggest features up to the compiled standard.
- A `compile_commands.json` is required: CMake `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON` (Makefile/Ninja generators only) or `bear -- make`. `-p <dir>` points at it.

## Run

```sh
clang-tidy --list-checks -checks='*'        # discover; modernize-* group
clang-tidy --verify-config                  # misspelled checks are silent otherwise
run-clang-tidy -p <build> -header-filter='.*' -checks='-*,modernize-*' -fix
```

- `run-clang-tidy` covers the whole database; `-header-filter='.*'` fixes headers too; fixes are applied at the end via clang-apply-replacements. Single file: `clang-tidy -p <build> -checks='-*,modernize-*' -fix <file>`.
- Preview without applying: `-export-fixes fixes.yml`, review, then apply.
- `.clang-tidy` config; a subfolder file replaces the root's unless `InheritParentConfig: true`.

## Verify

- Project build + tests; re-run clang-tidy to a fixed point.

## Manual pass

- Standard "what's new" deprecations/removals (e.g. `std::auto_ptr`) and judgment migrations no check covers.