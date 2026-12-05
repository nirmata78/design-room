from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and finished tables. I'll walk each requirement as a journey, let the endpoint fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known at each step; that decides the contract."])

# ── FR2 · view a chart (the core one, first) ──
stage("3.1 · journey for FR2", "A viewer opens a dashboard: what is known, and what must happen", "j-view", [
 "C: FR2 first, the core one. A viewer opens a dashboard.", P,
 "C: What does the client know? Who the viewer is, from their token. And the dashboard's eight chart specs. Nothing about what the viewer may see; the client must never decide that.", P,
 "C: So it sends one request per chart, with that chart's spec.", P,
 "C: The API asks the permission service what this viewer may see.", P,
 "C: Their teams and their private projects.", P,
 "C: It runs one statement on the copy: the spec, inside that scope.", P,
 "C: Grouped rows come back.", P,
 f"C: And each chart paints as its answer lands, with the position of the data it was computed from. One slow chart never holds up seven fast ones: that's {ps('L2')}."],
 cap="Journey FR2: one request per chart; the API resolves the scope; the copy answers")

api_build("3.1 · API for FR2", "POST /v1/charts:query, one field at a time", "POST /v1/charts:query", [
  ("POST /v1/charts:query\nAuthorization: Bearer <viewer>", ("FR2", "S1")),
  ('{"spec": {"entity": "task",', ("FR2",)),
  ('  "filter": [["due_on", "<", "today"]],', ("FR2",)),
  ('  "group_by": ["field:1207"],', ("FR2",)),
  ('  "metric": "count"}}', ("FR2",)),
  ('HTTP/1.1 200 OK\nETag: "c9f…"', ("L2",)),
  ('{"rows": [["Eng", 120], …],', ("FR2",)),
  (' "as_of": 88410}', ("L1",))], [
 "C: Now the endpoint falls out of the journey, field by field.", P,
 f"C: POST v1 charts query. A POST, because the spec is a document, not a URL. The viewer comes from the Authorization header, never from the body: the scope is derived from who is calling, so no caller can ask as someone else. That's {ps('S1')}.", P,
 "C: The spec. First the entity: tasks here; projects or goals elsewhere.", P,
 "C: Filters: due before today. Today in the viewer's time zone, from their profile.", P,
 "C: The group-by, and it names a custom field by its ID, twelve-oh-seven, never by its display name. Renaming the department field breaks nothing.", P,
 "C: And the metric: count.", P,
 f"C: The answer is a synchronous two hundred: the eight-hundred-millisecond target fits inside a request. With an ETag, so a phone reopening the dashboard can get a three-oh-four and draw from its copy. That's {ps('L2')} again.", P,
 "C: The rows, already grouped. Never task data: the chart is the answer.", P,
 f"C: And as-of: the position in the change log this answer was computed at. It's how a chart can say how fresh it is, for {ps('L1')}."])

