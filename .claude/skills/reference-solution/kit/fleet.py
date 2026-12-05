"""fleet.py — everything built on the audit that changes something or plans a change (issue #21): the upgrade work queue,
the YouTube upload record, the shared index sync, the build receipts and the deep gates. Stdlib only."""
from __future__ import annotations

import json, pathlib, re, shutil, subprocess, sys, tempfile, time

import audit
import build_state as bs
import paths

RS = "python3 .claude/skills/reference-solution/scripts/ref_solution.py"
SKILL_REL = ".claude/skills/reference-solution"


def upgrade_plan(root: pathlib.Path | None = None, sols=None, tier="all", limit=0, isolated=False) -> dict:
    root = (root or paths.REPO).resolve()
    want = {"patch": ("PATCH_AUTHOR",), "recut": ("RECUT_AUTHOR",), "all": ("PATCH_AUTHOR", "RECUT_AUTHOR")}[tier]
    rep = audit.audit(sols, root, isolated=isolated, with_recipes=True)
    rows = [r for r in rep["solutions"] if r["tier"] in want]
    rows.sort(key=lambda r: (want.index(r["tier"]), audit.ERA_ORDER.index(r["era"]), int(r["id"].split("-")[1])))
    items = [plan_item(root, r, isolated) for r in (rows[:limit] if limit else rows)]
    return dict(status="ok", stage="upgrade-plan", tier=tier, isolated=isolated, queued=len(rows), items=items)


def plan_item(root, r, isolated) -> dict:
    sdir = f"solutions/{r['solution']}"
    failing = [f for f in r["failing_capabilities"] if f["tier"] != "render"]
    files = [f"{SKILL_REL}/SKILL.md", f"{SKILL_REL}/GUIDELINES.md", f"{SKILL_REL}/MIGRATIONS.md"]
    for f in failing:
        for rel in f["files_touched"]:
            p = rel if rel in audit.INDEXES else f"{sdir}/{rel.rstrip('/')}"
            if p not in files and (root / p).exists():
                files.append(p)
    flag = " --isolated" if isolated else ""
    verify = f"{RS} author {r['id']}{flag}"
    check = f"{RS} audit {r['id']}{flag} --fail-below RENDER_ONLY"
    owned = [sdir + "/"] if isolated else [sdir + "/", *audit.INDEXES]
    prompt = "\n".join([
        f"Upgrade the reference solution {r['id']} ({sdir}) of this repository: tier {r['tier']}, era {r['era']}.",
        f"Read {SKILL_REL}/SKILL.md and GUIDELINES.md first. Fix exactly the failing capabilities below; change nothing else.",
        "The repository is public: write generic content only; never read or copy profile.md, private/, sessions/ or Progress-Log.md.",
        "Write only inside: " + ", ".join(owned) + ("  (shared indexes are synced afterwards by the coordinator)" if isolated else ""),
        "Authoring only: never run up, video, batch, publish or all (rendering is queued by the coordinator), and never commit or push.",
        f"Finish when both pass: `{verify}` and `{check}`.",
        *[f"\n## {f['id']} ({f['tier']})\nFound: {f['detail']}\n\n{f['recipe']}" for f in failing]])
    return dict(id=r["id"], solution_dir=sdir, tier=r["tier"], era=r["era"], failing_capabilities=failing, files_to_read=files,
                owned_paths=owned, verify_command=verify, audit_command=check, agent_prompt=prompt)


