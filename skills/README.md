# Skills in this plugin

| # | Skill | Invoke | What it does | Status |
|---|---|---|---|---|
| 1 | [`shortsedit_v1`](shortsedit_v1/SKILL.md) | `/video-edit-studio:shortsedit_v1` | Short-form (9:16) talking-head edits: cuts, word-synced captions, memes, site cards, stickers, SFX, loudness-matched mix | Stable (v1.2.0) |
| 2 | `longformedit` | planned | Long-form YouTube edits (code-rendered 3D / documentary style) | Planned, see `ROADMAP.md` |

## Adding a skill
1. Create `skills/<skill_name>/SKILL.md` with front matter `name: <skill_name>` (same as the folder) and a `description` that says when to use it.
2. Put scripts in `skills/<skill_name>/scripts/` and long docs in `references/`.
3. Add a row to the table above and an entry to `CHANGELOG.md`.
4. Run `python3 tools/check.py`.
