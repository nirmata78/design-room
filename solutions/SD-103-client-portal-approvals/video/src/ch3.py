from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns, one step at a time", [
 "C: Chapter three. I won't write a finished API and finished tables. I'll walk each requirement as a journey, let the requests fall out of it, and add each field only when something needs it. Then the entities, their names, and the columns, one group at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per functional requirement. Watch what is known where; that decides the contract."])

# ── FR1 · share ──
stage("3.1 · journey for FR1", "The agency shares a project: a policy, not a copy", "j-share", [
 "C: FR1 first: the agency shares the Acme rebrand project with Acme's portal.", P,
 "C: What does the member know? The project, the client, and what they want Acme to see.", P,
 "C: They share the project to portal p-acme.", P,
 "C: The API knows the agency and the project's fields.", P,
 "C: It writes one policy row: the project, which tasks, and an allow-list of fields.", P,
 "C: Saved. Nothing is copied: the policy is the only new thing.", P,
 "C: And the member gets a preview: this is what Acme will see. That preview is the same code path the client uses, which is the cheapest leak test there is."],
 cap="Journey FR1: one policy row; nothing is copied; the preview is the client's own view")

api_build("3.1 · API for FR1", "PUT a share policy, one field at a time", "PUT /v1/portals/{p}/shares/{project}", [
  ("PUT /v1/portals/p-acme/shares/acme\nAuthorization: Bearer <member>", ("FR1",)),
  ('{"tasks": "all" | {"tag": "client"},', ("FR1",)),
  (' "fields": ["title", "status", "due",', ("FR1", "S1")),
  ('  "cf:brand_colour", "cf:phase"]}', ("FR1", "S1"))], [
 "C: The contract falls out of the journey.", P,
 "C: PUT a share: portal and project in the path, so the call states the whole policy for that pair and can be repeated safely. An agency member's token; a guest can never call it.", P,
 "C: Which tasks: all of them, or those with a tag.", P,
 f"C: Fields: an allow-list, never a deny-list. Title, status, due date,", P,
 f"C: and the two custom fields the agency chose. A field added to the product next year is invisible until someone adds it here. That default is {ps('S1')}."])

# ── FR2 · follow ──
stage("3.1 · journey for FR2", "The client opens the portal", "j-follow", [
 "C: FR2: the client follows progress.", P,
 "C: The client's browser knows one thing: a guest session for portal p-acme.", P,
 "C: It asks for the tasks of p-acme.", P,
 "C: The portal API knows which portals this guest belongs to.", P,
 "C: It reads the shared tasks of p-acme,", P,
 "C: sixty tasks, as stored,", P,
 "C: and returns the title, status, due date and shared fields.", P,
 "C: In version one, the browser simply asks again every five seconds."],
 cap="Journey FR2: a guest session, the portal's shared tasks, and (in V1) a poll")

api_build("3.1 · API for FR2", "GET the portal's tasks: only what the policy allows", "GET /v1/portal/{p}/tasks", [
  ("GET /v1/portal/p-acme/tasks\nAuthorization: Guest <session>", ("FR2", "S1", "S3")),
  ('{"tasks": [{"id": "t-41",', ("FR2",)),
  ('  "title": "New logo",', ("FR2",)),
  ('  "status": "in_review", "due": "12-20",', ("FR2",)),
  ('  "fields": {"brand_colour": "teal"}}],', ("FR2", "S1")),
  (' "cursor": "c-88410"}', ("L1",))], [
 "C: The contract.", P,
 f"C: GET the portal's tasks, with a guest session: a different kind of token, on a different host. That's where {ps('S1')} and {ps('S3')} start.", P,
 "C: Each task: an ID,", P,
 "C: a title,", P,
 "C: a status and a due date,", P,
 "C: and only the shared fields, by name, never by internal field ID.", P,
 f"C: And a cursor, so a live feed can later continue from here, for {ps('L1')}. What's cut: assignee names, internal IDs of people, created-by. A client sees agency people as a role, unless the agency shares them."])

# ── FR3 · comment ──
stage("3.1 · journey for FR3", "Two comments, two visibilities, chosen at write time", "j-comment", [
 "C: FR3: comments, from both sides.", P,
 "C: The member writes on task forty-one: client is slow to pay.", P,
 "C: They didn't choose a visibility, so it's internal, by default.", P,
 "C: Stored as comment c-seven, internal.", P,
 "C: Ana, at the client, comments: the colour looks off.", P,
 "C: A guest's comment is always client-visible: the client wrote it.", P,
 "C: Stored as c-eight, client."],
 cap="Journey FR3: visibility is a column decided when the comment is written, internal by default")

