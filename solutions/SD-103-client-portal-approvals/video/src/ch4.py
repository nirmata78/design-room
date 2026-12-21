from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. I start with the container view, version one: the simplest thing that works for the happy path. Then the interviewer breaks it, six times, and each fix is a change to this one picture, or a zoom into one of its boxes."])

stage("C4 level 2 · containers", "The simplest design: a separate door for guests", "v1", [
 "C: Version one, in the order a request travels.", P,
 "C: The agency member, using the product as today.", P,
 "C: The work graph API, Java, the agency's existing service for reads and writes.", P,
 "C: The work graph database, MySQL, sharded by agency in the agency's region. The share policy, comments, versions and decisions are new tables in it, from chapter three.", P,
 "C: The client guest.", P,
 "C: The portal API: a separate service on its own hostname, with its own kind of session. Chapter two's first estimate is why it exists from day one: a guest token must open nothing but this. In V1 it calls the work graph API for data, with a guest check, and polls.", P,
 "C: And the file store, object storage, in the agency's region. In V1 the portal API passes the bytes through."],
 vtag="V1", cap="V1: the C4 container view: a separate portal API for guests, in front of the existing work graph API")

stage("Flow · FR2 and FR4 on V1", "A client reads, then approves", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: the agency shares and writes through its API.", P,
 "C: Two: the API writes the database.", P,
 "C: Three: the client's browser calls the portal API with a guest session.", P,
 "C: Four: the portal API calls the work graph API, with a guest check, for the shared tasks, and later records the decision.", P,
 "C: Five: files go through the portal API to the store. FR2, FR4 and FR5, end to end."],
 cap="V1 happy path: agency writes; the portal API reads through the work graph API; files through the portal API")

S(tech(**ST.tech("gw")), ST.say("gw"))

# ───────── Challenge 1 · an internal comment reached the client ─────────
challenge(1, T, "An internal comment reached the client", "A client's developer opens the browser's network tab on the portal and finds a comment that says “client is slow to pay, push the date”. How did it get there?",
          ["N: Challenge one is the crux of this question. Most answers add a check. The grade is for making the leak impossible by construction, on every channel."], crux=True)

stage("Challenge 1 of 6 · the trace", "Hidden on the page, present in the JSON", "seq-c1-leak", [
 "C: Trace what V1 does.", P,
 "C: At ten oh two, an agency member comments on task forty-one: client is slow to pay, push the date.", P,
 "C: It's stored as an internal comment.", P,
 "C: At ten oh three the client opens task forty-one in the portal.", P,
 "C: The portal API calls the work graph API's task endpoint, with the guest check.", P,
 "C: The work graph API returns what that endpoint has always returned: the task, its custom fields, all forty comments.", P,
 "C: The portal page shows twelve client comments. It filters in the template.", P,
 "C: But the JSON carries all forty,", P,
 f"C: and a developer at the client reads it in the network tab. {ps('S1')} broken, with every check passing."],
 q=True, red=True, cap="Challenge 1 trace: the internal API returns the whole task; the filter is on the page, not in the bytes")

stage("Challenge 1 of 6 · the break", "The portal borrows the agency's view of the object", "v1-break", [
 "C: Version one, with the problem marked.", P,
 "C: The portal API asks the work graph API for objects built for the agency,", P,
 "C: and the work graph API decides per endpoint what a guest may see. Every endpoint is a chance to forget."],
 cap="V1: the portal API and the work graph API, where the leak happens")

