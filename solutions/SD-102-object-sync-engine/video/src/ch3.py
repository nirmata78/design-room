from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished protocol and finished tables. I'll walk each requirement as a journey, let the messages fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known where; that decides the contract."])

# ── FR1 · open a view ──
stage("3.1 · journey for FR1", "A member opens a board: what is known, and where", "j-open", [
 "C: FR1 first: a member opens the board of project five.", P,
 "C: What does the client know? Who the member is, from their token, the view they asked for, and the rows it already has on disk from last time.", P,
 f"C: So it draws from disk at once. No network at all. That's {ps('L2')}.", P,
 "C: Then it subscribes: the board of project p5.", P,
 "C: What does the server know that the client doesn't? What this member may see. That can never be decided on the device.", P,
 "C: It runs the projection, inside that scope.", P,
 "C: Two thousand rows come back, each with its version.", P,
 "C: It sends only the rows the client lacks or has stale, with the sequence number they are as of.", P,
 "C: The client writes them to disk, and the view re-renders only the keys that changed."],
 cap="Journey FR1: draw from disk, then subscribe; the server decides scope and sends what is missing")

api_build("3.1 · API for FR1", "WS /v1/sync: subscribe, one field at a time", "WS /v1/sync", [
  ("WS /v1/sync    (one socket per client)\nAuthorization: Bearer <member>", ("FR1", "S1")),
  ('{"op": "subscribe", "sub": 7,', ("FR1",)),
  (' "query": "project_board",', ("FR1",)),
  (' "args": {"project": "p5"}}', ("FR1",)),
  ('{"op": "rows", "sub": 7, "seq": 9000,', ("FR1", "L1")),
  (' "put": [{"id": "t-77", "v": 8990, …}]}', ("FR1", "S2"))], [
 "C: The contract falls out of the journey, field by field.", P,
 f"C: One WebSocket per client, not per view: half a second for everyone else's edits needs a connection that's already open. The member comes from the token on the upgrade, never from a message, so no client can subscribe as someone else. {ps('S1')} starts there.", P,
 "C: Subscribe, with a subscription number the client picks, so later frames can say which view they're for.", P,
 "C: The query is a name: project board. A projection a product team declared, not SQL. The client can't ask for a table.", P,
 "C: And its arguments: project p5.", P,
 f"C: The answer: rows for subscription seven, as of sequence nine thousand. That number is how a client will later say where it is, for {ps('L1')} and offline catch-up.", P,
 f"C: And put: the objects, each with its version. The version is what makes a repeated message harmless and lets every copy converge: {ps('S2')}."])