api_build("3.1 · API for FR3", "POST a comment: visibility is part of the write", "POST /v1/tasks/{t}/comments", [
  ("POST /v1/tasks/t-41/comments", ("FR3",)),
  ('{"body": "Colour v2 attached",', ("FR3",)),
  (' "visibility": "client",', ("FR3", "S1")),
  (' "client_mutation_id": "m-5f2"}', ("FR3",))], [
 "C: The contract.", P,
 "C: POST a comment on the task.", P,
 "C: The body.", P,
 f"C: Visibility, part of the write, defaulting to internal for agency authors. Not a hide flag set later, because later is after the email went out. {ps('S1')} again.", P,
 "C: And a client mutation ID, so a retry from a phone doesn't post the same comment twice."])

# ── FR4 · approve ──
stage("3.1 · journey for FR4", "The client approves what is on the screen", "j-approve", [
 "C: FR4, the approval.", P,
 "C: The client's screen knows the deliverable, d-nine, the version, two, and its hash, nine f three c.", P,
 "C: It sends: approve d-nine at nine f three c, with an idempotency key.", P,
 "C: The portal API knows which version of d-nine is current.", P,
 "C: It inserts a decision: version two, Ana, approved, ten fourteen.", P,
 "C: Decision number three thousand one hundred and twenty,", P,
 "C: returned to Ana as her receipt."],
 cap="Journey FR4: the screen sends the hash of what it shows; the server records a decision row")

api_build("3.1 · API for FR4", "POST a decision on a version, never on a task", "POST /v1/deliverables/{d}/decisions", [
  ("POST /v1/deliverables/d-9/decisions\nIdempotency-Key: k-51", ("FR4", "S2")),
  ('{"decision": "approved",', ("FR4",)),
  (' "version_hash": "sha256:9f3c…",', ("S2",)),
  (' "note": "Approved for print"}', ("FR4",)),
  ('201 {"decision_id": 3120, "version": "v2"}', ("FR4", "S2"))], [
 "C: The contract.", P,
 f"C: POST a decision on a deliverable, with an idempotency key: a double click or a retry records one decision. {ps('S2')} starts here.", P,
 "C: The decision: approved, or else changes requested.", P,
 "C: The version hash: what was on the screen. Not approve latest. The client approves bytes, not a name.", P,
 "C: An optional note.", P,
 "C: And the response: a decision ID, the version, the time. The receipt."])

# ── FR5 · files ──
stage("3.1 · journey for FR5", "A file goes up (in V1, through us)", "j-file", [
 "C: FR5, files.", P,
 "C: The client knows the file: brief dot PDF, eight megabytes, and its SHA two fifty-six.", P,
 "C: In version one it uploads the bytes to the portal API in the request body.", P,
 "C: The API writes them to the file store.", P,
 "C: Stored.", P,
 "C: File f-seventy-seven, on task forty-one."],
 cap="Journey FR5 in V1: the bytes pass through the portal API")

api_build("3.1 · API for FR5", "POST a file: metadata first", "POST /v1/files", [
  ("POST /v1/files", ("FR5",)),
  ('{"task": "t-41", "name": "brief.pdf",', ("FR5",)),
  (' "size": 8388608, "sha256": "4c1d…"}', ("FR5", "S2"))], [
 "C: The contract, metadata first.", P,
 "C: POST a file,", P,
 "C: on a task, with its name,", P,
 f"C: its size and its hash. The hash is what a deliverable version is later identified by, which ties FR5 to {ps('S2')}. In V1 the bytes follow in the same request. Challenge four will change that."])

S(plain("3.1 · the field audit", "What is not in the contracts, and why I say it out loud", cards(
  ("red", "internal field IDs and people's IDs", "Fields by shared name; people as a role unless shared. An ID is a handle on something the client can't see."),
  ("red", "“approve latest”", "A decision names bytes. “Latest” is whatever the deliverable became after the click."),
  ("red", "a hide flag on comments", "Visibility is decided at write time; hiding later is after the notification went out."),
  ("red", "updated_at of the canonical row", "It moves on internal edits. The client gets a projected timestamp: challenge five."), cols=2)), [
 "C: And what I'm leaving out, said aloud, because an interviewer will ask.", P,
 "C: Internal field IDs and people's IDs. Fields go out by their shared name; people as a role. An ID is a handle on something the client can't see.", P,
 "C: Approve latest. A decision names bytes; latest is whatever the deliverable became after the click.", P,
 "C: A hide flag on comments. Visibility is decided when the comment is written; hiding it later is after the email went out.", P,
 "C: And the canonical updated at. It moves on internal edits. The client will get a projected timestamp, in challenge five.",
 "N: A field with no requirement behind it is a question the interviewer gets to ask you. Cut it first."])

