"""SD-102 reactive object sync engine — the one source of the video and the written design (derivation-first format, issue #18).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-102_Object_Sync_Engine_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-102)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-102 object sync engine: slides", stem="object-sync-engine-reference", format="derivation-first", spec_version="3.1",
    heading="# SD-102 Reactive multi-platform object sync engine: local-first state sync: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I SDK=S-D-K HTTPS=H-T-T-P-S SQL=S-Q-L ID=I-D IDs=I-Ds "
        "WebSocket=Web-Socket WebSockets=Web-Sockets gRPC=G-R-P-C ULID=you-lid "
        "IndexedDB=Indexed-D-B SQLite=S-Q-Lite "
        "PostgreSQL=Post-gres-Q-L Kafka=Kahf-kah Redis=Reddis AsyncAPI=Async-A-P-I OpenAPI=Open-A-P-I Debezium=Deh-bee-zee-um "
        "",
    md=dict(title="SD-102 · Reactive multi-platform object sync engine — reference design",
            description="Syncing a work graph of workspaces, projects, tasks and memberships to local stores on web, mobile and "
                        "desktop: query-shaped replicas, optimistic edits rebased on the server's order, one change feed per "
                        "workspace, revocation as eviction, and deploys without reconnect storms — a Staff-level system design "
                        "answer, driven by interviewer challenges.",
            question_id="SD-102", level="Staff L6/L7",
            tags=["local-first", "sync", "offline", "websocket", "change-data-capture", "permissions", "c4"],
            lede="Sync rows, not screens. Every client holds a permission-filtered, query-shaped replica; the server owns the "
                 "order, the client owns the latency, and losing access is a write that must reach the device."))
dsl.props(S1="revoked-means-gone", S2="no-lost-edit", L1="live-in-500ms", L2="instant-local")
dsl.frs(FR1="Read locally", FR2="Edit", FR3="Live updates", FR4="Offline", FR5="Search")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-102_Object_Sync_Engine_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
