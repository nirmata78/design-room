# `c4-structurizr`

Local-first C4 architecture diagramming skill for **Claude CLI**, **Antigravity (Gemini)**, and **Grok**. Converts **Structurizr DSL** workspaces into `1920×1080`-ready SVGs drawn in the c4model.com style with Google colours (`scripts/c4draw.py`, laid out on a per-view grid), reveal plans, and optional `@2x` PNGs. Pure Python: no Java, no Docker.

## Multi-Agent Discovery
- **Claude CLI:** `.claude/skills/c4-structurizr/SKILL.md`
- **Antigravity (Gemini) / Gemini CLI:** `.agents/skills/c4-structurizr` (symlinked to `.claude/skills/c4-structurizr`)
- **Grok (xAI API / CLI):** `schemas/tool-definition.json` (OpenAI/xAI `tools` JSON array) + `SKILL.md`

## Quickstart

```bash
# Parse, draw every view and gate-check a workspace
pdf-kit/.venv/bin/python .claude/skills/c4-structurizr/scripts/render_c4.py \
  --dsl path/to/workspace.dsl \
  --spec path/to/views.json \
  --out path/to/svg \
  --png                        # optional: @2x previews via Playwright Chromium

# Optional second opinion from the Structurizr CLI (needs Docker): add --use-structurizr-cli
```

## Components

| Path | Responsibility |
| :--- | :--- |
| `SKILL.md` | Agent instructions, C4 hierarchy rules, the supported DSL subset, slot budgets and workflow |
| `scripts/c4draw.py` | DSL parser, model, grid layout, routing, shapes, overlays, reveal plans and the legibility gate |
| `scripts/render_c4.py` | CLI: parse → draw every view in `views.json` → gate report (→ `@2x.png`); opt-in Structurizr CLI check |
| `resources/fonts/` | Inter (OFL), used by the `--png` previews |
| `schemas/tool-definition.json` | OpenAI / xAI Grok function-calling tool definitions |

## Tests

```bash
pdf-kit/.venv/bin/pytest .claude/skills/c4-structurizr/tests/ -v
```
