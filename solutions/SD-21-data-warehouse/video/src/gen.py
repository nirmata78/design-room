"""SD-21 data warehouse / batch analytics platform — the one source of the video and the written design (derivation-first).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-21_Data_Warehouse_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-21)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-21 data warehouse: slides", stem="data-warehouse-reference", format="derivation-first",
    heading="# SD-21 Data warehouse / batch analytics platform: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I JDBC=J-D-B-C CDC=C-D-C ETL=E-T-L SQL=S-Q-L "
        "PB=petabytes TB=terabytes GB=gigabytes MB=megabytes MB/s=megabytes_a_second GB/s=gigabytes_a_second "
        "dbt=D-B-T DAG=dag Trino=Treeno Iceberg=Iceberg "
        "lsn=L-S-N SLA=S-L-A p90=P-ninety "
        "ML=M-L BI=B-I CFO=C-F-O APAC=A-pack EU=E-U "
        "Parquet=Parkay ClickHouse=Click-House Debezium=Dee-bee-zee-um",
    md=dict(title="SD-21 · Data warehouse / batch analytics platform — reference design",
            description="A lakehouse for 100 sources and 50 TB a day: change data capture into immutable raw Parquet, "
                        "every table a reproducible per-day function of its inputs in a data-aware DAG, publication only "
                        "as an atomic, audited Iceberg snapshot (write-audit-publish), first-class backfills, a scan guard "
                        "and per-team cost attribution, and SLA paging from source watermarks — a Staff-level system "
                        "design answer, driven by interviewer challenges.",
            question_id="SD-21", level="Staff L6/L7",
            tags=["data-warehouse", "lakehouse", "iceberg", "write-audit-publish", "batch", "airflow", "trino", "c4"],
            lede="Land everything once, immutable; build every table as a reproducible function of the layer below; "
                 "and publish only as an atomic, audited snapshot, because a wrong number on time is worse than a "
                 "right number late."))
dsl.props(
    S1="no-partial-reads",
    S2="no-unaudited-publish",
    S3="raw-is-immutable",
    L1="tier1-by-8am",
    L2="late-is-announced",
)

dsl.frs(FR1="Land", FR2="Build", FR3="Publish", FR4="Query")
dsl.consumers(bi="BI dashboards")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-21_Data_Warehouse_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