# ── build receipts ─────────────────────────────────────────────────────────────────────────────────────────────────
def ffprobe(mp4: pathlib.Path) -> dict:
    p = subprocess.run(["ffprobe", "-v", "error", "-show_chapters", "-show_format", "-of", "json", str(mp4)],
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def stamp(sol: pathlib.Path, root: pathlib.Path, qa=None, probe=ffprobe) -> dict:
    """Seed build.json from what is on disk, without encoding anything. Refuses a solution whose authored capabilities fail;
    writes the video receipt only for an MP4 that is newer than its sources and passes QA."""
    r = audit.audit_solution(sol, root)
    authored = [f["id"] for f in r["failing_capabilities"] if f["tier"] != "render"]
    if authored:
        return dict(id=r["id"], stamped=False, why="authored capabilities fail: " + ", ".join(authored))
    x = audit.Context(sol.resolve(), root.resolve(), bs.Hasher(), audit.Times(root))
    stale = audit.r01_stale(x)
    if stale:
        return dict(id=r["id"], stamped=False, why="; ".join(f"{k}: {v}" for k, v in stale.items()))
    sections = dict(hashes=x.hasher.all(sol), phase1=bs.phase1(sol))
    if audit.DETECTORS["R02_SOCIAL_GIF_FRESH"](x) is None:
        sections["social_gif"] = bs.social_receipt(sol, x.hasher)
    mp4, _ = audit.mp4_files(x)
    why = ""
    if not mp4.exists():
        why = f"no local {mp4.name}"
    elif older := audit.mp4_older_than_sources(x, mp4):
        why = older
    else:
        try:
            info = probe(mp4)
            fails = qa(mp4, None)[0] if qa else []
        except (OSError, subprocess.CalledProcessError, ValueError) as ex:
            info, fails = None, [f"ffprobe failed: {ex}"]
        if fails:
            why = "; ".join(fails[:3])
        else:
            day = time.strftime("%Y-%m-%d", time.localtime(mp4.stat().st_mtime))
            sections["video"] = bs.video_receipt(sol, bs.video_inputs(sol), info, mp4, day)
    bs.update(sol, **sections)
    return dict(id=r["id"], stamped=True, video="video" in sections, **({"video_skipped": why} if why else {}))


# ── YouTube ────────────────────────────────────────────────────────────────────────────────────────────────────────
def video_id(url: str) -> str:
    m = re.search(r"(?:youtu\.be/|[?&]v=|/shorts/|/live/)([\w-]{6,})", url)
    return m.group(1) if m else ""


def record_upload(sol: pathlib.Path, url: str, disposition="unlisted_redirect", uploaded_at="") -> dict:
    """Write youtube.published into meta.json from the render receipt and keep the earlier upload in previous[]."""
    stage = "record-upload"
    bad = lambda why: dict(status="publish_failed", stage=stage, remedy=why)
    if not video_id(url):
        return bad("--youtube-url must be a YouTube video URL (https://youtu.be/<id> or …/watch?v=<id>).")
    day = uploaded_at or time.strftime("%Y-%m-%d")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
        return bad("--uploaded-at must be YYYY-MM-DD.")
    mpath = sol / "video/publish/meta.json"
    try:
        meta = json.loads(mpath.read_text(encoding="utf-8"))
        meta["youtube"]
    except (OSError, ValueError, KeyError, TypeError):
        return bad("video/publish/meta.json is missing or has no 'youtube' section.")
    receipt = bs.read(sol)
    v = (receipt or {}).get("video")
    if not v:
        return bad(f"build.json has no video receipt: render it (batch {bs.solution_id(sol)}) or seed it (stamp-build).")
    old = audit.published_of(meta)
    if old and old["url"] == url:
        return bad("this URL is already recorded as the published video.")
    previous = list((old or {}).get("previous", []))
    if old:
        previous.append({**{k: old[k] for k in ("url", "uploaded_at", "spec_version") if k in old}, "replaced_at": day,
                         "disposition": disposition})
    pub = dict(url=url, video_id=video_id(url), uploaded_at=day, content_rev=(old or {}).get("content_rev", 0) + 1,
               spec_version=receipt.get("spec_version", ""), engine_version=v["engine_version"], narration_hash=v["narration_hash"],
               visual_hash=v["visual_hash"], copy_hash=audit.copy_hash(meta), duration_s=v.get("duration_s"),
               reupload_needed=False, previous=previous)
    meta["youtube"]["published"] = pub
    meta["youtube_url"] = url
    mpath.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    bs.update(sol, uploaded=dict(narration_hash=v["narration_hash"], narration_lines=v.get("narration_lines", []),
                                 narration_chapters=v.get("narration_chapters", [])))
    warnings = []
    h = bs.Hasher()
    if any(v.get(k) != h.one(sol, n) for k, n in (("narration_hash", "narration"), ("visual_hash", "visual"))):
        warnings.append("the sources changed since the recorded render: audit will report the upload as stale")
    mp4 = sol / "video" / str(meta.get("mp4", ""))
    if mp4.is_file():
        p = subprocess.run([sys.executable, str(paths.KIT / "publish_kit.py"), str(mpath)], capture_output=True, text=True)
        if p.returncode:
            warnings.append("publish_kit.py failed: " + (p.stdout + p.stderr).strip()[-300:])
    else:
        warnings.append("no local MP4: linkedin.md keeps the pending link until publish runs where the MP4 is")
    sync = sync_indexes([sol], sol.parents[1])
    return dict(status="ok", stage=stage, id=bs.solution_id(sol), published=pub, warnings=warnings, indexes=sync["changed"])


# ── shared indexes ─────────────────────────────────────────────────────────────────────────────────────────────────
def sync_indexes(sols=None, root: pathlib.Path | None = None, dry_run=False) -> dict:
    """The one writer of the VIDEOS.md Length and Watch cells, run after parallel (--isolated) authoring. Length comes from
    the render receipt, the link from youtube.published; a solution without either keeps its row. Links in Question-Bank.md,
    solutions/README.md and VIDEOS.md are checked and reported, never rewritten."""
    root = (root or paths.REPO).resolve()
    sols = [s.resolve() for s in (sols or audit.solution_dirs(root))]
    vpath = root / "solutions/VIDEOS.md"
    text = vpath.read_text(encoding="utf-8") if vpath.exists() else ""
    lines, changed, problems = text.split("\n"), [], []
    times, h = audit.Times(root), bs.Hasher()
    for sol in sols:
        x = audit.Context(sol, root, h, times)
        problem = audit.DETECTORS["C14_SHARED_INDEX_SYNC"](x)
        if problem:
            problems.append(dict(id=x.sid, problem=problem))
        i = next((i for i, l in enumerate(lines) if re.match(rf"\|\s*{x.sid} ·", l)), None)
        if i is None:
            if (sol / "video/src/gen.py").exists():
                problems.append(dict(id=x.sid, problem="no row in solutions/VIDEOS.md"))
            continue
        cells = lines[i].split("|")
        if len(cells) < 7:
            continue
        v = (x.receipt or {}).get("video")
        if v:
            if audit.DETECTORS["R03_VIDEO_RENDER_FRESH"](x) is None:
                cells[3] = f" {round(v['minutes'])} min "
            elif "pending render" not in cells[3]:
                cells[3] = " pending render "
        pub = audit.published_of(x.json("video/publish/meta.json"))
        if pub:
            cells[4] = f" [YouTube]({pub['url']}) "
        new = "|".join(cells)
        if new != lines[i]:
            changed.append(dict(id=x.sid, length=cells[3].strip(), watch=cells[4].strip()))
            lines[i] = new
    if changed and not dry_run:
        vpath.write_text("\n".join(lines), encoding="utf-8")
    return dict(status="ok", stage="sync-indexes", dry_run=dry_run, changed=changed, problems=problems)


# ── audit --deep ───────────────────────────────────────────────────────────────────────────────────────────────────
def deep_gates(sol: pathlib.Path) -> dict:
    """The deck, sheet and social-card gates, on a throwaway copy: audit never writes into solutions/. Needs the pdf-kit
    venv (Chromium) and rendered video/svg/."""
    with tempfile.TemporaryDirectory(prefix="audit-deep-") as td:
        tmp = pathlib.Path(td)
        for name in (".claude", "pdf-kit", "theory"):
            (tmp / name).symlink_to(paths.REPO / name)
        copy = tmp / "solutions" / sol.name
        shutil.copytree(sol, copy, ignore=shutil.ignore_patterns("*.mp4", "*.srt", "*.vtt", "frames", "logs", "__pycache__"))
        out = {}
        for stage in ("deck", "sheet", "social-check"):
            cmd = [sys.executable, str(paths.SKILL / "scripts/ref_solution.py"), stage, str(copy)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            try:
                j = json.loads(p.stdout)
            except ValueError:
                j = dict(status="render_failed", log=(p.stdout + p.stderr)[-500:])
            out[stage] = dict(status=j["status"], **({k: j[k] for k in ("failures", "errors", "remedy", "log") if j.get(k)}
                                                     if j["status"] != "ok" else {}))
        return out
