#!/usr/bin/env python3
"""Repo sanity checks (also run by CI): plugin manifests are valid, every skill has a matching
SKILL.md, every .py compiles, presets are complete, scripts agree on the asset cache folder, and no
personal absolute paths slipped in."""
import ast, json, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
errors = []

plugin = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
market = json.loads((root / ".claude-plugin" / "marketplace.json").read_text())
for key in ("name", "version", "description", "license"):
    if not plugin.get(key):
        errors.append(f"plugin.json is missing '{key}'")
entry = (market.get("plugins") or [{}])[0]
if entry.get("name") != plugin.get("name"):
    errors.append("marketplace.json plugin name differs from plugin.json")
if entry.get("version") != plugin.get("version"):
    errors.append("marketplace.json version differs from plugin.json")
if f"## [{plugin.get('version')}]" not in (root / "CHANGELOG.md").read_text():
    errors.append(f"CHANGELOG.md has no entry for {plugin.get('version')}")

skills = sorted(d for d in (root / "skills").iterdir() if d.is_dir())
if not skills:
    errors.append("no skills found in skills/")

for skill in skills:
    md_path = skill / "SKILL.md"
    if not md_path.exists():
        errors.append(f"{skill.name}: SKILL.md missing")
        continue
    m = re.match(r"---\nname: \"?([\w-]+)\"?\ndescription: .+\n---\n", md_path.read_text())
    if not m:
        errors.append(f"{skill.name}: SKILL.md front matter missing or malformed")
    elif m.group(1) != skill.name:
        errors.append(f"{skill.name}: SKILL.md name '{m.group(1)}' != folder")

    cache_dirs = set()
    for p in skill.rglob("*.py"):
        text = p.read_text()
        try:
            ast.parse(text, filename=str(p))
        except SyntaxError as e:
            errors.append(f"syntax error in {p.relative_to(root)}: {e}")
        cache_dirs.update(re.findall(r"\.cache/([\w-]+)", text))
        for i, line in enumerate(text.splitlines(), 1):
            if re.search(r"['\"]/(home|root|Users)/", line):
                errors.append(f"absolute path in {p.relative_to(root)}:{i}")
    if len(cache_dirs) > 1:
        errors.append(f"{skill.name}: scripts disagree on the asset cache folder: {sorted(cache_dirs)}")

    presets_file = skill / "presets.json"
    if presets_file.exists():
        presets = json.loads(presets_file.read_text())["presets"]
        for name, pr in presets.items():
            for key in ("fonts", "colors"):
                if key not in pr:
                    errors.append(f"{skill.name}: preset {name} is missing '{key}'")
        print(f"{skill.name}: {len(presets)} presets checked")

print(f"plugin {plugin.get('name')} {plugin.get('version')}: {len(skills)} skill(s)")
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("all checks passed")