S(plain("3.1 · the field audit", "What is not in the protocol, and why I say it out loud", cards(
  ("red", "SQL or a table name", "The client names a projection. Only the server compiles queries, and only inside a scope."),
  ("red", "a page size or a sort order", "The client holds the rows and sorts locally; the server sends what is in the set, once."),
  ("red", "user_id in a message", "The member comes from the token. A field would let a client ask as someone else."),
  ("red", "the whole result on each change", "Chapter two: 2 MB against 100 bytes. Rows carry versions so the server can send the difference."), cols=2)), [
 "C: And what I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: SQL, or a table name. The client names a projection; the server compiles it, inside a scope.", P,
 "C: A page size or a sort order. The client holds the rows and sorts them itself; the server sends each object once.", P,
 "C: A user ID in a message. The member comes from the token.", P,
 "C: And the whole result on each change. Chapter two priced that: two megabytes against a hundred bytes.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

# ── FR2 · edit ──
stage("3.1 · journey for FR2", "A member edits: local first, then the server's order", "j-edit", [
 "C: FR2, an edit.", P,
 "C: The member sets task seventy-seven to done.", P,
 "C: The client applies it locally and queues mutation forty-two. On screen in one frame.", P,
 "C: It pushes the mutation, on the same socket: client c-nine-f, mutation forty-two, set status.", P,
 "C: The server runs set status as one transaction,", P,
 "C: which commits at sequence nine thousand and one.", P,
 "C: The acknowledgement says: the last mutation applied from this client is forty-two.", P,
 "C: And forty-two leaves the queue."],
 cap="Journey FR2: applied locally, pushed by name, committed in the server's order, acknowledged by number")

api_build("3.1 · API for FR2", "push: a named mutation, numbered by the client", "push", [
  ('{"op": "push", "client": "c-9f",', ("FR2", "S2")),
  (' "mutations": [{"id": 42,', ("S2",)),
  ('   "name": "setStatus",', ("FR2",)),
  ('   "args": {"task": "t-77",', ("FR2",)),
  ('            "status": "done"}}]}', ("FR2",)),
  ('{"op": "ack", "last_mutation": 42}', ("S2",))], [
 "C: The contract.", P,
 "C: Push, on the same socket, because the order of one client's mutations matters, with the client's ID: one per device and app install.", P,
 f"C: A mutation number that only goes up, per client. Resent after a reconnect, the server sees forty-two again and knows it's done. That's {ps('S2')}: applied once.", P,
 "C: The mutation's name: set status. A named operation, not a row: the server re-runs it against the current state, which is what makes rebase possible later.", P,
 "C: And its arguments: the task,", P,
 "C: and the new status. Creating a task would carry an ID the client minted itself, so an object made offline can be referred to before the server has seen it.", P,
 "C: The acknowledgement is one number, the last mutation applied. No per-mutation receipts, no client timestamp: clocks on phones lie, and the server's order is the order."])

# ── FR3 · live ──
stage("3.1 · journey for FR3", "A colleague's commit reaches an open board", "j-live", [
 "C: FR3, live updates, from the other side.", P,
 "C: Task seventy-seven is committed at nine thousand and one.", P,
 "C: The row change goes into workspace w-one's feed, in order.", P,
 "C: The sync server reads w-one's feed.", P,
 "C: It knows who holds task seventy-seven: subscription seven on the colleague's phone, at version eight nine nine oh.", P,
 "C: So it sends a delta: subscription seven, sequence nine thousand and one, status is done.", P,
 "C: The phone patches the row and re-renders: about four tenths of a second after the tap."],
 cap="Journey FR3: the feed in commit order; the server knows which session holds the object, and at which version")

api_build("3.1 · API for FR3", "delta: a patch, never the whole result", "delta", [
  ('{"op": "delta", "sub": 7, "seq": 9001,', ("FR3", "L1")),
  (' "patch": [{"id": "t-77", "v": 9001,', ("FR3", "S2")),
  ('   "set": {"status": "done"}}]}', ("FR3",))], [
 "C: The frame.", P,
 "C: Delta, for subscription seven, at sequence nine thousand and one. The client's cursor moves to that number.", P,
 "C: Patch: the object and its new version. If the client already has nine thousand and one, it ignores it.", P,
 "C: And set: only the fields that changed. One field, a hundred bytes."])

# ── FR4 · reconnect ──
stage("3.1 · journey for FR4", "A phone comes back after days", "j-reconnect", [
 "C: FR4, offline and back.", P,
 "C: The phone knows its cursor, eight nine nine oh, and that mutations forty-three to forty-seven were never acknowledged.", P,
 "C: The first frame on a new socket is hello, with the client ID and the cursor.", P,
 "C: The server reads w-one after eight nine nine oh,", P,
 "C: and sends the missed patches, in order. The cursor moves to nine thousand four hundred.", P,
 "C: The phone pushes forty-three to forty-seven again: it can't know which ones arrived before the connection dropped.", P,
 "C: Acknowledged up to forty-seven, each one applied exactly once."],
 cap="Journey FR4: hello with a cursor; missed patches in order; pending mutations re-sent and applied once")

api_build("3.1 · API for FR4", "hello: where I am, before anything else", "hello", [
  ('{"op": "hello", "client": "c-9f",', ("FR4", "S2")),
  (' "cursor": 8990}', ("FR4",))], [
 "C: The contract is small.", P,
 "C: Hello, with the client ID, so the server can find this client's last applied mutation.", P,
 "C: And the cursor. Not a list of every object and its version: the cursor says all of that in eight bytes, as long as the log still covers it. How long that is was in chapter two's summary: seven days."])

# ── FR5 · search ──
stage("3.1 · journey for FR5", "Search what is not on the device", "j-search", [
 "C: FR5, search.", P,
 "C: The client knows the text, vendor contract, and that it holds forty thousand of five million objects.", P,
 "C: So it asks the search service, over HTTPS.", P,
 "C: Twelve hits: IDs and titles, inside the member's scope.", P,
 "C: The member opens one: the client subscribes to that task,", P,
 "C: and from then on it's live like any other row."],
 cap="Journey FR5: the server-side escape hatch, then an ordinary subscription")

api_build("3.1 · API for FR5", "GET /v1/search: ids and titles, not rows", "GET /v1/search", [
  ("GET /v1/search?ws=w1&q=vendor+contract", ("FR5",)),
  ('{"hits": [{"id": "t-9", "title": "…"}]}', ("FR5", "S1"))], [
 "C: The contract.", P,
 "C: GET search, with the workspace and the text. A plain request: it's a question, not a stream.", P,
 f"C: Hits: IDs and titles, filtered by the same scope. A title is data, so {ps('S1')} applies here too. Never the rows: those come through a subscription, so they can be kept live and taken away."])

S(plain("3.1 · every interface", "Five messages and one request, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>subscribe</code> → <code>rows</code>", "FR1", "a named projection; the member from the token; versions; <code>seq</code>"],
  ["<code>push</code> → <code>ack</code>", "FR2", "a mutation by name and number; one <code>last_mutation</code>"],
  ["<code>delta</code>", "FR3", "changed fields with the object's new version"],
  ["<code>hello</code>", "FR4", "the cursor: everything after N"],
  ["<code>GET /v1/search</code>", "FR5", "ids and titles in scope; rows only by subscribing"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", P,
 "C: Subscribe and rows, for reading: a named projection, versions and a sequence.", P,
 "C: Push and ack, for editing: a mutation by name and number, acknowledged by one number.", P,
 "C: Delta, for live updates: changed fields with the new version.", P,
 "C: Hello, for offline: the cursor.", P,
 "C: And search, the one plain request: IDs in scope, rows only by subscribing."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Three entities, two relationships, one protected path", "erd-concept", [
 "C: The journeys talk about three things. Identity only, for now.", P,
 "C: A task, with its ID.", P,
 "C: A project, with its ID and its visibility: the whole workspace, a team, or private.", P,
 "C: A task is homed in projects, many to many. One task can live in several projects at once.", P,
 "C: A member.", P,
 "C: Members belong to projects, also many to many. Membership is what makes a private project visible.", P,
 "C: And the note: a task reaches a member through any of its homes. Lose every path, and it must leave the device. That path is the revocation property; the whole design protects it."],
 cap="Conceptual model (Chen): TASK homed in PROJECT (N:M); MEMBER belongs to PROJECT (N:M)")

S(plain("3.2 · naming and boundaries", "“Object” is three things, in three places", table(["Part", "Changes", "Owner and store", "Holds"], [
  ["<b>the row</b>: the truth", "by mutators, in transactions", "the server; PostgreSQL", "current state"],
  ["<b>the change</b>: what happened, in order", "appended, never rewritten", "the server; the change log", "after-image, sequence"],
  ["<b>the copy</b>: what a device has", "patched, rebased, evicted", "the device; IndexedDB or SQLite", "a version, maybe an overlay"]], "bt sm") +
  line("And “subscription”, not “query result”: the server keeps which objects each session holds, not the answer.", "a")), [
 "C: Before any table, a naming question. Object is really three things, in three places.", P,
 "C: The row: the truth, changed only by mutators, in transactions, in PostgreSQL.", P,
 "C: The change: what happened, in order. Appended, never rewritten. It carries the after-image and the sequence number.", P,
 "C: The copy: what a device has. Patched, rebased and sometimes evicted. It has a version, and maybe pending edits on top.", P,
 "C: And one name I'd defend: subscription, not query result. The server keeps which objects each session holds, with their versions, not the answer. Two overlapping views share one held object."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: one physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · task", "workspace and task: one order, ids minted on the client", "erd-3a", [
 "C: The server tables first, from the FR2 and FR3 journeys.", P,
 "C: Workspace, with a sequence. Every transaction in the workspace takes the next number: that's the one order a cursor follows.", P,
 "C: Task: identity is the workspace and a task ID. The ID is a ULID minted on the client, so a task created offline can be referred to before the server has seen it, and two devices never collide.", P,
 "C: The fields the journeys edit: title, status, assignee.", P,
 "C: And a version: the workspace sequence at the commit that last wrote the row. A replayed change never moves a copy backwards."],
 cap="Physical model, step 1: workspace sequence; task with a client-minted ID and a version")

stage("3.3 · physical · homes and access", "task_home, project and member, beside task", "erd-3b", [
 "C: Now everything access needs, on the same picture.", P,
 "C: Task home: workspace, project, task. A task in three projects is three rows here. This is the table the design hinges on: reach is a path through it.", P,
 "C: Project, with its visibility.", P,
 "C: And member: project and user. Access is data, a row like any other, so a change to it travels through the same feed, in the same order as the tasks it governs."],
 cap="Physical model, step 2: task_home, project visibility, member")

stage("3.3 · physical · copies and fingerprints", "On the device and in the server's memory", "erd-3c", [
 "C: And the two places a copy lives.", P,
 "C: On the device: local row, the object's ID, its version and its data.", P,
 "C: Local meta, with the cursor: the last sequence this device has, for FR4.", P,
 "C: And on the sync server, in memory: session object. Which session holds which object, at which version. Those are the fingerprints chapter two sized at four gigabytes a server."],
 cap="Physical model, step 3: local_row and local_meta on the device; session_object in the server's memory")

S(dia("3.3 · a copy's lifecycle", "What the FRs need a device's copy to be", "state-object-v1",
      cap="The lifecycle of an object on a device: absent, synced at a version, pending local edits"), [
 "C: The lifecycle of one object on a device, from the requirements alone.", P,
 "C: It starts absent.", "[+2]",
 "C: A put makes it synced, at the server's version.", "[+2]",
 "C: A local edit makes it pending: the version, plus edits on top.", P,
 "C: An acknowledgement, after the rebase, makes it synced again.", P,
 "C: And a delete makes it absent.",
 "N: Notice what isn't here: no eviction, no rejected edit, no schema version. Each answers a failure we haven't met yet. They arrive in the challenge that needs them."])