S(plain("Challenge 1 of 6 · the options", "Four ways to keep internal data in, before picking one", table(["Approach", "Keeps " + pid("S1"), "Fails when"], [
  ["A · filter in the portal's UI (V1)", "no", "the bytes still carry everything"],
  ["B · a portal copy database", "on day one", "runner-up R1: next"],
  ["C · guests in the internal API, a check per endpoint", "while nobody forgets", "runner-up R2"],
  ["D · one projection service, deny by default, every channel through it", "yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Four ways to keep internal data in. Fast on the one that fails on an obvious axis, slow on the two an interviewer would argue for.", P,
 "C: A is V1: filter in the page. The bytes still carry everything.", P,
 "C: B, a separate portal database, holding only what's shared. Correct on day one. Runner-up R1.", P,
 "C: C, keep guests in the internal API and add a guest check to every endpoint. Correct while nobody forgets. Runner-up R2.", P,
 "C: And D, one projection service, deny by default, that every client channel goes through. I won't assert it. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Here's V1, exactly where we left it.", P,
 "C: The portal API is coloured: it would read only from portal tables.", P,
 "C: And so is the database, which would hold a second, portal-only copy of every shared object."],
  how=[
 "C: How it works, step by step.", P,
 "C: The agency edits task forty-one's status and an internal field.", P,
 "C: On each write, the API copies the allowed fields of task forty-one into portal tables.", P,
 "C: The copy holds the title, status, due date, the two shared fields and the client comments.", P,
 "C: The portal reads only the copy.", P,
 "C: Internal data isn't even there to leak. That's the attraction, and it's real."],
  breaks=[
 "C: Where it breaks. On a number, then on correctness.", P,
 "C: At nine on Monday, agencies edit shared tasks three hundred and fifty times a second.", P,
 "C: That's three hundred and fifty copies a second. If one in ten thousand fails, eighteen thousand objects drift each month.", P,
 "C: A stale status: the client chases a task that's already done.", P,
 "C: Then the agency unshares the budget field across sixty thousand tasks.", P,
 "C: Sixty thousand rewrites, and the half not yet done still shows the budget. A drifted copy isn't just stale. It can be a leak. That's chapter two's copy estimate."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: Clients read only allowed data, from a path that never touches the internal view.", P,
 "C: What it adds: one truth. The allow-list is applied on read, from the canonical row, so unsharing a field is one policy change, not sixty thousand rewrites."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, on the same board.", P,
 "C: V1 again.", P,
 "C: The work graph API is coloured: guests would call it directly, and each endpoint would check the guest role."],
  how=[
 "C: How it works.", P,
 "C: Ana has a guest role on the Acme rebrand project.", P,
 "C: She asks for task forty-one.", P,
 "C: The portal sends her to the same API the agency uses, as a guest.", P,
 "C: Each endpoint checks: if this is a guest, strip internal comments and fields.", P,
 f"C: She gets a filtered task. Done carefully, {ps('S1')} holds, and it reuses the permission model everyone already knows."],
  breaks=[
 "C: Where does it break? On the next endpoint.", P,
 "C: Another team ships an activity endpoint for tasks.", P,
 "C: It has no guest check. Nobody on that team knew guests could call it.", P,
 "C: Ana calls the activity of task forty-one,", P,
 "C: and gets every internal comment and field change.", P,
 "C: One point seven million internal comments sit behind whichever check is forgotten first: chapter two's leak estimate. R2 fails because it's allow by default."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: The existing permission model. Memberships still decide which portals a guest is in.", P,
 "C: What it adds: deny by default at one choke point. A guest token is accepted only by the portal API, which reads only through the projector."]))

mech_slide(1, T, "One projection, deny by default, every channel", pid("S1"),
           "A guest token works only on the portal API. Every client output (page, feed, email, export, assistant) asks one projector: allowed fields, client comments, people as roles.",
           "Internal data in a client response; a guest reaching an internal endpoint; copies drifting.",
           "A hop per read; an allow-list to maintain; the projector is the most tested code.", [
 "C: Now the mechanism, earned: one projection, deny by default, on every channel.", P,
 f"C: It protects {ps('S1')}.", P,
 "C: A guest principal that only the portal API accepts. Every output that reaches a client, a page, the live feed, an email, an export, the assistant, asks one projector for the portal's view of an object: allowed fields by name, client comments only, people outside the portal as a role, and a projected timestamp.", P,
 "C: It rules out internal data in any client response, a new internal endpoint reachable by a guest, and two copies drifting apart.", P,
 "C: It costs a hop on every portal read, an allow-list that is a product decision to maintain, and the fact that a projector bug is a leak. So it's the most tested code in the system."], part="Mechanism")

stage("Challenge 1 of 6 · the fix", "A projector between the portal and the data", "v2", [
 "C: Version two. Everything from version one stays where it was; the portal API's call into the work graph API is gone.", P,
 "C: New: the projector. The portal API reads only through it, and it reads canonical rows and the share policy from the database."],
 vtag="V2", cap="V2: the projector added; the portal API no longer calls the agency's API")

stage("Mechanism 1 · as a sequence", "The bytes that leave are already projected", "seq-project", [
 "C: As a sequence.", P,
 "C: The client asks for the tasks of p-acme, with a guest token.", P,
 "C: The portal API is a guest principal's service: only portal routes exist here.", P,
 "C: It asks the projector for task forty-one, for portal p-acme.", P,
 "C: The projector reads the canonical task and p-acme's share policy.", P,
 "C: It keeps three fields plus the two shared ones, and client comments only.", P,
 "C: People outside p-acme become agency team.", P,
 "C: It returns the projected task, with the policy version, seven.", P,
 "C: Nothing internal is in the bytes. There's nothing to forget to filter."],
 cap="Projection as a sequence: guest principal, then the projector, then bytes with nothing internal in them")

S(plain("Challenge 1 of 6 · the fix, one level down", "What the projector does, and what it does not",
  strip(("fixb", "Mechanism", "project(obj, portal) = allowed(fields by name) + comments where visibility = client + people outside the portal → role + projected changed_at. The policy has a version; a new object type has an empty allow-list."),
        ("whyb", "Covers, and does not", "Every client channel that calls it. Not a channel that doesn't: which is why the next push matters, and why challenge six tests each channel.")) + rejl(*ST.rej(1))), [
 "C: One level down, inside the projector.", P,
 "C: Project an object for a portal: the allowed fields by name, comments whose visibility is client, people outside the portal replaced by a role, and a projected changed-at timestamp. The policy has a version, and a new object type starts with an empty allow-list.", P,
 "C: It covers every client channel that calls it. Not a channel that doesn't, which is exactly the next push, and why challenge six tests each channel separately.", P,
 "C: Rejected: hiding internal tabs in the portal's UI. The API behind it still returns every internal comment: one point seven million of them one call away in the largest agency."])

S(tech(**ST.tech("proj")), ST.say("proj"))

stage("Challenge 1 of 6 · the data delta", "The policy carries a version", "erd-c1", [
 "C: The data delta: one column, marked new.", P, "C: Projection version, on the share policy. A response says which policy produced it, so a contract test or an audit can replay it."],
 cap="Data delta, challenge 1: portal_share.proj_v")

api_build("Challenge 1 of 6 · the API delta", "The response says which policy produced it", "GET /v1/portal/{p}/tasks", [
  ('{"tasks": [{"id": "t-41", …}],', (), "old"),
  (' "cursor": "c-88410",', (), "old"),
  (' "policy_v": 7}', ("S1",))], [
 "C: The contract gains one field, marked new. The tasks and the cursor, as before,", P,
 f"C: and the policy version that produced them. When an allow-list changes, a client never sees a mix of two policies on one page, and a leak report can be traced to one version. {ps('S1')}, made checkable."],
 delta=True)

push("The agency member's comment was internal. But the follower emails still went out at 10:02, quoting it. What now?")
stage("Challenge 1 of 6 · one level deeper", "Email is a client channel", "seq-notify", [
 "C: This is the push that separates a projection from a filter.", P,
 "C: At ten oh two the internal comment triggers notifications to the task's followers, and Ana follows it.", P,
 "C: Version two's notifier rendered the comment text into every follower's email. The page was safe; the inbox wasn't.", P,
 "C: The fix: render per recipient, and for a guest, through the projector.", P,
 "C: The notifier asks: what may Ana, a guest in p-acme, see of this event?", P,
 "C: Nothing. The comment is internal.", P,
 "C: So no email. A client comment would have arrived projected, like the page."],
 cap="Notifications through the projector: per recipient, so an internal event produces no client email")

say_slide(["A guest token opens only the portal API",
           "Every client channel reads through one projector, deny by default",
           "Email, export and the assistant are channels too"], [
 P, "V: If asked, I'd say: a client is a separate principal, and its token is accepted by one small portal API and nowhere else.", P,
 "V: Every client-bound output reads through one projector that applies an allow-list by default: allowed fields by name, client comments only, people as roles, a projected timestamp.", P,
 "V: Email, exports and the assistant are client channels too, so they render per recipient through the same projector.", "[pause: 1.0]",
 "N: That fix creates the next question: the client can now see exactly what's shared. What happens when what's shared changes while they're deciding?"])

# ───────── Challenge 2 · approved the old version ─────────
challenge(2, T, "Approved the old version", "Ana opens logo v2 to review at 10:10. At 10:12 the designer uploads v3. At 10:14 Ana clicks Approve. What did she approve, and what does your database say she approved?",
          ["N: Challenge two is a race, and the grade is for the evidence. An approval that names the wrong bytes is worse than no approval."])

stage("Challenge 2 of 6 · the trace", "A click on v2 recorded as v3", "seq-c2-race", [
 "C: The trace.", P,
 "C: At ten ten, Ana opens logo version two to review.", P,
 "C: At ten twelve, the designer uploads version three with new colours.", P,
 "C: At ten fourteen Ana clicks approve. In V1 that means approve deliverable d-nine.", P,
 "C: The portal sets approved to true on d-nine.", P,
 "C: But d-nine is version three now. The record says Ana approved version three,", P,
 f"C: and Ana never saw version three. {ps('S2')} broken, and the evidence is wrong."],
 q=True, red=True, cap="Challenge 2 trace: approval as a flag lands on whatever the deliverable has become")

stage("C4 level 3 · the portal API", "Inside the portal API, as V2 has it", "comp-portal-v2", [
 "C: Before the fix, one level down: the portal API's components, as version two has them.", P,
 "C: The link sign-in creates guest sessions.", P,
 "C: The session guard checks each session, against the database.", P,
 "C: The portal routes serve the overview, tasks and files, reading through the projector.", P,
 "C: And the approval handler records decisions."],
 cap="C4 component view: the portal API in V2, from sign-in to the approval handler")

zoom("Challenge 2 of 6 · the break", "The approval handler writes a flag", "ledger-break", strip(("case", "Naive answer", "“Approve sets approved = true and approved_by on the deliverable.”"),
                  ("case", "Break", "The flag is about the deliverable, not a version: it stays true when v3 replaces v2, and a second click overwrites the first.")), [
 "C: The same picture, with the routes, the approval handler and the database in play.", P, "C: The approval handler is marked.", P,
 "C: The naive answer: approve sets approved equals true and approved by, on the deliverable.", P,
 "C: But the flag is about the deliverable, not a version. It stays true when version three replaces version two, and a second click overwrites the first. The evidence is a mutable cell."], q=True, red=True, cap="C4 component zoom: the approval handler writes a mutable flag")

S(plain("Challenge 2 of 6 · the options", "Three ways to make an approval mean one version", table(["Approach", "Keeps " + pid("S2"), "Fails when"], [
  ["A · a flag on the deliverable (V1)", "no", "it approves whatever the deliverable becomes"],
  ["B · lock the deliverable while in review", "yes", "runner-up R3: the agency is blocked"],
  ["C · compare-and-set on the version hash, append-only ledger", "yes", "to be earned: after R3"]], "bt xs mx")), [
 "C: Three ways.", P,
 "C: A is V1: a flag. It approves whatever the deliverable becomes.", P,
 "C: B, lock the deliverable while it's in review. Correct, and it's the one an interviewer will propose. Runner-up R3.", P,
 "C: C, compare-and-set on the version's hash, into an append-only ledger. Let me earn it against R3."])

runner_up(2, ST.runner(2, "R3"), dict(
  view=[
 "C: Runner-up R3, on the portal API's own picture.", P,
 "C: The components as they are.", P,
 "C: The approval handler is coloured: it would hold a lock on the deliverable from the request for approval until the client decides."],
  how=[
 "C: How it works.", P,
 "C: The agency requests approval of version two.", P,
 "C: The handler locks d-nine: no new versions until a decision.", P,
 "C: Ana approves.", P,
 f"C: Version two is approved, and the lock is released. {ps('S2')} holds: nothing can change under her."],
  breaks=[
 "C: Where it breaks.", P,
 "C: On Monday the agency requests approval of version two.", P,
 "C: Ana is away until Thursday.", P,
 "C: On Tuesday the designer fixes a typo and uploads version three.", P,
 "C: Four twenty-three, locked until the client decides.", P,
 "C: Chapter two's race estimate: about five thousand new versions a day arrive during a review. Each one becomes blocked work. R3 is correct, and it stops the agency."],
  keeps=[
 "C: What does the pick keep from R3?", P,
 "C: No approval of an unseen version. The decision is tied to exactly what was on the client's screen.", P,
 "C: What it adds: the agency keeps working. A new version supersedes the review, and the client's click on the old one gets four oh nine superseded, not a lock."]))

mech_slide(2, T, "Compare-and-set on the version hash; an append-only ledger", pid("S2"),
           "The click carries the hash on screen. One transaction: still current? insert a decision row; else 409 with the current hash. The ledger role may insert, never update or delete.",
           "Approving unseen bytes; editing a decision; a double click recorded twice.",
           "A retry when the version changes; a hash-chained export.", [
 "C: The mechanism, earned: compare-and-set on the version hash, into an append-only ledger.", P,
 f"C: It protects {ps('S2')}.", P,
 "C: The click carries the hash that's on screen. In one transaction: if the deliverable's current version still has that hash, insert a decision row, with the version, the actor, the decision, the time and the idempotency key. Otherwise return four oh nine with the current hash. And the database role can insert into the ledger, but never update or delete.", P,
 "C: It rules out an approval recorded against bytes the client didn't see, a decision edited later, and a double click recorded twice.", P,
 "C: It costs one more round trip when a version changes under the client, and an exporter that chains decisions by hash for evidence."], part="Mechanism")

stage("Mechanism 2 · as a sequence", "409 superseded, then a receipt for v3", "seq-cas", [
 "C: As a sequence.", P,
 "C: Ana's screen shows version two, nine f three c.", P,
 "C: She approves d-nine at nine f three c, with key k-fifty-one.", P,
 "C: In one transaction: is the current version of d-nine still nine f three c?", P,
 "C: No: the current one is version three, a seven one e.", P,
 "C: So: four oh nine superseded, current a seven one e.", P,
 "C: Her screen says a newer version arrived, and shows version three.", P,
 "C: She approves d-nine at a seven one e, key k-fifty-two.", P,
 "C: Still current, so the decision is inserted,", P,
 "C: and she gets receipt three thousand one hundred and twenty-one, for version three. Exactly what she saw."],
 cap="Compare-and-set as a sequence: the stale click is refused; the fresh one becomes a receipt for what was on screen")

zoom("Challenge 2 of 6 · the fix", "The approval handler appends, conditionally", "ledger-fix", strip(("fixb", "Mechanism", "BEGIN; SELECT current_version_id … FOR UPDATE; compare hashes; INSERT decision (… idem_key UNIQUE); COMMIT. A new version sets current_version_id and marks open reviews superseded."),
                  ("whyb", "Covers, and does not", "Races between upload and click, retries, double clicks, later edits. Not what the file contains: that is the scanner's job, challenge four.")) + rejl(*ST.rej(2)), [
 "C: The fix, on the zoom.", P, "C: The approval handler.", P,
 "C: One level down: begin; select the current version for update; compare the hashes; insert the decision, with a unique idempotency key; commit. And uploading a new version sets the current version and marks open reviews superseded.", P,
 "C: It covers the race between an upload and a click, retries, double clicks, and later edits. Not what the file contains; that's the scanner, in challenge four.", P,
 "C: Rejected: approved equals true on the task. The flag stays true when version three replaces version two, and the record says the client approved a file they never saw."], cap="C4 component zoom: the approval handler")

S(plain("Mechanism 2 · the handler, as pseudocode", "One transaction; the database is the referee",
  pseudo("decide(d, hash, decision, actor, key):\n  tx:\n    if exists(decision where idem_key = key):\n      return that decision        -- a retry\n    cur = select current_version_id\n          from deliverable where id = d\n          for update\n    if sha256(cur) != hash:\n      return 409 superseded(sha256(cur))\n    insert decision(cur, actor, decision,\n                    now(), key)\n    return 201", hl=(3, 8, 10))), [
 "C: The handler as pseudocode, key lines marked.",
 "C: Line three: a known idempotency key returns the decision already made, so a retry is harmless. Line eight: if the hash on screen isn't the current version's, four oh nine, with the current hash. Line ten: the only write is an insert. There is no update statement anywhere near the ledger."])

S(dia("Challenge 2 of 6 · a version's lifecycle, now", "Superseded, not overwritten", "state-version",
      cap="A deliverable version: superseded when a newer one arrives, whether it was in review or approved"), [
 "C: The lifecycle gains one state.", P,
 "C: Draft, as before.", "[+2]",
 "C: In review.", "[+2]",
 "C: Approved, but only if the hash on screen is current.", "[+2]",
 "C: And superseded: a newer version arrived while this one was in review,", P,
 "C: or after it was approved. The old approval stays true, about the old bytes. It never moves to the new ones."])

S(tech(**ST.tech("db")), ST.say("db"))

stage("Challenge 2 of 6 · the data delta", "The pointer and the key", "erd-c2", [
 "C: The data delta, marked new.", P,
 "C: Current version, on the deliverable: the compare-and-set target.", P,
 "C: And an idempotency key on each decision, unique, so a retry records nothing new."],
 cap="Data delta, challenge 2: deliverable.current_version_id, decision.idem_key")

api_build("Challenge 2 of 6 · the API delta", "The server can say “not that one”", "POST /v1/deliverables/{d}/decisions", [
  ('201 {"decision_id": 3120, "version": "v2"}', (), "old"),
  ('409 {"error": "superseded",', ("S2",)),
  (' "current_hash": "sha256:a71e…"}', ("S2", "FR4"))], [
 "C: The contract gains a response, marked new. Two oh one with a receipt, as before,", P,
 "C: or four oh nine, superseded,", P,
 f"C: with the current hash, so the screen can load the version that actually exists. A refused click is how {ps('S2')} looks to the user."],
 delta=True)

push("Ana is on a train, offline, in the mobile app. She taps Approve. What happens?")
S(plain("Challenge 2 of 6 · one level deeper", "Some writes queue offline; a decision does not", cards(
  ("grn", "Comments and uploads: queue", "A comment offline is queued with a client_mutation_id and sent later; order and idempotency make that safe."),
  ("red", "Decisions: fail closed", "Approve needs a round trip: the app says “connect to approve” instead of queueing. A queued approval would land on whatever is current hours later."),
  ("amb", "The hash covers the deliverable", "The version hash covers its files and its shared description fields, so editing the brief text after approval is a new version too."), cols=3)), [
 "C: Offline is where approvals usually break.", P,
 "C: Comments and uploads can queue. A comment written offline goes later, with its mutation ID; order and idempotency make that safe.", P,
 "C: A decision fails closed. Approve needs a round trip, so the app says connect to approve, instead of queueing. A queued approval would land on whatever is current hours later, which is the bug we just fixed.", P,
 "C: And one detail: the version hash covers the files and the shared description fields of the deliverable, so editing the brief's text after an approval is a new version too."])

say_slide(["The click carries the hash of what is on screen",
           "Compare-and-set, then an insert-only decision row",
           "Decisions fail closed offline; a new version supersedes"], [
 P, "V: If asked, I'd say: the client approves bytes, not a name: the request carries the content hash of the version on screen.", P,
 "V: In one transaction the handler checks it's still the current version and inserts a decision row, or returns four oh nine superseded; the ledger only ever gets inserts.", P,
 "V: Decisions need a round trip, so they fail closed offline, and a new version supersedes open reviews instead of being blocked by a lock.", "[pause: 1.0]",
 "N: That fix creates the next question: the receipt names who approved. What if that person shouldn't be in the portal any more?"])

# ───────── Challenge 3 · the contact left on Friday ─────────
challenge(3, T, "The contact left the client on Friday", "Tom leaves Acme on Friday at five; his laptop stays logged in to the portal over the weekend. On Monday at nine the agency removes him. What can he still see at 9:00 and five seconds?",
          ["N: Challenge three is revocation. A token's lifetime is a promise about the past, not a revocation."])

stage("Challenge 3 of 6 · the trace", "Removed at 9:00, still in at 9:40", "seq-c3-revoke", [
 "C: The trace.", P,
 "C: Friday at five, Tom leaves Acme, and his laptop stays logged in.", P,
 "C: Monday at nine, the agency admin removes Tom from p-acme.", P,
 "C: Five seconds later, Tom's open portal asks for the tasks. His session token is valid until nine forty.", P,
 "C: In V2 a valid token is enough,", P,
 "C: so he gets the portal, as before,", P,
 f"C: for about thirty minutes on average, two thousand times a day. {ps('S3')} broken."],
 q=True, red=True, cap="Challenge 3 trace: removal waits for a token to expire")

zoom("Challenge 3 of 6 · the break", "The session guard trusts the token", "revoke-break", strip(("case", "Naive answer", "“Sessions expire after an hour; shorten that to five minutes.”"),
                  ("case", "Break", "Five-minute tokens are still up to five minutes of access, and 12 refreshes an hour for 2 M guests; an open page keeps showing what it loaded.")), [
 "C: The same picture, with the routes, the session guard and the database in play.", P, "C: The session guard is marked.", P,
 "C: The naive answer: sessions expire after an hour, so shorten that to five minutes.", P,
 "C: Five minutes is still up to five minutes of access, twelve refreshes an hour for two million guests, and an open page keeps showing what it already loaded."], q=True, red=True, cap="C4 component zoom: the session guard trusts the token's lifetime")

mech_slide(3, T, "Revocation as a guest epoch", pid("S3"),
           "Removal bumps the membership's epoch; a session carries its epoch. The guard compares on every request (cached ≤ 1 s); the change is pushed to open sockets, which clear the page.",
           "Access after removal; an open page still showing data; a refresh that revives a removed guest.",
           "A check per request; a priority lane; a page that can be cleared.", [
 "C: The mechanism: revocation as a guest epoch.", P,
 f"C: It protects {ps('S3')}.", P,
 "C: Each membership has an epoch, bumped on removal, and each session carries the epoch it was issued at. The guard compares them on every request: an indexed read, cached for at most a second. The change is also pushed, on a priority lane, to open sockets, which close and clear the page.", P,
 "C: It rules out access that outlives a removal, an open page that keeps showing data, and a refreshed token that brings a removed guest back.", P,
 "C: It costs a check per request, cached for a second, a priority lane, and a page that knows how to be cleared."], part="Mechanism")

stage("Mechanism 3 · as a sequence", "Epoch 4 → 5; the next request is refused", "seq-epoch", [
 "C: As a sequence.", P,
 "C: At nine, the admin removes Tom: his membership's epoch goes from four to five, and it's marked revoked.", P,
 "C: The change reaches the portal API on the priority lane.", P,
 "C: The session guard knows Tom's sessions were issued at epoch four.", P,
 "C: Two seconds later, Tom's page asks for the tasks, with a session at epoch four.", P,
 "C: Four oh one, revoked, and the session is deleted.", P,
 "C: And the open page clears itself."],
 cap="Revocation as a sequence: the epoch moves; the next request, and any open socket, is refused")

zoom("Challenge 3 of 6 · the fix", "The session guard compares epochs", "revoke-fix", strip(("fixb", "Mechanism", "session = (guest, portal, epoch, expiry). guard: epoch(session) == guest_member.epoch AND revoked_at IS NULL, cached ≤ 1 s; on a pushed epoch change, evict the cache entry at once."),
                  ("whyb", "Covers, and does not", "Removal, a deleted portal, an agency offboarding a client: all within seconds. Not a screenshot Tom took on Friday: that is policy, not software.")) + rejl(*ST.rej(3)), [
 "C: The fix, on the zoom.", P, "C: The session guard.", P,
 "C: One level down: a session is a guest, a portal, an epoch and an expiry. The guard checks the epoch still matches and the membership isn't revoked, cached for at most a second, and a pushed epoch change evicts that cache entry at once.", P,
 "C: It covers a removal, a deleted portal, and an agency offboarding a whole client: all within seconds. Not a screenshot Tom took on Friday. That's policy, not software, and I'd say so.", P,
 "C: Rejected: a short session-token lifetime. A one-hour token leaves about thirty minutes of access after removal, about a thousand guest-hours a day."], cap="C4 component zoom: the session guard")

stage("Challenge 3 of 6 · the data delta", "An epoch and a time of removal", "erd-c3", [
 "C: The data delta, marked new.", P,
 "C: Epoch, on the guest membership.", P,
 "C: And revoked at: when, and a soft delete, so the ledger's receipts still resolve to a person after they're gone."],
 cap="Data delta, challenge 3: guest_member.epoch and revoked_at")

api_build("Challenge 3 of 6 · the API delta", "A refusal the page understands", "GET /v1/portal/{p}/tasks", [
  ('401 {"error": "revoked",', ("S3",)),
  (' "clear": true}', ("S3",))], [
 "C: The contract gains a response, marked new.", P,
 "C: Four oh one, revoked: not expired, so the page doesn't try to refresh the token,", P,
 f"C: and clear: true, so it wipes what it's showing. {ps('S3')} on the screen, not just on the server."],
 delta=True)

push("Ana forwards a portal notification to a colleague. The colleague clicks the sign-in link in it. Now what?")
stage("Challenge 3 of 6 · one level deeper", "A forwarded link is not a login", "seq-link", [
 "C: Magic links are the other door.", P,
 "C: Ana's sign-in link is valid for fifteen minutes.", P,
 "C: Her colleague opens it from the forwarded email.", P,
 "C: The link is single use, bound to ana at acme, and this is a new device.", P,
 "C: So the portal sends a code to Ana's address first. The colleague doesn't have it.", P,
 "C: And approvals always ask for a fresh code. Step-up, before anything that creates evidence."],
 cap="Magic links: single use, bound to the address, a new device needs a code, step-up before approving")

zoom("Challenge 3 of 6 · the second fix", "Link sign-in: single use, bound, stepped up", "link-fix", strip(("fixb", "Mechanism", "A link is a random one-time token, hashed at rest, bound to the email, 15 minutes; a new device gets a code by email; a decision requires a code issued in the last 10 minutes."),
                  ("amb", "The honest limit", "Someone who controls Ana's mailbox is Ana, as far as email can tell. Clients with SSO use it; the receipt records which method signed in.")), [
 "C: The second fix. The link sign-in.", P,
 "C: A link is a random one-time token, hashed at rest, bound to the email, fifteen minutes. A new device gets a code by email, and a decision needs a code issued in the last ten minutes.", P,
 "C: And the honest limit: whoever controls Ana's mailbox is Ana, as far as email can tell. Clients with SSO use it, and the receipt records which method was used to sign in."], cap="C4 component zoom: the link sign-in")

say_slide(["Removal bumps an epoch; every request and frame checks it",
           "Pushed on a priority lane; the open page clears",
           "Links: single use, bound, stepped up for decisions"], [
 P, "V: If asked, I'd say: each guest membership has an epoch; removal bumps it, and every request and every live frame checks it, cached for at most a second.", P,
 "V: The change is pushed ahead of data to open sessions, which get four oh one revoked and clear the page.", P,
 "V: Sign-in links are single use and bound to the address, and anything that creates evidence asks for a fresh code.", "[pause: 1.0]",
 "N: That fix creates the next question: the portal API now checks everything on every request. What happens when the requests are two hundred megabyte videos?"])

# ───────── Challenge 4 · 160 TB a month of files ─────────
challenge(4, T, "160 TB a month of files", "Monday morning, agencies and clients upload 300 megabytes a second of briefs, videos and artwork through the portal. Where does that land, and what checks a file before someone opens it?",
          ["N: Challenge four is bulk data. The grade is for keeping the bytes out of your services without letting the checks go with them."])

stage("Challenge 4 of 6 · the trace", "Bytes through the API, unscanned", "seq-c4-files", [
 "C: The trace.", P,
 "C: Monday at nine: three hundred and ten megabytes a second of uploads in request bodies.", P,
 "C: A client uploads a two-hundred-megabyte video,", P,
 "C: and the portal API streams it to the store.", P,
 "C: About ten nodes are doing nothing but copying bytes,", P,
 "C: and the upload gets a five oh four after sixty seconds, while page loads queue behind it.", P,
 "C: And even when it works, the file is offered for download before anything has scanned it."],
 q=True, red=True, cap="Challenge 4 trace: file bytes through the portal API, and no scan before download")

stage("Challenge 4 of 6 · the break", "The portal API carries the bytes", "v2-break", [
 "C: Version two, with the problem marked.", P,
 "C: The portal API proxies every byte to the file store."],
 cap="V2: the portal API carries file bytes")

mech_slide(4, T, "Pre-signed URLs, quarantine, release", pid("S1") + " and " + pid("S3") + " for files, at 7.5 Gbit/s",
           "After membership and epoch checks, sign one object, one method, 5 minutes, in the agency's region. Uploads land in quarantine; a scanner releases clean files; only those are signed for download.",
           "Bytes through our services; unscanned downloads; links that outlive removal.",
           "A two-step upload; “checking” while scanning; URLs live up to 5 min after removal.", [
 "C: The mechanism: pre-signed URLs, quarantine, release.", P,
 f"C: It protects {ps('S1')} and {ps('S3')} for files, at seven and a half gigabits a second.", P,
 "C: The portal API checks membership and epoch, then signs a URL for one object, one method, five minutes, in the agency's region. Uploads land in quarantine; a scanner releases clean files; and only released objects are ever signed for download.", P,
 "C: It rules out bytes through our services, an unscanned file offered for download, and a permanent link that outlives a removal.", P,
 "C: It costs a two-step upload, a scan delay the page shows as checking, and URLs that stay valid up to five minutes after a removal. I'd say that number out loud."], part="Mechanism")

stage("Challenge 4 of 6 · the fix", "Clients talk to the bucket; a scanner releases", "v3", [
 "C: Version three. The portal API no longer proxies bytes; the client talks to the bucket directly with a signed URL.", P,
 "C: New: the file scanner, which moves clean files from quarantine to released."],
 vtag="V3", cap="V3: direct uploads and downloads by signed URL; the file scanner added")

stage("Mechanism 4 · as a sequence", "Sign, upload, scan, release", "seq-presign", [
 "C: As a sequence.", P,
 "C: The client posts the file's metadata: brief dot PDF, eight megabytes, its hash.", P,
 "C: The portal API checks membership and epoch, then signs one PUT, for five minutes.", P,
 "C: It returns an upload URL under quarantine.", P,
 "C: The client puts eight megabytes straight into the EU bucket.", P,
 "C: The bucket emits an object-created event to the scanner.", P,
 "C: Clean: it's copied to released, and the file's state becomes clean.", P,
 "C: Downloads get a signed GET, and only for released objects."],
 cap="Files as a sequence: metadata, a signed PUT, a quarantine, a scan, then signed GETs for released objects only")

zoom("Challenge 4 of 6 · the fix, one level down", "The URL signer: one object, one method, five minutes", "sign-fix", strip(("fixb", "Mechanism", "sign(method, key, 300 s) after membership + epoch; PUT keys only under quarantine/agency/portal/; GET only for state = clean; bucket policy: no DELETE for guests; regional bucket by agency."),
                  ("whyb", "Covers, and does not", "7.5 Gbit/s that never touch a service; unscanned files never offered. Not a link copied within its 5 minutes: short, stated, and logged.")) + rejl(*ST.rej(4)), [
 "C: One level down.", P, "C: The URL signer.", P,
 "C: It signs a method, a key and three hundred seconds, after the membership and epoch check. PUT keys only under quarantine, the agency and the portal; GET only for files whose state is clean; a bucket policy with no delete for guests; and a bucket in the agency's region.", P,
 "C: It covers seven and a half gigabits a second that never touch a service, and no unscanned file is ever offered. Not a link copied within its five minutes. That window is short, stated and logged.", P,
 "C: Rejected: streaming files through the portal API. About two and a half gigabits up and seven and a half down at peak, through nodes that only copy bytes."], cap="C4 component zoom: the URL signer")

S(tech(**ST.tech("files")), ST.say("files"))
S(tech(**ST.tech("scanner")), ST.say("scanner"))

stage("Challenge 4 of 6 · the data delta", "A file has a state and a region", "erd-c4", [
 "C: The data delta, one table, marked new.", P, "C: File, with its version, its state, quarantined, clean or blocked, and its region."],
 cap="Data delta, challenge 4: file (state, region)")

api_build("Challenge 4 of 6 · the API delta", "Metadata in, a signed URL out", "POST /v1/files", [
  ('{"task": "t-41", "name": "brief.pdf",', (), "old"),
  (' "size": 8388608, "sha256": "4c1d…"}', (), "old"),
  ('201 {"file_id": "f-77",', ("FR5",)),
  ('  "upload_url": "https://…", "expires": 300,', ("FR5", "S3")),
  ('  "state": "quarantined"}', ("FR5", "S1"))], [
 "C: The contract changes shape, marked new. The same metadata goes in,", P,
 "C: and a file ID comes back,", P,
 f"C: with an upload URL that expires in three hundred seconds, which bounds {ps('S3')} for files,", P,
 f"C: and a state: quarantined. The page shows checking until it's clean. {ps('S1')} covers what the client's files could do to the agency, too."],
 delta=True)

push("The scanner's signatures update overnight, and a file it released yesterday is now flagged. Twenty people have downloaded it. What do you do?")
S(plain("Challenge 4 of 6 · one level deeper", "Released is not forever", cards(
  ("grn", "Rescan recent files", "A signature update rescans the last 30 days of released files, newest first."),
  ("red", "Block the version", "state = blocked: no new signed GETs; signed URLs expire within 5 minutes; the version is marked in the portal."),
  ("amb", "Tell both sides, with the list", "The agency and the client get who downloaded it and when, from the access log; the decision ledger notes the block."), cols=3)), [
 "C: Released isn't forever.", P,
 "C: A signature update rescans the last thirty days of released files, newest first.", P,
 "C: A flagged file is blocked: no new signed GETs, existing URLs expire within five minutes, and the version is marked in the portal.", P,
 "C: And both sides are told, with who downloaded it and when, from the access log. The ledger notes the block, because it's evidence too."])

say_slide(["Sign one object, one method, five minutes",
           "Quarantine, scan, then release; only clean files are signed",
           "Regional buckets; guests can upload, never delete"], [
 P, "V: If asked, I'd say: files never pass through our services; after the membership and epoch check, the portal signs a URL for one object, one method and five minutes.", P,
 "V: Uploads land in quarantine, a scanner releases them, and only released files are ever signed for download, so nothing unscanned is offered.", P,
 "V: Buckets live in the agency's region, and guests can upload and download but never delete.", "[pause: 1.0]",
 "N: That fix creates the next question: the portal is correct now. What does the client see when the agency is busy?"])

# ───────── Challenge 5 · Monday 9 a.m., and the timestamps move ─────────
challenge(5, T, "Monday 9 a.m., and the timestamps move", "Monday at nine, the agency re-prices sixty of Acme's tasks in a private margin field. A hundred thousand portals are open. What does Acme's portal show at 9:00 and five seconds?",
          ["N: Challenge five looks like a scaling question. It's really the crux again: a leak with no data in it."])

stage("Challenge 5 of 6 · the trace", "Nothing shared changed; everything looks updated", "seq-c5-storm", [
 "C: The trace.", P,
 "C: At nine, the agency changes a private margin field on sixty of Acme's tasks.", P,
 "C: Updated at moves on all sixty.", P,
 "C: Clients poll every five seconds: a hundred thousand sessions, twenty thousand requests a second.", P,
 "C: Acme's poll returns sixty tasks updated at nine.", P,
 "C: So the client learns the agency is busy on their tasks, right now, and nothing they can see changed.", P,
 f"C: Two hundred and forty-five changes a second like that, fleet-wide. {ps('S1')}, through metadata, and {ps('L1')} paid for with polling."],
 q=True, red=True, cap="Challenge 5 trace: polling, and a canonical timestamp that moves on internal edits")

stage("Challenge 5 of 6 · the break", "Polling the projector", "v3-break", [
 "C: Version three, with the problem marked.", P,
 "C: The portal API asks the projector for every open page every five seconds,", P,
 "C: and the projector has no idea what each client already has."],
 cap="V3: polling through the portal API and the projector")

S(plain("Challenge 5 of 6 · the options", "Four ways to keep portals fresh, one picked", table(["Approach", "Work per change", "Fails when"], [
  ["A · poll every 5 s (V3)", "a projection per session per 5 s", "20 k requests/s; timestamps leak"],
  ["B · reuse the agency's sync engine for guests", "already built", "it holds internal rows by design"],
  ["C · diff the canonical row; push to the portal", "one frame per change", "245 frames/s of pure signal"],
  ("pick", ["<b>D · change capture → project → hash → push if changed</b>", "a projection per affected portal", "a burst needs coalescing: next"])], "bt xs mx") +
  line("Decide on what the client would see, never on what changed.", "a")), [
 "C: Four ways to keep portals fresh.", P,
 "C: A is V3: poll. Twenty thousand requests a second, and the timestamps leak.", P,
 "C: B, reuse the agency's real-time sync engine for guests. Already built, and it holds internal rows by design; one permission bug there and a guest sees internal fields.", P,
 "C: C, diff the canonical row and push. Two hundred and forty-five frames a second whose only content is that someone's working.", P,
 "C: D, which I pick: change capture into the projector, which projects each changed object for each portal that shares it, hashes the result, and pushes only if the hash changed.", P,
 "V: Decide on what the client would see, never on what changed."])

mech_slide(5, T, "Project, then hash, then push", pid("S1") + " for metadata, and " + pid("L1"),
           "The binlog feeds a change log. The projector projects each change for every portal sharing it and compares hashes. Equal: nothing sent, changed_at unmoved. Different: a delta, coalesced 2 s per portal.",
           "A frame or timestamp from an internal edit; polling; a burst flooding a portal.",
           "A projection per affected portal; a hash per (portal, object); 2 s of the spare.", [
 "C: The mechanism: project, then hash, then push.", P,
 f"C: It protects {ps('S1')} for metadata, and {ps('L1')}.", P,
 "C: The database's binlog feeds a change log, by agency. The projector maps each changed row to the portals that share it, projects it, hashes the projection, and compares with the last hash for that portal. Equal: nothing is sent, and the projected changed-at doesn't move. Different: a delta goes to the broker, coalesced over two seconds per portal.", P,
 "C: It rules out a frame or a timestamp caused by an internal edit, polling load, and a burst that floods one portal.", P,
 "C: It costs a projection per affected portal per change, a hash per portal and object, and two of the three point eight spare seconds."], part="Mechanism")

stage("Challenge 5 of 6 · the fix", "A change log and a broker that only sees projections", "v4", [
 "C: Version four. The same picture; two boxes more.", P,
 "C: New: the change log, Kafka, fed from the database's binlog, which the projector reads.", P,
 "C: And the portal broker, Go WebSockets, which receives only projected deltas. It can't leak what it never has."],
 vtag="V4", cap="V4: the change log and the portal broker added; polling gone")

stage("Mechanism 5 · as a sequence", "An internal edit produces nothing; a shared one, one frame", "seq-feed", [
 "C: As a sequence.", P,
 "C: Task forty-one changes, the internal margin field, at sequence eighty-eight thousand four hundred and ten.", P,
 "C: The projector reads agency a-three's changes.", P,
 "C: Portals sharing task forty-one: p-acme.", P,
 "C: It projects, then hashes: seven c one e, the same as last time.", P,
 "C: Unchanged: no frame, and changed-at doesn't move.", P,
 "C: Later, the status changes to done: the hash becomes two b nine oh.", P,
 "C: The broker takes the projected delta for p-acme,", P,
 "C: and sends it, after checking Tom's, or Ana's, epoch."],
 cap="The live feed as a sequence: project, hash, compare; only a change the client can see becomes a frame")

S(tech(**ST.tech("log")), ST.say("log"))
S(tech(**ST.tech("broker")), ST.say("broker"))

api_build("Challenge 5 of 6 · the API delta", "The feed speaks in projections", "WS /v1/portal/feed", [
  ('{"op": "delta", "portal": "p-acme",', ("L1",)),
  (' "cursor": "c-88512",', ("L1",)),
  (' "tasks": [{"id": "t-41", "status": "done",', ("L1", "S1")),
  ('   "changed_at": "09:14"}]}', ("S1",))], [
 "C: The live contract, new.", P,
 "C: A delta for a portal,", P,
 "C: with a cursor, continuing the one from the first GET,", P,
 "C: carrying projected tasks, only the fields that changed in the projection,", P,
 f"C: and a projected changed-at that moves only when the client's view does. {ps('S1')}, down to the timestamp."])

push("An automation moves 10,000 of Acme's tasks to a new section at 9:00. Acme has the timeline open.")
S(plain("Challenge 5 of 6 · one level deeper", "A burst becomes one frame", cards(
  ("grn", "Coalesce per portal", "Within a 2 s window per portal the projector keeps only the newest projection of each object."),
  ("grn", "One batched frame", "10,000 changes become one frame of the objects whose projection changed: often far fewer, if the section is not shared."),
  ("amb", "Budgets per agency", "An agency over its budget gets a wider window, labelled “updating”, so one agency's burst never slows another's portals."), cols=3)), [
 "C: The burst.", P,
 "C: Within a two-second window per portal, the projector keeps only the newest projection of each object.", P,
 "C: Ten thousand changes become one frame, and only of the objects whose projection changed. If the section isn't shared, that's zero.", P,
 "C: And each agency has a budget. Over it, its window widens, labelled updating, so one agency's burst never slows another agency's portals."])

say_slide(["Change capture into the projector; push from a broker",
           "Project, hash, compare: internal edits produce nothing",
           "Coalesce 2 s per portal; budgets per agency"], [
 P, "V: If asked, I'd say: the database's log feeds a projector, and a broker that only ever holds projected data pushes to open portals.", P,
 "V: Each change is projected for every portal that shares it and hashed, so an internal edit produces no frame and no moved timestamp.", P,
 "V: Bursts are coalesced over two seconds per portal, within the five-second target, with a budget per agency.", "[pause: 1.0]",
 "N: That fix creates the last question. Everything claims to be correct. How would you know it isn't?"])

# ───────── Challenge 6 · how would you know you leaked? ─────────
challenge(6, T, "How would you know you leaked?", "A client's lawyer emails the agency a screenshot of an internal comment. Every dashboard is green. How would you have known first?",
          ["N: Challenge six is observability, and the failure is a successful response."])

S(trace("Challenge 6 of 6 · the trace", "A leak, and a month of green", [
  ("Day 0", "a release adds an export column without going through the projector"),
  ("Day 0 →", "portal latency, 4xx and 5xx rates: green; every export succeeds"),
  ("Day 12", "an agency exports a client report; internal notes are in column K"),
  ("Day 30", B("the client's lawyer sends the agency a screenshot"))],
  hedge=("What the dashboards saw", "Nothing. A leak is a 200 OK."),
  why_table="a month across every agency: nothing is exchanged that shows the fault, so a timeline, not a sequence"), [
 "C: The trace.", P, "C: On day zero, a release adds a column to the client export without going through the projector.", P,
 "C: Portal latency and error rates stay green. Every export succeeds.", P,
 "C: On day twelve an agency exports a client report, and internal notes are in column K.", P,
 "C: On day thirty, the client's lawyer sends the agency a screenshot.", P,
 "C: Nothing moved on any dashboard. A leak is a two hundred OK."])

zoom("Challenge 6 of 6 · the fix", "A leak auditor with known answers", "audit-fix", rejl(*ST.rej(6)), [
 P, "C: The fix is a component in the portal API, because that's where every client channel can be exercised as a client: the leak auditor.", P,
 "C: Rejected: dashboards of error rates and portal latency. A leak is a two hundred OK; only checks with known answers see it."], cap="C4 component zoom: the leak auditor")

S(plain("Challenge 6 of 6 · the fix, one level down", "Four checks with known answers", cards(
  ("grn", "Canaries on every channel", "A synthetic agency writes internal data with a unique token every minute; a synthetic guest reads every channel and must never see one."),
  ("grn", "Projection contract tests", "Every client response schema is checked in CI against the allow-list."),
  ("grn", "Ledger verification", "A nightly job recomputes each deliverable's hash chain; any mismatch pages."),
  ("", "Revocation latency", "Synthetic guests are removed every minute; their next request must be 401 within 5 s."), cols=2)), [
 "C: One level down, four checks with known answers.", P,
 "C: Canaries on every channel. A synthetic agency writes internal comments and fields containing a unique token every minute, in every region, and a synthetic guest reads every channel, pages, the feed, email, exports, search and the assistant. It must never see a token. That export column would have paged on day zero.", P,
 "C: Projection contract tests: every client response schema is checked in CI against the allow-list. A field that isn't on it fails the build.", P,
 "C: Ledger verification: a nightly job recomputes each deliverable's hash chain, and any mismatch pages.", P,
 "C: And revocation latency: synthetic guests are removed every minute, and their next request must be a four oh one within five seconds."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptoms in pairs: what each one means", table(["Symptom", "Paired with", "Means"], [
  ["Canary token seen", "one channel, one release", "a channel bypasses the projector: roll back, page"],
  ["Canary token seen", "every channel", "the projector or a policy is wrong: stop the portal"],
  ["Revocation canary late", "priority-lane depth up", "the lane is starved: page"],
  ["Ledger chain mismatch", "one shard", "a write outside the handler: freeze and investigate"],
  ["409 superseded rate up", "one agency", "a workflow uploading during reviews: product, not a bug"]], "bt sm")), [
 "C: Read symptoms in pairs; a number alone is not a diagnosis.", P,
 "C: A canary token seen on one channel after one release: that channel bypasses the projector. Roll back, and page.", P,
 "C: A token seen on every channel: the projector or a policy is wrong. Stop the portal, because a down portal is better than a leaking one.", P,
 "C: A late revocation canary with the priority lane backed up: the lane is starved. Page.", P,
 "C: A ledger chain mismatch on one shard: something wrote outside the handler. Freeze and investigate.", P,
 "C: And four oh nines up for one agency: a workflow that uploads during reviews. That's a product conversation, not a bug."])

push("And if the canary itself stops running, or a new channel is added that it doesn't read?")
S(plain("Challenge 6 of 6 · one level deeper", "Check the checker", cards(
  ("grn", "Channels are registered", "A client channel ships only when it is in the canary's list: the registry is a release gate."),
  ("amb", "Silence is a failure", "No canary result for 5 minutes pages: an alert that cannot fire is not an alert."), cols=2)), [
 P, "C: A client channel ships only when it's in the canary's list of channels. The registry is a release gate, owned by a different team from the channels.", P,
 "C: And silence is a failure. No canary result for five minutes pages too. An alert that cannot fire is not an alert."])

say_slide(["Canary tokens written internally, read on every client channel",
           "Contract tests against the allow-list; ledger chains verified",
           "Revocation measured every minute; silence pages"], [
 P, "V: If asked, I'd say: a synthetic agency writes internal data with unique tokens, and a synthetic guest reads every client channel; any token seen pages.", P,
 "V: Every client response schema is tested in CI against the allow-list, and the decision ledger's hash chains are verified nightly.", P,
 "V: Revocation is measured with synthetic removals every minute, and a check that stops reporting pages like a check that fails.", "[pause: 1.0]"])
