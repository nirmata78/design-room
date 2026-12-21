"""SD-104: the pictures that are not C4 views -> ./svg/ (journeys, cases and mechanisms as sequences, the conceptual and the
staged physical data model, the story's lifecycle, the hook figure and the budget bar). Every C4 view comes from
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
BOB = ("bob", "Bob (edits)", "person")
ANA = ("ana", "Ana's devices", "person")
WA = ("wa", "Work graph API", "container")
DB = ("db", "Work graph DB", "db")
LG = ("lg", "Change log", "queue")
PL = ("pl", "Activity pipeline", "container")
IB = ("ib", "Inbox store", "db")
IA = ("ia", "Inbox API", "container")
PD = ("pd", "Push dispatcher", "container")

# ═════════ chapter 1 · the primer: folding events into a story ═════════
seq("primer-fold",
    [BOB, ("fd", "Story folder", "component"), ("ana", "Ana's inbox", "person")],
    [("m", "bob", "fd", "09:00:00  title changed on t-41", A),
     ("n", "fd", "fd", "no open story for (Ana, t-41): open s-77, window until 09:01:30", "blue"),
     ("m", "bob", "fd", "09:00:05 … 09:01:20  7 more edits", A),
     ("n", "fd", "fd", "open story found: count 8, latest summary", "green"),
     ("n", "fd", "fd", "09:01:30  window closes: the story is final", "blue"),
     ("r", "fd", "ana", "one story: 'Bob made 8 changes to Launch plan'", HL)])

# ═════════ chapter 3.1 · one journey per functional requirement ═════════
seq("j-notify",
    [BOB, WA, DB, LG, PL, IB],
    [("n", "bob", "bob", "known: task t-41, a comment '@Ana can you check?'", "blue"),
     ("m", "bob", "wa", "POST comment on t-41"),
     ("m", "wa", "db", "commit the comment (the task write as today)"),
     ("m", "db", "lg", "row change, seq 9,120", A),
     ("n", "lg", "lg", "known here: task, actor, mentions; not who follows", "blue"),
     ("m", "pl", "db", "assignee, collaborators, followers of t-41"),
     ("r", "db", "pl", "Cy (assignee), Ana (follower), Bob (actor)"),
     ("n", "pl", "pl", "drop Bob: never your own action", "green"),
     ("m", "pl", "ib", "one story each for Cy and Ana", HL)])

seq("j-inbox",
    [ANA, IA, IB],
    [("n", "ana", "ana", "known: Ana's session; nothing cached on a new phone", "blue"),
     ("m", "ana", "ia", "GET /v1/inbox?limit=30"),
     ("m", "ia", "ib", "stories of Ana, newest first"),
     ("r", "ib", "ia", "30 stories, unread 5"),
     ("r", "ia", "ana", "stories, unread 5, next cursor", HL)])

seq("j-read",
    [("web", "Ana's laptop", "person"), IA, IB, ("ph", "Ana's phone", "person")],
    [("m", "web", "ia", "10:02  open s-77: mark it read"),
     ("m", "ia", "ib", "read_at on s-77; unread 5 → 4"),
     ("r", "ia", "web", "unread 4", HL),
     ("n", "ph", "ph", "V1: the phone still says 5 until it asks again", "amber")])

# ═════════ chapter 3.2 · the conceptual model (Chen): identity only ═════════
c = er.Chen(1600, 640, size=24)
c.entity("u", 200, 170, "USER")
c.entity("t", 1400, 170, "TASK")
c.entity("s", 800, 480, "STORY")
c.entity("d", 200, 480, "DEVICE")
c.rel("fo", 800, 170, "FOLLOWS")
c.rel("re", 500, 330, "RECEIVES")
c.rel("ab", 1100, 330, "ABOUT")
c.rel("ow", 200, 330, "OWNS")
c.attr("uid", 200, 60, "user_id", of="u", key=True)
c.attr("tid", 1400, 60, "task_id", of="t", key=True)
c.attr("sid", 800, 590, "story_id", of="s", key=True)
c.link("u", "fo", "N"); c.link("fo", "t", "M")
c.link("u", "re", "1"); c.link("re", "s", "N", total=True)
c.link("s", "ab", "N"); c.link("ab", "t", "1")
c.link("u", "ow", "1"); c.link("ow", "d", "N")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["u", "t", "fo", "s", "re", "ab", "d", "ow"])

# ═════════ chapter 3.3 and the challenges: ONE physical model, built column group by column group ═════════
STAGES = ("3a", "3b", "3c", "C1", "C2", "C3")
e = er.ERD(1700, 700, size=22, stages=STAGES)
e.entity("fo", 10, 24, 390, "follower", [("task_id", "uuid", "PK"), ("user_id", "uuid", "PK"),
         ("reason", "enum", "")], kind="ext", caption="work graph DB, today")
e.entity("st", 450, 24, 430, "story", [("user_id", "uuid", "PK"), ("story_id", "timeuuid", "PK"),
         ("task_id", "uuid", ""), ("summary", "text", ""), ("read_at", "time", "", "3b"),
         ("event_count", "int", "", "C1"), ("window_end", "time", "", "C1"),
         ("class", "enum", "", "C2"), ("push_state", "enum", "", "C2"),
         ("project_id", "uuid", "", "C3"), ("retracted_at", "time", "", "C3")], kind="focus",
         caption="partition user_id; TTL 90 d")
e.entity("is", 930, 24, 350, "inbox_state", [("user_id", "uuid", "PK"), ("unread", "int", ""), ("seq", "int64", "")],
         since="3b", caption="one row per user")
e.entity("dv", 1320, 24, 370, "device", [("user_id", "uuid", "PK"), ("device_id", "uuid", "PK"), ("platform", "enum", ""),
         ("token", "text", ""), ("badge_seq", "int64", "", "C2")], since="3c", caption="a push token per device")
e.rel("st", "fo", "N", "1", src="l:@task_id", dst="r:@task_id", via="elbow")
e.rel("is", "st", "1", "N", src="l:@user_id", dst="r:@user_id", via="elbow", since="3b")
e.rel("dv", "is", "N", "1", src="l:@user_id", dst="r:@user_id", via="elbow", since="3c")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=["fo", ("st", "st.user_id", "st.story_id"), ("st.task_id", "st.summary")])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["st.read_at", "is"])
e.save(OUT / "erd-3c.svg", upto="3c", reveal="new", order=["dv"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=[("st.event_count", "st.window_end")])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=[("st.class", "st.push_state"), "dv.badge_seq"])
e.save(OUT / "erd-c3.svg", upto="C3", reveal="new", order=[("st.project_id", "st.retracted_at")])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once

# ═════════ lifecycles: chapter 3 has the story's, from the FRs; challenge 3 adds Open and Retracted ═════════
m = States(1640, 420, box=(330, 150), size=30)
m.state("un", 40, 60, "Unread", "counts in the badge")
m.start("un")
m.state("rd", 650, 60, "Read", "on any device")
m.go("un", "rd", "open or mark read")
m.state("ar", 1260, 60, "Archived", "out of the list", kind="final")
m.go("rd", "ar", "archive")
m.save(OUT / "state-story-v1.svg")

m = States(1640, 560, box=(330, 150), size=30)
m.state("op", 40, 60, "Open", "folding, ≤ 90 s")
m.start("op")
m.state("un", 650, 60, "Unread", "window closed")
m.go("op", "un", "window ends")
m.state("rd", 1260, 60, "Read", "on any device", kind="final")
m.go("un", "rd", "open or mark read")
m.state("rt", 650, 360, "Retracted", "access lost", kind="warn")
m.go("op", "rt", "access revoked")
m.go("un", "rt", "access revoked")
m.save(OUT / "state-story.svg")

# ═════════ chapter 4 · the challenge cases and mechanisms, as sequences (GUIDELINES §7.2) ═════════
seq("seq-c1-burst",
    [BOB, LG, ("wa1", "Worker A", "container"), ("wb", "Worker B", "container"), ANA],
    [("m", "bob", "lg", "09:00:00 … 09:01:20  8 edits to t-41", A),
     ("n", "lg", "lg", "V1: partitioned by task, one item per event", "amber"),
     ("m", "wa1", "lg", "edits 1–8 for t-41"),
     ("r", "wa1", "ana", "8 stories, 8 buzzes", HL),
     ("m", "wb", "lg", "09:00:40  Cy's comment on t-52"),
     ("n", "wa1", "wb", "both read Ana's unread = 5, both write 6", "red"),
     ("n", "ana", "ana", "badge 6, inbox shows 7 new: the count is wrong", "red")])

seq("seq-ru1-how",
    [PL, IB, IA, ANA],
    [("m", "pl", "ib", "one row per event: 8 rows for t-41"),
     ("m", "ana", "ia", "GET /v1/inbox"),
     ("m", "ia", "ib", "Ana's last 300 rows"),
     ("n", "ia", "ia", "group by task within 90 s: 8 rows → 1 story", "blue"),
     ("r", "ia", "ana", "one story for t-41", HL),
     ("n", "ana", "ana", "the inbox looks folded, and writes stay simple", "green")])

seq("seq-ru1-breaks",
    [PL, PD, IA, ANA],
    [("m", "pl", "pd", "a push per event row", A),
     ("r", "pd", "ana", "8 buzzes: a push cannot be folded on read", HL),
     ("m", "ana", "ia", "badge: how many unread stories?"),
     ("n", "ia", "ia", "group all unread rows to count stories: up to 3,000", "amber"),
     ("n", "ia", "ia", "35 k badge reads/s × 3,000 rows ≈ 100 M rows/s", "red")])

seq("seq-fold",
    [LG, ("fd", "Story folder (Ana's partition)", "component"), ("fs", "Fold state", "db"), IB, PD],
    [("n", "lg", "lg", "re-keyed by recipient: every item for Ana, in order", "blue"),
     ("m", "fd", "lg", "item 1: (Ana, t-41), normal"),
     ("m", "fd", "fs", "SET open:ana:t-41 = s-77, until 09:01:30, if absent"),
     ("m", "fd", "ib", "story s-77, count 1; unread 5 → 6, seq 812"),
     ("m", "fd", "fs", "items 2–8: open s-77 found"),
     ("m", "fd", "ib", "s-77 count 8; unread stays 6"),
     ("n", "fs", "fs", "09:01:30  timer fires: window closed", "blue"),
     ("m", "fd", "pd", "one send candidate: s-77, normal", HL)])

seq("seq-c2-buzz",
    [("web", "Ana's laptop", "person"), BOB, PL, PD, ("ph", "Ana's phone", "person")],
    [("n", "web", "web", "10:00  Ana has t-41 open on the laptop", "blue"),
     ("m", "bob", "pl", "10:00:05  comment on t-41", A),
     ("r", "pl", "web", "the comment appears on the open task"),
     ("m", "pl", "pd", "10:01:35  window closed: s-90, normal"),
     ("r", "pd", "ph", "push: 'Bob commented on Launch plan'", HL),
     ("n", "ph", "ph", "buzz, for something Ana just read; badge still 5", "red")])

seq("seq-presence",
    [("web", "Ana's laptop", "person"), IA, ("pr", "Presence", "db"), PD, ("ph", "Ana's phone", "person")],
    [("m", "web", "ia", "heartbeat: viewing t-41 (every 15 s)"),
     ("m", "ia", "pr", "SET view:ana = t-41, TTL 30 s"),
     ("m", "pd", "pr", "10:01:35  s-90 (t-41): is Ana viewing t-41?"),
     ("r", "pr", "pd", "yes: skip the push, mark it seen", HL),
     ("m", "web", "ia", "10:02  read s-88"),
     ("n", "ia", "ia", "via Ana's partition: unread 5 → 4, seq 813", "blue"),
     ("r", "ia", "web", "live feed to every open client: unread 4"),
     ("m", "pd", "ph", "silent push: badge 4, remove s-88's notification", HL)], width=1640)

seq("seq-c3-revoke",
    [BOB, PL, ("ad", "Admin", "person"), PD, ("dan", "Dan's phone", "person")],
    [("m", "bob", "pl", "10:00:00  budget changed on t-77 (project p-9)", A),
     ("n", "pl", "pl", "Dan follows t-77: story s-5, held until 10:01:30", "blue"),
     ("m", "ad", "pl", "10:00:40  remove Dan from p-9", A),
     ("n", "pl", "pl", "V2: nothing looks at held stories", "amber"),
     ("m", "pl", "pd", "10:01:30  window closed: s-5, normal"),
     ("r", "pd", "dan", "lock screen: 'Bob changed the budget'", HL),
     ("n", "dan", "dan", "and s-5 is still in Dan's inbox", "red")])

seq("seq-retract",
    [("ad", "Admin", "person"), LG, ("gd", "Access guard (Dan's partition)", "component"), IB, PD],
    [("m", "ad", "lg", "10:00:40  member row: Dan leaves p-9", A),
     ("n", "lg", "lg", "keyed by Dan: ordered with Dan's stories", "blue"),
     ("m", "gd", "ib", "retract Dan's stories where project = p-9"),
     ("n", "gd", "gd", "drop open:dan:* for p-9; cancel held sends", "green"),
     ("m", "gd", "pd", "silent push: remove delivered s-3, s-4", A),
     ("n", "pd", "pd", "every send re-checks access first (fail closed)", "green"),
     ("r", "gd", "ad", "Dan sees nothing more of p-9", HL)])


# ═════════ figures ═════════
def tension():
    """One task, three people, three promises."""
    p = [T(40, 50, "09:00, task t-41 'Launch plan': one change, three people", 28, INK, 800)]
    cols = [("Bob edits it", "8 times in 90 seconds", "1 story", "Ana, who follows it, gets one inbox story and at most one push, not eight", RED, "#fce8e6"),
            ("Ana reads it", "on her laptop, at 10:02", "0 buzz", "her phone must not buzz for it, and its badge must drop on every device", BLUE, "#e8f0fe"),
            ("Dan is removed", "from the project at 10:00:40", "0 after", "a story held in the window must never reach his lock screen", AMBER, "#fef7e0")]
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
          T(60, 480, "The inbox is the record; push is a hint it can take back", 24, INK, 700)]
    (OUT / "tension.svg").write_text(svgdoc(1600, 510, "".join(p)))


tension()
budget_bar(OUT / "budget.svg", [("change capture", 300, "data"), ("pipeline + inbox", 300, "service"),
                                ("dispatch", 200, "service"),
                                ("APNs/FCM to the phone", 900, "edge")],
           total=3000, unit="ms", title="From the comment's commit to Ana's lock screen, @mention, p99 (initial target 3 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
