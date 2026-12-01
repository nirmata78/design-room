"""SD-12 notification & push platform — the one source of the video and the written design (issue #5 format).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-12_Notification_Platform_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-12)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-12 notification platform: slides", stem="notification-platform-reference",
    heading="# SD-12 Notification & push platform: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S ID=I-D IDs=I-Ds "
        "TB=terabytes "
        "SMS=S-M-S APNs=A-P-N-s FCM=F-C-M SES=S-E-S "
        "CAS=C-A-S Lua=Loo-ah "
        "PostgreSQL=Postgres-Q-L Kafka=Kahf-kah "
        "2FA=two-F-A "
        "SLI=S-L-I",
    md=dict(title="SD-12 · Notification & push platform — reference design",
            description="Govern, prioritize and deliver notifications across mobile push, email, SMS and an in-app inbox for "
                        "twenty product teams at a billion messages a day: central deduplication, consent and quiet hours, "
                        "isolated priority lanes, an in-flight campaign kill switch, receipt-gated channel fallback, and "
                        "carrier-level observability — a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-12", level="Staff L6/L7", tags=["notifications", "push", "rate-limiting", "priority-queues", "idempotency", "c4"],
            lede="Governance is the product, not the HTTP call to the provider. Accepting an intent and delivering a message "
                 "are two different jobs: a central policy gate enforces deduplication, consent, quiet hours and per-user "
                 "frequency caps once for twenty product teams, while priority lanes and provider adapters keep password "
                 "resets fast during a marketing blast, price SMS as the dominant bill, and halt a bad campaign in flight."))
dsl.props(S1="no-duplicate-send", S2="respect-consent-and-caps", S3="halted-campaign-stops",
          L1="critical-in-3s", L2="every-intent-resolves")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-12_Notification_Platform_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
