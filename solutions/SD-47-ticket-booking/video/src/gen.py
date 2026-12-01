"""SD-47 ticket / seat booking under contention — the one source of the video and the written design (issue #5 format).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-47_Ticket_Booking_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-47)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-47 ticket booking: slides", stem="ticket-reference",
    heading="# SD-47 Ticket / seat booking under contention: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S HTTP=H-T-T-P ID=I-D IDs=I-Ds CDN=C-D-N WAF=waff "
        "SQL=S-Q-L JWT=J-W-T TTL=T-T-L FIFO=fifo AIMD=A-I-M-D "
        "NOWAIT=no-wait Lua=loo-ah HMAC=H-mac PSP=P-S-P "
        "KB=kilobytes MB=megabytes "
        "PostgreSQL=Postgres-Q-L Kafka=Kahf-kah Redis=Reddis Ed25519=E-D-two-five-five-one-nine "
        "SLI=S-L-I SLIs=S-L-Is "
        "p99=P-ninety-nine T0=T-zero "
        "201=two-oh-one 202=two-oh-two 304=three-oh-four 409=four-oh-nine",
    md=dict(title="SD-47 · Ticket / seat booking under contention — reference design",
            description="Sell fifty thousand stadium seats to a million fans arriving in the same minute without overselling "
                        "or freezing inventory: a virtual waiting room with an AIMD rate dial, sorted NOWAIT conditional claims "
                        "with lazy and sweeper expiry, fenced payment freezes with UNKNOWN reconciliation, and a 6.25 KB "
                        "versioned seat-map bitmap — a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-47", level="Staff L6/L7",
            tags=["transactions", "contention", "waiting-room", "idempotency", "payments", "c4"],
            lede="This is not a booking system, it is a rejection system: fifty thousand seats cannot be shared with a million "
                 "people, so the design converts a stampede into a stream at the edge, and gives every seat one place where its "
                 "state lives and one atomic way to change it."))
dsl.props(S1="no-double-sale", S2="money-matches-seats", L1="no-seat-in-limbo", L2="honest-fan-view", L3="survive-the-opening")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-47_Ticket_Booking_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
