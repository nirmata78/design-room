"""batch.py — `ref_solution.py batch`: render many finished solutions with shared, CPU-bounded pools and no AI in the loop
(issue #13, phase 2). ref_solution.py imports this; it is not run on its own.

  A  gates    per solution, in parallel: diagrams → gen.py + Markdown lint → meta-check. Any failure stops the batch here
              (or, with --keep-going, drops that solution)
  B  frames   kit/frames_pool.py: one Chromium, W pages. The layout gate runs on every deck before any screenshot
  C  voices   kit/media_pool.py: one deduplicated Kokoro pool, then one ffmpeg pool for the spoken lines
  D  video    kit/media_pool.py: the masters in parallel, every segment through one pool
  E  finish   publish kit, automated QA (ffprobe + captions), clean, one report

Logs go to solutions/.batch-logs/ (gitignored). Progress is on stderr; stdout is one JSON object, like every other stage.
"""
from __future__ import annotations

import json, os, pathlib, re, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor

import audit
import build_state
import ref_solution as rs

KIT, REPO, PY, paths = rs.KIT, rs.REPO, rs.PY, rs.paths
CORES = os.cpu_count() or 4
SOFT_MINUTES, HARD_MINUTES = (60, 120), 300        # GUIDELINES §3 (issue #18: derivation clarity before length)
# a change here changes every video, so --changed then means every ready solution
SHARED = (".claude/skills/reference-solution/kit/", "theory/video/say.py", "pdf-kit/")


def say(msg: str, fh=None) -> None:
    print(msg, file=sys.stderr, flush=True)
    if fh:
        fh.write(f"{time.strftime('%H:%M:%S')}  {msg}\n"); fh.flush()


# ── which solutions ────────────────────────────────────────────────────────────────────────────────────────────────
def current_format(sol: pathlib.Path) -> bool:
    """The six-chapter format: a C4 workspace and a gen.py on the kit's own dsl.py. Batch refuses anything else before it
    runs a stage: the diagrams stage clears video/svg/, which an older solution's committed pictures do not survive."""
    v = sol / "video"
    return (sol / "workspace.dsl").exists() and (v / "src/gen.py").exists() and not (v / "src/dsl.py").exists()


def is_ready(sol: pathlib.Path) -> bool:
    """What --all-ready renders: the current format, with its publish data written."""
    return current_format(sol) and (sol / "video/publish/meta.json").exists()


def ready_solutions() -> list[pathlib.Path]:
    return [p.resolve() for p in sorted((REPO / "solutions").glob("SD-*/")) if is_ready(p)]


def changed_paths() -> list[str]:
    def git(*a):
        return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True, check=True).stdout
    base = git("merge-base", "origin/main", "HEAD").strip()
    return (git("diff", "--name-only", base).splitlines()                          # committed on the branch + uncommitted
            + git("ls-files", "--others", "--exclude-standard").splitlines())


def changed_solutions() -> list[pathlib.Path]:
    files = changed_paths()
    ready = ready_solutions()
    if any(f.startswith(SHARED) for f in files):
        return ready
    return [s for s in ready if any(f.startswith(f"solutions/{s.name}/") for f in files)]


def audit_needs_video_render(sol: pathlib.Path) -> bool:
    return any(f["id"] == "R03_VIDEO_RENDER_FRESH" for f in audit.audit_solution(sol)["failing_capabilities"])


def stale_render_solutions() -> list[pathlib.Path]:
    return [s for s in ready_solutions() if audit_needs_video_render(s)]


def select(args: list[str], all_ready: bool, changed: bool, stale_render: bool = False):
    """(solutions, names that matched nothing)."""
    found, unknown = [], []
    for name in args:
        sol = rs.find_solution(name)
        if sol and current_format(sol):
            found.append(sol)
        else:
            unknown.append(name)
    if all_ready:
        found += ready_solutions()
    if changed:
        found += changed_solutions()
    if stale_render:
        found += stale_render_solutions()
    return list(dict.fromkeys(found)), unknown


