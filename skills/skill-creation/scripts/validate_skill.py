#!/usr/bin/env python3
"""Validate an Agent Skill directory against the spec and this repo's contract.

Usage:
  python3 scripts/validate_skill.py <skill-dir> [<skill-dir> ...] [--json]

Stdlib only: no install step, no network. Exit 0 when every check passes on
every skill, 1 otherwise. Each check prints PASS/FAIL with the reason, so the
agent can fix the named defect and re-run.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MIN_DESCRIPTION = 40
MAX_BODY_LINES = 500
MAX_BODY_TOKENS = 5000
INVOCATIONS = {"auto", "dual"}
SCOPES = {"full", "lite"}


class FrontmatterError(ValueError):
    pass


def _scalar(raw: str) -> str:
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def _indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _block_scalar(lines: list[str], start: int, style: str) -> tuple[str, int]:
    """Collect an indented block scalar. Returns (text, next_index)."""
    body: list[str] = []
    index = start
    base = None
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            body.append("")
            index += 1
            continue
        pad = _indent_of(line)
        if pad == 0:
            break
        if base is None:
            base = pad
        body.append(line[base:])
        index += 1
    while body and not body[-1]:
        body.pop()
    text = "\n".join(body)
    if style.startswith(">"):
        text = " ".join(part.strip() for part in text.splitlines() if part.strip())
    return text, index


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse the YAML subset a SKILL.md frontmatter uses.

    Supports scalars, one level of nested maps, lists of scalars, and block
    scalars (| and >). Raises FrontmatterError when the shape is unusable.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("SKILL.md must open with a `---` frontmatter block")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise FrontmatterError("frontmatter block is never closed")
    body = "\n".join(lines[end + 1 :])

    data: dict = {}
    index = 1
    while index < end:
        line = lines[index]
        index += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if _indent_of(line) != 0:
            raise FrontmatterError(f"unexpected indentation: {line!r}")
        match = re.match(r"^([A-Za-z0-9_.-]+):(.*)$", line)
        if not match:
            raise FrontmatterError(f"frontmatter line is not `key: value`: {line!r}")
        key, raw = match.group(1), match.group(2).strip()

        if raw in ("|", "|-", "|+", ">", ">-", ">+"):
            value, index = _block_scalar(lines[:end], index, raw)
            data[key] = value
            continue

        if raw == "":
            nested: dict = {}
            items: list[str] = []
            while index < end:
                nxt = lines[index]
                if not nxt.strip():
                    index += 1
                    continue
                if _indent_of(nxt) == 0:
                    break
                item = re.match(r"^\s*-\s*(.*)$", nxt)
                if item:
                    items.append(_scalar(item.group(1)))
                    index += 1
                    continue
                sub = re.match(r"^\s+([A-Za-z0-9_.-]+):(.*)$", nxt)
                if not sub:
                    raise FrontmatterError(f"frontmatter line is not `key: value`: {nxt!r}")
                nested[sub.group(1)] = _scalar(sub.group(2))
                index += 1
            data[key] = items if items else nested
            continue

        data[key] = _scalar(raw)
    return data, body


def _owning_skill(body: str, ref: str, own_name: str) -> str | None:
    """Name the sibling skill a path belongs to, when the body says so.

    A reference like "the `plan-first` skill's `scripts/x.py`" points into another
    skill's directory, so it is resolved there rather than locally.
    """
    pattern = re.compile(
        r"`([a-z0-9-]+)`\s+skill'?s?\s+(?:own\s+)?`?" + re.escape(ref),
    )
    for match in pattern.finditer(body):
        name = match.group(1)
        if name != own_name:
            return name
    return None


def check_skill(skill_dir: Path) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, message: str) -> None:
        results.append((name, ok, message))

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        add("skill.md present", False, f"{skill_md} not found")
        return results
    add("skill.md present", True, str(skill_md))

    text = skill_md.read_text(encoding="utf-8")
    try:
        meta, body = parse_frontmatter(text)
    except FrontmatterError as exc:
        add("frontmatter parses", False, str(exc))
        return results
    add("frontmatter parses", True, "frontmatter block read")

    name = meta.get("name", "")
    if not name:
        add("name present", False, "frontmatter has no `name`")
    else:
        add("name present", True, name)
        add(
            "name matches directory",
            name == skill_dir.name,
            f"name={name!r} directory={skill_dir.name!r}",
        )
        add(
            "name format",
            bool(NAME_RE.match(name)) and len(name) <= MAX_NAME,
            f"{name!r} must be lowercase-hyphen alphanumeric, <= {MAX_NAME} chars",
        )

    description = meta.get("description", "")
    if not isinstance(description, str) or not description.strip():
        add("description present", False, "frontmatter has no `description`")
    else:
        add("description present", True, f"{len(description)} chars")
        add(
            "description length",
            MIN_DESCRIPTION <= len(description) <= MAX_DESCRIPTION,
            f"{len(description)} chars must be within {MIN_DESCRIPTION}..{MAX_DESCRIPTION}",
        )

    metadata = meta.get("metadata", {})
    if not isinstance(metadata, dict):
        add("metadata is a map", False, f"metadata must be a map, got {type(metadata).__name__}")
        metadata = {}
    else:
        add("metadata is a map", True, ", ".join(sorted(metadata)) or "(empty)")

    invocation = metadata.get("invocation", "")
    scope = metadata.get("auto_scope", "")
    add(
        "metadata.invocation",
        invocation in INVOCATIONS,
        f"{invocation!r} must be one of {sorted(INVOCATIONS)}",
    )
    add(
        "metadata.auto_scope",
        scope in SCOPES,
        f"{scope!r} must be one of {sorted(SCOPES)}",
    )
    add(
        "invocation matches scope",
        (invocation, scope) in (("auto", "full"), ("dual", "lite")),
        f"{invocation}/{scope} must be auto/full or dual/lite",
    )

    lines = body.splitlines()
    add(
        "body length",
        len(lines) <= MAX_BODY_LINES and len(body) // 4 <= MAX_BODY_TOKENS,
        f"{len(lines)} lines (~{len(body) // 4} tokens); limits are {MAX_BODY_LINES} lines / {MAX_BODY_TOKENS} tokens",
    )

    refs = set(re.findall(r"(?:references|scripts|assets)/[A-Za-z0-9_.\-/]+", body))
    missing = []
    for ref in sorted(refs):
        if (skill_dir / ref).exists():
            continue
        owner = _owning_skill(body, ref, skill_dir.name)
        if owner and (skill_dir.parent / owner / ref).exists():
            continue
        missing.append(ref)
    add(
        "referenced files resolve",
        not missing,
        "all resolve" if not missing else "missing: " + ", ".join(missing),
    )
    nested = sorted(r for r in refs if r.count("/") > 1)
    add(
        "references one level deep",
        not nested,
        "all one level" if not nested else "too deep: " + ", ".join(nested),
    )
    absolute = sorted(
        set(re.findall(r"(?<![\w/])/(?:Users|home|var|tmp|opt|etc)/[\w./-]+", body))
    )
    add(
        "no absolute paths",
        not absolute,
        "none" if not absolute else ", ".join(absolute),
    )
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("skill_dirs", nargs="+", help="skill directories to validate")
    parser.add_argument("--json", action="store_true", help="emit machine-readable results")
    args = parser.parse_args()

    payload = []
    failed = 0
    for raw in args.skill_dirs:
        skill_dir = Path(raw).resolve()
        checks = check_skill(skill_dir)
        bad = [c for c in checks if not c[1]]
        failed += len(bad)
        payload.append(
            {
                "skill": str(skill_dir),
                "passed": not bad,
                "checks": [{"name": n, "passed": ok, "message": m} for n, ok, m in checks],
            }
        )
        if args.json:
            continue
        print(f"== {skill_dir}")
        for name, ok, message in checks:
            print(f"  {'PASS' if ok else 'FAIL'}  {name}: {message}")

    if args.json:
        print(json.dumps({"skills": payload, "failures": failed}, indent=2))
    else:
        print()
        print("FAILURES:" if failed else "All checks passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
