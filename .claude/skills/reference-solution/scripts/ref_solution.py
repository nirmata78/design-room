#!/usr/bin/env python3
"""ref_solution.py — the deterministic, staged runner for a reference solution (issue #5, Workstream 1).

    ref_solution.py <stage> <SD-NN | solution dir> [--keep-intermediates] [--no-video] [--encoder x264|videotoolbox]
                    [--verbose] [--log [FILE|off]]
    ref_solution.py batch <SD-NN …> | --all-ready | --changed | --stale-render  [--jobs auto|N] [--keep-going] [--encoder …]

Two phases (issue #13):  1 authoring — "author", seconds, no TTS or ffmpeg: all an AI agent runs
                         2 rendering — "batch", from a terminal, no AI: many videos through shared, CPU-bounded pools

Stages (each prints one JSON object on stdout and exits 0 on "ok"):
    doctor     what is installed (ref_runtime.sh doctor)
    outline    video/OUTLINE.md exists and states the scale line; creates it from the template if missing
    diagrams   video/svg/ from workspace.dsl + views.json (c4-diagrams) and video/diagrams.py (sequences, ERDs, figures)
    deck       video/src/gen.py → slides + narration (build intermediates), then the 1080p layout gate
    markdown   video/src/gen.py → SD-NN_<Title>_Reference_Design.md, then the GitHub lint (md_github.py)
    video      gen.py → frames (one Chromium pass: the layout gate, then element screenshots, cached by slide HTML) →
               narrated <stem>.mp4 + .srt + .vtt (TTS pool for uncached sentences, per-slide segments encoded in parallel
               and cached); cleans intermediates. --encoder videotoolbox for a fast draft; the published master is x264.
    publish    video/publish/* from video/publish/meta.json (publish_kit.py)
    clean      removes every build intermediate (frames, slides HTML, scripts, layout reports, PDFs)
    meta-check video/publish/meta.json against the platform limits and META["say"], before any MP4 exists (meta_check.py)
    sheet      the one-page A4 recap sheet from sheet.json + the recap view → SD-NN_<Title>_Recap_Sheet.pdf (sheet.py)
    social     the animated social card from social.json + the recap view → video/publish/social-card.gif
               (social_card.py; --theme dark|light, --aspect 4:5|16:9, --duration 10–12; about 30 s, ffmpeg)
    author     phase 1: outline → diagrams → deck → markdown → sheet → social-check → meta-check
               (social-check: the card's HTML and gate only, no media; skipped with a warning without social.json)
    batch      phase 2: gates → frames (one Chromium) → TTS (one pool) → masters + segments (one pool) → publish → QA →
               clean, for many solutions, with one report (batch.py)
    all        diagrams → deck → markdown → video → publish → clean   (--no-video stops after markdown)

The one command (2026-12-05):
    up SD-NN […] [--wait] [--retry] [--no-video]   audit, rebuild what is stale and queue the video for a detached render
               worker; "needs_authoring" lists the gaps an agent has to close first. Without an id: the render queue.
               Everything below is what `up` is made of.

Fleet maintenance (issue #21; VERSION.json, MIGRATIONS.md):
    audit      [SD-NN …] | --all   classify every solution (UP_TO_DATE · RENDER_ONLY · PATCH_AUTHOR · RECUT_AUTHOR) and its
               YouTube status; read-only, JSON on stdout, table on stderr (--table: on stdout) · --tier · --youtube ·
               --recipes · --deep (deck, sheet and card gates on a copy) · --fail-below <tier> · --isolated (skip C14)
    upgrade-plan  [SD-NN …] [--tier patch|recut|all] [--limit N] [--isolated]   the AI work queue (scripts/upgrade_fleet.sh)
    refresh-assets [SD-NN …] | --stale [--include-social]   no AI, no TTS: diagrams, markdown, sheet, social, build.json
    record-upload SD-NN --youtube-url URL [--disposition unlisted_redirect|deleted] [--uploaded-at YYYY-MM-DD]
    sync-indexes  [SD-NN …] | --all [--dry-run]   VIDEOS.md Length and Watch from the receipts; index links checked
    stamp-build   [SD-NN …] | --all-fresh   seed video/publish/build.json for what is already built, without encoding
    batch --stale-render   every ready solution whose render receipt (R03) is missing or stale

Status values: ok · outline_created · solution_not_found · diagram_gate_failed · dsl_error · missing_reveal_markers ·
layout_gate_failed · markdown_lint_failed · meta_check_failed · render_failed · publish_failed · missing_dependency;
batch adds batch_failed (see each solution's status), qa_failed and not_rendered.
Every non-ok result carries a "remedy" an agent can act on, and "log" with the tail of the failing tool's output.
Exit codes: 0 ok · 1 a stage failed · 2 usage or missing solution.

Timings (issue #7): every tool prints "[time] <step>: <s> s · key=value …"; each stage's JSON carries them as "timings"
and the render log (video/logs/) ends each stage with a timing table. --verbose (REF_VERBOSE=1) adds one log line per
frame, sentence, audio line and segment with its cache decision. Caches live in $SD_CACHE (default ~/.cache/sd-course):
tts/ lines/ master/ frames/ segments/ — deleting the folder only costs time.
"""
from __future__ import annotations

