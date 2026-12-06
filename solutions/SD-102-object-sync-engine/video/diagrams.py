"""SD-102: the pictures that are not C4 views -> ./svg/ (journeys, cases and mechanisms as sequences, the conceptual and the
staged physical data model, two lifecycles, the hook figure and the budget bar). Every C4 view comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                         # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"


def seq(name, parts, steps, size=24, row=54, width=1600):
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

# ═════════ chapter 1 · the primer: local-first sync ═════════
seq("primer-overlay",
    [("u", "Member", "person"), ("ui", "UI", "component"), ("st", "Local store", "db"), ("q", "Pending queue", "queue"),
     ("s", "Server", "container")],
    [("m", "u", "ui", "mark t-77 done"),
     ("m", "ui", "q", "append mutation #42: setStatus(t-77, done)"),
     ("n", "ui", "st", "UI shows: server state + pending #42 → done, in one frame", "blue"),
     ("m", "q", "s", "push #42", A),
     ("n", "s", "s", "commit: t-77 version 9,001", "green"),
     ("r", "s", "st", "delta: t-77 v9,001 done; ack #42"),
     ("n", "q", "st", "drop #42: the server state now says it", "green")], size=23)

seq("primer-cursor",
    [("ph", "Phone", "person"), ("s", "Server", "container"), ("lg", "Change feed (workspace w1)", "queue")],
    [("n", "lg", "lg", "… 8,990 · 8,991 · … · 9,001: one order for w1", "blue"),
     ("n", "ph", "ph", "goes offline; cursor = 8,990", "amber"),
     ("m", "ph", "s", "back: hello, cursor 8,990"),
     ("m", "s", "lg", "read w1 after 8,990"),
     ("r", "lg", "s", "11 changes"),
     ("r", "s", "ph", "11 patches, in order; cursor = 9,001", HL),
     ("n", "ph", "ph", "replayed twice? a version never goes backwards", "green")], size=23)

# ═════════ chapter 3.1 · one journey per functional requirement ═════════
seq("j-open",
    [("u", "Member", "person"), ("c", "Client SDK", "container"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("n", "c", "c", "known: the member (token), the view 'board p5', its rows already on disk", "blue"),
     ("r", "c", "u", "draw from disk at once: 0 network", HL),
     ("m", "c", "s", "subscribe: board of project p5"),
     ("n", "s", "s", "known here only: what this member may see", "blue"),
     ("m", "s", "db", "the projection, inside that scope"),
     ("r", "db", "s", "2,000 rows, each with its version"),
     ("r", "s", "c", "the rows it lacks or has stale; the seq they're as of"),
     ("n", "c", "c", "write to disk; the view re-renders the changed keys", "green")], size=23)

seq("j-edit",
    [("u", "Member", "person"), ("c", "Client SDK", "container"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("m", "u", "c", "status of t-77 → done"),
     ("n", "c", "c", "apply locally, queue mutation #42: on screen in one frame", "blue"),
     ("m", "c", "s", "push: client c-9f, mutation #42 setStatus(t-77, done)", A),
     ("m", "s", "db", "run setStatus in one transaction"),
     ("r", "db", "s", "committed at seq 9,001"),
     ("r", "s", "c", "ack: last mutation applied = 42", HL),
     ("n", "c", "c", "drop #42 from the queue", "green")], size=23)

seq("j-live",
    [("b", "Colleague's phone", "person"), ("s", "Sync server", "container"), ("lg", "Change log", "queue"), ("db", "Work graph DB", "db")],
    [("n", "db", "db", "t-77 committed at seq 9,001", "blue"),
     ("m", "db", "lg", "row change, in w1's order", A),
     ("m", "s", "lg", "read w1's feed"),
     ("n", "s", "s", "who holds t-77? sub 7 on the phone, at version 8,990", "blue"),
     ("r", "s", "b", "delta: sub 7, seq 9,001, t-77 status = done", HL),
     ("n", "b", "b", "patch the row, re-render: 0.4 s after the tap", "green")], size=23)

seq("j-reconnect",
    [("ph", "Phone", "person"), ("s", "Sync server", "container"), ("lg", "Change log", "queue")],
    [("n", "ph", "ph", "known: cursor 8,990; mutations #43–#47 not acked", "blue"),
     ("m", "ph", "s", "hello: client c-9f, cursor 8,990"),
     ("m", "s", "lg", "w1 after 8,990"),
     ("r", "s", "ph", "missed patches, in order; cursor 9,400"),
     ("m", "ph", "s", "push #43–#47 again"),
     ("r", "s", "ph", "ack 47: each applied once", HL)], size=23)

seq("j-search",
    [("u", "Member", "person"), ("c", "Client SDK", "container"), ("se", "Search service", "ext"), ("s", "Sync server", "container")],
    [("n", "c", "c", "known: the text 'vendor contract'; only 40 k of 5 M objects on disk", "blue"),
     ("m", "c", "se", "search 'vendor contract' in w1"),
     ("r", "se", "c", "12 hits: ids and titles, inside the member's scope"),
     ("m", "c", "s", "open hit t-9: subscribe to it"),
     ("r", "s", "c", "the row, then live like any other", HL)], size=23)

# ═════════ chapter 3.2 · the conceptual model (Chen): identity only ═════════
c = er.Chen(1600, 640, size=24)
c.entity("t", 230, 330, "TASK")
c.entity("p", 800, 330, "PROJECT")
c.entity("m", 1370, 330, "MEMBER")
c.rel("in", 515, 330, "HOMED IN")
c.rel("bt", 1085, 330, "BELONGS TO")
c.attr("tid", 230, 160, "task_id", of="t", key=True)
c.attr("pid", 690, 160, "project_id", of="p", key=True)
c.attr("vis", 910, 160, "visibility", of="p")
c.attr("uid", 1370, 160, "user_id", of="m", key=True)
c.link("t", "in", "N", total=True); c.link("in", "p", "M")
c.link("m", "bt", "N"); c.link("bt", "p", "M")
c.note(240, 500, 1080, "A task reaches a member through ANY of its homes; lose every path and it must leave the device")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["t", "p", "in", "m", "bt"])

# ═════════ chapter 3.3 and the challenges: ONE physical model, built column group by column group ═════════
STAGES = ("3a", "3b", "3c", "C1", "C3", "C4")
e = er.ERD(1700, 660, size=22, stages=STAGES)
e.entity("ws", 10, 24, 250, "workspace", [("ws_id", "uuid", "PK"), ("seq", "int64", "")], caption="one order per workspace")
e.entity("tk", 296, 24, 320, "task", [
    ("ws_id", "uuid", "PK"), ("task_id", "ulid", "PK"), ("title", "text", ""), ("status", "enum", ""),
    ("assignee_id", "uuid", ""), ("version", "int64", "")], caption="ids minted on the client")
e.entity("th", 686, 24, 330, "task_home", [
    ("ws_id", "uuid", "PK"), ("project_id", "uuid", "PK"), ("task_id", "ulid", "PK")],
    kind="focus", since="3b", caption="a task in 3 projects: 3 rows")
e.entity("pj", 1076, 24, 280, "project", [("project_id", "uuid", "PK"), ("visibility", "enum", "")], since="3b")
e.entity("mb", 1410, 24, 280, "member", [("project_id", "uuid", "PK"), ("user_id", "uuid", "PK")], since="3b",
         caption="access is data too")
y2 = e.below("ws", "tk", "th", "pj", "mb", gap=44)
e.entity("lr", 10, y2, 300, "local_row", [("object_id", "ulid", "PK"), ("version", "int64", ""), ("data", "json", "")],
         kind="ext", since="3c", caption="on the device")
e.entity("lm", 344, y2, 320, "local_meta", [("ws_id", "uuid", "PK"), ("cursor_seq", "int64", ""),
         ("scope_v", "int64", "", "C1"), ("schema_v", "int", "", "C4")], kind="ext", since="3c", caption="on the device")
e.entity("pm", 698, y2, 330, "pending_mutation", [("mutation_id", "int64", "PK"), ("name", "text", ""),
         ("args", "json", "")], kind="ext", since="C3", caption="on the device")
e.entity("so", 1062, y2, 330, "session_object", [("session_id", "uuid", "PK"), ("object_id", "ulid", "PK"),
         ("version", "int64", ""), ("homes", "uuid[]", "", "C1")], kind="redis", since="3c", caption="broker memory")
e.entity("cs", 1426, y2, 264, "client_state", [("client_id", "uuid", "PK"), ("last_mut", "int64", "")], since="C3")
e.rel("th", "tk", "N", "1", src="l:@task_id", dst="r:@task_id", via="elbow", since="3b")
e.rel("th", "pj", "N", "1", src="r:@project_id", dst="l:@project_id", via="elbow", since="3b")
e.rel("mb", "pj", "N", "1", src="l:@project_id", dst="r:@project_id", via="elbow", since="3b")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["ws", ("tk", "tk.ws_id", "tk.task_id"), ("tk.title", "tk.status", "tk.assignee_id"), "tk.version"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["th", "pj", "mb"])
e.save(OUT / "erd-3c.svg", upto="3c", reveal="new", order=["lr", "lm", "so"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["so.homes", "lm.scope_v"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=["pm", "cs"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["lm.schema_v"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once

# ═════════ lifecycles: chapter 3 has the client copy's, from the FRs; challenge 3 adds the mutation's ═════════
m = States(1640, 460, box=(340, 150), size=30)
m.state("abs", 40, 60, "Absent", "not on the device")
m.start("abs")
m.state("syn", 640, 60, "Synced", "server version v")
m.go("abs", "syn", "put")
m.state("pen", 1240, 60, "Pending", "v + local edits")
m.go("syn", "pen", "local edit")
m.go("pen", "syn", "ack, rebased", bend=-150)
m.go("syn", "abs", "delete", bend=150)
m.save(OUT / "state-object-v1.svg")

m = States(1640, 600, box=(340, 150), size=32)
m.state("qd", 40, 70, "Queued", "on disk, by ID")
m.start("qd")
m.state("snt", 650, 70, "Sent", "maybe applied")
m.go("qd", "snt", "push")
m.go("snt", "qd", "socket lost", bend=-150)
m.state("ack", 1250, 70, "Applied", "ack ≥ its ID", kind="final")
m.go("snt", "ack", "ack")
m.state("rej", 650, 410, "Rejected", "rolled back, shown", kind="warn")
m.go("snt", "rej", "invariant fails")
m.save(OUT / "state-mutation.svg")

# ═════════ chapter 4 · the challenge cases, as sequences (GUIDELINES §7.2) ═════════
seq("seq-c1-leak",
    [("ad", "Admin", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db"), ("l", "Lena's laptop", "person")],
    [("n", "l", "l", "holds board p7 (M&A): 2,000 tasks on disk", "blue"),
     ("m", "ad", "s", "10:02:00  remove Lena from p7"),
     ("m", "s", "db", "delete member(p7, Lena)"),
     ("n", "s", "s", "V1: re-run Lena's subscription: 0 rows match", "amber"),
     ("n", "s", "s", "no rows = nothing to send", "amber"),
     ("n", "l", "l", "10:02:05  board still shows p7, from disk", "red"),
     ("n", "l", "l", "offline tonight: still readable, searchable", "red")], size=23)

seq("seq-c2-storm",
    [("au", "Automation", "ext"), ("db", "Shard of w1", "db"), ("s", "Sync servers", "container"), ("u", "5,000 open screens", "person")],
    [("m", "au", "db", "09:00  set due date on 10,000 tasks"),
     ("m", "db", "s", "10,000 row changes, via the change log", A),
     ("n", "s", "s", "V1: per change, re-run every affected subscription", "amber"),
     ("m", "s", "db", "10,000 × 5,000 = 50 M projection queries", HL),
     ("n", "db", "db", "one shard, ~10 k queries/s: 5,000 s of work", "red"),
     ("n", "db", "db", "every edit in w1 now waits behind it", "red"),
     ("r", "s", "u", "09:00:40  updates arrive minutes late", HL)], size=23)

seq("seq-c3-offline",
    [("ph", "Phone (offline)", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db"), ("co", "Colleague", "person")],
    [("n", "ph", "ph", "Mon–Fri offline: 50 edits queued, cursor 8,990", "blue"),
     ("m", "co", "db", "Wed: move t-12 into project p9, set status of t-30", A),
     ("m", "ph", "s", "Fri: back. naive: push each queued row whole"),
     ("m", "s", "db", "t-30: overwrite the whole row (Monday's copy)"),
     ("n", "db", "db", "the colleague's status on t-30 is gone, silently", "red"),
     ("m", "s", "db", "t-12: 'add subtask under t-12 in p5'"),
     ("n", "db", "db", "t-12 is in p9 now: invariant broken, or the edit vanishes", "red")], size=23)

seq("seq-c4-deploy",
    [("op", "Deploy", "ext"), ("s1", "Sync server 7", "container"), ("s2", "Sync servers 8–40", "container"), ("db", "Work graph DB", "db")],
    [("m", "op", "s1", "10:00  roll: restart server 7"),
     ("n", "s1", "s1", "50,000 sockets close at once", "amber"),
     ("m", "s1", "s2", "50,000 reconnects, in 2 s", A),
     ("n", "s2", "s2", "caches cold for these workspaces", "amber"),
     ("m", "s2", "db", "re-hydrate: 50 k × 5 k rows = 250 M row reads", HL),
     ("n", "db", "db", "~8 M rows/s for 30 s; edits slow everywhere", "red"),
     ("m", "op", "s2", "10:00:30  restart server 8: again", HL),
     ("n", "db", "db", "40 steps, 40 storms: every deploy", "red")], size=23)

# ═════════ challenge 1 · the runner-ups: how each works, and where it breaks ═════════
seq("seq-ru1-how",
    [("l", "Lena's laptop", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("n", "l", "l", "every row has an expiry: 15 min", "blue"),
     ("m", "l", "s", "10:15  re-validate my 40 k ids"),
     ("m", "s", "db", "which of these may Lena see?"),
     ("r", "db", "s", "all but the 2,000 in p7"),
     ("r", "s", "l", "these 2,000: drop them"),
     ("n", "l", "l", "delete; p7 is gone from the device", "green")])

seq("seq-ru1-breaks",
    [("ad", "Admin", "person"), ("s", "Sync server", "container"), ("l", "Lena's laptop", "person")],
    [("m", "ad", "s", "10:02  remove Lena from p7"),
     ("n", "l", "l", "10:02 → 10:15  p7 still on screen and on disk", "red"),
     ("n", "l", "l", "offline at 10:05: the lease can't be renewed, but who deletes?", "amber"),
     ("n", "s", "s", "shorten the lease to 1 s: 2 M sessions × 5 k objects", "amber"),
     ("n", "s", "s", "= 10 B checks a second, to catch a handful of changes", "red")])

seq("seq-ru2-how",
    [("ad", "Admin", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db"), ("l", "Lena's laptop", "person")],
    [("m", "ad", "s", "remove Lena from p7"),
     ("n", "s", "s", "access changed for Lena: reset all her sessions", "blue"),
     ("r", "s", "l", "reset: drop everything"),
     ("m", "s", "db", "re-run all her subscriptions"),
     ("r", "s", "l", "her 40 MB working set, without p7"),
     ("n", "l", "l", "correct: p7 gone, nothing else lost", "green")])

seq("seq-ru2-breaks",
    [("ad", "Admin", "person"), ("s", "Sync servers", "container"), ("db", "Shard of w1", "db"), ("u", "4,950 sessions", "person")],
    [("m", "ad", "s", "10:02  make p7 private"),
     ("r", "s", "u", "reset 4,950 sessions"),
     ("m", "s", "db", "4,950 × 40 MB ≈ 200 GB re-read", HL),
     ("r", "s", "u", "200 GB re-sent to fix 2,000 tasks each"),
     ("n", "u", "u", "t-501 is also in p1: it vanishes, then comes back", "amber"),
     ("n", "db", "db", "and again for every membership change today", "red")], size=23)

# ═════════ mechanisms ═════════
seq("seq-evict",
    [("ad", "Admin", "person"), ("db", "Work graph DB", "db"), ("lg", "Change log", "queue"), ("s", "Sync server", "container"),
     ("l", "Lena's laptop", "person")],
    [("m", "ad", "db", "10:02:00.0  delete member(p7, Lena): seq 9,120"),
     ("m", "db", "lg", "a row change like any other, in w1's order", A),
     ("m", "s", "lg", "read: access change for Lena, p7"),
     ("n", "s", "s", "Lena's held objects whose homes ∩ scope = ∅", "blue"),
     ("n", "s", "s", "t-501 is also in p1: still reachable, kept", "green"),
     ("r", "s", "l", "evict scope p7, keep [t-501], seq 9,120 (priority lane)", HL),
     ("n", "l", "l", "10:02:00.4  rows deleted, views re-render", "green")], width=1640, size=23)

seq("seq-purge",
    [("l", "Lena's laptop", "person"), ("s", "Sync server", "container"), ("lg", "Change log", "queue")],
    [("n", "l", "l", "offline since Mon; p7 on disk; scope_v 41", "blue"),
     ("n", "lg", "lg", "Tue: Lena removed from p7 → scope_v 42", "amber"),
     ("m", "l", "s", "Fri: hello, cursor 8,990, scope_v 41"),
     ("n", "s", "s", "41 ≠ 42: compute what she lost first", "blue"),
     ("r", "s", "l", "evict scope p7, before any data", HL),
     ("n", "l", "l", "purge, then render: p7 never painted", "green"),
     ("r", "s", "l", "then the missed patches, in order")], size=23)

seq("seq-fanout",
    [("db", "Work graph DB", "db"), ("iv", "Invalidator", "container"), ("lg", "Change log", "queue"), ("s", "Sync server 12", "container"),
     ("u", "Sessions on 12", "person")],
    [("m", "db", "iv", "10,000 row changes for w1, with after-images", A),
     ("n", "iv", "iv", "50 ms window: newest version per object", "blue"),
     ("m", "iv", "lg", "10,000 invalidations, once, to the instances holding w1", A),
     ("m", "s", "lg", "read w1's invalidations"),
     ("n", "s", "s", "index by home: p5 → 900 sessions here", "blue"),
     ("n", "s", "s", "per session: version held < new? reachable?", "blue"),
     ("r", "s", "u", "one batched frame per session: 2,000 field patches", HL),
     ("n", "u", "u", "apply in one transaction, one re-render", "green")], width=1640, size=23)

seq("seq-lanes",
    [("au", "Automation", "ext"), ("ad", "Admin", "person"), ("iv", "Invalidator", "container"), ("s", "Sync server", "container"),
     ("l", "Lena's laptop", "person")],
    [("m", "au", "iv", "09:00:00  10,000 changes in w1: data lane", A),
     ("m", "ad", "iv", "09:00:01  p7 private: access lane", A),
     ("n", "iv", "iv", "access lane is read first; never coalesced away", "blue"),
     ("m", "iv", "s", "access change for p7"),
     ("r", "s", "l", "evict p7: ahead of 2,000 queued patches", HL),
     ("n", "s", "s", "later patch for a p7 task: reach checked at send → dropped", "green"),
     ("n", "s", "s", "w1 over budget: its window widens to 2 s, labelled", "amber")], width=1640, size=23)

seq("seq-rebase",
    [("ph", "Phone", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("m", "ph", "s", "hello, cursor 8,990"),
     ("r", "s", "ph", "patches up to 9,400 (t-30 status, t-12 moved)"),
     ("n", "ph", "ph", "rebase: server rows + re-apply pending #43–#92", "blue"),
     ("m", "ph", "s", "push #43–#92 by name: setTitle(t-30), addSubtask(t-12)…"),
     ("m", "s", "db", "run each mutator on current rows, once per ID"),
     ("n", "db", "db", "setTitle(t-30): only the title field; status kept", "green"),
     ("n", "db", "db", "addSubtask(t-12): re-checks; t-12 in p9 → added there", "green"),
     ("r", "s", "ph", "ack 92; #57 rejected: task deleted", HL)], width=1640, size=23)

seq("seq-drain",
    [("op", "Deploy", "ext"), ("s1", "Sync server 7", "container"), ("c", "50 k clients", "person"), ("s2", "Other servers", "container"),
     ("ld", "Loaders + cache", "container")],
    [("m", "op", "ld", "10:00  deploy loaders: no socket moves", A),
     ("m", "op", "s1", "10:05  drain server 7 over 30 min"),
     ("r", "s1", "c", "reconnect after_ms: spread over 30 min, jittered"),
     ("m", "c", "s2", "~28 a second: hello, cursor, subscriptions"),
     ("m", "s2", "ld", "rows changed since the cursor: cache hits"),
     ("r", "s2", "c", "seconds of patches, not 5,000 rows", HL),
     ("n", "s1", "s1", "empty at 10:35: restart", "green")], width=1640, size=23)


# ═════════ figures ═════════
def tension():
    """One task, three devices, three different obligations."""
    p = [T(40, 50, "10:02, task t-77 in a private project: three devices, three obligations", 28, INK, 800)]
    cols = [("Editor's laptop", "marks it done", "0 ms", "on screen in the same frame, before any server replies", BLUE, "#e8f0fe"),
            ("Colleague's phone", "has the board open", "0.4 s", "the change arrives while they are looking at it", GREEN, "#e6f4ea"),
            ("Removed member", "lost access at 10:01", "must lose it", "within 1 s; offline, before anything renders on reconnect", RED, "#fce8e6")]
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
          T(60, 480, "Instant locally, live remotely, and taken away when access is lost: all three, on every platform", 24, INK, 700)]
    (OUT / "tension.svg").write_text(svgdoc(1600, 510, "".join(p)))


tension()
budget_bar(OUT / "budget.svg", [("CDC to log", 100, "data"), ("invalidator", 80, "service"), ("broker", 20, "service"),
                                ("socket to phone", 150, "edge"), ("apply", 30, "client")],
           total=500, unit="ms", title="From a commit to a colleague's open screen, p95 (initial target 500 ms)")
print(sorted(p.name for p in OUT.glob("*.svg")))
