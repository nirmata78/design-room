"""SD-96 URL shortener — the one source of the video and the written design (derivation-first format, issue #18).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-96_URL_Shortener_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-96)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    format="derivation-first",
    title="SD-96 URL shortener: slides", stem="url-shortener-reference",
    heading="# SD-96 URL shortener: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S HTTP=H-T-T-P SQL=S-Q-L ID=I-D "
        "URL=U-R-L URLs=U-R-Ls CDN=C-D-N DNS=D-N-S PK=P-K LRU=L-R-U QR=Q-R "
        "PostgreSQL=Postgres-Q-L etcd=et-see-dee ClickHouse=Click-House Feistel=Fy-stel ristretto=ris-tretto "
        "p99=P-ninety-nine 302=three-oh-two 301=three-oh-one "
        "V1=version_one ",
    md=dict(title="SD-96 · URL shortener — reference design",
            description="Short codes for 100 million new links a month and redirects for 10 billion clicks: codes that never collide "
                        "and cannot be walked, a redirect that is one memory read even at 40,000 clicks a second on one link, "
                        "and counting and takedowns beside it — a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-96", level="Staff L6/L7", tags=["url-shortener", "hot-key", "caching", "id-generation", "c4"],
            lede="A URL shortener is a read path with a write path attached: codes unique without a lock per create and not "
                 "enumerable, a redirect that is one memory read, and nothing else standing between the click and the answer."))
dsl.props(S1="one-code-one-url", S2="not-enumerable", S3="dead-in-5-min",
          L1="create-never-waits", L2="redirect-in-20ms", L3="every-click-counted")
dsl.frs(FR1="Create", FR2="Redirect", FR3="Count", FR4="Withdraw")
dsl.consumers(browser="the browser", edge="the edge cache", stats="the stats pipeline", owner="the owner's dashboard")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-96_URL_Shortener_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
