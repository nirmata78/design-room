"""SD-103: the pictures that are not C4 views -> ./svg/ (journeys, cases and mechanisms as sequences, the conceptual and the
staged physical data model, the deliverable version's lifecycle, the hook figure and the budget bar). Every C4 view comes from
../workspace.dsl + ../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                         # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"


def seq(name, parts, steps, size=23, row=54, width=1600):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


A = dict(kind="async")
HL = dict(hl=True)
AG = ("ag", "Agency member", "person")
GU = ("gu", "Client guest", "person")
PA = ("pa", "Portal API", "container")
WA = ("wa", "Work graph API", "container")
PJ = ("pj", "Projector", "container")
DB = ("db", "Work graph DB", "db")

# ═════════ chapter 1 · the primer: a projection and a receipt ═════════
seq("primer-projection",
    [("db", "Canonical task t-41", "db"), ("pj", "Allow-list (portal p-acme)", "component"), ("gu", "What the client sees", "person")],
    [("n", "db", "db", "t-41: title, status, due, 15 custom fields, 40 comments", "blue"),
     ("m", "db", "pj", "the whole row, inside our service"),
     ("n", "pj", "pj", "keep: title, status, due, 2 shared fields", "green"),
     ("n", "pj", "pj", "keep: comments marked client-visible (12 of 40)", "green"),
     ("n", "pj", "pj", "drop: 13 fields, 28 internal comments, other clients", "red"),
     ("r", "pj", "gu", "a projected task: one object, two views", HL)])

seq("primer-receipt",
    [("gu", "Client (Ana)", "person"), ("pa", "Portal API", "container"), ("lg", "Decision ledger", "db")],
    [("n", "gu", "gu", "looking at logo v2, sha256 9f3c…", "blue"),
     ("m", "gu", "pa", "approve v2 (9f3c…)"),
     ("m", "pa", "lg", "append: v2 · 9f3c… · Ana · approved · 10:14"),
     ("n", "lg", "lg", "never updated; v3 later gets its own rows", "green"),
     ("r", "lg", "gu", "receipt: what, which bytes, who, when", HL)])

# ═════════ chapter 3.1 · one journey per functional requirement ═════════
seq("j-share",
    [AG, WA, DB],
    [("n", "ag", "ag", "known: project 'Acme rebrand', client Acme, what to show", "blue"),
     ("m", "ag", "wa", "share 'Acme rebrand' to portal p-acme"),
     ("n", "wa", "wa", "known here: the agency, the project's fields", "blue"),
     ("m", "wa", "db", "one policy row: project, tasks, field allow-list"),
     ("r", "db", "wa", "saved; nothing is copied", HL),
     ("r", "wa", "ag", "preview: 'what Acme will see'")])

seq("j-follow",
    [GU, PA, DB],
    [("n", "gu", "gu", "known: a guest session for portal p-acme", "blue"),
     ("m", "gu", "pa", "GET tasks of p-acme"),
     ("n", "pa", "pa", "known here: which portals this guest belongs to", "blue"),
     ("m", "pa", "db", "shared tasks of p-acme"),
     ("r", "db", "pa", "60 tasks, as stored"),
     ("r", "pa", "gu", "title, status, due, shared fields", HL),
     ("n", "gu", "gu", "every 5 s: ask again (V1)", "amber")])

seq("j-comment",
    [AG, WA, DB, GU],
    [("m", "ag", "wa", "comment on t-41: 'client is slow to pay'"),
     ("n", "wa", "wa", "visibility not chosen: internal, by default", "blue"),
     ("m", "wa", "db", "comment c-7, visibility internal"),
     ("m", "gu", "wa", "comment on t-41: 'colour looks off'"),
     ("n", "wa", "wa", "a guest's comment is always client-visible", "blue"),
     ("m", "wa", "db", "comment c-8, visibility client", HL)])

seq("j-approve",
    [GU, PA, DB],
    [("n", "gu", "gu", "known: deliverable d-9, version v2, sha256 9f3c…", "blue"),
     ("m", "gu", "pa", "approve d-9 at 9f3c…, key k-51"),
     ("n", "pa", "pa", "known here: the current version of d-9", "blue"),
     ("m", "pa", "db", "insert decision: v2, Ana, approved, 10:14"),
     ("r", "db", "pa", "decision #3,120"),
     ("r", "pa", "gu", "receipt #3,120", HL)])

seq("j-file",
    [GU, PA, ("fs", "File store", "db")],
    [("n", "gu", "gu", "known: brief.pdf, 8 MB, its sha256", "blue"),
     ("m", "gu", "pa", "upload brief.pdf to t-41 (V1: the bytes in the body)"),
     ("m", "pa", "fs", "put 8 MB"),
     ("r", "fs", "pa", "stored"),
     ("r", "pa", "gu", "file f-77 on t-41", HL)])

# ═════════ chapter 3.2 · the conceptual model (Chen): identity only ═════════
c = er.Chen(1600, 640, size=24)
c.entity("g", 200, 170, "GUEST")
c.entity("p", 800, 170, "PORTAL")
c.entity("t", 1400, 170, "TASK")
c.entity("v", 800, 480, "VERSION")
c.rel("mo", 500, 170, "MEMBER OF")
c.rel("sh", 1100, 170, "SHOWS")
c.rel("de", 500, 480, "DECIDES ON")
c.rel("hv", 1100, 480, "HAS VERSIONS")
c.attr("gid", 200, 60, "user_id", of="g", key=True)
c.attr("pid", 800, 60, "portal_id", of="p", key=True)
c.attr("tid", 1400, 60, "task_id", of="t", key=True)
c.attr("vid", 800, 590, "sha256", of="v", key=True)
c.link("g", "mo", "N"); c.link("mo", "p", "M")
c.link("p", "sh", "N"); c.link("sh", "t", "M")
c.link("t", "hv", "1"); c.link("hv", "v", "N", total=True)
c.link("g", "de", "N"); c.link("de", "v", "1")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["g", "p", "mo", "t", "sh", "v", "hv", "de"])

# ═════════ chapter 3.3 and the challenges: ONE physical model, built column group by column group ═════════
STAGES = ("3a", "3b", "3c", "C1", "C2", "C3", "C4")
e = er.ERD(1700, 700, size=22, stages=STAGES)
e.entity("ps", 10, 24, 390, "portal_share", [("portal_id", "uuid", "PK"), ("project_id", "uuid", "PK"),
         ("fields", "json", ""), ("proj_v", "int", "", "C1")], caption="what a portal may see")
e.entity("po", 440, 24, 380, "portal", [("portal_id", "uuid", "PK"), ("agency_id", "uuid", ""), ("client_id", "uuid", "")],
         caption="sharded by agency")
e.entity("gm", 860, 24, 400, "guest_member", [("portal_id", "uuid", "PK"), ("user_id", "uuid", "PK"),
         ("epoch", "int64", "", "C3"), ("revoked_at", "time", "", "C3")], caption="who is in a portal")
e.entity("cm", 1300, 24, 390, "comment", [("comment_id", "uuid", "PK"), ("task_id", "uuid", ""), ("body", "text", ""),
         ("visibility", "enum", "")], since="3b", caption="internal by default")
y2 = e.below("ps", "po", "gm", "cm", gap=48)
e.entity("dc", 10, y2, 370, "decision", [("decision_id", "int64", "PK"), ("version_id", "uuid", ""), ("actor_id", "uuid", ""),
         ("decision", "enum", ""), ("at", "time", ""), ("idem_key", "uuid", "", "C2")], kind="focus", since="3c",
         caption="insert-only")
e.entity("dv", 440, y2, 350, "deliverable_version", [("version_id", "uuid", "PK"), ("deliverable_id", "uuid", ""),
         ("sha256", "bytes", "")], since="3c", caption="immutable")
e.entity("fl", 880, y2, 380, "file", [("file_id", "uuid", "PK"), ("version_id", "uuid", ""), ("state", "enum", ""),
         ("region", "text", "")], since="C4", caption="quarantined until clean")
e.entity("dl", 1300, y2, 390, "deliverable", [("deliverable_id", "uuid", "PK"), ("task_id", "uuid", ""),
         ("current_version_id", "uuid", "", "C2")], since="3c")
e.rel("ps", "po", "N", "1", src="r:@portal_id", dst="l:@portal_id", via="elbow")
e.rel("gm", "po", "N", "1", src="l:@portal_id", dst="r:@portal_id", via="elbow")
e.rel("dc", "dv", "N", "1", src="r:@version_id", dst="l:@version_id", via="elbow", since="3c")
e.rel("fl", "dv", "N", "1", src="l:@version_id", dst="r:@version_id", via="elbow", since="C4")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=[("po", "po.portal_id"), ("po.agency_id", "po.client_id"), "ps", "gm"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=[("cm", "cm.comment_id", "cm.task_id", "cm.body"), "cm.visibility"])
e.save(OUT / "erd-3c.svg", upto="3c", reveal="new", order=["dl", "dv", "dc"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["ps.proj_v"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["dl.current_version_id", "dc.idem_key"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["gm.epoch", "gm.revoked_at"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["fl"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once

# ═════════ lifecycles: chapter 3 has the version's, from the FRs; challenge 2 adds Superseded ═════════
m = States(1640, 480, box=(330, 150), size=30)
m.state("dr", 40, 60, "Draft", "agency only")
m.start("dr")
m.state("rv", 650, 60, "In review", "the client sees it")
m.go("dr", "rv", "request approval")
m.state("ap", 1260, 60, "Approved", "a decision row", kind="final")
m.go("rv", "ap", "approve")
m.state("ch", 650, 300, "Changes requested", "a decision row", kind="warn")
m.go("rv", "ch", "request changes")
m.save(OUT / "state-version-v1.svg")

m = States(1640, 560, box=(330, 150), size=30)
m.state("dr", 40, 60, "Draft", "agency only")
m.start("dr")
m.state("rv", 650, 60, "In review", "the client sees it")
m.go("dr", "rv", "request approval")
m.state("ap", 1260, 60, "Approved", "a decision row", kind="final")
m.go("rv", "ap", "approve, hash = current")
m.state("su", 650, 360, "Superseded", "a newer version exists", kind="warn")
m.go("rv", "su", "new version uploaded")
m.go("ap", "su", "new version uploaded", bend=120)
m.save(OUT / "state-version.svg")

# ═════════ chapter 4 · the challenge cases, as sequences (GUIDELINES §7.2) ═════════
seq("seq-c1-leak",
    [AG, WA, GU, PA],
    [("m", "ag", "wa", "10:02  comment on t-41: 'client is slow to pay, push the date'"),
     ("n", "wa", "wa", "stored as an internal comment", "blue"),
     ("m", "gu", "pa", "10:03  GET /portal/tasks/t-41"),
     ("m", "pa", "wa", "GET /tasks/t-41 with the guest check"),
     ("r", "wa", "pa", "the task, its custom fields, all 40 comments"),
     ("n", "pa", "pa", "the page shows 12 client comments", "amber"),
     ("r", "pa", "gu", "the JSON carries all 40", HL),
     ("n", "gu", "gu", "browser dev tools: the internal comment is there", "red")])

seq("seq-ru1-how",
    [AG, WA, ("cp", "Portal copy tables", "db"), GU],
    [("m", "ag", "wa", "edit t-41's status and an internal field"),
     ("m", "wa", "cp", "copy the allowed fields of t-41", A),
     ("n", "cp", "cp", "title, status, due, 2 shared fields, client comments", "blue"),
     ("m", "gu", "cp", "the portal reads only the copy"),
     ("n", "gu", "gu", "internal data is not even there to leak", "green")])

seq("seq-ru1-breaks",
    [AG, WA, ("cp", "Portal copy tables", "db"), GU],
    [("m", "ag", "wa", "09:00  edits on shared tasks: 350 a second"),
     ("m", "wa", "cp", "350 copies a second; 0.01% fail ≈ 18 k drifted a month", A),
     ("n", "gu", "gu", "a stale status: the client chases a done task", "amber"),
     ("m", "ag", "wa", "unshare 'budget' on 60 k tasks"),
     ("n", "cp", "cp", "60 k rewrites; the half not yet done still shows budget", "red")])

seq("seq-ru2-how",
    [GU, PA, WA],
    [("n", "gu", "gu", "a guest role on project 'Acme rebrand'", "blue"),
     ("m", "gu", "pa", "GET task t-41"),
     ("m", "pa", "wa", "the same API the agency uses, as a guest"),
     ("n", "wa", "wa", "each endpoint: if guest, strip comments and fields", "blue"),
     ("r", "wa", "gu", "a filtered task", HL)])

seq("seq-ru2-breaks",
    [("dv", "Another team", "ext"), WA, GU],
    [("m", "dv", "wa", "ships GET /tasks/{id}/activity"),
     ("n", "wa", "wa", "no guest check: nobody knew guests could call it", "amber"),
     ("m", "gu", "wa", "GET /tasks/t-41/activity"),
     ("r", "wa", "gu", "every internal comment and field change", HL),
     ("n", "gu", "gu", "1.7 M comments behind the first forgotten check", "red")])

seq("seq-project",
    [GU, PA, PJ, DB],
    [("m", "gu", "pa", "GET tasks of p-acme (guest token)"),
     ("n", "pa", "pa", "guest principal: only portal routes exist here", "blue"),
     ("m", "pa", "pj", "project t-41 for portal p-acme"),
     ("m", "pj", "db", "canonical t-41 and p-acme's share policy"),
     ("n", "pj", "pj", "allow-list: 3 fields + 2 shared; client comments only", "green"),
     ("n", "pj", "pj", "people outside p-acme: 'Agency team'", "green"),
     ("r", "pj", "pa", "projected t-41, policy v7"),
     ("r", "pa", "gu", "nothing internal is in the bytes", HL)])

seq("seq-notify",
    [AG, ("nt", "Notifier", "container"), PJ, ("em", "Ana's inbox", "person")],
    [("m", "ag", "nt", "10:02  internal comment on t-41 → notify followers", A),
     ("n", "nt", "nt", "V2: renders the comment text for every follower", "red"),
     ("n", "nt", "nt", "fix: render per recipient, through the projector", "blue"),
     ("m", "nt", "pj", "what may Ana (guest, p-acme) see of this event?"),
     ("r", "pj", "nt", "nothing: the comment is internal", HL),
     ("n", "em", "em", "no email; a client comment would arrive projected", "green")])

seq("seq-c2-race",
    [AG, ("fs", "Deliverable d-9", "db"), GU, PA],
    [("n", "gu", "gu", "10:10  Ana opens logo v2 to review", "blue"),
     ("m", "ag", "fs", "10:12  upload v3: new colours"),
     ("m", "gu", "pa", "10:14  'approve' (V1: approve d-9)"),
     ("m", "pa", "fs", "set approved = true on d-9"),
     ("n", "fs", "fs", "d-9 is now v3: v3 'approved' by Ana", "red"),
     ("n", "gu", "gu", "Ana never saw v3", "red")])

seq("seq-ru3-how",
    [AG, ("ap", "Approval handler", "component"), GU],
    [("m", "ag", "ap", "request approval of v2"),
     ("n", "ap", "ap", "lock d-9: no new versions until a decision", "blue"),
     ("m", "gu", "ap", "approve"),
     ("n", "ap", "ap", "v2 approved; unlock", "green")])

seq("seq-ru3-breaks",
    [AG, ("ap", "Approval handler", "component"), GU],
    [("m", "ag", "ap", "Mon: request approval of v2"),
     ("n", "gu", "gu", "Ana is away until Thursday", "amber"),
     ("m", "ag", "ap", "Tue: the designer fixes a typo: upload v3"),
     ("r", "ap", "ag", "423 locked until the client decides", HL),
     ("n", "ag", "ag", "≈ 5,000 a day become blocked work", "red")])

seq("seq-cas",
    [GU, PA, DB],
    [("n", "gu", "gu", "screen shows v2, sha256 9f3c…", "blue"),
     ("m", "gu", "pa", "approve d-9 at 9f3c…, key k-51"),
     ("m", "pa", "db", "tx: current_version(d-9) = 9f3c… ?"),
     ("r", "db", "pa", "no: current is v3 (a71e…)"),
     ("r", "pa", "gu", "409 superseded, current a71e…", HL),
     ("n", "gu", "gu", "'a newer version arrived': shows v3", "green"),
     ("m", "gu", "pa", "approve d-9 at a71e…, key k-52"),
     ("m", "pa", "db", "tx: still a71e → insert decision"),
     ("r", "pa", "gu", "receipt #3,121 for v3", HL)])

seq("seq-c3-revoke",
    [("ad", "Agency admin", "person"), DB, GU, PA],
    [("n", "gu", "gu", "Fri 17:00  Tom leaves Acme; his laptop stays logged in", "blue"),
     ("m", "ad", "db", "Mon 09:00  remove Tom from p-acme"),
     ("m", "gu", "pa", "Mon 09:00:05  GET tasks (token valid until 09:40)"),
     ("n", "pa", "pa", "V1: a valid token is enough", "amber"),
     ("r", "pa", "gu", "the portal, as before", HL),
     ("n", "gu", "gu", "≈ 30 min on average; 2,000 removals a day", "red")])

seq("seq-epoch",
    [("ad", "Agency admin", "person"), DB, PA, GU],
    [("m", "ad", "db", "09:00:00  remove Tom: guest_member.epoch 4 → 5, revoked"),
     ("m", "db", "pa", "epoch change, on the priority lane", A),
     ("n", "pa", "pa", "session guard: Tom's sessions at epoch 4", "blue"),
     ("m", "gu", "pa", "09:00:02  GET tasks (session epoch 4)"),
     ("r", "pa", "gu", "401 revoked; session deleted", HL),
     ("n", "gu", "gu", "the open page clears itself", "green")])

seq("seq-link",
    [GU, ("fw", "Forwarded to a colleague", "person"), PA],
    [("n", "gu", "gu", "Ana's sign-in link, valid 15 min", "blue"),
     ("m", "fw", "pa", "opens Ana's link from her forwarded email"),
     ("n", "pa", "pa", "single use; bound to ana@acme; new device", "blue"),
     ("r", "pa", "fw", "send a code to ana@acme first", HL),
     ("n", "pa", "pa", "approvals: step-up, a fresh code", "green")])

seq("seq-c4-files",
    [GU, PA, ("fs", "File store", "db")],
    [("n", "pa", "pa", "Monday 09:00: 310 MB/s of uploads in the body", "amber"),
     ("m", "gu", "pa", "PUT 200 MB video"),
     ("m", "pa", "fs", "stream 200 MB"),
     ("n", "pa", "pa", "≈ 10 nodes doing nothing but copying bytes", "red"),
     ("r", "pa", "gu", "a 504 after 60 s; page loads queue behind it", HL),
     ("n", "fs", "fs", "and it is offered for download unscanned", "red")])

seq("seq-presign",
    [GU, PA, ("fs", "File store (EU)", "db"), ("sc", "File scanner", "container")],
    [("m", "gu", "pa", "POST /files: brief.pdf, 8 MB, sha256"),
     ("n", "pa", "pa", "member? epoch? then sign one PUT, 5 min", "blue"),
     ("r", "pa", "gu", "upload_url to quarantine/…"),
     ("m", "gu", "fs", "PUT 8 MB, straight to the EU bucket"),
     ("m", "fs", "sc", "object created", A),
     ("n", "sc", "sc", "clean → copy to released/, state clean", "green"),
     ("r", "pa", "gu", "download: a signed GET, released objects only", HL)])

seq("seq-c5-storm",
    [AG, DB, PA, GU],
    [("m", "ag", "db", "09:00  internal field 'margin' on 60 tasks"),
     ("n", "db", "db", "updated_at moves on all 60", "amber"),
     ("m", "gu", "pa", "poll every 5 s: 100 k sessions = 20 k req/s", HL),
     ("r", "pa", "gu", "60 tasks 'updated 09:00'", HL),
     ("n", "gu", "gu", "the client sees the agency is busy on their tasks", "red"),
     ("n", "pa", "pa", "and 245 such changes a second fleet-wide", "red")])

seq("seq-feed",
    [DB, ("lg", "Change log", "queue"), PJ, ("bk", "Portal broker", "container"), GU],
    [("m", "db", "lg", "t-41 changed (internal 'margin'), seq 88,410", A),
     ("m", "pj", "lg", "read agency a-3's changes"),
     ("n", "pj", "pj", "portals sharing t-41: p-acme", "blue"),
     ("n", "pj", "pj", "project, then hash: 7c1e… = last 7c1e…", "green"),
     ("n", "pj", "pj", "unchanged → no frame, changed_at not moved", "green"),
     ("m", "pj", "lg", "t-41 status → done: hash 2b90…", A),
     ("m", "bk", "pj", "projected delta for p-acme"),
     ("r", "bk", "gu", "t-41 status done (epoch checked)", HL)], width=1640)


# ═════════ figures ═════════
def tension():
    """One task, two screens, two obligations."""
    p = [T(40, 50, "10:02, task t-41 'New logo': one object, two audiences", 28, INK, 800)]
    cols = [("The agency writes", "an internal comment and v3", "0 signal", "the client's portal must not change at all: no text, no field, no new timestamp", RED, "#fce8e6"),
            ("The client looks at v2", "and clicks Approve at 10:14", "v2 only", "the receipt must say v2 and its bytes, never 'the logo', and never v3", BLUE, "#e8f0fe"),
            ("The contact leaves Acme", "at 17:00 on Friday", "≤ 5 s", "after removal on Monday, the open portal on their laptop must stop working", AMBER, "#fef7e0")]
    for i, (who, note, n, unit, col, fill) in enumerate(cols):
        x = 60 + i * 510
        p += [R(x, 100, 470, 300, fill, col, rx=14), T(x + 24, 150, who, 30, col, 800), T(x + 24, 192, note, 22, INK, 500),
              T(x + 24, 270, n, 56, INK, 800)]
        words, line, ys = unit.split(), "", 320
        for w_ in words:
            if len(line) + len(w_) > 34: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 28
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
    p += [L(60, 440, 1540, 440, GREY, 3),
          T(60, 480, "Share the work, never the workshop; approve a version, never a task", 24, INK, 700)]
    (OUT / "tension.svg").write_text(svgdoc(1600, 510, "".join(p)))


tension()
budget_bar(OUT / "budget.svg", [("commit + capture", 550, "data"), ("projector", 300, "service"),
                                ("broker to screen", 350, "edge")],
           total=5000, unit="ms", title="From an agency commit to the client's open portal, p95 (initial target 5 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
