"""up.py — `ref_solution.py up SD-NN`: the one command that brings a solution to the current skill level. ref_solution.py
imports this; it is not run on its own.

    audit → mechanical fixes → authoring gaps? hand them to the agent (needs_authoring, with the recipes)
          → stale outputs? rebuild them (author gate, social card)
          → stale or missing video? queue it for the render worker and return at once ("rendering")
          → otherwise "ok", with the YouTube action if there is one

The render worker is a detached process (its own session, so it survives the terminal or agent that started it), one per
machine, guarded by a file lock. It renders everything queued in one `batch`, records receipts, syncs VIDEOS.md and posts
a desktop notification. State lives in solutions/.batch-logs/render/ (gitignored; REF_RENDER_DIR overrides):
queue/ running/ done/ <solution>.json, worker.lock, worker.log.
"""
from __future__ import annotations

import contextlib, fcntl, json, os, pathlib, re, shutil, subprocess, sys, time

import audit
import build_state
import fleet
import paths
import ref_solution as rs

MAX_ATTEMPTS = 2


def state_dir() -> pathlib.Path:
    d = pathlib.Path(os.environ.get("REF_RENDER_DIR") or paths.REPO / "solutions/.batch-logs/render")
    for sub in ("queue", "running", "done"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    return d


def load(p: pathlib.Path) -> dict | None:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def save(p: pathlib.Path, d: dict) -> None:
    tmp = p.with_name(f".{p.name}.{os.getpid()}")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)


def job(kind: str, name: str) -> pathlib.Path:
    return state_dir() / kind / f"{name}.json"


def jobs(kind: str) -> list[dict]:
    return [d for p in sorted((state_dir() / kind).glob("*.json")) if (d := load(p))]


@contextlib.contextmanager
def render_lock():
    """Yields True while this process holds the machine's one render slot, False when someone else does."""
    with open(state_dir() / "worker.lock", "a") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def worker_alive() -> bool:
    with render_lock() as mine:
        return not mine


def rendering_now(sol: pathlib.Path) -> bool:
    """Its sources, slides and frames belong to the worker: nothing else may rebuild them."""
    return job("running", sol.name).exists() and worker_alive()


def render_key(sol: pathlib.Path) -> str:
    h = build_state.Hasher()
    return "-".join(h.one(sol, n) for n in ("narration", "visual", "kit_video"))


def enqueue(sol: pathlib.Path, encoder: str) -> dict:
    d = dict(solution=sol.name, path=str(sol), id=build_state.solution_id(sol), key=render_key(sol), encoder=encoder,
             queued_at=time.strftime("%Y-%m-%d %H:%M:%S"), attempts=0)
    job("done", sol.name).unlink(missing_ok=True)
    save(job("queue", sol.name), d)
    return d


def spawn_worker() -> None:
    """Detached: a new session, no inherited pipes. If a worker already holds the lock, the new one exits at once."""
    with open(state_dir() / "worker.log", "a", encoding="utf-8") as log:
        subprocess.Popen([sys.executable, str(rs.HERE / "ref_solution.py"), "render-worker"], stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, start_new_session=True, cwd=str(paths.REPO))


def run_batch(claimed: list[dict]) -> dict:
    """{solution folder: batch row} for the claimed jobs, from one `batch --keep-going` in a child process."""
    cmd = [sys.executable, str(rs.HERE / "ref_solution.py"), "batch", *[j["path"] for j in claimed], "--keep-going",
           "--encoder", claimed[0]["encoder"]]
    if shutil.which("caffeinate"):                           # a laptop must not sleep in the middle of a render
        cmd = ["caffeinate", "-i", *cmd]
    p = subprocess.run(cmd, cwd=str(paths.REPO), stdout=subprocess.PIPE, text=True, env={**os.environ, "REF_RENDER_LOCKED": "1"})
    try:
        res = json.loads(p.stdout)
    except ValueError:
        res = dict(status="render_failed", remedy="batch printed no report: see worker.log.", log=p.stdout[-800:])
    rows = {r["solution"]: {**r, "log": r.get("log") or res.get("log")} for r in res.get("solutions", [])}
    failed = {k: res[k] for k in ("status", "remedy", "log") if res.get(k)}
    return {j["solution"]: rows.get(j["solution"], failed or {"status": "render_failed"}) for j in claimed}