S(plain("3.1 · the field audit", "What is not in the spec, and why I say it out loud", cards(
  ("red", "chart type, colours, axes", "How to draw is the client's business: a phone, the web and a widget draw the same rows differently."),
  ("red", "user_id in the body", "The viewer comes from the token. A body field would let a caller ask as someone else."),
  ("red", "SQL, or a table name", "Never: the spec is data. Only the engine writes SQL, and only inside a scope."),
  ("red", "a field's display name", "Names change and collide; IDs don't. The catalog maps names to IDs for the builder."), cols=2)), [
 "C: And the fields I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: Chart type, colours and axes. How to draw is the client's business: a phone, the web and an embedded widget draw the same rows differently. The spec says what to measure, never how to draw it.", P,
 "C: A user ID in the body. The viewer comes from the token.", P,
 "C: SQL, or a table name. Never. The spec is data; only the engine writes SQL, and only inside a scope.", P,
 "C: A field's display name. Names change and collide. IDs don't.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

# ── FR4 · history: the same journey with a time axis ──
stage("3.1 · journey for FR4", "A burn-up is a chart with a time axis", "j-history", [
 "C: FR4, history. It's the same journey with one more thing known.", P,
 "C: The client knows the same spec, plus a time axis: daily, since the first of June.", P,
 "C: It sends the spec with a range.", P,
 "C: The API asks the copy, for each day, how many tasks were open on that day, inside the scope.", P,
 "C: One row per day comes back.", P,
 "C: And the burn-up is drawn. A history chart is just a chart: same endpoint, same scope, same engine."],
 cap="Journey FR4: the same query with a range; one row per day")

api_build("3.1 · API for FR4", "The same endpoint, plus a range", "POST /v1/charts:query", [
  ('{"spec": {"entity": "task", …,', (), "old"),
  ('  "range": {"from": "2026-06-01",', ("FR4",)),
  ('            "step": "day"}}}', ("FR4",)),
  ('{"rows": [["2026-06-01", 412], …],', (), "old")], [
 "C: The contract changes by one field.", P,
 "C: A range, with where it starts,", P,
 "C: and the step: a row per day. No list of snapshot dates: the step is enough, and the copy can answer any day. How it can is a chapter-two number, and a table later in this chapter."])

# ── FR3 · drill down ──
stage("3.1 · journey for FR3", "A click on a bar asks for the tasks behind it", "j-drill", [
 "C: FR3, drill-down.", P,
 "C: The click knows the chart's spec and the bar that was clicked: engineering.", P,
 "C: It sends the spec and that bucket.", P,
 "C: The API runs the same predicate, listing instead of counting.", P,
 "C: Fifty tasks, sorted by due date,", P,
 "C: and a next page. The list's length must be the bar's number."],
 cap="Journey FR3: the same spec plus the bucket, listing instead of counting")

api_build("3.1 · API for FR3", "POST /v1/charts:drill: the spec and a bucket", "POST /v1/charts:drill", [
  ("POST /v1/charts:drill", ("FR3",)),
  ('{"spec": {…}, "bucket": "Eng",', ("FR3",)),
  (' "page_token": null}', ("FR3",)),
  ('{"tasks": [{"gid": 501, "name": …}],', ("FR3",)),
  (' "next": "p2"}', ("FR3",))], [
 "C: The contract.", P,
 "C: POST v1 charts drill.", P,
 "C: The same spec, and the bucket that was clicked. Not a list of task IDs from the client: the server decides what is in the bar.", P,
 "C: A page token, because a bar can hold forty thousand tasks.", P,
 "C: The tasks: their IDs and names, the minimum to show a list.", P,
 "C: And the next page.",
 "N: Hold on to this one. In challenge three, this contract gets one field more."])

# ── FR1 · save a dashboard ──
stage("3.1 · journey for FR1", "Two people edit the same dashboard", "j-save", [
 "C: FR1, building and saving.", P,
 "C: The editor knows the dashboard, d-twelve, at version seven, and the charts they changed.", P,
 "C: They save the charts and the layout, if it's still version seven.", P,
 "C: The API writes the dashboard object in the work graph, conditional on version seven. Dashboards are work-graph objects, shared like anything else.", P,
 "C: Version eight.", P,
 "C: Saved.", P,
 "C: A second editor still holding version seven gets a conflict, not a silent overwrite of the first one's work."],
 cap="Journey FR1: a conditional save on the dashboard's version")

api_build("3.1 · API for FR1", "PUT /v1/dashboards/{id}, conditional on its version", "PUT /v1/dashboards", [
  ("PUT /v1/dashboards/d-12", ("FR1",)),
  ('If-Match: "v7"', ("FR1",)),
  ('{"charts": [{"spec": {…}}, …],', ("FR1",)),
  (' "layout": [[0, 0, 6, 4], …]}', ("FR1",)),
  ('HTTP/1.1 200 OK\nETag: "v8"', ("FR1",))], [
 "C: The contract.", P,
 "C: PUT the dashboard: the whole document, replaced.", P,
 "C: If-Match on the version, so two editors can't overwrite each other. A stale version gets a four-twelve.", P,
 "C: The charts, each one a spec, exactly the spec the query endpoint takes.", P,
 "C: The layout: where each chart sits.", P,
 "C: And the new version, as an ETag. No owner, no theme: ownership and sharing are the work graph's, and the theme is the client's."])

# ── FR5 · embed ──
stage("3.1 · journey for FR5", "Another team's widget asks what it may chart", "j-embed", [
 "C: FR5: another team's page embeds a widget.", P,
 "C: The widget knows the viewer's token, and that it charts tasks.", P,
 "C: It asks which fields and metrics this viewer may use.", P,
 "C: The API resolves the viewer's scope,", P,
 "C: and answers with fields by ID, with their names and types, and the metrics.", P,
 "C: Then the widget sends a spec through the same query endpoint,", P,
 "C: and draws the rows its own way. No second engine, and no second place that decides permissions."],
 cap="Journey FR5: the catalog first, then the same query endpoint")

api_build("3.1 · API for FR5", "GET /v1/catalog: what this viewer may chart", "GET /v1/catalog", [
  ("GET /v1/catalog?entity=task", ("FR5", "FR1")),
  ('{"fields": [{"id": 1207,', ("FR5",)),
  ('   "name": "Department",', ("FR5",)),
  ('   "type": "enum"}, …],', ("FR5",)),
  (' "metrics": ["count", "sum", "avg"]}', ("FR5", "S1"))], [
 "C: The catalog contract.", P,
 "C: GET v1 catalog, for an entity. The builder in FR1 uses it too.", P,
 "C: Fields, by ID,", P,
 "C: with the name to show,", P,
 "C: and the type, which decides which metrics and filters make sense.", P,
 f"C: And the metrics. All per viewer: a field that only exists in a private project isn't listed for someone outside it. Even a field's name is data, so {ps('S1')} starts here."])

S(plain("3.1 · every interface", "Four contracts, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>POST /v1/charts:query</code>", "FR2, FR4, FR5", "the spec; the viewer from the token; <code>as_of</code>; <code>ETag</code>"],
  ["<code>POST /v1/charts:drill</code>", "FR3", "the same spec plus the bucket: the server decides what is in a bar"],
  ["<code>PUT /v1/dashboards/{id}</code>", "FR1", "<code>If-Match</code> on the version: no silent overwrite"],
  ["<code>GET /v1/catalog</code>", "FR1, FR5", "fields by ID, per viewer: a field's name is data too"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", P,
 "C: The query, for viewing, history and embedding: a spec, the viewer from the token, and the data's position.", P,
 "C: The drill-down, for FR3: the same spec plus a bucket.", P,
 "C: The dashboard save, for FR1, conditional on its version.", P,
 "C: And the catalog, for the builder and for embedding teams, per viewer."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Three entities, two relationships, one protected cardinality", "erd-concept", [
 "C: The journeys talk about three things. Identity only, for now.", P,
 "C: A task, identified by its global ID.", P,
 "C: A project, with its ID and its visibility: the whole organisation, a team, or private.", P,
 "C: A task is in projects. And read the cardinality: many to many. One task can live in several projects at once. That's multi-homing.", P,
 "C: A viewer.", P,
 "C: Projects are visible to viewers, also many to many: through the organisation, a team, or membership.", P,
 "C: And the note: a task in many projects is counted once in every chart. That cardinality is the chart-equals-list property. The visibility line is the other property. The whole design protects these two lines."],
 cap="Conceptual model (Chen): TASK in PROJECT (N:M); PROJECT visible to VIEWER (N:M)")

S(plain("3.2 · naming and boundaries", "“Task” is three things, in three places", table(["Part", "Changes", "Owner and store", "Here?"], [
  ["<b>the work-graph task</b>: the object people edit", "5 k/s, transactional", "the work graph; MySQL", "out: we never query it"],
  ["<b><code>task</code></b>: our latest copy", "replaced by a newer version", "us; the columnar store", "<b>yes</b>"],
  ["<b><code>task_interval</code></b>: what it was, when", "appended, never rewritten", "us; the columnar store", "<b>yes</b>"]], "bt sm") +
  line("And <code>membership</code>, not <code>project_id</code> on the task: a column can hold one home; a task has several.", "a")), [
 "C: Before any table, a naming question. Task is really three things, in three places.", P,
 "C: The work-graph task: the object people edit, five thousand changes a second, owned by the work graph. We never query it for a chart.", P,
 "C: Task, in our copy: the latest version of each one. A newer version replaces an older one.", P,
 "C: And task interval: what it was, and from when to when. Appended, never rewritten. Different access pattern, so its own name and its own table.", P,
 "C: And one name I'd defend: membership, not a project ID on the task. A column can hold one home. A task has several."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: one physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · task", "task: one row per task, sorted by organisation", "erd-3a", [
 "C: The task table, from the FR2 journey. All of this lives in the column store.", P,
 "C: Its identity: organisation first, then the task's global ID. Organisation first is the sort key from the background slides: a query only reads its own organisation's rows.", P,
 "C: What the FR2 filters test: completed, the due date, the assignee. Overdue is not a column; it's due before today, computed at query time.", P,
 "C: And a version: the binlog position of the change that wrote this row. A newer version replaces an older one, so a replayed change rewrites the same row instead of adding a second."],
 cap="Physical model, step 1: task (identity by org, the FR2 fields, the version)")

stage("3.3 · physical · homes, visibility, fields", "membership, project and field_value, beside task", "erd-3b", [
 "C: Now everything a filter or a scope needs, on the same picture.", P,
 "C: Membership: organisation, project, task. A task in three projects is three rows here and one row in task. That split is the many-to-many from three point two.", P,
 "C: Project, with its visibility, org, team or private, and its team. That's exactly what a viewer's scope will test.", P,
 "C: And field value: a custom field's ID, the task, and a typed value. Thirty billion of them. Group-by field twelve-oh-seven reads this table, by ID, never by name."],
 cap="Physical model, step 2: membership, project visibility, field values by ID")

stage("3.3 · physical · history", "task_interval: one row per change, valid from and to", "erd-3c", [
 "C: And the history chapter two sized.", P,
 "C: Task interval: the task, valid from, valid to, and the state in between. One row per change, seventy-two billion rows, not three point seven trillion. Open on a given day means valid-from at or before it and valid-to after it."],
 cap="Physical model, step 3: task_interval, for FR4")

S(dia("3.3 · the task's lifecycle", "What the FRs need a task's state to be", "state-task-v1",
      cap="The task lifecycle the charts need: incomplete, completed, deleted; overdue is computed, not stored"), [
 "C: The lifecycle the charts need, from the requirements alone.", P,
 "C: A task starts incomplete: it counts as open.", "[+2]",
 "C: Completing it sets completed.", P,
 "C: Reopening it goes back.", "[+2]",
 "C: And deleting it removes it from every chart.",
 "N: Notice what isn't here: no scope version, no cached result, no epoch. Each answers a failure we haven't met yet. They arrive in the challenge that needs them."])