def sid(sol: pathlib.Path) -> str:
    m = re.match(r"SD-\d+", sol.name)
    return m.group(0) if m else sol.name


# ── stage A ────────────────────────────────────────────────────────────────────────────────────────────────────────
def gate_pass(sol, a) -> dict:
    t0, info = time.time(), {"inputs": build_state.video_inputs(sol)}        # before anything renders
    for name, stage in (("diagrams", rs.st_diagrams), ("markdown", rs.st_markdown), ("sheet", rs.st_sheet),
                        ("meta-check", rs.st_meta_check)):
        r = stage(sol, a)                              # st_markdown runs gen.py once: it writes the deck, script and .md
        if r["status"] != "ok":
            return {**r, "stage": name}
        info.update({k: r[k] for k in ("chapters", "warnings") if name == "meta-check" and k in r})
    return {"status": "ok", "seconds": round(time.time() - t0, 1), **info}


def drop_stray_mp4s(sol: pathlib.Path, keep: pathlib.Path) -> list[str]:
    """One MP4 per solution: after a render passed QA, an earlier cut under another name goes, with its caption files."""
    gone = []
    for p in sorted((sol / "video").glob("*.mp4")):
        if p.name != keep.name:
            for f in (p, p.with_suffix(".srt"), p.with_suffix(".vtt")):
                if f.exists():
                    f.unlink()
                    gone.append(f.name)
    return gone


