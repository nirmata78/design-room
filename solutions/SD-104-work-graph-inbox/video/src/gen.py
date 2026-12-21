"""SD-104 work-graph inbox and activity notifications — the one source of the video and the written design (derivation-first).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-104_Work_Graph_Inbox_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-104).
A deliberately short cut (40-50 min): what was left out, and how to add it back, is ../../CUTS.md."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-104 work-graph inbox: slides", stem="work-graph-inbox-reference", format="derivation-first",
    spec_version="3.0",
    heading="# SD-104 Work-graph inbox and activity notifications: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S SQL=S-Q-L ID=I-D "
        "APNs=A-P-N-s FCM=F-C-M Kafka=Kahf-kah Redis=Red-iss Cassandra=Cassandra MySQL=My-S-Q-L "
        "binlog=bin-log WebSocket=Web-Socket TTL=T-T-L",
    md=dict(title="SD-104 · Work-graph inbox & activity notifications — reference design",
            description="People assign, comment, mention and edit tasks all day; the inbox tells each person what matters, on "
                        "web, desktop and phone. Recipients from the work graph, one story per person and task folded in a short "
                        "window by one writer per user, urgency and presence-aware push, read state synced on every device, and "
                        "retraction when access is lost: a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-104", level="Staff L6/L7",
            tags=["notifications", "inbox", "fan-out", "kafka", "presence", "multi-device-sync", "c4"],
            lede="The inbox is the record, written by one writer per user; push is a hint it can take back."))
dsl.props(S1="never-twice", S2="no-access-no-notice", L1="mention-in-3s", L2="read-everywhere")
dsl.frs(FR1="Notify", FR2="Inbox", FR3="Push", FR4="Settings")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-104_Work_Graph_Inbox_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
