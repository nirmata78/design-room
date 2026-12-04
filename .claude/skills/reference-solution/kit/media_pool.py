#!/usr/bin/env python3
"""media_pool.py — voices, masters and video segments of many solutions through shared, CPU-bounded pools (issue #13,
batch stages C and D). One process, run with the Kokoro venv's python:

    media_pool.py JOBS.json RESULT.json [--encoder x264] [--jobs N] [--tts-workers N]

JOBS.json: [{"id", "script": <stem>.script.md, "frames": dir, "out": <stem>.mp4, "log": build.log}, …]
  C1  every script's uncached sentences, deduplicated across the scripts, through ONE pool of Kokoro workers
  C2  every uncached spoken line, deduplicated, levelled through ONE ffmpeg pool
  D   one build_video.build() thread per solution (each starts its own loudnorm master), all of them encoding their
      uncached segments through ONE pool of N threads (REF_ENC_THREADS ffmpeg threads each); the segment cache is pruned once,
      after the last video, so no video can lose a segment another one's build just pruned
A solution that fails is reported and skipped; the others finish. The settings are the ones `ref_solution.py video` uses.
"""
import argparse, io, json, os, pathlib, sys, tempfile, threading, time, traceback
from concurrent.futures import ThreadPoolExecutor

os.environ["KOKORO_REEXEC"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tts_cached as tc
bv = tc.bv

BUILD = dict(mode="sidecar", max_minutes=300, res=1080, gap_scale=1.3, want_srt=False, dissolve=0.3, chapter_gap=0.0,
             reveal_fade=0.4)

_tag = threading.local()


class Tagged(io.TextIOBase):
    """Prefix each line a build thread prints with its solution, and copy it to that solution's build.log."""
    def __init__(self, real): self.real, self.lock, self.part = real, threading.Lock(), {}

    def write(self, s):
        me = threading.get_ident()
        *lines, self.part[me] = (self.part.get(me, "") + s).split("\n")
        job = getattr(_tag, "job", None)
        for line in lines:
            with self.lock:
                self.real.write(f"[{job['id']}] {line}\n" if job else line + "\n")
                if job:
                    job["fh"].write(line + "\n")
        return len(s)

    def flush(self): self.real.flush()


def failed(res, jid, stage, ex):
    msg = str(ex) if isinstance(ex, SystemExit) else f"{type(ex).__name__}: {ex}"
    res[jid].update(status="render_failed", stage=stage, error=msg[:800])
    print(f"  [{jid}] {stage} failed: {msg[:300]}", flush=True)
    if not isinstance(ex, SystemExit):
        traceback.print_exc(file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("jobs"); ap.add_argument("result")
    ap.add_argument("--encoder", choices=list(bv.ENCODERS), default="x264")
    ap.add_argument("--jobs", dest="n", type=int, default=bv.JOBS); ap.add_argument("--tts-workers", type=int, default=tc.tts_workers())
    a = ap.parse_args()
    jobs = json.loads(pathlib.Path(a.jobs).read_text())
    tc.install()
    cores = os.cpu_count() or 4
    res = {j["id"]: dict(status="ok") for j in jobs}
    sys.stdout = Tagged(sys.__stdout__)
    def alive(): return [j for j in jobs if res[j["id"]]["status"] == "ok"]

    # C1: sentences
    t0, wanted, total = time.time(), {}, 0
    for j in alive():
        try:
            s = tc.sentences(pathlib.Path(j["script"]), pathlib.Path(j["frames"]))
        except BaseException as ex:                              # build_video.parse exits on a missing frame or a bad line
            if isinstance(ex, KeyboardInterrupt):
                raise
            failed(res, j["id"], "tts", ex); continue
        misses = [x for x in s if not tc.cache_path(*x).exists()]
        res[j["id"]].update(sentences=len(s), uncached=len(misses))
        total += len(misses); wanted.update(dict.fromkeys(misses))
    tc.synthesize(list(wanted), a.tts_workers)
    bv.tlog("tts prewarm (all videos)", t0, synthesized=len(wanted), shared=total - len(wanted), workers=a.tts_workers)

    # C2: spoken lines
    t0, pending, hits = time.time(), {}, 0
    with tempfile.TemporaryDirectory(prefix="lines-") as td, ThreadPoolExecutor(max_workers=cores) as pool:
        slots, k, mine = threading.BoundedSemaphore(cores * 3), bv.Kokoro(
            str(bv.ba.HOME / "kokoro-v1.0.onnx"), str(bv.ba.HOME / "voices-v1.0.bin")), {}
        for j in alive():
            try:
                _, voices, _, items, say = bv.parse(pathlib.Path(j["script"]).read_text(encoding="utf-8"),
                                                    pathlib.Path(j["frames"]))
                _, mine[j["id"]], h, _ = bv.level_lines(items, voices, say, k, pathlib.Path(td), pool, pending, slots)
                hits += h
            except BaseException as ex:
                if isinstance(ex, KeyboardInterrupt):
                    raise
                failed(res, j["id"], "lines", ex)
        for jid, futures in mine.items():
            try:
                for f in futures:
                    f.result()
            except BaseException as ex:
                if isinstance(ex, KeyboardInterrupt):
                    raise
                failed(res, jid, "lines", ex)
    bv.tlog("lines (all videos)", t0, levelled=len(pending), cache_hits=hits, ffmpeg_pool=cores)

    # D: masters + segments
    t0, todo = time.time(), alive()
    with ThreadPoolExecutor(max_workers=a.n) as seg_pool:
        def one(j):
            t1 = time.time()
            with open(j["log"], "w", encoding="utf-8") as fh:
                _tag.job = {"id": j["id"], "fh": fh}
                try:
                    bv.build(pathlib.Path(j["script"]), pathlib.Path(j["frames"]), pathlib.Path(j["out"]), encoder=a.encoder,
                             seg_pool=seg_pool, **BUILD)
                    res[j["id"]]["build_s"] = round(time.time() - t1, 1)
                except BaseException as ex:
                    if isinstance(ex, KeyboardInterrupt):
                        raise
                    failed(res, j["id"], "build", ex)
                finally:
                    _tag.job = None
        if todo:
            with ThreadPoolExecutor(max_workers=min(len(todo), a.n)) as builds:      # bounds the loudnorm processes too
                list(builds.map(one, todo))
    bv.prune(bv.CACHE_ROOT / "segments", bv.SEG_CACHE_GB)
    bv.tlog("masters + segments + mux (all videos)", t0, videos=len(todo), segment_pool=a.n)
    pathlib.Path(a.result).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
