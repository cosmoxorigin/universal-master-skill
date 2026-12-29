"""Validate skill structure, links, syntax, schemas and optionally package as .skill zip.

Standard library only.
"""
import argparse
import ast
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile


EXCLUDE_DIRS = {"__pycache__", ".git", ".github", ".venv", "venv", "dist", "build", "tests", "docs"}
EXCLUDE_FILES = {"README.md", ".gitignore"}
EXCLUDE_EXTS = {".pyc", ".pyo", ".pyd", ".skill"}


def parse_frontmatter(text):
    lines = text.splitlines()
    if len(lines) < 3 or lines[0].strip() != "---":
        raise ValueError("SKILL.md missing opening YAML frontmatter delimiter '---'")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        raise ValueError("SKILL.md missing closing YAML frontmatter delimiter '---'")
    meta = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"Invalid frontmatter line: {line!r}")
        k, v = line.split(":", 1)
        k = k.strip()
        v = v.strip()
        if len(v) >= 2 and ((v[0] == '"' and v[-1] == '"') or (v[0] == "'" and v[-1] == "'")):
            v = v[1:-1]
        meta[k] = v
    return meta, "\n".join(lines[end + 1:])


def _read_text(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read()


def validate(skill_dir):
    root = os.path.abspath(skill_dir)
    errors = []
    warnings = []

    skill_md_path = os.path.join(root, "SKILL.md")
    if not os.path.isfile(skill_md_path):
        return {"ok": False, "errors": ["Missing SKILL.md"], "warnings": []}

    raw_skill = _read_text(skill_md_path)
    try:
        meta, body = parse_frontmatter(raw_skill)
    except ValueError as e:
        return {"ok": False, "errors": [str(e)], "warnings": []}

    name = meta.get("name", "")
    desc = meta.get("description", "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        errors.append(f"Invalid skill name {name!r} (expected lowercase hyphen-case)")
    if not desc or len(desc) < 20:
        errors.append("Frontmatter description missing or too short")
    extra_keys = set(meta) - {"name", "description", "license", "compatibility", "metadata"}
    if extra_keys:
        warnings.append("Extra frontmatter keys: " + ", ".join(sorted(extra_keys)))
    if len(raw_skill.splitlines()) > 500:
        warnings.append("SKILL.md exceeds 500 lines")
    if os.path.basename(root) != name:
        warnings.append(f"Directory name {os.path.basename(root)!r} differs from frontmatter name {name!r}")

    # Validate markdown links across SKILL.md and references/*.md
    md_files = [skill_md_path]
    refs_dir = os.path.join(root, "references")
    if os.path.isdir(refs_dir):
        for fn in sorted(os.listdir(refs_dir)):
            if fn.endswith(".md"):
                md_files.append(os.path.join(refs_dir, fn))

    link_count = 0
    for md in md_files:
        content = _read_text(md)
        base = os.path.dirname(md)
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target_path = target.split("#", 1)[0]
            resolved = os.path.normpath(os.path.join(base, target_path))
            link_count += 1
            if not os.path.isfile(resolved):
                errors.append(f"Broken link in {os.path.relpath(md, root)}: {target}")

    # Syntax-check Python scripts
    scripts_dir = os.path.join(root, "scripts")
    py_count = 0
    if os.path.isdir(scripts_dir):
        for fn in sorted(os.listdir(scripts_dir)):
            if fn.endswith(".py"):
                p = os.path.join(scripts_dir, fn)
                py_count += 1
                try:
                    ast.parse(_read_text(p), filename=p)
                except SyntaxError as e:
                    errors.append(f"Syntax error in scripts/{fn}: {e}")

    # Validate JSON & SVG assets
    assets_dir = os.path.join(root, "assets")
    asset_count = 0
    if os.path.isdir(assets_dir):
        for fn in sorted(os.listdir(assets_dir)):
            p = os.path.join(assets_dir, fn)
            if fn.endswith(".json"):
                asset_count += 1
                try:
                    def unique_pairs(items):
                        obj = {}
                        for k, v in items:
                            if k in obj:
                                raise ValueError(f"Duplicate key {k!r}")
                            obj[k] = v
                        return obj
                    json.loads(_read_text(p), object_pairs_hook=unique_pairs)
                except (ValueError, json.JSONDecodeError) as e:
                    errors.append(f"Invalid JSON in assets/{fn}: {e}")
            elif fn.endswith((".svg", ".xml")):
                asset_count += 1
                try:
                    ET.parse(p)
                except ET.ParseError as e:
                    errors.append(f"Invalid XML in assets/{fn}: {e}")

    # Cross-check orphan files across references/, scripts/, assets/
    corpus_parts = [_read_text(md) for md in md_files]
    yaml_path = os.path.join(root, "agents", "openai.yaml")
    if os.path.isfile(yaml_path):
        corpus_parts.append(_read_text(yaml_path))
    if os.path.isdir(scripts_dir):
        for fn in os.listdir(scripts_dir):
            if fn.endswith(".py"):
                corpus_parts.append(_read_text(os.path.join(scripts_dir, fn)))
    corpus = "\n".join(corpus_parts)

    orphans = []
    for sub in ("references", "scripts", "assets"):
        sub_dir = os.path.join(root, sub)
        if not os.path.isdir(sub_dir):
            continue
        for fn in sorted(os.listdir(sub_dir)):
            if fn.endswith(".pyc") or fn == "__pycache__":
                continue
            stem = os.path.splitext(fn)[0]
            if fn not in corpus and not (sub == "scripts" and re.search(rf"\b(?:import\s+{re.escape(stem)}|from\s+{re.escape(stem)}\s+import)\b", corpus)):
                orphans.append(f"{sub}/{fn}")
    if orphans:
        warnings.append("Unreferenced files: " + ", ".join(orphans))

    return {
        "ok": not errors,
        "name": name,
        "skill_md_lines": len(raw_skill.splitlines()),
        "links_checked": link_count,
        "scripts_checked": py_count,
        "assets_checked": asset_count,
        "errors": errors,
        "warnings": warnings,
    }


def package_skill(skill_dir, out_dir, name):
    root = os.path.abspath(skill_dir)
    os.makedirs(out_dir, exist_ok=True)
    archive_path = os.path.join(os.path.abspath(out_dir), f"{name}.skill")
    file_count = 0
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
            for fn in sorted(filenames):
                if fn in EXCLUDE_FILES or (fn.startswith("README.") and fn.endswith(".md")) or os.path.splitext(fn)[1].lower() in EXCLUDE_EXTS:
                    continue
                full = os.path.join(dirpath, fn)
                if os.path.abspath(full) == archive_path:
                    continue
                rel = os.path.relpath(full, root).replace("\\", "/")
                zf.write(full, f"{name}/{rel}")
                file_count += 1
    return {"archive": archive_path, "files": file_count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skill_dir", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    parser.add_argument("--package", help="Output directory to write <name>.skill zip archive if valid")
    args = parser.parse_args()

    report = validate(args.skill_dir)
    if args.package and report["ok"]:
        report["package"] = package_skill(args.skill_dir, args.package, report["name"])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["ok"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
