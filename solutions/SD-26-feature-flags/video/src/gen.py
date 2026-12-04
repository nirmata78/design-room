"""SD-26 feature flags & config delivery — the one source of the video and the written design (derivation-first format, issue #18).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-26_Feature_Flags_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-26)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    format="derivation-first",
    title="SD-26 feature flags: slides", stem="feature-flags-reference",
    heading="# SD-26 Feature flags & config delivery: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="SLO=S-L-O SLOs=S-L-Os SLI=S-L-I API=A-P-I HTTPS=H-T-T-P-S HTTP=H-T-T-P SQL=S-Q-L ID=I-D "
        "SDK=S-D-K SDKs=S-D-Ks SSE=S-S-E CDN=C-D-N PM=P-M PMs=P-Ms ETag=E-tag YAML=yamel PR=P-R "
        "PostgreSQL=Postgres-Q-L etcd=et-see-dee iOS=eye-O-S "
        "p99=P-ninety-nine 304s=three-oh-fours "
        "V1=version_one "
        "NATs=nats NOTIFY=notify modulo=mod-you-low uncachable=un-cashable curveball=curve_ball resync=re_sync",
    md=dict(title="SD-26 · Feature flags & config delivery — reference design",
            description="Flags and configuration for 10,000 service instances and 100 million phones: evaluated in process, "
                        "delivered as versioned deltas that can never stop a service from starting, a kill switch in seconds, "
                        "and every change rolled out like a deploy — a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-26", level="Staff L6/L7", tags=["feature-flags", "config-delivery", "static-stability", "kill-switch", "c4"],
            lede="A flag system is a production-change system whose failure mode is a company-wide outage. Evaluate locally, "
                 "deliver on a path that cannot break the caller, and treat every change like a deploy, with a kill switch faster than all of it."))
dsl.props(S1="evaluate-locally", S2="always-starts", S3="sticky-variants", L1="kill-in-5s", L2="converge-in-10s")
dsl.frs(FR1="Evaluate", FR2="Deliver", FR3="Change", FR4="Audit and explain")
dsl.consumers(sdk="the SDKs", relay="the relays", mobile="the mobile apps", guard="the rollout guard")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-26_Feature_Flags_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
