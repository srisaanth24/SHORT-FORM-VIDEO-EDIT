#!/usr/bin/env python3
"""Repo sanity checks (also run by CI): every .py compiles, presets.json is valid and complete,
SKILL.md has front matter, and no personal absolute paths slipped in."""
import ast, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
skill = root / "shortsedit_v1"
errors = []

for p in skill.rglob("*.py"):
    try:
        ast.parse(p.read_text(), filename=str(p))
    except SyntaxError as e:
        errors.append(f"syntax error in {p.relative_to(root)}: {e}")
    for i, line in enumerate(p.read_text().splitlines(), 1):
        if re.search(r"['\"]/(home|root|Users)/", line):
            errors.append(f"absolute path in {p.relative_to(root)}:{i}")

cache_dirs = set()
for p in skill.rglob("*.py"):
    cache_dirs.update(re.findall(r"\.cache/([\w-]+)", p.read_text()))
if len(cache_dirs) > 1:
    errors.append(f"scripts disagree on the asset cache folder: {sorted(cache_dirs)}")

presets = json.loads((skill / "presets.json").read_text())["presets"]
for name, pr in presets.items():
    for key in ("fonts", "colors"):
        if key not in pr:
            errors.append(f"preset {name} is missing '{key}'")

md = (skill / "SKILL.md").read_text()
m = re.match(r"---\nname: \"?([\w-]+)\"?\ndescription: .+\n---\n", md)
if not m:
    errors.append("SKILL.md front matter missing or malformed")
elif m.group(1) != skill.name:
    errors.append(f"SKILL.md name '{m.group(1)}' != folder '{skill.name}'")

print(f"{len(presets)} presets checked")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("all checks passed")
