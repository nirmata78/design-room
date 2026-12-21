"""SD-77 card authorisation & issuer processing — the one source of the video and the written design (derivation-first).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-77_Card_Authorisation_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-77)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-77 card authorisation: slides", stem="card-authorisation-reference", spec_version="3.0",
    format="derivation-first",
    heading="# SD-77 Card authorisation & issuer processing: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S ID=I-D IDs=I-Ds GB=gigabytes "
        "SQL=S-Q-L PostgreSQL=Postgres-Q-L Kafka=Kahf-kah gRPC=G-R-P-C SFTP=S-F-T-P "
        "SLIs=S-L-Is 8583=eighty-five_eighty-three",
    md=dict(title="SD-77 · Card authorisation & issuer processing — reference design",
            description="Approve or decline card purchases inside the card network's deadline, place holds instead of debits, "
                        "make every network message take effect once in any order, keep fraud scoring inside a budget with an "
                        "owned fail policy, absorb stand-in decisions, and settle the real amount from the clearing file — a "
                        "Staff-level system design answer, derived step by step.",
            question_id="SD-77", level="Staff L6/L7",
            tags=["fintech", "card-issuing", "authorisation", "idempotency", "fraud", "c4"],
            lede="Card authorisation is a promise made inside someone else's deadline: answer in milliseconds with a hold, "
                 "not a debit; make every network message take effect once, in any order; spend the deadline on the signals "
                 "that matter, with a written answer for when one is late; and let the ledger absorb the decisions we did not "
                 "make."))
dsl.props(S1="our-approvals-stay-funded", S2="one-effect-per-message", S3="every-decision-replayable",
          L1="answer-inside-deadline", L2="every-hold-ends")
dsl.frs(FR1="Authorise", FR2="Reverse and advise", FR3="Clear", FR4="Change rules")
dsl.consumers(matcher="clearing and posting", ledger="the core ledger", audit="disputes and audit")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-77_Card_Authorisation_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