def notify(text: str) -> None:
    if shutil.which("osascript") and not os.environ.get("REF_NO_NOTIFY"):
        subprocess.run(["osascript", "-e", f"display notification {json.dumps(text)} with title \"reference-solution\""],
                       capture_output=True)


def finish_job(j: dict, row: dict) -> None:
    done = {**j, "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"), "status": row.get("status", "render_failed"),
            **{k: row[k] for k in ("mp4", "minutes", "failed_stage", "remedy", "log", "qa_failures", "qa_warnings",
                                   "removed_stray") if row.get(k)}}
    if done["status"] == "ok":
        sol = pathlib.Path(j["path"])
        try:
            fleet.sync_indexes([sol], sol.parents[1])
        except OSError as ex:
            done["index_warning"] = str(ex)
    save(job("done", j["solution"]), done)
    job("running", j["solution"]).unlink(missing_ok=True)
    notify(f"{j['id']}: " + (f"video ready ({done.get('minutes', '?')} min)" if done["status"] == "ok" else f"render {done['status']}"))


def drain(render=run_batch) -> None:
    """Holding the lock: recover what a dead worker left, then render until the queue is empty."""
    for j in jobs("running"):
        j["attempts"] = j.get("attempts", 0) + 1
        if job("queue", j["solution"]).exists():
            job("running", j["solution"]).unlink()
        elif j["attempts"] >= MAX_ATTEMPTS:
            finish_job(j, dict(status="render_failed", remedy="The worker died twice on this render: see worker.log."))
        else:
            save(job("running", j["solution"]), j)
            job("running", j["solution"]).replace(job("queue", j["solution"]))
    while queued := jobs("queue"):
        claimed = [j for j in queued if j["encoder"] == queued[0]["encoder"]]
        for j in claimed:
            job("queue", j["solution"]).replace(job("running", j["solution"]))
        print(f"{time.strftime('%F %T')}  rendering {', '.join(j['id'] for j in claimed)}", flush=True)
        try:
            rows = render(claimed)
        except Exception as ex:                              # a job must end in done/, whatever broke
            rows = {j["solution"]: dict(status="render_failed", remedy=f"{type(ex).__name__}: {ex}") for j in claimed}
        for j in claimed:
            finish_job(j, rows.get(j["solution"], {}))


def worker(render=run_batch) -> None:
    while True:
        with render_lock() as mine:
            if not mine:
                return
            drain(render)
        if not jobs("queue"):                                # a job queued while the lock was being released is not lost
            return


def wait(name: str, poll=5.0) -> dict:
    while True:
        if d := load(job("done", name)):
            return d
        if not (job("queue", name).exists() or job("running", name).exists()):
            if d := load(job("done", name)):
                return d
            return dict(status="render_failed", remedy="The render job disappeared: see worker.log and run up again.")
        if not worker_alive():
            spawn_worker()
        time.sleep(poll)


def overview() -> dict:
    return rs.out("ok", "up", worker="running" if worker_alive() else "idle", queued=[j["id"] for j in jobs("queue")],
                  rendering=[j["id"] for j in jobs("running")],
                  finished=[{k: d[k] for k in ("id", "status", "finished_at", "minutes", "mp4", "remedy") if k in d}
                            for d in jobs("done")],
                  log=str(state_dir() / "worker.log"))


def drop_retired_document(sol: pathlib.Path) -> bool:
    """The one gap that needs no judgement: linkedin.document, retired with the PDF. The rest of the file is untouched."""
    p = sol / "video/publish/meta.json"
    meta = load(p)
    if not meta or not isinstance(meta.get("linkedin"), dict) or not meta["linkedin"].get("document"):
        return False
    text, n = re.subn(r',\s*"document":\s*\{[^{}]*\}', "", p.read_text(encoding="utf-8"))
    del meta["linkedin"]["document"]
    if n != 1 or json.loads(text) != meta:
        text = json.dumps(meta, indent=2, ensure_ascii=False) + "\n"
    p.write_text(text, encoding="utf-8")
    return True


def missing_tools() -> list[str]:
    need = [str(p) for p in (paths.PY, paths.kokoro_python()) if not p.exists()]
    return need + [t for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]