import argparse, contextlib, json, os, pathlib, re, shutil, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
SKILL = HERE.parent
KIT = SKILL / "kit"
sys.path.insert(0, str(KIT))
import audit, build_state, fleet, paths  # noqa: E402,E401

REPO = paths.REPO
PY = str(paths.PY)
INTERMEDIATES = ["frames", "frames-theory", "video-slides.html", "video-theory.html", "layout-report.txt",
                 "layout-report-theory.txt", "build.log", "__pycache__", "src/__pycache__"]
INTERMEDIATE_GLOBS = ["*.script.md", "*.built.html", "*.pdf", ".v1-retrofit-*"]


def out(status: str, stage: str, **kw) -> dict:
    return {"status": status, "stage": stage, **kw}


LOG: dict = {"fh": None}       # --log: every tool's output, line by line, with wall-clock stamps and per-step timings


def log_line(msg: str) -> None:
    if LOG["fh"]:
        LOG["fh"].write(f"{time.strftime('%H:%M:%S')}  {msg}\n")
        LOG["fh"].flush()


def run(cmd: list[str], cwd: pathlib.Path | None = None, env: dict | None = None) -> tuple[int, str]:
    e = os.environ.copy()
    e.update(env or {})
    if not LOG["fh"]:
        t0 = time.time()
        p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=e, capture_output=True, text=True)
        o = (p.stdout or "") + (p.stderr or "")
        collect_timings(o)
        TIMINGS.append({"step": "$ " + pathlib.Path(cmd[1] if len(cmd) > 1 else cmd[0]).name, "s": round(time.time() - t0, 1)})
        return p.returncode, o
    t0 = time.time()
    log_line("$ " + " ".join(pathlib.Path(c).name if i < 2 else c for i, c in enumerate(cmd)))
    p = subprocess.Popen(cmd, cwd=str(cwd) if cwd else None, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    buf = []
    for line in p.stdout:
        buf.append(line)
        log_line("  " + line.rstrip("\n"))
    rc = p.wait()
    log_line(f"  → exit {rc} in {time.time() - t0:.1f} s")
    o = "".join(buf)
    collect_timings(o)
    TIMINGS.append({"step": "$ " + pathlib.Path(cmd[1] if len(cmd) > 1 else cmd[0]).name, "s": round(time.time() - t0, 1)})
    return rc, o


TIMINGS: list = []          # (tool step, seconds, details) parsed from "[time]" lines, per stage


def collect_timings(log: str) -> None:
    for m in re.finditer(r"^\s*\[time\] ([^:]+): ([\d.]+) s(.*)$", log, flags=re.M):
        TIMINGS.append({"step": m.group(1).strip(), "s": float(m.group(2)),
                        **({"detail": m.group(3).strip(" ·")} if m.group(3).strip() else {})})


def tail(s: str, n: int = 25) -> str:
    return "\n".join(s.strip().splitlines()[-n:])


def find_solution(arg: str) -> pathlib.Path | None:
    p = pathlib.Path(arg)
    if p.is_dir():
        return p.resolve()
    m = re.fullmatch(r"(?i)sd-?(\d+)", arg)
    if m:
        hits = sorted((REPO / "solutions").glob(f"SD-{int(m.group(1)):02d}-*/"))
        return hits[0].resolve() if hits else None
    hits = sorted((REPO / "solutions").glob(f"*{arg}*/"))
    return hits[0].resolve() if hits else None


def stem_of(sol: pathlib.Path) -> str:
    m = re.search(r"stem=['\"]([^'\"]+)", (sol / "video/src/gen.py").read_text(encoding="utf-8"))
    return m.group(1) if m else "reference"


# ── stages ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def st_doctor(sol, a):
    rc, log = run(["bash", str(HERE / "ref_runtime.sh"), "doctor"])
    try:
        return out("ok", "doctor", runtime=json.loads(log))
    except json.JSONDecodeError:
        return out("missing_dependency", "doctor", log=tail(log), remedy="Run scripts/ref_runtime.sh doctor and fix what it reports.")


def stamp_stage(sol, *keys, **sections) -> None:
    """Record in video/publish/build.json what a successful stage built (issue #21)."""
    h = build_state.Hasher()
    if keys:
        sections["hashes"] = h.all(sol, keys)
    build_state.update(sol, **sections)


def st_outline(sol, a):
    o = sol / "video" / "OUTLINE.md"
    if not o.exists():
        o.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(SKILL / "templates" / "outline.template.md", o)
        return out("outline_created", "outline", path=str(o),
                   remedy="Fill in OUTLINE.md (scale line, FRs/NFRs, versions, the challenge list), then run the diagrams stage.")
    t = o.read_text(encoding="utf-8")
    need = ["Scale line", "Challenges"]
    if re.search(r"Format:\s*derivation-first", t):           # issue #18: the derivation-first outline
        need += ["Causal chain", "3.1 Journeys", "3.2 Entities", "3.3 Physical", "Runner-ups"]
    missing = [h for h in need if h.lower() not in t.lower()]
    if missing:
        return out("dsl_error", "outline", path=str(o), missing=missing,
                   remedy=f"OUTLINE.md must have sections: {missing} (templates/outline.template.md).")
    return out("ok", "outline", path=str(o))


def st_diagrams(sol, a):
    svg = sol / "video" / "svg"
    if svg.exists():
        shutil.rmtree(svg)
    svg.mkdir(parents=True)
    res = {}
    if (sol / "workspace.dsl").exists():
        c4_script = paths.c4_skill_dir() / "scripts/render_c4.py"
        if not c4_script.exists():
            return out("missing_dependency", "diagrams",
                       remedy="Install c4-diagrams from nirmata78/dev-standards (`/plugin marketplace add nirmata78/dev-standards && "
                              "/plugin install c4-diagrams@dev-standards`) or set C4_SKILL_DIR.")
        cmd = [PY, str(c4_script), "--dsl", str(sol / "workspace.dsl"), "--out", str(svg)]
        runner_views = []
        if (sol / "views.json").exists():
            try:
                spec, runner_views = runner_up_spec(sol / "views.json", svg)
            except ValueError as e:
                return out("spec_error", "diagrams", remedy=str(e))
            cmd += ["--spec", str(spec)]
        rc, log = run(cmd)
        for v in runner_views:
            relabel_runner_up(svg / f"{v}.svg")
        (svg / ".views.runner-up.json").unlink(missing_ok=True)
        try:
            j = json.loads(log[log.index("{"):])
        except (ValueError, json.JSONDecodeError):
            j = {}
        if rc != 0:
            return out("diagram_gate_failed" if rc == 3 else "dsl_error", "diagrams", log="" if j else tail(log, 40),
                       failures=j.get("failures", []), missing_sources=j.get("missing_sources", []),
                       remedy=(j.get("failures") or [{}])[0].get("remedy") or "Fix the workspace.dsl error: the log names the line.")
        res["c4_views"] = j.get("views_rendered", 0)
    d = sol / "video" / "diagrams.py"
    if d.exists():
        rc, log = run([PY, str(d)], env={"REF_DIAGRAM_GATE": "1"})
        if rc != 0:
            if "gate failed" in log:
                return out("diagram_gate_failed", "diagrams", log=tail(log),
                           remedy="video/diagrams.py drew an unreadable figure: each line names the table or column and the fix "
                                  "(place a row at y=d.below(...), widen a table, anchor a relation at r:@column).")
            return out("dsl_error", "diagrams", log=tail(log), remedy="video/diagrams.py raised: fix the generator call named in the traceback.")
    res["svgs"] = len(list(svg.glob("*.svg")))
    if (sol / "workspace.dsl").exists():
        stamp_stage(sol, "c4")
    return out("ok", "diagrams", **res)


def runner_up_spec(views: pathlib.Path, svg: pathlib.Path):
    """views.json may mark a runner-up's boxes with "runner_up": [aliases] (issue #18). c4-diagrams knows "alternate" (the
    same dashed yellow look), so the stage renders from a translated copy and relabels the pill RUNNER-UP afterwards."""
    data = json.loads(views.read_text(encoding="utf-8"))
    names = [k for k, v in (data.get("views") or {}).items() if isinstance(v, dict) and v.get("runner_up")]
    if not names:
        return views, []
    for k in names:
        v = data["views"][k]
        if not v.get("from"):
            raise ValueError(f"views.json: runner-up view {k!r} has its own layout. Draw it on the whiteboard instead: derive it "
                             "with \"from\" from the view the challenge broke (V1's base, plus its \"hide\"), so every box stays "
                             "where the viewer already saw it and only the runner-up's boxes change colour. A box the design "
                             "does not have goes in a board view: a copy of the master view with that box in a free grid cell "
                             "(GUIDELINES §4.2)")
        v["alternate"] = list(v.get("alternate", [])) + list(v.pop("runner_up"))
    tmp = svg / ".views.runner-up.json"
    tmp.write_text(json.dumps(data), encoding="utf-8")
    return tmp, names


def relabel_runner_up(p: pathlib.Path) -> None:
    if p.exists():
        p.write_text(p.read_text(encoding="utf-8").replace(">ALTERNATE<", ">RUNNER-UP<"), encoding="utf-8")


def _gen(sol):
    rc, log = run([PY, str(sol / "video/src/gen.py")])
    if rc != 0:
        if re.search(r"units revealed|reveal marker|reveals but only", log):
            return out("missing_reveal_markers", "deck", log=tail(log),
                       remedy="The slide named in the log has more reveal units than [+] markers (or a marker on a steps=False slide). "
                              "Add [+]/[+N]/[+*] lines to its narration, or pass steps=False.")
        return out("dsl_error", "deck", log=tail(log), remedy="gen.py raised: the file:line in the traceback is the slide source to fix.")
    return out("ok", "deck", log=tail(log, 4))


def st_deck(sol, a):
    r = _gen(sol)
    if r["status"] != "ok":
        return r
    v = sol / "video"
    rc, log = run([PY, str(KIT / "check_layout.py"), "--html", str(v / "video-slides.html"), "--svg-dir", str(v / "svg"),
                   "--css-dir", str(KIT)])
    (v / "layout-report.txt").write_text(log, encoding="utf-8")
    last = log.strip().splitlines()[-1] if log.strip() else ""
    if rc != 0:
        fails = [l.strip() for l in log.splitlines() if " FAIL " in l][:15]
        return out("layout_gate_failed", "deck", summary=last, failures=fails, report=str(v / "layout-report.txt"),
                   remedy="Each FAIL names slide data-n and the element: shorten text, split the slide, crop the figure "
                          "(views.json keep+crop) or use dsl.stage() for a C4 view. Re-run the deck stage.")
    warns = [l for l in log.splitlines() if " WARN " in l]
    return out("ok", "deck", summary=last, warnings=len(warns), gen=r.get("log"))


def st_markdown(sol, a):
    r = _gen(sol)
    if r["status"] != "ok":
        return {**r, "stage": "markdown"}
    mds = sorted(sol.glob("SD-*_Reference_Design.md"))
    if not mds:
        return out("dsl_error", "markdown", remedy="gen.py must call dsl.write_reference_markdown(ROOT / 'SD-NN_<Title>_Reference_Design.md').")
    rc, log = run([sys.executable, str(KIT / "md_github.py"), str(mds[0])])
    if rc != 0:
        return out("markdown_lint_failed", "markdown", path=str(mds[0]), log=tail(log),
                   remedy="Fix the slide or narration the lint line points to (missing figure: add it to views.json or diagrams.py).")
    stamp_stage(sol, "deck_md", "narration", "visual", "kit_video", phase1=build_state.phase1(sol))
    return out("ok", "markdown", path=str(mds[0].relative_to(REPO)), words=len(mds[0].read_text(encoding="utf-8").split()))


def st_sheet(sol, a):
    """The one-page recap sheet (kit/sheet.py): sheet.json + the recap view → <solution>/SD-NN_<Title>_Recap_Sheet.pdf."""
    rc, log = run([PY, str(KIT / "sheet.py"), str(sol)])
    try:
        j = json.loads(log[log.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return out("sheet_failed", "sheet", log=tail(log), remedy="sheet.py raised: see log (Chromium comes from the pdf-kit venv).")
    j.pop("status", None)
    if rc != 0:
        return out("sheet_failed", "sheet", **j, remedy="Fix each entry of errors in <solution>/sheet.json (shorter rows, fewer rows), "
                                                       "then re-run the sheet stage.")
    stamp_stage(sol, "sheet")
    return out("ok", "sheet", **j)


def _social(sol, a, check: bool):
    stage = "social-check" if check else "social"
    if not (sol / "social.json").exists():
        if check:
            return out("ok", stage, warnings=["no social.json: the social card is not written (GUIDELINES §11.2)"])
        return out("social_failed", stage, remedy="Write <solution>/social.json (GUIDELINES §11.2; worked example SD-08).")
    cmd = [PY, str(KIT / "social_card.py"), str(sol), "--theme", a.theme, "--aspect", a.aspect, "--duration", str(a.duration)]
    rc, log = run(cmd + (["--check"] if check else []))
    try:
        j = json.loads(log[log.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return out("social_failed", stage, log=tail(log), remedy="social_card.py raised: see log (Chromium comes from the pdf-kit venv).")
    j.pop("status", None)
    if rc != 0:
        return out("social_failed", stage, **j, remedy="Fix each entry of errors in <solution>/social.json (shorter rows; legs as "
                                                        "'a->b' along a relationship of the recap view), then re-run.")
    if not check:
        stamp_stage(sol, "social", social_gif=build_state.social_receipt(sol))
    return out("ok", stage, **j)


def st_social(sol, a):
    """The animated social card (kit/social_card.py): social.json + the recap view → video/publish/social-card.gif."""
    return _social(sol, a, check=False)


def st_social_check(sol, a):
    """The social card's HTML and gate, no media: part of the authoring gate."""
    return _social(sol, a, check=True)


def st_meta_check(sol, a):
    if not (sol / "video/src/gen.py").exists():
        return out("meta_check_failed", "meta-check", remedy="video/src/gen.py is missing: write the slide sources first.")
    r = _gen(sol)                       # about 0.1 s: never check a script older than its sources
    if r["status"] != "ok":
        return {**r, "stage": "meta-check"}
    stem = stem_of(sol)
    rc, log = run([sys.executable, str(KIT / "meta_check.py"), str(sol), "--stem", stem])
    try:
        j = json.loads(log[log.index("{"):])
    except (ValueError, json.JSONDecodeError):
        return out("meta_check_failed", "meta-check", log=tail(log), remedy="meta_check.py raised: see log.")
    if rc != 0:
        return out("meta_check_failed", "meta-check", **j,
                   remedy="Fix each entry of errors in video/publish/meta.json or in META['say'] (video/src/gen.py).")
    return out("ok", "meta-check", **j)


def st_video(sol, a):
    # one Chromium pass (issue #7): the layout gate runs inside the frame render, on the page the frames are shot from
    r = _gen(sol)
    if r["status"] != "ok":
        return {**r, "stage": "video"}
    v, stem = sol / "video", stem_of(sol)
    inputs = build_state.video_inputs(sol)
    frames = v / "frames"
    shutil.rmtree(frames, ignore_errors=True)
    frames.mkdir()
    rc, log = run([PY, str(KIT / "render_slides.py"), "--html", str(v / "video-slides.html"), "--prefix", "v", "--svg-dir", str(v / "svg"),
                   "--css-dir", str(KIT), "--out", str(frames)], env={"LAYOUT_CHECK": "fail"})
    gate = next((l.strip() for l in log.splitlines() if re.search(r"\bslides?\b.*\bfail", l, re.I)), "")
    if rc != 0:
        if "layout check failed" in log:
            rep = v / "layout-report.txt"
            fails = [l.strip() for l in rep.read_text(encoding="utf-8").splitlines() if " FAIL " in l][:15] if rep.exists() else []
            return out("layout_gate_failed", "video", summary=gate, failures=fails, report=str(rep),
                       remedy="Each FAIL names slide data-n and the element: shorten text, split the slide, crop the figure "
                              "or use dsl.stage() for a C4 view. Re-run the video stage.")
        return out("render_failed", "video", log=tail(log), remedy="Frame rendering failed: see the Playwright error in log.")
    tts = str(paths.kokoro_python())
    if not pathlib.Path(tts).exists():
        return out("missing_dependency", "video", remedy="Set KOKORO_PYTHON to the Kokoro TTS venv python (see ref_runtime.sh doctor).")
    rc, log = run([tts, str(KIT / "tts_cached.py"), str(v / f"{stem}.script.md"), "--frames", str(frames), "--out", str(v / f"{stem}.mp4"),
                   "--dissolve", "0.3", "--chapter-gap", "0", "--captions", "sidecar", "--reveal-fade", "0.4", "--max-minutes", "300",
                   "--encoder", a.encoder])
    (v / "build.log").write_text(log, encoding="utf-8")
    if rc != 0:
        return out("render_failed", "video", log=tail(log), remedy="The narrated build failed: see build.log (missing frame names a [slide:] cue).")
    stamp_video(sol, inputs, v / f"{stem}.mp4")
    if not a.keep_intermediates:
        st_clean(sol, a)
    return out("ok", "video", mp4=str((v / f"{stem}.mp4").relative_to(REPO)), layout=gate, encoder=a.encoder, log=tail(log, 6))


def stamp_video(sol, inputs, mp4) -> list:
    """The Phase-2 receipt, with the chapter marks of the MP4 itself. Returns the marks."""
    receipt = build_state.video_receipt(sol, inputs, fleet.ffprobe(mp4), mp4, time.strftime("%Y-%m-%d"))
    stamp_stage(sol, "narration", "visual", "kit_video", video=receipt)
    return receipt["chapter_marks"]


def st_publish(sol, a):
    meta = sol / "video" / "publish" / "meta.json"
    if not meta.exists():
        return out("publish_failed", "publish", remedy="Create video/publish/meta.json (templates/publish.meta.example.json).")
    rc, log = run([sys.executable, str(KIT / "publish_kit.py"), str(meta)])
    if rc != 0:
        return out("publish_failed", "publish", log=tail(log), remedy="publish_kit.py reported a platform limit or a missing MP4: see log.")
    stamp_stage(sol, phase1=build_state.phase1(sol))
    return out("ok", "publish", log=tail(log, 6))


def st_clean(sol, a):
    v, gone = sol / "video", []
    for name in INTERMEDIATES:
        p = v / name
        if p.exists():
            shutil.rmtree(p) if p.is_dir() else p.unlink()
            gone.append(name)
    for g in INTERMEDIATE_GLOBS:
        for p in v.glob(g):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
            gone.append(p.name)
    return out("ok", "clean", removed=gone)


STAGES = {"doctor": st_doctor, "outline": st_outline, "diagrams": st_diagrams, "deck": st_deck, "markdown": st_markdown,
          "meta-check": st_meta_check, "sheet": st_sheet, "social": st_social, "social-check": st_social_check, "video": st_video, "publish": st_publish, "clean": st_clean}
AUTHOR = ["outline", "diagrams", "deck", "markdown", "sheet", "social-check", "meta-check"]


# ── fleet maintenance (issue #21) ──────────────────────────────────────────────────────────────────────────────────
FLEET = ["audit", "upgrade-plan", "refresh-assets", "record-upload", "sync-indexes", "stamp-build"]


def tier_name(s: str) -> str:
    t = s.upper().replace("-", "_")
    t = {"PATCH": "PATCH_AUTHOR", "RECUT": "RECUT_AUTHOR", "RENDER": "RENDER_ONLY", "FRESH": "UP_TO_DATE"}.get(t, t)
    if t != "ALL" and t not in audit.TIERS:
        raise ValueError(s)
    return t


def refresh_assets(sols, a) -> tuple[dict, int]:
    import batch
    if a.stale:
        sols = [s for s in batch.ready_solutions()
                if {"R01_PHASE1_ARTIFACTS_FRESH", "R02_SOCIAL_GIF_FRESH"} &
                   {f["id"] for f in audit.audit_solution(s)["failing_capabilities"]}]
    old = [s.name for s in sols if not batch.current_format(s)]
    if old:                     # the diagrams stage clears video/svg/, which an older solution's pictures do not survive
        return out("solution_not_found", "refresh-assets", unknown=old, remedy="Only six-chapter solutions can be rebuilt; re-cut the others."), 2
    rows = []
    for sol in sols:
        failing = {f["id"] for f in audit.audit_solution(sol)["failing_capabilities"]}
        stages = ["diagrams", "markdown"] + (["sheet"] if (sol / "sheet.json").exists() else [])
        if (sol / "social.json").exists() and (a.include_social or "R02_SOCIAL_GIF_FRESH" in failing):
            stages.append("social")
        row = dict(id=build_state.solution_id(sol), status="ok", stages=[])
        for name in stages:
            r = STAGES[name](sol, a)
            row["stages"].append(name)
            if r["status"] != "ok":
                row.update(status=r["status"], failed_stage=name, remedy=r.get("remedy"), log=r.get("log"))
                break
        rows.append(row)
    ok = all(r["status"] == "ok" for r in rows)
    return out("ok" if ok else "batch_failed", "refresh-assets", solutions=rows), 0 if ok else 1


def run_fleet(a) -> int:
    sols = []
    for name in a.solutions:
        s = find_solution(name)
        if not s:
            print(json.dumps(out("solution_not_found", a.stage, unknown=[name], remedy="Pass SD-NN or a path to solutions/SD-NN-<slug>/.")))
            return 2
        sols.append(s)

    def usage(remedy):
        print(json.dumps(out("solution_not_found", a.stage, remedy=remedy)))
        return 2

    rc = 0
    if a.stage == "audit":
        res = audit.audit(sols or None, isolated=a.isolated, with_recipes=a.recipes)
        below = [r["id"] for r in res["solutions"]
                 if a.fail_below and audit.TIERS.index(r["tier"]) > audit.TIERS.index(a.fail_below)]
        if a.tier and a.tier != "ALL":
            res["solutions"] = [r for r in res["solutions"] if r["tier"] == a.tier]
        if a.youtube:
            res["youtube_playlist"] = build_state.versions()["youtube_playlist"]
        if a.deep:
            import batch
            for r in res["solutions"]:
                sol = REPO / "solutions" / r["solution"]
                if batch.current_format(sol):
                    r["deep"] = fleet.deep_gates(sol)
        text = audit.table(res, youtube=a.youtube)
        if below:
            res.update(status="audit_below_tier", below=below, fail_below=a.fail_below)
            rc = 1
        if a.table:
            print(text)
            return rc
        print(text, file=sys.stderr)
    elif a.stage == "upgrade-plan":
        tier = {"PATCH_AUTHOR": "patch", "RECUT_AUTHOR": "recut", "ALL": "all", None: "all"}.get(a.tier)
        if not tier:
            return usage("upgrade-plan --tier is patch, recut or all.")
        res = fleet.upgrade_plan(sols=sols or None, tier=tier, limit=a.limit, isolated=a.isolated)
    elif a.stage == "refresh-assets":
        if bool(sols) == a.stale:
            return usage("Pass SD-NN ids, or --stale.")
        res, rc = refresh_assets(sols, a)
    elif a.stage == "record-upload":
        if len(sols) != 1 or not a.youtube_url:
            return usage("record-upload takes one SD-NN and --youtube-url.")
        res = fleet.record_upload(sols[0], a.youtube_url, a.disposition, a.uploaded_at)
        rc = 0 if res["status"] == "ok" else 1
    elif a.stage == "sync-indexes":
        res = fleet.sync_indexes(sols or None, dry_run=a.dry_run)
    else:
        if bool(sols) == a.all_fresh:
            return usage("Pass SD-NN ids, or --all-fresh.")
        import batch
        rows = [fleet.stamp(s, REPO, qa=batch.qa) for s in (sols or [s for s in audit.solution_dirs(REPO) if batch.current_format(s)])]
        if a.all_fresh:                  # a refusal is expected here: it only seeds what is authored and built
            res = out("ok", "stamp-build", stamped=[r for r in rows if r["stamped"]], skipped=[r for r in rows if not r["stamped"]])
        else:
            res = out("ok" if all(r["stamped"] for r in rows) else "stamp_refused", "stamp-build", solutions=rows)
            rc = 0 if res["status"] == "ok" else 1
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return rc


# ── up: the one command ────────────────────────────────────────────────────────────────────────────────────────────
WRITES = {"diagrams", "deck", "markdown", "meta-check", "sheet", "social", "social-check", "video", "publish", "clean", "author", "all"}


def run_up(a) -> int:
    import up
    if not a.solutions:
        print(json.dumps(up.overview(), indent=2, ensure_ascii=False))
        return 0
    results = []
    for name in a.solutions:
        sol = find_solution(name)
        results.append(up.up(sol, a) if sol else
                       out("needs_authoring", "up", id=name, tier="NEW",
                           remedy="No solution folder yet: author it (SKILL.md steps 0–7), then run up again."))
    ok = all(r["status"] in ("ok", "rendering") for r in results)
    res = results[0] if len(results) == 1 else out("ok" if ok else "up_incomplete", "up", solutions=results)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if ok else 1


def job_count(s: str) -> int:
    if s.lower() == "auto":
        return 0
    n = int(s)
    if n < 1:
        raise argparse.ArgumentTypeError("--jobs is auto or a positive number")
    return n


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["up", *STAGES, "author", "all", "batch", *FLEET, "render-worker"])
    ap.add_argument("solutions", nargs="*", metavar="solution", help="SD-NN or a path; batch takes several")
    ap.add_argument("--all-ready", action="store_true", help="batch: every six-chapter solution that has publish/meta.json")
    ap.add_argument("--changed", action="store_true",
                    help="batch: ready solutions changed since origin/main (all of them when the kit or the renderer changed)")
    ap.add_argument("--jobs", type=job_count, default=0, metavar="auto|N", help="batch: segment encoders (auto: cores / 2)")
    ap.add_argument("--keep-going", action="store_true", help="batch: drop a solution that fails a gate and render the rest")
    ap.add_argument("--keep-intermediates", action="store_true", help="keep frames, slides HTML and scripts after the video stage")
    ap.add_argument("--no-video", action="store_true", help="all: stop after the markdown stage")
    ap.add_argument("--encoder", choices=["x264", "videotoolbox"], default="x264",
                    help="video: x264 (the published master, default) or videotoolbox (hardware, for drafts)")
    ap.add_argument("--theme", choices=["dark", "light"], default="dark", help="social: the card's theme (dark for LinkedIn's white feed)")
    ap.add_argument("--aspect", choices=["4:5", "16:9"], default="4:5", help="social: 4:5 = 1080×1350 (default), 16:9 = 1920×1080")
    ap.add_argument("--duration", type=float, default=11.0, help="social: loop length in seconds (10–12)")
    ap.add_argument("--verbose", "-v", action="store_true", help="one log line per frame, sentence, audio line and segment")
    ap.add_argument("--log", nargs="?", const="auto", default=None,
                    help="write every tool's output with timestamps and step timings to a file (default for 'video' and 'all': "
                         "<solution>/video/logs/<stage>-<date-time>.log, kept by clean, gitignored); --log off disables it")
    ap.add_argument("--stale-render", action="store_true", help="batch: ready solutions whose video receipt is missing or stale")
    ap.add_argument("--all", action="store_true", help="audit, sync-indexes: every solution (the default without ids)")
    ap.add_argument("--tier", type=tier_name, help="audit: show one tier; upgrade-plan: patch, recut or all")
    ap.add_argument("--youtube", action="store_true", help="audit: the YouTube view of the table, and the playlist")
    ap.add_argument("--recipes", action="store_true", help="audit: include the MIGRATIONS.md recipe of each failing capability")
    ap.add_argument("--deep", action="store_true", help="audit: also run the deck, sheet and social-card gates on a copy")
    ap.add_argument("--table", action="store_true", help="audit: print the table on stdout instead of JSON")
    ap.add_argument("--fail-below", type=tier_name, help="audit: exit 1 when a solution is worse than this tier")
    ap.add_argument("--limit", type=int, default=0, help="upgrade-plan: at most N items")
    ap.add_argument("--isolated", action="store_true", help="author, audit, upgrade-plan: leave the shared indexes (C14) to sync-indexes")
    ap.add_argument("--stale", action="store_true", help="refresh-assets: every ready solution with stale tracked outputs")
    ap.add_argument("--include-social", action="store_true", help="refresh-assets: re-render the social card even when fresh")
    ap.add_argument("--youtube-url", help="record-upload: the uploaded video")
    ap.add_argument("--disposition", choices=["unlisted_redirect", "deleted"], default="unlisted_redirect", help="record-upload: what happened to the replaced video")
    ap.add_argument("--uploaded-at", default="", help="record-upload: YYYY-MM-DD (default today)")
    ap.add_argument("--dry-run", action="store_true", help="sync-indexes: report, write nothing")
    ap.add_argument("--all-fresh", action="store_true", help="stamp-build: every solution that is already authored and built")
    ap.add_argument("--wait", action="store_true", help="up: block until the queued render is finished")
    ap.add_argument("--retry", action="store_true", help="up: queue again a version that failed to render")
    a = ap.parse_intermixed_args()
    if a.stage != "batch" and (a.all_ready or a.changed or a.jobs or a.keep_going or a.stale_render or
                               (len(a.solutions) > 1 and a.stage not in [*FLEET, "up"])):
        ap.error("several solutions, --all-ready, --changed, --stale-render, --jobs and --keep-going belong to the batch stage")
    a.solution = a.solutions[0] if a.solutions else ""
    if a.verbose:
        os.environ["REF_VERBOSE"] = "1"
    sys.modules.setdefault("ref_solution", sys.modules[__name__])          # batch.py and up.py reuse these stage functions
    if a.stage == "doctor":
        print(json.dumps(st_doctor(None, a), indent=2)); return 0
    if a.stage == "batch":
        import batch, up
        with up.render_lock() as mine:
            if mine or os.environ.get("REF_RENDER_LOCKED"):
                res, rc = batch.run_batch(a)
            else:
                res, rc = out("render_busy", "batch", remedy="The render worker is busy: `ref_solution.py up` shows the queue."), 1
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return rc
    if a.stage == "render-worker":
        import up
        up.worker()
        return 0
    if a.stage == "up":
        return run_up(a)
    if a.stage in FLEET:
        return run_fleet(a)
    if a.tier or a.fail_below:
        ap.error("--tier and --fail-below belong to audit and upgrade-plan")
    sol = find_solution(a.solution) if a.solution else None
    if not sol:
        print(json.dumps(out("solution_not_found", a.stage, remedy="Pass SD-NN or a path to solutions/SD-NN-<slug>/.")))
        return 2
    if a.stage in WRITES:
        import up
        if up.rendering_now(sol) and not os.environ.get("REF_RENDER_LOCKED"):
            print(json.dumps(out("render_busy", a.stage, remedy=f"{sol.name} is being rendered: wait (`up {sol.name} --wait`).")))
            return 1
    seq = {"all": ["diagrams", "deck", "markdown", "sheet"] + ([] if a.no_video else ["video", "publish"]) + ["clean"],
           "author": AUTHOR}.get(a.stage, [a.stage])
    if a.log != "off" and (a.log or ("video" in seq)):
        lp = pathlib.Path(a.log) if a.log and a.log != "auto" else sol / "video" / "logs" / f"{a.stage}-{time.strftime('%Y%m%d-%H%M%S')}.log"
        lp.parent.mkdir(parents=True, exist_ok=True)
        LOG["fh"] = open(lp, "w", encoding="utf-8")
        LOG["path"] = lp
        log_line(f"ref_solution {a.stage} {sol.name}")
    slot = contextlib.nullcontext(True)
    if "video" in seq and not os.environ.get("REF_RENDER_LOCKED"):
        import up
        slot = up.render_lock()
    with slot as mine:
        if not mine:
            print(json.dumps(out("render_busy", a.stage, remedy="Another render holds the slot: `ref_solution.py up` shows the queue.")))
            return 1
        return run_sequence(a, sol, seq)


def run_sequence(a, sol, seq) -> int:
    results = []
    for s in seq:
        t0 = time.time()
        log_line(f"== stage {s}")
        TIMINGS.clear()
        r = STAGES[s](sol, a)
        el = time.time() - t0
        r["seconds"] = round(el, 1)
        if TIMINGS:
            r["timings"] = list(TIMINGS)
            log_line(f"== timings, stage {s}")
            for tm in TIMINGS:
                log_line(f"   {tm['s']:8.1f} s  {tm['step']}" + (f"  ({tm['detail']})" if tm.get("detail") else ""))
        log_line(f"== stage {s}: {r['status']} in {el:.1f} s")
        results.append(r)
        if r["status"] != "ok":
            break
    if LOG["fh"]:
        results[-1]["render_log"] = str(LOG["path"].relative_to(REPO)) if LOG["path"].is_relative_to(REPO) else str(LOG["path"])
        LOG["fh"].close()
    final = results[-1] if len(seq) == 1 else {"status": results[-1]["status"], "stage": a.stage, "solution": sol.name,
                                               "seconds": round(sum(r["seconds"] for r in results), 1), "stages": results}
    if a.stage == "author" and final["status"] == "ok" and sol.parent == REPO / "solutions":
        r = audit.audit_solution(sol, isolated=a.isolated)
        final["audit"] = dict(tier=r["tier"], failing=[f"{f['id']}: {f['detail']}" for f in r["failing_capabilities"]])
    print(json.dumps(final, indent=2))
    return 0 if final["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
