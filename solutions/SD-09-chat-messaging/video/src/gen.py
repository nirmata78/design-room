"""SD-09 chat / messaging (1:1 and groups) — the one source of the video and the written design (spec 3.0 derivation-first).
    python3 gen.py      -> ../video-slides.html + ../<stem>.script.md (build intermediates) and
                           ../../SD-09_Chat_Messaging_Reference_Design.md (tracked, GitHub Pages ready)
Run through ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-09)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-09 chat & messaging: slides",
    stem="chat-messaging-reference",
    spec_version="3.0",
    format="derivation-first",
    heading="# SD-09 Chat / messaging (1:1 and groups): reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S HTTP=H-T-T-P ID=I-D IDs=I-Ds "
        "ACK=ack ACKs=acks SYNC=sync "
        "ScyllaDB=Silla-D-B PostgreSQL=Postgres-Q-L SQL=S-Q-L "
        "gRPC=G-R-P-C TLS=T-L-S RAM=ram CPU=C-P-U NVMe=N-V-M-e "
        "TTL=T-T-L LSM=L-S-M LWT=L-W-T SLO=S-L-O "
        "200=two-hundred 5xx=five-X-X "
        "INCR=increment HGETALL=H-get-all ECONNREFUSED=connection_refused "
        "PB=petabytes TB=terabytes GB=gigabytes",
    md=dict(
        title="SD-09 · Chat / messaging (1:1 and groups) — reference design",
        description="Design a 1:1 and group messaging system for a billion users and 100 million concurrent WebSockets: "
                    "a durable sequenced conversation log with multi-Raft per-conversation ordering and dedup-before-numbering, "
                    "per-device cursors unifying online push and offline sync, Kafka fan-out, aggregated group receipts, "
                    "jittered reconnects, and synthetic end-to-end probes — a Staff-level system design answer, driven by challenges.",
        question_id="SD-09",
        level="Staff L6/L7",
        tags=["messaging", "chat", "websockets", "raft", "scylladb", "kafka", "c4"],
        lede="Start from the mailbox, not the socket: append every message durably to its conversation log with a "
             "server-assigned sequence number before acknowledging the sender, and let every device catch up by cursor — "
             "the WebSocket push only delivers early.",
    ),
)

dsl.props(
    S1="no-loss-after-ack",
    S2="no-duplicate-send",
    S3="per-conv-total-order",
    L1="online-under-500ms",
    L2="offline-device-converges",
)

dsl.frs(FR1="Send", FR2="Deliver", FR3="Sync", FR4="Receipts", FR5="History")
dsl.consumers(
    push="Push notification platform (SD-12)",
    search="Async search indexer",
    inbox="Inbox change index",
)

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-09_Chat_Messaging_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
by = {}
for x in dsl.SL[1:]:
    c = str(x["chapter"][0]).split(".")[0] if x["chapter"] else "-"
    by[c] = by.get(c, 0) + 1
print("slides by chapter", by)
print("markdown", md.name)
