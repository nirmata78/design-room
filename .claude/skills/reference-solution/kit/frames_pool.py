#!/usr/bin/env python3
"""frames_pool.py — the frames of many decks from one bounded pool of W Chromium pages (issue #13, batch stage B).

    frames_pool.py JOBS.json RESULT.json [--pages W] [--browsers B] [--keep-going]      (the pdf-kit venv's python)

JOBS.json: [{"id", "html": video-slides.html, "svg_dir", "css_dir", "out": frames dir}, …]
First every deck is loaded, gated (check_layout, report beside the deck) and planned: cached frames are hard-linked from
$SD_CACHE/frames, the rest are queued. A layout failure stops the whole batch before a single screenshot, unless
--keep-going (then only that deck is dropped). Then W pages work through one queue of (deck, slides) chunks; a page stays
on its deck while that deck has chunks left, so a deck is not reloaded for every chunk.
The W pages are spread over B browsers because one browser takes screenshots more or less one at a time. Measured on
2026-11-29, M2 Max, 1,173 cold frames of SD-03/25/26: 1 browser × 6 pages 46.5 s, 4.3 GB peak; 3 browsers × 2 pages
31.8 s, 4.8 GB, 17 processes; the old way, 3 renders at once (12 browsers) 32.1 s, 10.8 GB, 94 processes.
Frames and cache keys are render_slides.py's own (all 1,173 byte-identical): a frame shot here is a cache hit for
`ref_solution.py video`.
"""
import argparse, asyncio, collections, json, os, pathlib, shutil, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_layout, paths, render_slides as rs
sys.path.insert(0, str(paths.PDFKIT))
from build import inline_css, inline_svgs

CHUNK = 20
SCALE = rs.WIDTH / 1280


def build_page(job, tmp):
    src = pathlib.Path(job["html"])
    page = inline_css(inline_svgs(src.read_text(encoding="utf-8"), pathlib.Path(job["svg_dir"])), pathlib.Path(job["css_dir"]))
    built = tmp / f"{job['id']}.html"
    built.write_text(page, encoding="utf-8")
    return built.as_uri(), 'data-n="' in page


async def load(pg, uri):
    await pg.goto(uri, wait_until="load")
    await pg.evaluate("document.fonts.ready.then(() => true)")


async def run(jobs, n_pages, keep_going, n_browsers):
    from playwright.async_api import async_playwright
    mode = os.environ.get("LAYOUT_CHECK", "fail")
    use_cache = os.environ.get("FRAME_CACHE", "on") != "off"
    res = {j["id"]: dict(status="ok", frames=0, cached=0, rendered=0) for j in jobs}
    queues, uris = collections.OrderedDict(), {}
    with tempfile.TemporaryDirectory(prefix="slides-pool-") as td:
        tmp = pathlib.Path(td)
        async with async_playwright() as p:
            n_browsers = max(1, min(n_browsers, n_pages))
            browsers = [await p.chromium.launch() for _ in range(n_browsers)]

            async def new_page(browser):
                pg = await browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=SCALE)
                await pg.emulate_media(media="print")
                return pg

            pages = [await new_page(browsers[i % n_browsers]) for i in range(n_pages)]
            free = asyncio.Queue()
            for pg in pages:
                free.put_nowait(pg)

            async def gate(job):
                r, jid = res[job["id"]], job["id"]
                pg = await free.get()
                try:
                    t0 = time.time()
                    out = pathlib.Path(job["out"]); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
                    uris[jid], numbered = build_page(job, tmp)
                    await load(pg, uris[jid])
                    if mode != "off" and numbered:
                        o = check_layout.options()
                        report = pathlib.Path(job["html"]).with_name("layout-report.txt")
                        fails, _, lines = check_layout.verdict(await pg.evaluate(check_layout.JS, o), o,
                                                              pathlib.Path(job["svg_dir"]), report)
                        r["layout"] = lines[-1]
                        if fails and mode != "warn":
                            r.update(status="layout_gate_failed", report=str(report),
                                     failures=[l for l in lines if " FAIL " in l][:15])
                            return
                    htmls = await pg.locator(".slide").evaluate_all(rs.SLIDES_JS)
                    todo, hits = rs.frame_plan(await pg.evaluate(rs.HEAD_JS), htmls, "v", SCALE, out, use_cache)
                    r.update(frames=len(htmls), cached=hits, rendered=len(todo), gate_s=round(time.time() - t0, 1))
                    queues[jid] = collections.deque(todo[i:i + CHUNK] for i in range(0, len(todo), CHUNK))
                    print(f"  [{jid}] gate ok: {len(htmls)} frames, {hits} cached, {len(todo)} to render", file=sys.stderr, flush=True)
                except Exception as ex:                          # one broken deck must not lose the others' results
                    r.update(status="render_failed", error=f"{type(ex).__name__}: {ex}"[:600])
                finally:
                    free.put_nowait(pg)

            t0 = time.time()
            await asyncio.gather(*(gate(j) for j in jobs))
            print(f"[time] gate: {time.time() - t0:.1f} s · decks={len(jobs)}", file=sys.stderr, flush=True)
            bad = [i for i, r in res.items() if r["status"] != "ok"]
            if bad and not keep_going:
                for r in res.values():
                    if r["status"] == "ok":
                        r["status"] = "not_rendered"
                for b in browsers:
                    await b.close()
                return res
            outs = {j["id"]: pathlib.Path(j["out"]) for j in jobs}

            async def worker(pg):
                on = None
                while True:
                    live = [i for i, q in queues.items() if q and res[i]["status"] == "ok"]
                    if not live:
                        return
                    jid = on if on in live else max(live, key=lambda i: len(queues[i]))
                    chunk = queues[jid].popleft()
                    try:
                        if on != jid:
                            await load(pg, uris[jid]); on = jid
                        slides = pg.locator(".slide")
                        for i, name, _ in chunk:
                            await slides.nth(i).screenshot(path=str(outs[jid] / f"{name}.png"), animations="disabled")
                            rs._vlog(f"[{jid}] frame {name} rendered")
                        if use_cache:
                            rs.frame_store(chunk, outs[jid])
                    except Exception as ex:
                        res[jid].update(status="render_failed", error=f"{type(ex).__name__}: {ex}"[:600]); on = None

            t0 = time.time()
            await asyncio.gather(*(worker(pg) for pg in pages))
            shot = sum(r["rendered"] for r in res.values() if r["status"] == "ok")
            print(f"[time] frames: {time.time() - t0:.1f} s · rendered={shot} · cached={sum(r['cached'] for r in res.values())} "
                  f"· pages={n_pages} · browsers={n_browsers}", file=sys.stderr, flush=True)
            for b in browsers:
                await b.close()
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("jobs"); ap.add_argument("result")
    ap.add_argument("--pages", type=int, default=4); ap.add_argument("--browsers", type=int, default=1)
    ap.add_argument("--keep-going", action="store_true")
    a = ap.parse_args()
    res = asyncio.run(run(json.loads(pathlib.Path(a.jobs).read_text()), max(1, a.pages), a.keep_going, a.browsers))
    pathlib.Path(a.result).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
