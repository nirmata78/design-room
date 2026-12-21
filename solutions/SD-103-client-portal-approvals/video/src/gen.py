"""SD-103 client portal with deliverable approvals — the one source of the video and the written design (derivation-first).
    python3 gen.py      → ../video-slides.html + ../<stem>.script.md (build intermediates) and
                          ../../SD-103_Client_Portal_Approvals_Reference_Design.md (tracked, GitHub Pages ready)
Run through the kit's ref_solution.py (deck / markdown stages); diagrams first (ref_solution.py diagrams SD-103)."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                            # the solution folder
sys.path.insert(0, str(ROOT.parents[1] / ".claude/skills/reference-solution/kit"))
sys.path.insert(0, str(HERE))
import dsl  # noqa: E402

dsl.META.update(
    title="SD-103 client portal and approvals: slides", stem="client-portal-approvals-reference", format="derivation-first",
    heading="# SD-103 External client portal with deliverable approvals: reference solution (Staff L6/L7)",
    svg=str(ROOT / "video" / "svg"),
    say="API=A-P-I HTTPS=H-T-T-P-S SQL=S-Q-L ID=I-D IDs=I-Ds JSON=Jason SSO=S-S-O OIDC=O-I-D-C "
        "WebSockets=Web-Sockets MySQL=My-S-Q-L Kafka=Kahf-kah "
        "ClamAV=Clam-A-V CDN=C-D-N OWASP=Oh-wasp "
        "eIDAS=e-I-das binlog=bin-log PDF=P-D-F",
    md=dict(title="SD-103 · External client portal with deliverable approvals — reference design",
            description="An agency shares part of its work with clients through a portal: live progress, comments, files and "
                        "formal approvals, without ever exposing internal work. A deny-by-default projection at one choke point, "
                        "approvals as version-bound receipts, revocation by epoch, pre-signed files and a project-then-hash live "
                        "feed: a Staff-level system design answer, driven by interviewer challenges.",
            question_id="SD-103", level="Staff L6/L7",
            tags=["authorization", "multi-tenant", "approvals", "audit", "websocket", "presigned-urls", "c4"],
            lede="The client sees a projection, never a copy; an approval is a receipt for one exact version, never a flag "
                 "on a task."))
dsl.props(S1="no-internal-leak", S2="approval-binds-version", S3="revoked-means-gone", L1="client-sees-in-5s")
dsl.frs(FR1="Share", FR2="Follow live", FR3="Comment", FR4="Approve", FR5="Files")

import ch1, ch2, ch3, ch4, ch5_6  # noqa: E401,E402,F401

n, pages = dsl.write(ROOT / "video")
md = dsl.write_reference_markdown(ROOT / "SD-103_Client_Portal_Approvals_Reference_Design.md")
tot = sum(dsl.words(p) for p in "CIVN")
print("slides", n, "frames", pages, "words", {p: dsl.words(p) for p in "CIVN"}, "total", tot, "≈ min", round(tot * 0.505 / 60, 1))
print("by chapter", dsl.words_by_chapter())
print("markdown", md.name)
