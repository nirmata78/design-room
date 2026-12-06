"""SD-03 ad click aggregation — the one source of the video and the written design (derivation-first format, issue #18).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-03_Ad_Click_Aggregation_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-03)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-03 ad click aggregation: slides", stem="ad-click-aggregation-reference", spec_version="3.0",
    heading="# SD-03 Ad click aggregation: live counts and exact billing: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="TTL=T-T-L API=A-P-I SDK=S-D-K SDKs=S-D-Ks MB=megabytes "
        "HTTPS=H-T-T-P-S ID=I-D IDs=I-Ds CPU=C-P-U Kafka=Kahf-kah dedup=dee-dupe "
        "ClickHouse=Click-House RocksDB=Rocks-D-B HyperLogLog=Hyper-Log-Log 202=two-oh-two "
        "Iceberg=Ice-berg Parquet=Par-kay Kinesis=Kin-ee-sis GCS=G-C-S "
        "keyBy=key-by "
        "V1=version_one",
    md=dict(title="SD-03 · Ad click aggregation: live counts and exact billing — reference design",
            description="Count ad impressions and clicks once: live within 10 seconds for the dashboard, exact, versioned and "
                        "reproducible for the bill. Derived step by step: Kafka partitions and replication, Lambda against Kappa, "
                        "event time and watermarks, Flink streaming and batch, Iceberg snapshots — a Staff-level system design "
                        "answer, driven by interviewer challenges.",
            question_id="SD-03", level="Staff L6/L7",
            tags=["stream-processing", "exactly-once", "event-time", "kafka", "flink", "iceberg", "billing", "c4"],
            lede="Count once, from one log, with one piece of code run twice: fast and provisional for the dashboard, exact and "
                 "pinned for the bill. Never increment a number you can recompute — replace it."))
dsl.props(S1="count-once", S2="right-hour-right-version", S3="reproducible", L1="final-in-48h", L2="fresh-in-10s")
dsl.frs(FR1="Record", FR2="Live", FR3="Bill", FR4="Correct")
dsl.consumers(invoicing="invoicing pulls final hours and adjustments", pacing="budget pacing reads live spend")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-03_Ad_Click_Aggregation_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))   # 0.505 s a word all-in, measured on this video
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
