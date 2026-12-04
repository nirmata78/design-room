"""SD-08 news feed / home timeline — the one source of the video and the written design (derivation-first format, issue #18).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-08_News_Feed_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-08)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-08 news feed: slides", stem="news-feed-reference", format="derivation-first",
    heading="# SD-08 News feed / home timeline: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="HTTPS=H-T-T-P-S ID=I-D IDs=I-Ds TTL=T-T-L RAM=ram SQL=S-Q-L "
        "TB=terabytes KB=kilobytes "
        "PostgreSQL=Postgres-Q-L Memcached=Mem-cache-D gRPC=G-R-P-C "
        "ZADD=Z-add API=A-P-I "
        "SLI=S-L-I SLO=S-L-O",
    md=dict(title="SD-08 · News feed / home timeline — reference design",
            description="Design the home feed for a social network with a billion users: push post IDs into bounded timelines "
                        "for active followers of ordinary accounts, pull celebrities at read time, derive the threshold from "
                        "arithmetic, and keep every correctness rule on the read path — a Staff-level system design answer, "
                        "driven by interviewer challenges.",
            question_id="SD-08", level="Staff L6/L7", tags=["news-feed", "fan-out", "redis", "caching", "c4"],
            lede="A home feed is a materialised view that is cheap to read for almost everyone and impossible to precompute "
                 "for a few: push post IDs into bounded timelines for active followers of ordinary accounts, pull celebrities "
                 "at read time, derive the line between them from arithmetic, and keep every correctness rule — deletes, "
                 "blocks, audience — on the read path."))
dsl.props(
    S1="hidden-stays-hidden",
    S2="never-lose-a-post",
    S3="no-duplicate-posts",
    L1="fresh-in-5s",
    L2="open-in-200ms",
    L3="rebuilt-on-open",
)

dsl.frs(FR1="Publish", FR2="Read", FR3="Follow", FR4="Remove")
dsl.consumers(fanout="fan-out workers", ranking="the ranking service")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-08_News_Feed_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
