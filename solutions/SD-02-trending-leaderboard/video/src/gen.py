"""SD-02 trending now / Top-K leaderboard — the one source of the video and the written design (issue #5 format).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-02_Trending_Leaderboard_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-02)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-02 trending leaderboard: slides", stem="trending-leaderboard-reference",
    heading="# SD-02 Trending now / Top-K leaderboard: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="SLI=S-L-I SLIs=S-L-Is TTL=T-T-L API=A-P-I CDN=C-D-N TB=terabytes GB=gigabytes MB=megabytes KB=kilobytes "
        "HTTPS=H-T-T-P-S SQL=S-Q-L ID=I-D IDs=I-Ds p99=P-ninety-nine Kafka=Kahf-kah dedup=dee-dupe "
        "ClickHouse=Click-House UUIDv7=U-U-I-D-version-seven RocksDB=Rocks-D-B ZSET=Z-set JSON=jay-son "
        "202=two-oh-two 503=five-oh-three V1=version_one V2=version_two V3=version_three V4=version_four",
    md=dict(title="SD-02 · Trending now / Top-K leaderboard — reference design",
            description="Precompute the Top-10 trending shows across the country and 200 regions over a 10-minute sliding "
                        "window on the write path, bound 50 million keys with windowed Count-Min Sketches, and serve "
                        "immutable cached blobs at 1 million reads a second — a Staff-level system design answer.",
            question_id="SD-02", level="Staff L6/L7",
            tags=["stream-processing", "top-k", "count-min-sketch", "sliding-window", "caching", "c4"],
            lede="Reads outnumber writes ten to one and leaderboard updates twenty-five thousand to one, so never sort on "
                 "read: precompute a sliding window of ten-second sub-buckets on the write path, sum across partitions "
                 "before taking a top-K heap, bound fifty million keys with a windowed Count-Min Sketch plus a heavy-hitter "
                 "heap, and serve an immutable snapshot blob whose freshness is proved by a live canary."))
dsl.props(S1="monotonic-expiry", S2="complete-partition-sum", S3="bounded-overcount",
          L1="fresh-in-5s", L2="read-insulated")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-02_Trending_Leaderboard_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