# ── the pool processes ─────────────────────────────────────────────────────────────────────────────────────────────
def pool_process(python: str, script: str, jobs: list, extra: list[str], fh) -> tuple[int, dict]:
    """Run one pool tool: its output is streamed to stderr and the batch log; its per-solution results come back as JSON."""
    with tempfile.TemporaryDirectory(prefix="batch-") as td:
        jf, rf = pathlib.Path(td) / "jobs.json", pathlib.Path(td) / "result.json"
        jf.write_text(json.dumps(jobs))
        p = subprocess.Popen([python, str(KIT / script), str(jf), str(rf), *extra], stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True, bufsize=1, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        for line in p.stdout:
            say("  " + line.rstrip("\n"), fh)
        rc = p.wait()
        return rc, json.loads(rf.read_text()) if rf.exists() else {}


# ── stage E: QA ────────────────────────────────────────────────────────────────────────────────────────────────────
def seconds_of(ts: str) -> float:
    h, m, s = ts.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def qa(mp4: pathlib.Path, chapters: int | None) -> tuple[list[str], list[str], dict]:
    """The mechanical part of SKILL.md's video QA: (failures, warnings, facts). Listening and looking stay with a person."""
    fails, warns = [], []
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-show_format", "-of", "json", str(mp4)],
                        capture_output=True, text=True)
    if pr.returncode:
        return [f"ffprobe cannot read {mp4.name}: {pr.stderr.strip()[:200]}"], warns, {}
    d = json.loads(pr.stdout)
    streams = {s["codec_type"]: s for s in d["streams"]}
    dur = float(d["format"]["duration"])
    v, au = streams.get("video", {}), streams.get("audio", {})
    if v.get("codec_name") != "h264" or (v.get("width"), v.get("height")) != (1920, 1080):
        fails.append(f"video is {v.get('codec_name')} {v.get('width')}x{v.get('height')}, expected h264 1920x1080")
    if au.get("codec_name") != "aac":
        fails.append(f"audio is {au.get('codec_name')}, expected aac")
    if "subtitle" in streams:
        fails.append("the MP4 has a subtitle stream")
    if chapters is not None and len(d["chapters"]) != chapters:
        fails.append(f"the MP4 has {len(d['chapters'])} chapters, the script {chapters}")
    if dur > HARD_MINUTES * 60:
        fails.append(f"{dur / 60:.1f} min, over the {HARD_MINUTES}-minute limit")
    elif not SOFT_MINUTES[0] * 60 <= dur <= SOFT_MINUTES[1] * 60:
        warns.append(f"{dur / 60:.1f} min, outside the {SOFT_MINUTES[0]}–{SOFT_MINUTES[1]} minute target")
    for ext in ("srt", "vtt"):
        f = mp4.with_suffix("." + ext)
        if not f.exists():
            fails.append(f"{f.name} is missing"); continue
        cues = []
        for block in re.split(r"\n\s*\n", f.read_text(encoding="utf-8")):
            lines = block.strip().splitlines()
            k = next((i for i, l in enumerate(lines) if " --> " in l), None)
            if k is not None:
                a, b = lines[k].split(" --> ")
                cues.append((seconds_of(a), seconds_of(b), lines[k + 1:]))
        if not cues:
            fails.append(f"{f.name} has no cues"); continue
        if cues[0][0] > 2.0:                           # the title card opens with a short silence
            fails.append(f"{f.name} starts at {cues[0][0]:.1f} s")
        if not -0.5 <= dur - cues[-1][1] <= 5.0:       # after the last word: the closing pause plus 1.5 s of silence (≈ 3 s)
            fails.append(f"{f.name} ends at {cues[-1][1]:.1f} s, the video at {dur:.1f} s")
        if any(b[0] < a[0] for a, b in zip(cues, cues[1:])):
            fails.append(f"{f.name}: cues out of order")
        text = [[re.sub(r"<[^>]+>", "", l).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&") for l in c[2]] for c in cues]
        long = sum(len(t) > 2 or any(len(l) > 42 for l in t) for t in text)
        if long:
            fails.append(f"{f.name}: {long} cues over 2 lines of 42 characters")
        if ext == "vtt":
            bare = sum(not (c[2] and c[2][0].startswith("<v ")) for c in cues)
            if bare:
                fails.append(f"{f.name}: {bare} cues without a <v Name> voice span")
    return fails, warns, dict(minutes=round(dur / 60, 1), mb=round(mp4.stat().st_size / 1e6), chapters=len(d["chapters"]))


def finish(sol, a, row, inputs=None) -> None:
    mp4 = sol / "video" / f"{rs.stem_of(sol)}.mp4"
    row["mp4"] = str(mp4.relative_to(REPO)) if mp4.is_relative_to(REPO) else str(mp4)
    r = rs.st_publish(sol, a)
    if r["status"] != "ok":
        row.update(status=r["status"], failed_stage="publish", remedy=r["remedy"], log=r.get("log")); return
    fails, warns, facts = qa(mp4, row.get("chapters"))
    row.update(facts)
    row["qa_warnings"] = warns
    if fails:
        row.update(status="qa_failed", failed_stage="qa", qa_failures=fails,
                   remedy="The video was built but failed a check; intermediates are kept. Fix the cause and re-run.")
        return
    row["chapter_marks"] = rs.stamp_video(sol, inputs or build_state.video_inputs(sol), mp4)
    if gone := drop_stray_mp4s(sol, mp4):
        row["removed_stray"] = gone
    if not a.keep_intermediates:
        rs.st_clean(sol, a)


def table(rows: list[dict]) -> str:
    head = ["solution", "status", "min", "MB", "frames", "shot", "segments", "encoded", "tts new", "QA"]
    body = [[r["id"], r["status"] + (f" ({r['failed_stage']})" if r.get("failed_stage") else ""), r.get("minutes", ""),
             r.get("mb", ""), r.get("frames", ""), r.get("frames_rendered", ""), r.get("segments", ""),
             r.get("segments_encoded", ""), r.get("uncached_sentences", ""),
             "fail" if r.get("qa_failures") else "warn" if r.get("qa_warnings") else "ok" if r["status"] == "ok" else ""]
            for r in rows]
    body = [[str(c) for c in b] for b in body]
    w = [max(len(x[i]) for x in [head, *body]) for i in range(len(head))]
    fmt = lambda cells: "  ".join(c.ljust(w[i]) for i, c in enumerate(cells))
    return "\n".join([fmt(head), fmt(["-" * n for n in w]), *map(fmt, body)])


# ── the run ────────────────────────────────────────────────────────────────────────────────────────────────────────
def run_batch(a) -> tuple[dict, int]:
    try:
        sols, unknown = select(a.solutions, a.all_ready, a.changed, getattr(a, "stale_render", False))
    except subprocess.CalledProcessError as ex:
        return rs.out("missing_dependency", "batch", log=(ex.stderr or str(ex))[-500:],
                      remedy="--changed compares with origin/main: run git fetch, or name the solutions."), 2
    if unknown:
        return rs.out("solution_not_found", "batch", unknown=unknown,
                      remedy="Pass SD-NN ids (or paths) of six-chapter solutions (workspace.dsl, video/src/gen.py on the kit's "
                             "dsl.py). An older-format solution must be re-cut first (SKILL.md, step 0)."), 2
    if not sols:
        if a.changed:
            return rs.out("ok", "batch", solutions=[], note="no ready solution has changed"), 0
        if getattr(a, "stale_render", False):
            return rs.out("ok", "batch", solutions=[], note="no ready solution has a missing or stale render"), 0
        return rs.out("solution_not_found", "batch", remedy="Pass SD-NN ids, --all-ready, --changed or --stale-render."), 2
    ids = [sid(s) for s in sols]
    if len(set(ids)) != len(ids):
        return rs.out("solution_not_found", "batch", remedy=f"Two folders share an id: {ids}."), 2
    tts = paths.kokoro_python()
    if not tts.exists() or not paths.PY.exists():
        return rs.out("missing_dependency", "batch", remedy="Run scripts/ref_runtime.sh doctor: the pdf-kit and Kokoro venvs are needed."), 1

    segment_jobs = a.jobs or int(os.environ.get("REF_JOBS", "0")) or max(2, CORES // 2)
    pages = int(os.environ.get("REF_FRAME_WORKERS", "0")) or max(2, min(6, CORES // 2))
    browsers = int(os.environ.get("REF_FRAME_BROWSERS", "0")) or max(1, min(3, pages // 2))
    tts_workers = int(os.environ.get("REF_TTS_WORKERS", "0")) or min(6, max(1, CORES // 2))
    logdir = REPO / "solutions" / ".batch-logs"
    logdir.mkdir(parents=True, exist_ok=True)
    logpath = logdir / f"batch-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}.log"
    rows = {sid(s): dict(id=sid(s), solution=s.name, status="ok") for s in sols}
    by_id = {sid(s): s for s in sols}
    inputs: dict = {}
    stages, t_all = {}, time.time()

    def alive():
        return [i for i in rows if rows[i]["status"] == "ok"]

    def drop(i, status, stage, **kw):
        rows[i].update(status=status, failed_stage=stage, **{k: v for k, v in kw.items() if v})

    with open(logpath, "w", encoding="utf-8") as fh:
        say(f"batch: {len(sols)} solutions ({', '.join(ids)}) · {CORES} cores · {pages} pages in {browsers} Chromium · "
            f"{tts_workers} TTS workers · {segment_jobs} segment encoders", fh)

        # A
        t0 = time.time()
        with ThreadPoolExecutor(max_workers=min(len(sols), CORES)) as ex:
            for i, r in zip(rows, ex.map(lambda s: gate_pass(s, a), sols)):
                if r["status"] == "ok":
                    rows[i]["chapters"] = r.get("chapters")
                    inputs[i] = r["inputs"]
                    say(f"  [{i}] diagrams, Markdown and meta-check ok in {r['seconds']} s", fh)
                else:
                    drop(i, r["status"], r["stage"], remedy=r.get("remedy"), log=r.get("log"), failures=r.get("failures"),
                         errors=r.get("errors"))
                    say(f"  [{i}] {r['stage']}: {r['status']} — {'; '.join(r.get('errors') or []) or r.get('remedy', '')}", fh)
        stages["gates"] = round(time.time() - t0, 1)
        stopped = len(alive()) < len(rows) and not a.keep_going

        # B
        if alive() and not stopped:
            t0 = time.time()
            jobs = [dict(id=i, html=str(by_id[i] / "video/video-slides.html"), svg_dir=str(by_id[i] / "video/svg"),
                         css_dir=str(KIT), out=str(by_id[i] / "video/frames")) for i in alive()]
            rc, res = pool_process(PY, "frames_pool.py", jobs, ["--pages", str(pages), "--browsers", str(browsers)] + (["--keep-going"] if a.keep_going else []), fh)
            for j in jobs:
                r = res.get(j["id"], {"status": "render_failed", "error": f"frames_pool.py exited {rc}; see the log"})
                rows[j["id"]].update(frames=r.get("frames", ""), frames_rendered=r.get("rendered", ""), layout=r.get("layout"))
                if r["status"] != "ok":
                    drop(j["id"], r["status"], "frames", log=r.get("error"), failures=r.get("failures"),
                         remedy=None if r["status"] == "not_rendered" else
                         "layout_gate_failed: fix the slides named in video/layout-report.txt; render_failed: see log.")
            stages["frames"] = round(time.time() - t0, 1)
            stopped = any(r.get("failed_stage") == "frames" for r in rows.values()) and not a.keep_going

        # C + D
        if alive() and not stopped:
            t0 = time.time()
            jobs = []
            for i in alive():
                v, stem = by_id[i] / "video", rs.stem_of(by_id[i])
                jobs.append(dict(id=i, script=str(v / f"{stem}.script.md"), frames=str(v / "frames"), out=str(v / f"{stem}.mp4"),
                                 log=str(v / "build.log")))
            rc, res = pool_process(str(tts), "media_pool.py", jobs, ["--encoder", a.encoder, "--jobs", str(segment_jobs),
                                                                    "--tts-workers", str(tts_workers)], fh)
            for j in jobs:
                i = j["id"]
                r = res.get(i, {"status": "render_failed", "stage": "media", "error": f"media_pool.py exited {rc}; see the log"})
                rows[i].update(uncached_sentences=r.get("uncached", ""))
                bl = pathlib.Path(j["log"])
                m = re.search(r"encode: (\d+) segments, (\d+) cached, (\d+) encoded", bl.read_text(encoding="utf-8")) if bl.exists() else None
                if m:
                    rows[i].update(segments=int(m.group(1)), segments_encoded=int(m.group(3)))
                if r["status"] != "ok":
                    drop(i, r["status"], r.get("stage", "media"), log=r.get("error"),
                         remedy="The narrated build failed: see log and video/build.log.")
            stages["voices_and_video"] = round(time.time() - t0, 1)

            # E
            t0 = time.time()
            with ThreadPoolExecutor(max_workers=2) as ex:           # the thumbnail is a Chromium launch: two at a time
                def safe(i):
                    try:
                        finish(by_id[i], a, rows[i], inputs.get(i))
                    except Exception as ex_:                        # the report must survive any one solution
                        drop(i, "publish_failed", "finish", log=f"{type(ex_).__name__}: {ex_}")
                list(ex.map(safe, alive()))
            stages["publish_qa_clean"] = round(time.time() - t0, 1)

        if stopped:
            for i in alive():
                drop(i, "not_rendered", None)
            say("batch stopped: a gate failed before the heavy work (--keep-going renders the others)", fh)
        total = round(time.time() - t_all, 1)
        report = table(list(rows.values()))
        say(f"\n{report}\n\n" + "  ·  ".join(f"{k} {v} s" for k, v in stages.items()) + f"  ·  total {total} s", fh)

    ok = all(r["status"] == "ok" for r in rows.values())
    res = rs.out("ok" if ok else "batch_failed", "batch", seconds=total, stage_seconds=stages,
                 pools=dict(chromium_browsers=browsers, chromium_pages=pages, tts_workers=tts_workers, segment_encoders=segment_jobs),
                 solutions=list(rows.values()), log=str(logpath.relative_to(REPO)))
    logpath.with_suffix(".json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return res, 0 if ok else 1
