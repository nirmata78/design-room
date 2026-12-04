"""SD-101: the pictures that are not C4 views -> ./svg/ (journeys, traces and mechanisms as sequences, the conceptual and the
staged physical data model, two lifecycles, the primer and the hook figures, the budget bar). Every C4 view comes from
../workspace.dsl + ../views.json through c4-diagrams; this file never draws a box of the architecture.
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


# ═════════ chapter 1 · the primer: change capture into a columnar copy ═════════
seq("primer-cdc",
    [("ed", "Editor", "person"), ("db", "MySQL primary", "db"), ("cn", "CDC connector", "container"),
     ("k", "Kafka topic", "queue"), ("cs", "Consumer", "container")],
    [("m", "ed", "db", "UPDATE task 77 SET completed = true"),
     ("n", "db", "db", "commit, appended to the binlog at position 9,001", "blue"),
     ("m", "cn", "db", "read the binlog after position 9,000"),
     ("r", "db", "cn", "row event: before {completed: false}, after {completed: true}"),
     ("m", "cn", "k", "publish, key = task 77, in commit order", dict(kind="async")),
     ("m", "cs", "k", "poll: per key, in order"),
     ("n", "cs", "cs", "apply: position 9,001 replaces any older version", "green")], size=23)


def figure(name, w, h, units, extra=""):
    """units: [(key, svg)]: one <g data-k> per reveal unit, revealed in order (steps.json), then the always-on extra."""
    body = extra + "".join(f'<g data-k="{k}">{x}</g>' for k, x in units)
    (OUT / f"{name}.svg").write_text(svgdoc(w, h, body))
    (OUT / f"{name}.steps.json").write_text(json.dumps([[k] for k, _ in units]))


def primer_columnar():
    """Row store vs column store, for one chart that needs 3 of 20 columns."""
    cols = ["#e8f0fe", "#fef7e0", "#e6f4ea", "#f8f9fa", "#e8f0fe", "#f8f9fa"]
    row = [T(40, 60, "Row store: every row read whole", 28, INK, 800)]
    for i in range(6):
        y = 100 + i * 58
        for j in range(6):
            row.append(R(40 + j * 105, y, 100, 46, cols[j], BLUE if j in (1, 2, 4) else GREY, rx=4, sw=1.8))
    row += [T(40, 480, "the chart needs 3 columns; the disk reads all 20", 24, INK, 600),
            T(40, 520, "40 M tasks × 200 B ≈ 8 GB scanned", 26, RED, 800)]
    col = [T(860, 60, "Column store: only the columns asked for", 28, INK, 800)]
    for j in range(6):
        x = 860 + j * 118
        need = j in (1, 2, 4)
        col.append(R(x, 100, 100, 336, cols[j] if need else "#ffffff", BLUE if need else "#dadce0", rx=4, sw=2.6 if need else 1.4))
        col.append(T(x + 50, 280, ["id", "due", "dept", "name", "done", "notes"][j], 22, INK if need else GREY, 700 if need else 500, "middle"))
    col += [T(860, 480, "3 columns, sorted by org, compressed to ~2 B a value", 24, INK, 600),
            T(860, 520, "40 M × 3 × 2 B ≈ 240 MB: about 33 × fewer bytes", 26, GREEN, 800)]
    figure("primer-columnar", 1600, 560, [("row", "".join(row)), ("col", "".join(col))],
           extra=L(800, 80, 800, 530, "#dadce0", 2))


primer_columnar()


# ═════════ chapter 3.1 · one journey per functional requirement ═════════
seq("j-view",
    [("v", "Dashboard (viewer)", "person"), ("api", "Reporting API", "container"), ("p", "Permission service", "ext"),
     ("c", "Analytics copy", "db")],
    [("n", "v", "v", "known: who the viewer is (token), the dashboard's 8 chart specs", "blue"),
     ("m", "v", "api", "one request per chart: its spec"),
     ("m", "api", "p", "what may this viewer see?"),
     ("r", "p", "api", "their teams and private projects"),
     ("m", "api", "c", "one statement: the spec, inside that scope"),
     ("r", "c", "api", "grouped rows"),
     ("r", "api", "v", "rows + the data's position: each chart paints as it lands", dict(hl=True))])

seq("j-history",
    [("v", "Dashboard (viewer)", "person"), ("api", "Reporting API", "container"), ("c", "Analytics copy", "db")],
    [("n", "v", "v", "known: the same spec, plus a time axis: daily since 1 June", "blue"),
     ("m", "v", "api", "the spec with a range"),
     ("m", "api", "c", "for each day d: count tasks open on d, inside the scope"),
     ("r", "c", "api", "one row per day"),
     ("r", "api", "v", "a burn-up: the same kind of answer as any chart", dict(hl=True))])

seq("j-drill",
    [("v", "Dashboard (viewer)", "person"), ("api", "Reporting API", "container"), ("c", "Analytics copy", "db")],
    [("n", "v", "v", "known: the chart's spec and the clicked bar, 'Eng'", "blue"),
     ("m", "v", "api", "drill: the spec + the bucket"),
     ("m", "api", "c", "the same predicate, listing instead of counting"),
     ("r", "c", "api", "50 tasks, sorted by due date"),
     ("r", "api", "v", "the tasks behind the bar, and a next page", dict(hl=True))])

seq("j-save",
    [("ed", "Editor", "person"), ("api", "Reporting API", "container"), ("wg", "Work graph", "ext")],
    [("n", "ed", "ed", "known: the dashboard d-12 at version 7, and the edited charts", "blue"),
     ("m", "ed", "api", "save: charts and layout, if still version 7"),
     ("m", "api", "wg", "write the dashboard object, conditional on version 7"),
     ("r", "wg", "api", "version 8"),
     ("r", "api", "ed", "saved, version 8", dict(hl=True)),
     ("n", "ed", "ed", "a second editor still on 7 gets a conflict, not a silent overwrite", "amber")])

seq("j-embed",
    [("w", "Widget (other team)", "person"), ("api", "Reporting API", "container"), ("p", "Permission service", "ext")],
    [("n", "w", "w", "known: the viewer's token, and that it charts tasks", "blue"),
     ("m", "w", "api", "which fields and metrics may this viewer use?"),
     ("m", "api", "p", "scope of the viewer"),
     ("r", "api", "w", "fields by ID, with names and types; metrics"),
     ("m", "w", "api", "a spec, through the same query endpoint"),
     ("r", "api", "w", "rows: the widget draws them its own way", dict(hl=True))])


# ═════════ chapter 3.2 · the conceptual model (Chen): identity only ═════════
c = er.Chen(1600, 640, size=24)
c.entity("t", 230, 330, "TASK")
c.entity("p", 800, 330, "PROJECT")
c.entity("v", 1370, 330, "VIEWER")
c.rel("in", 515, 330, "IN")
c.rel("vt", 1085, 330, "VISIBLE TO")
c.attr("tid", 230, 160, "task_gid", of="t", key=True)
c.attr("pid", 690, 160, "project_gid", of="p", key=True)
c.attr("vis", 910, 160, "visibility", of="p")
c.attr("vid", 1370, 160, "user_gid", of="v", key=True)
c.link("t", "in", "N", total=True); c.link("in", "p", "M")
c.link("p", "vt", "N"); c.link("vt", "v", "M")
c.note(240, 500, 1080, "A task is IN many projects (N:M), and every chart counts it ONCE: that cardinality is chart-equals-list")
c.legend(1330, 470, size=18, rows=["rect", "dia", "key", "dbl"])
c.save(OUT / "erd-concept.svg", order=["t", "p", "in", "v", "vt"])


# ═════════ chapter 3.3 and the challenges: ONE physical model, built column group by column group ═════════
STAGES = ("3a", "3b", "3c", "C1", "C2", "C4")
e = er.ERD(1640, 800, size=22, stages=STAGES)
e.entity("pj", 20, 24, 360, "project", [
    ("project_gid", "uint64", "PK"), ("visibility", "enum", ""), ("team_gid", "uint64", "IX"),
    ("epoch", "uint64", "", "C4")], kind="ext", since="3b", caption="org, team or private")
e.entity("mb", 440, 24, 360, "membership", [
    ("org_id", "uint64", "PK"), ("project_gid", "uint64", "PK"), ("task_gid", "uint64", "PK")],
    since="3b", caption="a task in 3 projects: 3 rows")
e.entity("tk", 860, 24, 360, "task", [
    ("org_id", "uint64", "PK"), ("task_gid", "uint64", "PK"), ("completed", "bool", ""), ("due_on", "date", ""),
    ("assignee_gid", "uint64", ""), ("version", "uint64", "")], kind="focus", caption="one row per task")
e.entity("fv", 1280, 24, 340, "field_value", [
    ("field_id", "uint64", "PK"), ("task_gid", "uint64", "PK"), ("value", "variant", "")],
    since="3b", caption="by field ID, never by name")
y2 = e.below("pj", "mb", "tk", "fv", gap=44)
e.entity("vs", 20, y2, 360, "viewer_scope (RAM)", [
    ("viewer_gid", "uint64", "PK"), ("scope_version", "uint64", ""), ("fingerprint", "bytes", "")],
    kind="redis", since="C1")
e.entity("cr", 440, y2, 360, "chart_result (Redis)", [
    ("key", "bytes", "PK"), ("rows", "blob", ""), ("computed_at", "ts", "")], kind="redis", since="C2")
e.entity("iv", 860, y2, 360, "task_interval", [
    ("task_gid", "uint64", "PK"), ("valid_from", "ts", "PK"), ("valid_to", "ts", ""), ("completed", "bool", "")],
    since="3c", caption="history: 72 B rows")
e.rel("mb", "pj", "N", "1", src="l:@project_gid", dst="r:@project_gid", via="elbow", since="3b")
e.rel("mb", "tk", "N", "1", src="r:@task_gid", dst="l:@task_gid", via="elbow", since="3b")
e.rel("fv", "tk", "N", "1", src="l:@task_gid", dst="r:@task_gid", via="elbow", since="3b")
e.rel("iv", "tk", "N", "1", src="t:0.5", dst="b:0.5", since="3c")
e.legend()
e.save(OUT / "erd-3a.svg", upto="3a",
       order=[("tk", "tk.org_id", "tk.task_gid"), ("tk.completed", "tk.due_on", "tk.assignee_gid"), "tk.version"])
e.save(OUT / "erd-3b.svg", upto="3b", reveal="new", order=["mb", "pj", "fv"])
e.save(OUT / "erd-3c.svg", upto="3c", reveal="new", order=["iv"])
e.save(OUT / "erd-c1.svg", upto="C1", reveal="new", order=["vs"])
e.save(OUT / "erd-c2.svg", upto="C2", reveal="new", order=["cr"])
e.save(OUT / "erd-c4.svg", upto="C4", reveal="new", order=["pj.epoch"])
e.save(OUT / "erd-physical.svg", reveal="none")                 # the recap: the whole model, once


# ═════════ lifecycles: chapter 3 has the task's, from the FRs; challenge 2 adds the cached result's ═════════
m = States(1640, 420, box=(360, 150), size=30)
m.state("inc", 60, 60, "Incomplete", "counts as open")
m.start("inc")
m.state("done", 640, 60, "Completed", "completed = true")
m.go("inc", "done", "complete")
m.go("done", "inc", "reopen", bend=-150)
m.state("del", 1220, 60, "Deleted", "leaves every chart", kind="final")
m.go("done", "del", "delete")
m.save(OUT / "state-task-v1.svg")

m = States(1640, 600, box=(340, 150), size=32)
m.state("fresh", 70, 70, "Fresh", "epoch = latest")
m.start("fresh")
m.state("stale", 650, 70, "Stale", "within bound, labelled", kind="warn")
m.go("fresh", "stale", "epoch moves")
m.state("reval", 1230, 70, "Revalidating", "one request computes")
m.go("stale", "reval", "served, refetch")
m.go("reval", "fresh", "new entry", bend=-220)
m.state("gone", 650, 410, "Unreachable", "scope changed", kind="final")
m.go("fresh", "gone", "new scope version")
m.save(OUT / "state-result.svg")


# ═════════ chapter 4 · the challenge cases, as sequences (GUIDELINES §7.2) ═════════
seq("seq-c1-leak",
    [("a", "VP A (in M&A)", "person"), ("q", "Query service", "container"), ("c", "Analytics store", "db"),
     ("b", "VP B (not in M&A)", "person")],
    [("m", "a", "q", "09:00:00  open 'Overdue by department'"),
     ("m", "q", "c", "GROUP BY department, no scope"),
     ("r", "c", "q", "Eng 120, Sales 80, M&A 14"),
     ("n", "q", "q", "stored once, under chart c-77", "amber"),
     ("r", "q", "a", "214 overdue: correct for A"),
     ("m", "b", "q", "09:00:04  the same URL"),
     ("r", "q", "b", "A's result: 214, and a bar called M&A", dict(hl=True)),
     ("m", "b", "q", "click the M&A bar: drill-down, permission-checked"),
     ("r", "q", "b", "an empty list: which says even more", dict(hl=True)),
     ("n", "b", "b", "no task shown; a count, a label and a project's existence leaked", "red")], size=23, row=52)

seq("seq-c2-herd",
    [("v", "2,000 viewers", "person"), ("q", "Query service", "container"), ("c", "Big org's shards", "db"),
     ("o", "Other orgs", "person")],
    [("m", "v", "q", "09:00  8 charts each: 16,000 queries"),
     ("m", "q", "c", "16,000 scans of the 40 M-task org, 0.4 s each"),
     ("n", "c", "c", "6,400 node-seconds in a minute: ~107 nodes", "amber"),
     ("r", "c", "q", "09:00:30  queue builds: p95 9 s", dict(hl=True)),
     ("m", "v", "q", "09:01  someone exports every task to CSV"),
     ("m", "q", "c", "a full scan, on the same nodes"),
     ("r", "q", "o", "slower dashboards for orgs sharing those nodes", dict(hl=True)),
     ("n", "o", "o", "one tenant's Monday is everyone's Monday", "red")], size=23)

seq("seq-c3-homes",
    [("pm", "PM", "person"), ("q", "Query service", "container"), ("k", "Result cache", "db"), ("c", "Analytics store", "db")],
    [("n", "pm", "pm", "task t-501 is in Web, Mobile and Launch", "blue"),
     ("m", "pm", "q", "portfolio 9001: overdue count"),
     ("m", "q", "k", "reuse the cached project charts"),
     ("r", "k", "q", "Web 5, Mobile 4, Launch 5"),
     ("r", "q", "pm", "5 + 4 + 5 = 14", dict(hl=True)),
     ("m", "pm", "q", "click the bar: list the tasks"),
     ("m", "q", "c", "distinct overdue tasks in the portfolio"),
     ("r", "q", "pm", "11 tasks", dict(hl=True)),
     ("n", "pm", "pm", "14 against 11: the PM stops trusting every dashboard", "red")], size=23)

seq("seq-c4-stale",
    [("pm", "PM", "person"), ("wg", "Work graph", "ext"), ("ig", "Ingester", "container"),
     ("sc", "Big screen (dashboard)", "person")],
    [("m", "pm", "wg", "10:00:00.0  mark t-77 done"),
     ("n", "wg", "wg", "commit at binlog position 9,001", "blue"),
     ("m", "wg", "ig", "row change, via the change log", dict(kind="async")),
     ("n", "ig", "ig", "10:00:02.1  written; project p5's epoch = 9,001", "green"),
     ("n", "sc", "sc", "nothing tells the open dashboard to ask again", "amber"),
     ("n", "sc", "sc", "10:00:30  the chart still says 4 open", "red")], size=23)

seq("seq-c5-sql",
    [("v", "VP", "person"), ("a", "Assistant (naive)", "container"), ("m", "LLM", "ext"), ("c", "Analytics store", "db")],
    [("m", "v", "a", "'overdue Q4 launch tasks by department'"),
     ("m", "a", "m", "write SQL for this"),
     ("r", "m", "a", "SELECT dept, count(*) … (no scope)"),
     ("m", "a", "c", "run it, on its own connection"),
     ("r", "c", "a", "rows, including M&A's 14 tasks", dict(hl=True)),
     ("n", "a", "a", "'department' guessed as a column that doesn't exist", "amber"),
     ("r", "a", "v", "a chart with a total the model made up", dict(hl=True)),
     ("n", "v", "v", "a leak, and a number nobody can check", "red")], size=23)


# ═════════ challenge 1 · the runner-ups: how each works, and where it breaks ═════════
seq("seq-ru1-how",
    [("v", "VP B", "person"), ("q", "Query service", "container"), ("p", "Permission service", "ext"),
     ("c", "Analytics store", "db")],
    [("m", "v", "q", "spec: overdue by department"),
     ("m", "q", "p", "every project B may see"),
     ("r", "p", "q", "60,000 project IDs"),
     ("n", "q", "q", "WHERE project_gid IN (p1, p2, … p60000)", "blue"),
     ("m", "q", "c", "the spec AND the IN list"),
     ("r", "c", "q", "rows only from visible projects"),
     ("r", "q", "v", "Eng 120, Sales 80: correct", dict(hl=True))])

seq("seq-ru1-breaks",
    [("v", "4,000 loads/s", "person"), ("q", "Query service", "container"), ("p", "Permission service", "ext"),
     ("c", "Analytics store", "db")],
    [("m", "v", "q", "Monday 9:00, the big org"),
     ("m", "q", "p", "the list, for every viewer"),
     ("r", "p", "q", "480 KB per viewer"),
     ("m", "q", "c", "480 KB of SQL text per statement", dict(hl=True)),
     ("n", "c", "c", "× 4,000/s ≈ 1.9 GB/s of predicate to parse", "red"),
     ("n", "q", "q", "a project created or shared: a new list, a new cache key", "amber"),
     ("n", "q", "q", "tasks assigned to B inside a private project: not in any list", "red")], size=23)

seq("seq-ru2-how",
    [("v", "VP B", "person"), ("q", "Query service", "container"), ("c", "Analytics store", "db"),
     ("p", "Permission service", "ext")],
    [("n", "c", "p", "sync: a role per viewer, a row policy per role", "blue"),
     ("m", "v", "q", "spec: overdue by department"),
     ("m", "q", "c", "connect as role user_B; the unscoped spec"),
     ("n", "c", "c", "the store adds B's policy to every scan", "blue"),
     ("r", "c", "q", "rows only from visible tasks"),
     ("r", "q", "v", "Eng 120, Sales 80: correct", dict(hl=True))])

seq("seq-ru2-breaks",
    [("v", "2,000 viewers", "person"), ("q", "Query service", "container"), ("k", "Result cache", "db"),
     ("c", "Analytics store", "db")],
    [("m", "v", "q", "the exec dashboard, 09:00"),
     ("m", "q", "k", "key? the scope lives inside the store's session"),
     ("r", "k", "q", "no shareable key: a miss per viewer", dict(hl=True)),
     ("m", "q", "c", "2,000 viewers × 8 charts = 16,000 scans"),
     ("n", "c", "c", "~20 distinct scopes, computed 2,000 times", "red"),
     ("n", "c", "c", "2 M roles; policies lag the permission service", "amber")], size=23)


# ═════════ mechanisms ═════════
seq("seq-query",
    [("v", "VP B (viewer)", "person"), ("q", "Query service", "container"), ("p", "Permission service", "ext"), ("ch", "ClickHouse", "db")],
    [("m", "v", "q", "POST /v1/charts:query  spec: overdue by department"),
     ("m", "q", "p", "scope of B? (cached, version 41)"),
     ("r", "p", "q", "org-visible + teams {7, 12} + private {p88}"),
     ("n", "q", "q", "compile: spec AND scope in one WHERE", "blue"),
     ("m", "q", "ch", "SELECT dept, uniqExact(task) … WHERE scope"),
     ("r", "ch", "q", "rows only from visible tasks"),
     ("r", "q", "v", "200: Eng 120, Sales 80 (no M&A group)", dict(hl=True))])

seq("seq-revoke",
    [("ad", "Admin", "person"), ("p", "Permission service", "ext"), ("s", "Scope resolver", "container"), ("v", "VP A (viewer)", "person")],
    [("m", "ad", "p", "remove A from project M&A at 10:02:00"),
     ("m", "p", "s", "membership changed: user A, version 42", dict(kind="async")),
     ("n", "s", "s", "drop A's scope 41; next query resolves 42", "green"),
     ("m", "v", "s", "refresh at 10:02:03"),
     ("n", "s", "s", "new fingerprint: no cache entry of version 41 matches", "green"),
     ("r", "s", "v", "counts without M&A", dict(hl=True)),
     ("n", "s", "s", "event lost? scope entries expire after 60 s", "amber")])

seq("seq-live",
    [("pm", "PM (viewer)", "person"), ("wg", "Work graph", "ext"), ("ig", "Ingester", "container"), ("lh", "Live hub", "container"), ("q", "Query service", "container")],
    [("m", "pm", "wg", "mark task done: commit at binlog position 9,001"),
     ("r", "wg", "pm", "200, position 9,001"),
     ("m", "wg", "ig", "row change via Kafka", dict(kind="async")),
     ("n", "ig", "ig", "insert rows; project p5 epoch = 9,001", "blue"),
     ("m", "ig", "lh", "epoch(p5) = 9,001", dict(kind="async")),
     ("m", "lh", "pm", "dirty: p5, 9,001", dict(kind="async")),
     ("m", "pm", "q", "query, min_epoch 9,001"),
     ("r", "q", "pm", "the chart, as of 9,001: the task is done", dict(hl=True))], width=1640)

seq("seq-agent",
    [("v", "VP (viewer)", "person"), ("a", "Chart assistant", "container"), ("q", "Query service", "container"), ("m", "LLM", "ext")],
    [("m", "v", "a", "'overdue Q4 launch tasks by department'"),
     ("m", "a", "q", "catalog for this viewer"),
     ("r", "q", "a", "fields, projects, metrics the VP may use"),
     ("m", "a", "m", "prompt + catalog, output schema = spec"),
     ("r", "m", "a", "spec JSON: filter, group_by, metric"),
     ("m", "a", "q", "validate, then query as the VP"),
     ("r", "q", "v", "chart + the spec as editable chips", dict(hl=True))])


# ═════════ figures ═════════
def tension():
    """One shared dashboard, two viewers, two correct numbers."""
    p = [T(40, 50, "The same dashboard URL, Monday 9:00: two VPs, two different numbers, both correct", 28, INK, 800)]
    cols = [("VP A", "member of the private M&A project", "214", "overdue tasks", BLUE, "#e8f0fe"),
            ("VP B", "not a member", "200", "overdue tasks", GREEN, "#e6f4ea"),
            ("If cached per chart", "B is served A's result", "214", "14 tasks B may not see, and their labels", RED, "#fce8e6")]
    for i, (who, note, n, unit, col, fill) in enumerate(cols):
        x = 60 + i * 510
        p += [R(x, 100, 470, 280, fill, col, rx=14), T(x + 24, 150, who, 30, col, 800), T(x + 24, 192, note, 22, INK, 500),
              T(x + 24, 270, n, 64, INK, 800)]
        words, line, ys = unit.split(), "", 320
        for w_ in words:
            if len(line) + len(w_) > 34: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 28
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
    p += [L(60, 430, 1540, 430, GREY, 3),
          T(60, 470, "A count, a group label and a drill-down are all data: each must be computed inside the viewer's scope", 24, INK, 700)]
    (OUT / "tension.svg").write_text(svgdoc(1600, 500, "".join(p)))


tension()
budget_bar(OUT / "budget.svg", [("binlog + CDC", 0.6, "edge"), ("Kafka + ingester batch", 1.2, "service"),
                                ("insert visible", 0.5, "data"), ("signal + refetch", 1.1, "cache")],
           total=5, unit="s", title="From a task edit to an open project chart, worst case (initial target 5 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
