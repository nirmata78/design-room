"""SD-102: the pictures that are not C4 views -> ./svg/ (journeys, cases and mechanisms as sequences, the conceptual and the
staged physical data model, the staged lifecycle of a copy and a mutation's, the hook figure and the budget bar). Every C4 view comes from ../workspace.dsl +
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
    [("ph", "Phone", "person"), ("s", "Server", "container"), ("db", "Rows of workspace w1", "db")],
    [("n", "db", "db", "every commit in w1 takes the next seq; a row keeps the seq that last wrote it", "blue"),
     ("n", "ph", "ph", "goes offline; cursor = 8,990", "amber"),
     ("m", "ph", "s", "back: hello, cursor 8,990"),
     ("m", "s", "db", "rows of w1 with version > 8,990, in my views"),
     ("r", "db", "s", "11 rows (t-77 changed 3 times: 1 row, newest)"),
     ("r", "s", "ph", "11 rows, in seq order; cursor = 9,001", HL),
     ("n", "ph", "ph", "sent twice? a version never goes backwards", "green")], size=23)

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
    [("b", "Colleague's phone", "person"), ("s", "Sync server 12", "container"), ("lg", "ws.changes", "queue"), ("db", "Work graph DB", "db")],
    [("n", "db", "db", "t-77 committed at seq 9,001", "blue"),
     ("m", "db", "lg", "row change, key w1 → partition 17", A),
     ("m", "s", "lg", "server 12 owns partition 17: already reading it"),
     ("n", "s", "s", "held versions: sub 7 on the phone has t-77 at 8,990", "blue"),
     ("r", "s", "b", "delta: sub 7, patch t-77 base 8,990 → v 9,001, status done", HL),
     ("n", "b", "b", "patch the row, re-render: 0.4 s after the tap", "green")], size=23, width=1640)

seq("j-reconnect",
    [("ph", "Phone", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("n", "ph", "ph", "known: cursor 8,990; mutations #43–#47 not acked", "blue"),
     ("m", "ph", "s", "hello: client c-9f, cursor 8,990"),
     ("m", "s", "db", "rows in my views with version > 8,990, tombstones too"),
     ("r", "s", "ph", "puts and dels, in seq order; cursor 9,400"),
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
STAGES = ("3a", "3b", "3c", "3d", "C1", "C2")
e = er.ERD(1700, 790, size=22, stages=STAGES)
e.entity("ws", 10, 24, 250, "workspace", [("ws_id", "uuid", "PK"), ("seq", "int64", "")], caption="one order per workspace")
e.entity("tk", 296, 24, 320, "task", [
    ("ws_id", "uuid", "PK"), ("task_id", "ulid", "PK"), ("title", "text", ""), ("status", "enum", ""),
    ("assignee_id", "uuid", ""), ("version", "int64", ""), ("deleted_at", "ts", "", "3d")], caption="ids minted on the client")
e.entity("th", 686, 24, 330, "task_home", [
    ("ws_id", "uuid", "PK"), ("project_id", "uuid", "PK"), ("task_id", "ulid", "PK")],
    kind="focus", since="3b", caption="a task in 3 projects: 3 rows")
e.entity("pj", 1076, 24, 280, "project", [("ws_id", "uuid", "PK"), ("project_id", "uuid", "PK"), ("visibility", "enum", "")],
         since="3b")
e.entity("mb", 1410, 24, 280, "member", [("ws_id", "uuid", "PK"), ("project_id", "uuid", "PK"), ("user_id", "uuid", "PK")],
         since="3b", caption="access is data too")
y2 = e.below("ws", "tk", "th", "pj", "mb", gap=44)
e.entity("lr", 10, y2, 300, "local_row", [("object_id", "ulid", "PK"), ("version", "int64", ""), ("data", "json", "")],
         kind="ext", since="3c", caption="on the device")
e.entity("lm", 344, y2, 320, "local_meta", [("ws_id", "uuid", "PK"), ("cursor_seq", "int64", ""),
         ("scope_v", "int64", "", "C1"), ("schema_v", "int", "", "C2")], kind="ext", since="3c", caption="on the device")
e.entity("pm", 698, y2, 330, "pending_mutation", [("mutation_id", "int64", "PK"), ("name", "text", ""),
         ("args", "json", "")], kind="ext", since="3c", caption="on the device")
e.entity("so", 1062, y2, 330, "session_object", [("session_id", "uuid", "PK"), ("object_id", "ulid", "PK"),
         ("version", "int64", ""), ("homes", "uuid[]", "", "C1")], kind="redis", since="3d", caption="held versions, broker memory")
e.entity("cs", 1426, y2, 264, "client_state", [("client_id", "uuid", "PK"), ("last_mut", "int64", "")], since="3d")
y3 = e.below("lr", "lm", "pm", "so", gap=40)
e.entity("sc", 1426, e.below("cs", gap=34), 264, "member_scope", [("ws_id", "uuid", "PK"), ("user_id", "uuid", "PK"),
         ("scope_v", "int64", "")], since="C1", caption="+1 on any access change")
e.rel("th", "tk", "N", "1", src="l:@task_id", dst="r:@task_id", via="elbow", since="3b")
e.rel("th", "pj", "N", "1", src="r:@project_id", dst="l:@project_id", via="elbow", since="3b")
e.rel("mb", "pj", "N", "1", src="l:@project_id", dst="r:@project_id", via="elbow", since="3b")
e.legend(30, y3)
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["ws", ("tk", "tk.ws_id", "tk.task_id"), ("tk.title", "tk.status", "tk.assignee_id"), "tk.version"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["th", "pj", "mb"])
e.save(OUT / "erd-3c.svg", upto="3c", reveal="new", order=["lr", "lm", "pm"])
e.save(OUT / "erd-3d.svg", upto="3d", reveal="new", order=["so", "cs", "tk.deleted_at"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["so.homes", "sc", "lm.scope_v"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["lm.schema_v"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once

# ═════════ the lifecycle of a copy on a device: ONE staged machine, grown by V1 and two challenges (GUIDELINES §3.5) ═════════
m = States(1660, 720, box=(330, 140), size=27, stages=("3", "V1", "C1", "C2"), name="state-copy")
m.state("abs", 70, 120, "Absent", "not on the device")
m.start("abs")
m.state("syn", 660, 120, "Synced", "server version v")
m.go("abs", "syn", "put")
m.state("pen", 1260, 120, "Pending", "v + my queued edits")
m.go("syn", "pen", "local edit")
m.go("pen", "syn", "ack covers my edits", bend=-170)
m.go("syn", "abs", "del", bend=150)
m.go("pen", "pen", "delta: rebased", since="V1")
m.go("pen", "syn", "rejected: rolled back", bend=150, since="V1")
m.state("evi", 360, 530, "Evicted", "rows purged, never painted", kind="bad", since="C1")
m.go("syn", "evi", "evict(scope)", since="C1")
m.go("evi", "abs", "purged", since="C1")
m.state("rst", 1200, 530, "Resetting", "reload; keep my queue", kind="warn", since="C2")
m.go("syn", "rst", "cursor or schema too old", since="C2")
m.go("rst", "syn", "reloaded, queue re-applied", bend=-170, since="C2")
m.save(OUT / "state-copy-3.svg", upto="3")
m.save(OUT / "state-copy-v1.svg", upto="V1", reveal="new")
m.save(OUT / "state-copy-c1.svg", upto="C1", reveal="new")
m.save(OUT / "state-copy-c2.svg", upto="C2", reveal="new")
m.save(OUT / "state-copy.svg", reveal="none")                   # the recap: the final lifecycle


# ═════════ chapter 4 · V1: how a change reaches a screen, how an edit survives offline ═════════
seq("seq-fanout",
    [("db", "Work graph DB", "db"), ("lg", "ws.changes · p17", "queue"), ("fr", "Feed reader (server 12)", "container"),
     ("dl", "Delta builder", "container"), ("u", "Sessions of w1", "person")],
    [("m", "db", "lg", "09:00  10,000 changes, key w1 → p17", A),
     ("m", "fr", "lg", "server 12 owns p17: reads them in order"),
     ("n", "fr", "fr", "50 ms: newest after-image per object", "blue"),
     ("n", "fr", "fr", "t-5 ×3 → 1 entry, status | due", "blue"),
     ("m", "fr", "dl", "every 50 ms: the window's entries, in seq order"),
     ("n", "dl", "dl", "held[t] → sessions; p5 → subs", "blue"),
     ("n", "dl", "dl", "per session: put, patch, del", "blue"),
     ("r", "dl", "u", "one frame per session per window", HL),
     ("n", "u", "u", "one tx, one re-render", "green")], width=1660, size=24)

seq("seq-subscribe",
    [("ph", "Phone", "person"), ("rg", "Registry (server 12)", "container"), ("fr", "Feed reader", "container"),
     ("db", "Work graph DB", "db")],
    [("m", "ph", "rg", "subscribe sub 7: board p5"),
     ("n", "rg", "rg", "sub 7 = loading: hold p5's changes from now on", "blue"),
     ("m", "rg", "db", "board p5 in Lena's scope, and w1.seq, in one read"),
     ("r", "db", "rg", "2,000 rows, as of seq 9,000"),
     ("r", "rg", "ph", "rows: 2,000 puts, seq 9,000"),
     ("m", "fr", "rg", "held changes: v ≤ 9,000 dropped, v > 9,000 kept"),
     ("r", "rg", "ph", "delta from 9,001 on: live", HL)], width=1640, size=23)

seq("seq-rebase-client",
    [("so", "Socket", "container"), ("rb", "Rebaser", "container"), ("bs", "Server rows", "db"), ("q", "Pending queue", "queue"),
     ("sc", "Screen", "person")],
    [("n", "q", "q", "#43 setTitle(t-30, 'Q3 plan') · #57 addSubtask(t-12)", "blue"),
     ("n", "sc", "sc", "shows: server rows at 8,990 + #43 + #57", "blue"),
     ("m", "so", "rb", "delta: t-30 v9,210 status done · t-12 v9,300 home p9"),
     ("m", "rb", "bs", "apply to the server rows only: base moves to 9,400"),
     ("n", "rb", "rb", "throw away the old overlay", "amber"),
     ("m", "rb", "q", "re-run #43, #57 (client mutators) on the new base"),
     ("r", "rb", "sc", "done + 'Q3 plan'; the subtask sits under t-12 in p9", HL),
     ("m", "so", "rb", "ack 57"),
     ("n", "q", "q", "drop #43 and #57: the base now says it", "green")], width=1660, size=23)

seq("seq-rebase-server",
    [("ph", "Phone", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("n", "db", "db", "Wed: a colleague sets t-30 done, moves t-12 to p9, deletes t-44", "blue"),
     ("m", "ph", "s", "Fri: hello, cursor 8,990; rows since, then rebase"),
     ("m", "ph", "s", "push #43 setTitle(t-30) · #57 addSubtask(t-12) · #61 setDue(t-44)"),
     ("m", "s", "db", "run each mutator on current rows, in order, once per ID"),
     ("n", "db", "db", "#43 writes the title only: the colleague's status stays", "green"),
     ("n", "db", "db", "#57 re-checks: t-12 is in p9, so the subtask is homed in p9", "green"),
     ("n", "db", "db", "#61: t-44 is deleted: reject, reason task_deleted", "amber"),
     ("r", "s", "ph", "ack 61, rejected [#61 task_deleted]: shown on screen", HL)], width=1660, size=23)

# ═════════ the challenge cases, as sequences (GUIDELINES §7.2) ═════════
seq("seq-c1-leak",
    [("ad", "Admin", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db"), ("l", "Lena's laptop", "person")],
    [("n", "l", "l", "holds board p7 (M&A): 2,000 tasks on disk", "blue"),
     ("m", "ad", "s", "10:02:00  remove Lena from p7"),
     ("m", "s", "db", "delete member(w1, p7, Lena)"),
     ("n", "s", "s", "V1: the member row is held by no session: nothing matches", "amber"),
     ("n", "s", "s", "no task changed: no put, no patch, no del", "amber"),
     ("n", "l", "l", "10:02:05  board still shows p7, from disk", "red"),
     ("n", "l", "l", "offline tonight: still readable, searchable", "red")], size=23)

seq("seq-c2-deploy",
    [("op", "Deploy", "ext"), ("s1", "Sync server 7", "container"), ("s2", "Sync servers 8–40", "container"), ("db", "Work graph DB", "db")],
    [("m", "op", "s1", "10:00  roll: restart server 7"),
     ("n", "s1", "s1", "50,000 sockets close at once", "amber"),
     ("m", "s1", "s2", "50,000 reconnects, in 2 s", A),
     ("n", "s2", "s2", "nothing held for these sessions: snapshot again", "amber"),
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

# ═════════ challenge mechanisms ═════════
seq("seq-evict",
    [("ad", "Admin", "person"), ("db", "Work graph DB", "db"), ("lg", "ws.changes · p17", "queue"), ("s", "Sync server 12", "container"),
     ("l", "Lena's laptop", "person")],
    [("m", "ad", "db", "10:02:00.0  delete member(p7, Lena); scope_v 42: seq 9,120"),
     ("m", "db", "lg", "a row change like any other, in w1's order", A),
     ("m", "s", "lg", "feed reader: a member row = an access change, never coalesced"),
     ("n", "s", "s", "Lena's held objects whose homes ∩ her projects = ∅", "blue"),
     ("n", "s", "s", "t-501 is also in p1: still reachable, kept", "green"),
     ("r", "s", "l", "evict scope p7, keep [t-501], seq 9,120: ahead of queued data", HL),
     ("n", "l", "l", "10:02:00.4  rows deleted, views re-render", "green")], width=1660, size=23)

seq("seq-purge",
    [("l", "Lena's laptop", "person"), ("s", "Sync server", "container"), ("db", "Work graph DB", "db")],
    [("n", "l", "l", "offline since Mon; p7 on disk; scope_v 41", "blue"),
     ("n", "db", "db", "Tue: Lena removed from p7 → scope_v 42", "amber"),
     ("m", "l", "s", "Fri: hello, cursor 8,990, scope_v 41"),
     ("m", "s", "db", "41 ≠ 42: which projects did she lose?"),
     ("r", "s", "l", "evict scope p7, before any data", HL),
     ("n", "l", "l", "purge, then render: p7 never painted", "green"),
     ("r", "s", "l", "then the rows changed since 8,990, in order")], size=23)

seq("seq-drain",
    [("op", "Deploy", "ext"), ("s1", "Sync server 7", "container"), ("c", "50 k clients", "person"), ("s2", "Other servers", "container"),
     ("ld", "Loaders + cache", "container")],
    [("m", "op", "ld", "10:00  deploy loaders: no socket moves", A),
     ("m", "op", "s1", "10:05  drain 7: its 6 partitions also read by 3 others"),
     ("r", "s1", "c", "reconnect after_ms: spread over 30 min, jittered"),
     ("m", "c", "s2", "~28 a second, routed by workspace: hello, cursor"),
     ("m", "s2", "ld", "rows changed since the cursor: cache hits"),
     ("r", "s2", "c", "seconds of rows, not 5,000 each", HL),
     ("n", "s1", "s1", "empty at 10:35: stop reading, restart", "green")], width=1640, size=23)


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
budget_bar(OUT / "budget.svg", [("CDC to log", 100, "data"), ("coalesce window", 50, "service"), ("match, diff", 20, "service"),
                                ("socket to phone", 150, "edge"), ("apply", 30, "client")],
           total=500, unit="ms", title="From a commit to a colleague's open screen, p95 (initial target 500 ms)")
print(sorted(p.name for p in OUT.glob("*.svg")))
