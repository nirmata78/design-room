"""SD-39 nearby / ride matching (geo) — the one source of the video and the written design (issue #5 format).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-39_Ride_Matching_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-39)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-39 ride matching: slides", stem="ride-matching-reference", format="derivation-first",
    heading="# SD-39 Nearby / ride matching (geo): reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S HTTP=H-T-T-P ID=I-D "
        "MB/s=megabytes_a_second GB=gigabytes MB=megabytes "
        "ETA=E-T-A ETAs=E-T-As H3=H-three PostGIS=Post-G-I-S PostgreSQL=Postgres-Q-L SQL=S-Q-L "
        "etcd=et-see-dee gRPC=G-R-P-C "
        "202=two-oh-two 200=two-hundred "
        "SLIs=S-L-Is UPDATE=update CAS=cass SETNX=set-N-X",
    md=dict(title="SD-39 · Nearby / ride matching (geo) — reference design",
            description="Match riders to nearby moving drivers in seconds: 1.25 million location writes a second in an "
                        "in-memory H3 cell index sharded by city, and 2,100 ride matches a second as fenced conditional "
                        "claims in regional PostgreSQL under a single city matcher with 2-second min-cost batching and "
                        "heartbeat leases — a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-39", level="Staff L6/L7",
            tags=["geospatial", "h3", "ride-matching", "fencing-tokens", "bipartite-matching", "c4"],
            lede="Keep where drivers are as fast, overwrite-only, lossy memory, and keep who gets which driver as one "
                 "exact, fenced conditional write, owned by one matcher per city."))
dsl.props(
    S1="one-trip-per-driver",
    S2="one-trip-per-accept",
    L1="offer-within-5s",
    L2="ghost-drivers-released",
    L3="fresh-positions-only",
)

dsl.frs(FR1="Report", FR2="Match", FR3="Accept", FR4="Track")
dsl.consumers(lifecycle="trip lifecycle and analytics")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-39_Ride_Matching_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
