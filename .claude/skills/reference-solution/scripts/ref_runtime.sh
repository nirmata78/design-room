#!/usr/bin/env bash
# ref_runtime.sh — one place that resolves every tool the reference-solution pipeline needs (issue #5, Workstream 1).
# Source it (`. ref_runtime.sh`) to get the variables, or run `ref_runtime.sh doctor` for a JSON readiness report.
#   REPO   repository root                         KIT   .claude/skills/reference-solution/kit
#   PY     pdf-kit venv python (Playwright, lxml)  TTS   Kokoro venv python ($KOKORO_PYTHON, default ~/.cache/kokoro-tts/.venv/bin/python)
#   C4     c4-diagrams@dev-standards skill root    AUDIO the audio-version skill's scripts ($AUDIO_SKILL_DIR)
# kit/paths.py resolves the same values for Python callers; keep the two in step.
_here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export REPO="${REPO:-$(cd "$_here/../../../.." && pwd)}"
export KIT="$REPO/.claude/skills/reference-solution/kit"
export PY="${REF_PYTHON:-$REPO/pdf-kit/.venv/bin/python}"
export TTS="${KOKORO_PYTHON:-$HOME/.cache/kokoro-tts/.venv/bin/python}"
if [[ -n "${AUDIO_SKILL_DIR:-}" ]]; then export AUDIO="$AUDIO_SKILL_DIR"
elif [[ -d "$REPO/.claude/skills/audio-version/scripts" ]]; then export AUDIO="$REPO/.claude/skills/audio-version/scripts"
else export AUDIO="$HOME/.claude/skills/audio-version/scripts"; fi

_resolve_c4() {
  if [[ -n "${C4_SKILL_DIR:-}" ]]; then echo "$C4_SKILL_DIR"; return; fi
  python3 -c "import sys; sys.path.insert(0, '$KIT'); import paths; print(paths.c4_skill_dir())" 2>/dev/null \
    || echo "$HOME/.claude/skills/c4-diagrams"
}
export C4="$(_resolve_c4)"

doctor() {
  ok() { [[ -e "$1" ]] && echo true || echo false; }
  have() { command -v "$1" >/dev/null 2>&1 && echo true || echo false; }
  cat <<JSON
{"repo": "$REPO", "kit": $(ok "$KIT/dsl.py"), "pdf_kit_python": $(ok "$PY"), "kokoro_python": $(ok "$TTS"),
 "audio_skill": $(ok "$AUDIO/build_audio.py"), "c4_diagrams": $(ok "$C4/scripts/render_c4.py"),
 "ffmpeg": $(have ffmpeg), "node": $(have node),
 "needs": {"diagrams": ["pdf_kit_python", "c4_diagrams"], "deck": ["pdf_kit_python", "node"],
           "markdown": ["node"], "video": ["pdf_kit_python", "kokoro_python", "audio_skill", "ffmpeg"], "publish": ["pdf_kit_python"]}}
JSON
}
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  case "${1:-doctor}" in
    doctor) doctor ;;
    env) echo "REPO=$REPO"; echo "KIT=$KIT"; echo "C4=$C4"; echo "PY=$PY"; echo "TTS=$TTS"; echo "AUDIO=$AUDIO" ;;
    *) echo "usage: ref_runtime.sh [doctor|env]  (or source it)" >&2; exit 2 ;;
  esac
fi