def up(sol: pathlib.Path, a, root: pathlib.Path | None = None) -> dict:
    sol, root = sol.resolve(), (root or paths.REPO).resolve()
    sid = build_state.solution_id(sol)
    done = lambda status, **kw: rs.out(status, "up", id=sid, **kw)
    again = f"python3 .claude/skills/reference-solution/scripts/ref_solution.py up {sid}"
    if rendering_now(sol):
        if a.wait:
            return after_render(sol, root, wait(sol.name), done)
        return done("rendering", note="already rendering; nothing was touched", log=str(state_dir() / "worker.log"))
    import batch
    fixed = []
    if batch.current_format(sol) and drop_retired_document(sol):        # an older solution is re-cut, not patched
        fixed = ["removed the retired linkedin.document from meta.json"]
    r = audit.audit_solution(sol, root, with_recipes=True)
    gaps = [f for f in r["failing_capabilities"] if f["tier"] != "render"]
    if gaps:
        return done("needs_authoring", tier=r["tier"], era=r["era"], fixed=fixed, gaps=gaps,
                    remedy=f"Close every gap by its recipe (SKILL.md; a re-cut is the full authoring run), then run: {again}")
    behind = {f["id"][:3] for f in r["failing_capabilities"]}
    refreshed = []
    if behind:
        for name in rs.AUTHOR + (["social"] if "R02" in behind else []):
            res = rs.STAGES[name](sol, a)
            refreshed.append(name)
            if res["status"] != "ok":
                return done(res["status"], failed_stage=name, fixed=fixed, remedy=res.get("remedy"),
                            **{k: res[k] for k in ("failures", "errors", "log") if res.get(k)})
        r = audit.audit_solution(sol, root)
        behind = {f["id"][:3] for f in r["failing_capabilities"]}
        if behind & {"R01", "R02"}:
            return done("refresh_failed", fixed=fixed, remedy="Outputs are still stale after rebuilding them.",
                        failing=r["failing_capabilities"])
    if "R03" not in behind:
        mp4 = sol / "video" / f"{rs.stem_of(sol)}.mp4"
        if mp4.exists() and not (build_state.read(sol) or {}).get("video"):
            fleet.stamp(sol, root, qa=batch.qa)              # rendered from these sources, before receipts existed
        return current(sol, root, done, fixed=fixed, refreshed=refreshed)
    if a.no_video:
        return done("ok", tier=r["tier"], fixed=fixed, refreshed=refreshed, video=f"stale, not rendered (--no-video): {again}")
    if missing := missing_tools():
        return done("missing_dependency", fixed=fixed, missing=missing, remedy="Run scripts/ref_runtime.sh doctor, then up again.")
    queued = load(job("queue", sol.name))
    if not queued or queued["key"] != render_key(sol):
        last = load(job("done", sol.name))
        if last and last["status"] != "ok" and last["key"] == render_key(sol) and not a.retry:
            return done("render_failed", fixed=fixed, last_render=last,
                        remedy="This exact version already failed to render: fix the cause (see last_render), or pass --retry "
                               "if it was the machine.")
        queued = enqueue(sol, a.encoder)
    spawn_worker()
    if a.wait:
        return after_render(sol, root, wait(sol.name), done, fixed=fixed, refreshed=refreshed)
    return done("rendering", fixed=fixed, refreshed=refreshed, queued_at=queued["queued_at"], log=str(state_dir() / "worker.log"),
                note=f"A detached worker is rendering; it survives this session. `{again} --wait` blocks until it is done.")


def after_render(sol, root, result: dict, done, **kw) -> dict:
    if result["status"] != "ok":
        return done(result["status"], last_render=result, remedy=result.get("remedy") or "See last_render.log.", **kw)
    return current(sol, root, done, render=result, **kw)


def current(sol, root, done, **kw) -> dict:
    r = audit.audit_solution(sol, root)
    last = load(job("done", sol.name))                       # a render that ended before anyone waited for it
    if last and "render" not in kw and last["key"] == render_key(sol):
        kw["render"] = last
    return done("ok", tier=r["tier"], youtube=r["youtube_status"], youtube_action=r["youtube_action"],
                **{k: v for k, v in kw.items() if v})
