"""SD-44 payment processing & double-entry ledger — the one source of the video and the written design (derivation-first).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-44_Payments_Ledger_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-44)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-44 payment processing & double-entry ledger: slides",
    stem="payments-ledger-reference",
    spec_version="3.0",
    format="derivation-first",
    heading="# SD-44 Payment processing & double-entry ledger: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S ID=I-D SQL=S-Q-L PostgreSQL=Postgres-Q-L "
        "Kafka=Kahf-kah gRPC=G-R-P-C SFTP=S-F-T-P WAL=W-A-L CDC=C-D-C ACID=acid "
        "PCI=P-C-I HMAC=H-mac SLIs=S-L-Is SLA=S-L-A TTL=T-T-L FX=F-X KYC=K-Y-C "
        "Debezium=Deh-bee-zee-um JSON=jay-son HTTP=H-T-T-P TCP=T-C-P",
    md=dict(
        title="SD-44 · Payment processing & double-entry ledger — reference design",
        description="Design a payment processing system and immutable double-entry ledger at 10,000 payments/s: "
                    "explicit UNKNOWN state and inquiry for processor timeouts, insert-first idempotency keys, "
                    "Debezium WAL transactional outbox, merchant-partitioned PostgreSQL with async balance projection, "
                    "and expectation-based daily settlement reconciliation — derived step by step at the Staff bar.",
        question_id="SD-44",
        level="Staff L6/L7",
        tags=["fintech", "payments", "double-entry-ledger", "idempotency", "outbox", "reconciliation", "c4"],
        lede="Exactly-once does not exist across a network boundary. So the design is at-least-once delivery, "
             "one effect per intent, a state for not knowing yet, and a reconciliation that finds what the rest missed, "
             "on an append-only double-entry journal."))

dsl.props(
    S1="no-double-charge",
    S2="ledger-always-balances",
    S3="no-lost-event",
    L1="answer-within-deadline",
    L2="every-unknown-resolves")
dsl.frs(
    FR1="Pay",
    FR2="Adjust",
    FR3="Notify",
    FR4="Reconcile",
    FR5="Explain")
dsl.consumers(
    ledger="the double-entry ledger",
    webhooks="merchant webhook delivery",
    recon="daily settlement reconciliation",
    audit="7-year audit and finance")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-44_Payments_Ledger_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
