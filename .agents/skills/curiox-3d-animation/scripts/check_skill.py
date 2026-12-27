#!/usr/bin/env python3
"""Validate CURIOX Antigravity skill structure, YAML frontmatter, links, and Python scripts."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

REQUIRED_DIRS = ("references", "scripts", "templates", "examples")
EXPECTED_NAME = "curiox-3d-animation"
LINK_RE = re.compile(r"\[[^\]]+\]\((\.[^)#]+)\)")


def parse_frontmatter(md_text: str) -> tuple[dict | None, str | None]:
    if not md_text.startswith("---\n"):
        return None, "SKILL.md must start with YAML frontmatter '---'"
    end = md_text.find("\n---\n", 4)
    if end == -1:
        return None, "SKILL.md YAML frontmatter closing '---' not found"
    raw = md_text[4:end]
    try:
        import yaml
    except ImportError:
        return None, "PyYAML is required to validate frontmatter (pip install pyyaml)"
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError as exc:
        return None, f"Invalid YAML frontmatter: {exc}"
    if not isinstance(data, dict):
        return None, "YAML frontmatter must parse to a mapping/object"
    return data, None


def check_skill(skill_dir: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    stats = {
        "references": 0,
        "scripts": 0,
        "templates": 0,
        "examples": 0,
        "links_checked": 0,
        "json_checked": 0,
        "py_checked": 0,
    }

    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        errors.append(f"Missing SKILL.md at {skill_md}")
        return errors, stats

    text = skill_md.read_text(encoding="utf-8")
    fm, fm_err = parse_frontmatter(text)
    if fm_err:
        errors.append(fm_err)
    else:
        assert fm is not None
        if fm.get("name") != EXPECTED_NAME:
            errors.append(f"Frontmatter 'name' must be '{EXPECTED_NAME}', got '{fm.get('name')}'")
        desc = fm.get("description")
        if not isinstance(desc, str) or len(desc.strip()) < 30:
            errors.append("Frontmatter 'description' must be a clear string (>= 30 chars)")

    for sub in REQUIRED_DIRS:
        d = skill_dir / sub
        if not d.is_dir():
            errors.append(f"Missing required directory: {sub}/")
        else:
            files = [p for p in d.iterdir() if p.is_file()]
            stats[sub] = len(files)
            if not files:
                errors.append(f"Directory {sub}/ is empty")

    # Verify relative links across SKILL.md and all markdown reference docs.
    for md_file in sorted(skill_dir.rglob("*.md")):
        md_text = md_file.read_text(encoding="utf-8")
        for match in LINK_RE.findall(md_text):
            stats["links_checked"] += 1
            target = (md_file.parent / match).resolve()
            if not target.exists():
                errors.append(f"Broken relative link in {md_file.relative_to(skill_dir)}: {match}")

    # Syntax-check all Python files without leaving __pycache__ artifacts.
    for py_file in sorted(skill_dir.rglob("*.py")):
        try:
            ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            stats["py_checked"] += 1
        except SyntaxError as exc:
            errors.append(f"Python syntax error in {py_file.relative_to(skill_dir)}: {exc}")

    # Parse-check all JSON files in skill.
    for json_file in sorted(skill_dir.rglob("*.json")):
        try:
            json.loads(json_file.read_text(encoding="utf-8"))
            stats["json_checked"] += 1
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in {json_file.relative_to(skill_dir)}: {exc}")

    return errors, stats


def main() -> int:
    default_dir = Path(__file__).resolve().parent.parent
    skill_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else default_dir
    errors, stats = check_skill(skill_dir)
    if errors:
        print(f"SKILL CHECK FAILED ({skill_dir}):")
        for err in errors:
            print(f"  ERROR: {err}")
        return 1

    print(f"SKILL CHECK PASSED: {skill_dir}")
    print(f"  name       : {EXPECTED_NAME}")
    print(f"  references : {stats['references']} file(s)")
    print(f"  scripts    : {stats['scripts']} file(s)")
    print(f"  templates  : {stats['templates']} file(s)")
    print(f"  examples   : {stats['examples']} file(s)")
    print(f"  links_ok   : {stats['links_checked']} link(s)")
    print(f"  py_checked : {stats['py_checked']} file(s)")
    print(f"  json_valid : {stats['json_checked']} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