S(plain("3.1 · every interface", "Five calls, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>PUT …/shares/{project}</code>", "FR1", "an allow-list of fields; agency token only"],
  ["<code>GET /v1/portal/{p}/tasks</code>", "FR2", "a guest session; shared fields by name; a cursor"],
  ["<code>POST …/comments</code>", "FR3", "visibility at write time, internal by default"],
  ["<code>POST …/decisions</code>", "FR4", "the version hash; an idempotency key"],
  ["<code>POST /v1/files</code>", "FR5", "size and sha256 first"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", P,
 "C: Share: an allow-list of fields, agency tokens only.", P,
 "C: Follow: a guest session, shared fields by name, a cursor.", P,
 "C: Comment: visibility at write time, internal by default.", P,
 "C: Decide: the version hash and an idempotency key.", P,
 "C: Files: size and hash first."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: which things the journeys talk about, how they relate, and why each is called what it is."])

stage("3.2 · conceptual model", "Guests, portals, tasks and versions", "erd-concept", [
 "C: The journeys talk about four things. Identity only, for now.", P,
 "C: A guest, a person at the client.", P,
 "C: A portal: one client's window onto one agency.", P,
 "C: Guests are members of portals, many to many. A freelancer can be in two clients' portals of the same agency.", P,
 "C: A task, the agency's canonical object.", P,
 "C: Portals show tasks, many to many. And note: the task is not owned by the portal. It's shown in it.", P,
 "C: A version, identified by its content hash.", P,
 "C: A task has versions: one to many, and a version always belongs to exactly one task.", P,
 "C: And guests decide on versions. Each decision points at exactly one version, never at the task. That cardinality is the property the approval design protects."],
 cap="Conceptual model (Chen): GUEST member of PORTAL; PORTAL shows TASK; TASK has VERSIONs; GUEST decides on a VERSION")

S(plain("3.2 · naming and boundaries", "“The task” is two things; “approval” is not a state", table(["Name", "What it is", "Owner and store", "Changes"], [
  ["<b>the task</b>", "the canonical row: the agency's truth", "work graph; MySQL", "by agency writes"],
  ["<b>the projected task</b>", "what one portal may see of it, computed", "projector; nowhere stored", "when its projection changes"],
  ["<b>a version</b>", "immutable bytes with a hash", "file store + one row", "never; a new one is added"],
  ["<b>a decision</b>", "an event: who, which version, what, when", "the ledger; insert-only", "never; superseded by a newer one"]], "bt sm") +
  line("“Approved” is a fact about a version, read from the ledger, never a field on the task.", "a")), [
 "C: Before any table, the names I'd defend.", P,
 "C: The task is the canonical row, the agency's truth, in MySQL, changed by agency writes.", P,
 "C: The projected task is what one portal may see of it. Computed by the projector, stored nowhere.", P,
 "C: A version is immutable bytes with a hash. It never changes; a new one is added.", P,
 "C: And a decision is an event: who, which version, what, when. Inserted, never changed, only superseded.", P,
 "C: So approved is a fact about a version, read from the ledger. It's never a column on the task."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: one physical model, built a few columns at a time. Each column appears with the reason it exists, and not before."])

stage("3.3 · physical · portals and policy", "portal, portal_share, guest_member", "erd-3a", [
 "C: The tables from FR1 and FR2 first. The task itself lives in the work graph; I only add what the portal needs.", P,
 "C: Portal, with its ID,", P,
 "C: the agency it belongs to, which is also the shard key, and the client.", P,
 "C: Portal share: a portal and a project, and the field allow-list, as JSON. This is the policy row from FR1.", P,
 "C: And guest member: which guest is in which portal. Access is data, so a removal is a row change like any other."],
 cap="Physical model, step 1: portal (sharded by agency), portal_share with the allow-list, guest_member")

stage("3.3 · physical · comments", "comment, with its visibility", "erd-3b", [
 "C: From FR3.", P, "C: Comment, with its ID, the task and the body.", P,
 "C: And visibility, an enumeration, internal by default. One column, decided at write time, read by every projection."],
 cap="Physical model, step 2: comment.visibility")

stage("3.3 · physical · deliverables and decisions", "deliverable, version and the decision ledger", "erd-3c", [
 "C: From FR4 and FR5.", P,
 "C: Deliverable: the thing being approved, on a task.", P,
 "C: Deliverable version: its ID, which deliverable, and the SHA two fifty-six of its bytes. Immutable: no column here is ever updated.", P,
 "C: And decision: an ID, the version it's about, the actor, approved or changes requested, and the time. The table the design hinges on, so it's marked. It's insert-only: the application's database role can insert, and can't update or delete."],
 cap="Physical model, step 3: deliverable, deliverable_version (immutable) and decision (insert-only)")

S(dia("3.3 · a version's lifecycle", "What the FRs need a deliverable version to be", "state-version-v1",
      cap="A deliverable version: draft, in review, then approved or changes requested"), [
 "C: The lifecycle of a deliverable version, from the requirements alone.", P,
 "C: It starts as a draft, visible only to the agency.", "[+2]",
 "C: Requesting approval puts it in review: now the client sees it.", "[+2]",
 "C: Approve makes it approved: a decision row.", "[+2]",
 "C: Request changes makes it changes requested: also a decision row.",
 "N: Notice what isn't here: nothing about a newer version arriving during the review, and nothing about files that aren't scanned yet. Each answers a failure we haven't met. They arrive in the challenge that needs them."])
