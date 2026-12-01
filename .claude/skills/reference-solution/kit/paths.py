"""Where things are, resolved from this file: no path outside the repository is hard-coded in the kit (issue #5).

The kit lives at <repo>/.claude/skills/reference-solution/kit. Three external tools are found through environment variables,
with conventional defaults:
  KOKORO_PYTHON     the Kokoro TTS virtualenv's python   (default ~/.cache/kokoro-tts/.venv/bin/python)
  AUDIO_SKILL_DIR   the audio-version skill's scripts/   (default: <repo>/.claude/skills/audio-version/scripts if present,
                                                         else ~/.claude/skills/audio-version/scripts) — voices and loudness
  C4_SKILL_DIR      the c4-diagrams skill directory      (default: <repo>/.claude/skills/c4-diagrams if present, else the
                                                         installed c4-diagrams@dev-standards plugin in ~/.claude/plugins,
                                                         else ~/.claude/skills/c4-diagrams, else a sibling dev-standards clone)
Everything else (pdf-kit, its fonts and venv, the KaTeX/highlight.js helpers in theory/video) is inside the repo.
scripts/ref_runtime.sh resolves the same values for shell callers; keep the two in step.
"""
import json, os, pathlib

KIT = pathlib.Path(__file__).resolve().parent
SKILL = KIT.parent
REPO = KIT.parents[3]
PDFKIT = REPO / "pdf-kit"
PY = PDFKIT / ".venv" / "bin" / "python"                 # Playwright, lxml: slides, frames, layout gate
FONTS_CONF = PDFKIT / "fonts" / "fonts.conf"
THEORY_VIDEO = REPO / "theory" / "video"                  # tex.js, hl.js (node) and say.py, the course pronunciation map


def kokoro_python() -> pathlib.Path:
    return pathlib.Path(os.environ.get("KOKORO_PYTHON", pathlib.Path.home() / ".cache/kokoro-tts/.venv/bin/python")).expanduser()


def audio_skill_dir() -> pathlib.Path:
    if os.environ.get("AUDIO_SKILL_DIR"):
        return pathlib.Path(os.environ["AUDIO_SKILL_DIR"]).expanduser()
    local = REPO / ".claude" / "skills" / "audio-version" / "scripts"
    return local if local.exists() else pathlib.Path.home() / ".claude/skills/audio-version/scripts"


def c4_skill_dir() -> pathlib.Path:
    if os.environ.get("C4_SKILL_DIR"):
        return pathlib.Path(os.environ["C4_SKILL_DIR"]).expanduser()
    home = pathlib.Path.home()
    local = REPO / ".claude" / "skills" / "c4-diagrams"
    if (local / "scripts/render_c4.py").exists():
        return local
    reg = home / ".claude" / "plugins" / "installed_plugins.json"
    if reg.exists():
        try:
            entries = (json.loads(reg.read_text(encoding="utf-8")).get("plugins") or {}).get("c4-diagrams@dev-standards") or []
            for entry in entries:
                cand = pathlib.Path(entry.get("installPath", "")) / "skills" / "c4-diagrams"
                if (cand / "scripts/render_c4.py").exists():
                    return cand
        except (OSError, ValueError, TypeError):
            pass
    cached = sorted((home / ".claude/plugins/cache/dev-standards/c4-diagrams").glob("*/skills/c4-diagrams"), reverse=True)
    for cand in [
        *cached,
        home / ".claude" / "skills" / "c4-diagrams",
        REPO.parent / "nirmata78" / "dev-standards" / "plugins" / "c4-diagrams" / "skills" / "c4-diagrams",
        REPO.parent / "dev-standards" / "plugins" / "c4-diagrams" / "skills" / "c4-diagrams",
    ]:
        if (cand / "scripts/render_c4.py").exists():
            return cand
    return home / ".claude" / "plugins" / "cache" / "dev-standards" / "c4-diagrams" / "current" / "skills" / "c4-diagrams"


C4_SKILL = c4_skill_dir()
