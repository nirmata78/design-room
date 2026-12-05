"""SD-101 universal reporting — the one source of the video and the written design (derivation-first format, issue #18).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-101_Universal_Reporting_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-101)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-101 universal reporting: slides", stem="universal-reporting-reference", format="derivation-first",
    heading="# SD-101 Universal reporting: permission-aware dashboards over a work graph: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I SDK=S-D-K HTTPS=H-T-T-P-S SQL=S-Q-L ID=I-D IDs=I-Ds OLTP=O-L-T-P CDC=C-D-C LLM=L-L-M "
        "JSON=jason WebSocket=Web-Socket VP=V-P VPs=V-Ps PM=P-M "
        "KB=kilobytes "
        "ClickHouse=Click-House Kafka=Kahf-kah Debezium=De-bee-zee-um MySQL=My-S-Q-L Redis=Reddis "
        "OpenSearch=Open-Search ETag=E-tag CDN=C-D-N "
        "200=two-hundred ",
    md=dict(title="SD-101 · Universal reporting: permission-aware dashboards over a work graph — reference design",
            description="Custom charts and dashboards over tasks, custom fields, projects and portfolios for a whole organisation, "
                        "embedded by other product teams and asked for in English: one chart spec compiled by one engine, the "
                        "viewer's scope inside every query and cache key, change capture into a columnar store — a Staff-level "
                        "system design answer, driven by interviewer challenges.",
            question_id="SD-101", level="Staff L6/L7",
            tags=["analytics", "permissions", "multi-tenant", "change-data-capture", "caching", "c4"],
            lede="A chart is a query, not a document. Compile one declarative spec inside the viewer's permissions, against a copy "
                 "of the work graph built for scanning, and cache the answer per visibility, never per chart."))
dsl.props(S1="no-hidden-counts", S2="chart-equals-list", L1="fresh-in-seconds", L2="fast-first-paint")
dsl.frs(FR1="Build", FR2="View", FR3="Drill down", FR4="History", FR5="Embed")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-101_Universal_Reporting_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
