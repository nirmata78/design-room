from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 5   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. I start with the container view, version one: the simplest thing that is correct for the happy path. Then the interviewer breaks it, five times, and each fix is a change to this one picture, or a zoom into one of its boxes."])

stage("C4 level 2 · containers", "The simplest correct design: replica, feed, push", "v1", [
 "C: Version one, in the order an edit travels.", P,
 "C: The member, on any device.", P,
 "C: The client SDK: a local store, IndexedDB on the web, SQLite on mobile and desktop, and a durable queue of pending mutations. Chapter two's first estimate says it holds the member's working set, about forty megabytes, never the workspace.", P,
 "C: One WebSocket to the sync server. It accepts subscriptions and pushes, runs mutators, and keeps the fingerprints: which session holds which object, at which version. Chapter two sized those at four gigabytes a server.", P,
 "C: The work graph database, PostgreSQL, sharded by workspace: the system of record, with a sequence per workspace.", P,
 "C: Change capture from its write-ahead log into a change log, Kafka, partitioned by workspace, so each workspace has one order. The sync server reads it back, and pushes only changed fields: the latency budget had no room for a read on the way.", P,
 "C: Automations send bulk mutations over HTTPS, through the same mutators.", P,
 "C: And search stays a separate service, fed by events, for what isn't on the device."],
 vtag="V1", cap="V1: the C4 container view: a replica on the client, one sync server, the database's change feed")

stage("Flow · FR2 and FR3 on V1", "An edit on one device, live on another", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: the member edits; the client applies it locally.", P,
 "C: Two: the mutation goes up the socket.", P,
 "C: Three: the sync server runs the mutator in a transaction.", P,
 "C: Four: the commit lands in the change log, in the workspace's order.", P,
 "C: Five: the sync server reads it, finds the sessions holding that object, and pushes a patch. FR2 and FR3, end to end."],
 cap="V1 happy path: local apply, push, commit, change log, patch to every holder")

S(tech(**ST.tech("client")), ST.say("client"))
S(tech(**ST.tech("log")), ST.say("log"))

# ───────── Challenge 1 · removed, but still on the laptop ─────────
challenge(1, T, "Removed, but still on the laptop", "Lena has the M&A project open on her laptop. At 10:02 an admin removes her from it. What's on her screen at 10:02 and five seconds, and what's on her disk tonight?",
          ["N: Challenge one is the crux of this question. Most answers say “stop sending updates”. The grade is for taking back what was already sent."], crux=True)

stage("Challenge 1 of 5 · the trace", "Removed at 10:02, still readable tonight", "seq-c1-leak", [
 "C: Trace what V1 does.", P,
 "C: Lena's laptop holds the board of project seven, the M and A project: two thousand tasks on disk.", P,
 "C: At ten oh two the admin removes her.", P,
 "C: The sync server deletes the membership row.", P,
 "C: V1 re-runs Lena's subscription, and zero rows match.", P,
 "C: Zero rows means nothing to send. No delta, no message.", P,
 "C: Five seconds later the board still shows project seven, from disk,", P,
 f"C: and tonight, offline, it's still readable and searchable. {ps('S1')} broken, with every server healthy."],
 q=True, red=True, cap="Challenge 1 trace: access removed, nothing sent, the rows stay on the device")

stage("C4 level 3 · the sync server", "Inside the sync server, as V1 has it", "comp-sync-v1", [
 "C: Before the fix, one level down: the sync server's components, as V1 has them.", P,
 "C: The handshake checks the token and the client's cursor.", P,
 "C: The subscription registry keeps each session's projections; a scope tracker keeps what each member may reach.", P,
 "C: The feed reader reads the workspace's changes from the log.", P,
 "C: The delta builder compares a change with the fingerprints, what each session holds, and hands put, patch or evict to the send lanes, which write frames to the socket."],
 cap="C4 component view: the sync server in V1, from the handshake to the send lanes")

zoom("Challenge 1 of 5 · the break", "The delta builder only knows how to add", "revoke-break", strip(("case", "Naive answer", "“When access is removed, the next query returns nothing, so the client stops getting updates.”"),
                  ("case", "Break", "The delta builder diffs results going forward: an empty result produces no frame, and nothing tells the device to delete.")), [
 "C: The same picture, with the feed reader, the delta builder and the fingerprints in play.", P, "C: The delta builder is marked.", P,
 "C: The naive answer: when access is removed, the next query returns nothing, so the client stops getting updates.", P,
 "C: But the delta builder only sends what changed in a result. An empty result produces no frame. Stopping the updates leaves every row already sent exactly where it was."], q=True, red=True, cap="C4 component zoom: the delta builder emits nothing for a lost scope")

S(plain("Challenge 1 of 5 · the options", "Five ways to take data back, before picking one", table(["Approach", "Keeps " + pid("S1"), "Fails when"], [
  ["A · stop sending updates (V1)", "no", "the rows stay on disk, readable offline"],
  ["B · hide on the client by a local permission check", "no", "the device decides; the data is still there"],
  ["C · a lease on local data", "eventually", "runner-up R1: next"],
  ["D · resync every affected session", "<b>yes</b>", "runner-up R2: correct, at a price"],
  ["E · access as data in the same feed, evicted by scope", "yes", "to be earned: after R1 and R2"]], "bt xs mx")), [
 "C: Five ways to take data back. Fast on the ones that fail on one obvious axis, slow on the two an interviewer would argue for.", P,
 "C: A is V1: stop sending updates. The rows stay on disk.", P,
 "C: B, hide them on the client with a local permission check. The device decides, and the data is still there for anyone who opens the database file.", P,
 "C: C, a lease: every row expires unless the client re-validates it. Correct eventually. Runner-up R1.", P,
 "C: D, reset every session whose access changed and resend what's left. Correct. Runner-up R2.", P,
 "C: And E, access as data in the same feed, with evictions by scope. I won't assert it. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Here's V1, exactly where we left it.", P,
 "C: The client is coloured: every row it holds carries an expiry, fifteen minutes, and it deletes what isn't renewed.", P,
 "C: And so is the sync server, which answers renewal requests: which of these may this member still see?"],
  how=[
 "C: How it works, step by step.", P,
 "C: Every row on Lena's laptop has an expiry, fifteen minutes.", P,
 "C: At ten fifteen the client asks the server to re-validate its forty thousand IDs.", P,
 "C: The server asks the database which ones Lena may still see,", P,
 "C: and the answer is all but the two thousand in project seven.", P,
 "C: So the server says: drop these two thousand,", P,
 f"C: and the client deletes them. After the lease, {ps('S1')} holds, and the device can't keep anything forever."],
  breaks=[
 "C: Where it breaks. On a number.", P,
 "C: The admin removes Lena at ten oh two.", P,
 "C: From ten oh two to ten fifteen, project seven is still on her screen and her disk: nine hundred times the one-second target.", P,
 "C: And if she goes offline at ten oh five, nothing renews the lease, but nothing tells her client to delete either, unless it deletes everything it can't renew, which breaks offline.", P,
 "C: Shorten the lease to one second to meet the target: two million sessions times five thousand objects,", P,
 "C: ten billion checks a second, to catch the handful of access changes that actually happen. That's the latency budget from chapter two, turned into a polling bill."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: The client deletes what it may no longer hold. Revocation is a write on the device, not a hidden row.", P,
 "C: What it adds: the server tells it, at once, and by scope. Access changes ride the same ordered feed, so nothing is checked on a timer."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival, on the same board.", P,
 "C: V1 again.", P,
 "C: The sync server is coloured: on any access change, it resets the member's sessions.", P,
 "C: And so is the database, which serves every reset session's working set again."],
  how=[
 "C: How it works.", P,
 "C: The admin removes Lena from project seven.", P,
 "C: The server sees that Lena's access changed, and decides to reset all her sessions.", P,
 "C: It tells the laptop: drop everything.", P,
 "C: It re-runs all her subscriptions against the database,", P,
 "C: and sends her forty-megabyte working set, without project seven.", P,
 f"C: Correct: project seven is gone and nothing else is lost. {ps('S1')} holds, and it's simple to reason about."],
  breaks=[
 "C: Where does it break?", P,
 "C: At ten oh two the admin makes project seven private, with five thousand people looking at it.", P,
 "C: Four thousand nine hundred and fifty sessions are reset.", P,
 "C: Each re-reads forty megabytes: about two hundred gigabytes, from the one shard that holds the workspace. That's chapter two's revocation estimate.", P,
 "C: Two hundred gigabytes re-sent, to remove two thousand tasks from each device.", P,
 "C: And task five-oh-one is also in project one, so it vanishes from four thousand screens and comes back.", P,
 "C: And all of that again, for every membership change in the workspace today. R2 fails on a number, not on correctness."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: Correctness by recomputing reach from current access, never trusting what was sent before.", P,
 "C: What it adds: only the difference. One tombstone per lost scope, objects still reachable through another home kept, on a lane that overtakes data."]))

mech_slide(1, T, "Access as data, evicted by scope", pid("S1"),
           "Memberships are rows in the same ordered feed. On an access change, recompute reach for held objects; send one eviction per lost scope, minus what is still reachable, ahead of data.",
           "A revoked object kept on a device; an update sent after its eviction; a multi-homed task wrongly removed.",
           "A homes index per held object in memory; a priority lane.", [
 "C: Now the mechanism, earned: access as data, evicted by scope.", P,
 f"C: It protects {ps('S1')}.", P,
 "C: Memberships are rows, and their changes travel in the same ordered feed as the tasks they govern. On an access change, the server recomputes reach for the objects each affected session holds, through any of their homes. It sends one eviction per lost scope, minus what's still reachable, on a lane ahead of data. And it checks reach again just before sending anything.", P,
 "C: It rules out a revoked object kept on a device, an update sent after its eviction, and a multi-homed task removed by mistake.", P,
 "C: It costs a homes index per held object in the server's memory, a priority lane, and access changes in the hot path."], part="Mechanism")

stage("Mechanism 1 · as a sequence", "One membership row, one eviction", "seq-evict", [
 "C: As a sequence.", P,
 "C: At ten oh two the admin deletes Lena's membership: sequence nine thousand one hundred and twenty.", P,
 "C: It's a row change like any other, in workspace w-one's order.", P,
 "C: The sync server reads it: an access change for Lena, project seven.", P,
 "C: It finds Lena's held objects whose homes no longer meet her scope.", P,
 "C: Task five-oh-one is also in project one: still reachable, so it's kept.", P,
 "C: It sends one frame, on the priority lane: evict scope p7, keep task five-oh-one, at sequence nine one two oh.", P,
 "C: Four tenths of a second later, the rows are deleted and the views re-render."],
 cap="Eviction as a sequence: the membership change travels in order; one frame removes a scope, keeping multi-homed objects")

zoom("Challenge 1 of 5 · the fix", "Reach tracked per held object; evictions first", "revoke-fix", strip(("fixb", "Mechanism", "session_object.homes ∩ member's projects = ∅ → evict. One frame per lost scope with a keep list; the lane drains evictions before patches; reach re-checked at send time."),
                  ("whyb", "Covers, and does not", "Online removal within 1 s, multi-homed tasks kept. Not a screenshot or a copy the member already made: that is policy, not sync.")) + rejl(*ST.rej(1)), [
 "C: The fix, on the same zoom.", P, "C: The scope tracker.", P, "C: And the send lanes.", P,
 "C: One level down: each held object carries its homes, and if none of them meets the member's projects any more, it's evicted. One frame per lost scope, with a keep list. The lane drains evictions before any patch, and reach is re-checked at send time, so a patch queued before the eviction is dropped.", P,
 "C: It covers removal within a second online, with multi-homed tasks kept. It doesn't cover a screenshot or a copy the member already made. That's policy, not sync, and I'd say so.", P,
 "C: Rejected: stop sending updates and let the copy go stale. The rows the member lost stay on the device, readable offline, for as long as it keeps them."], cap="C4 component zoom: the scope tracker and the send lanes")

S(tech(**ST.tech("sync")), ST.say("sync"))

stage("Challenge 1 of 5 · the data delta", "Homes per held object, a scope version per device", "erd-c1", [
 "C: That needs two columns chapter three didn't have, marked new.", P,
 "C: Homes, on each held object in the server's memory: the projects through which this session reaches it.", P,
 "C: And scope version, on the device: the version of the member's access it last applied. It matters in a moment."],
 cap="Data delta, challenge 1: session_object.homes and local_meta.scope_v")

api_build("Challenge 1 of 5 · the API delta", "evict: a scope, a keep list, a place in the order", "evict", [
  ('{"op": "evict", "scope": "p7",', ("S1",)),
  (' "keep": ["t-501"], "seq": 9120}', ("S1", "FR4")),
  ('{"op": "hello", "client": "c-9f",', (), "old"),
  (' "cursor": 8990, "scope_v": 41}', ("S1", "FR4"))], [
 "C: The contract gains one frame and one field, marked new.", P,
 f"C: Evict, by scope: one message instead of two thousand. That's {ps('S1')} at chapter two's price.", P,
 "C: With a keep list and a sequence, so the eviction sits in the same order as the data around it.", P,
 "C: And hello, unchanged so far, gains the scope version. You'll see why now."],
 delta=True)

push("Lena's laptop was offline since Monday. She was removed on Tuesday. She opens it on Friday, on a plane, with no network. What does she see?")
stage("Challenge 1 of 5 · one level deeper", "Purge before render", "seq-purge", [
 "C: This is the hard half of the crux.", P,
 "C: The laptop has been offline since Monday, with project seven on disk and scope version forty-one.", P,
 "C: On Tuesday, Lena was removed: the server's scope version for her is forty-two.", P,
 "C: On Friday, with a network, hello carries cursor eight nine nine oh and scope version forty-one.", P,
 "C: Forty-one isn't forty-two, so the server computes what she lost before anything else.", P,
 "C: The eviction is the first frame.", P,
 "C: The client purges, and only then renders. Project seven is never painted.", P,
 "C: Then the missed patches, in order."],
 cap="Reconnect after a removal: the scope check runs first, and the client purges before it renders")

zoom("Challenge 1 of 5 · the second fix", "The handshake checks scope before any data", "purge-fix", strip(("fixb", "Mechanism", "hello carries scope_v; a mismatch sends evictions before any data and the client renders nothing until they are applied. Rows are encrypted with a key the server re-issues per session."),
                  ("amb", "The honest limit", "Fully offline, the device can't learn anything. A key with a lifetime (days, by policy) bounds how long the rows stay readable; remote wipe is the device-management team's.")), [
 "C: The second fix, on the zoom.", P, "C: The handshake.", P,
 "C: Hello carries the scope version. A mismatch sends evictions before any data, and the client renders nothing from the store until they're applied. The rows on disk are encrypted with a key the server re-issues each session.",
 "C: And the honest limit, which I'd say out loud: on the plane, fully offline, the device can't learn anything. A key with a lifetime, days, by policy, bounds how long those rows stay readable; wiping a lost device is the device-management team's job. Sync can only promise before render on reconnect."], cap="C4 component zoom: the handshake checks the scope version first")

say_slide(["Access is data, in the same ordered feed",
           "One eviction per lost scope, minus what's still reachable",
           "Purge before render on reconnect; a key with a lifetime offline"], [
 P, "V: If asked, I'd say: memberships are rows in the same ordered feed as the tasks, so an access change reaches the server in order with the data it governs.", P,
 "V: The server recomputes reach for what each session holds and sends one eviction per lost scope, keeping what is still reachable through another project, on a lane that overtakes data.", P,
 "V: On reconnect the scope version is checked first and the client purges before it renders; fully offline, a key with a lifetime is the bound, and I'd say so.", "[pause: 1.0]",
 "N: That fix creates the next question: every change now goes through per-session work on the sync server. What happens when ten thousand of them arrive at once?"])

# ───────── Challenge 2 · 10,000 tasks, 5,000 screens ─────────
challenge(2, T, "10,000 tasks, 5,000 screens", "Monday at nine. An automation sets the due date on ten thousand tasks in a workspace where five thousand people are online. Where does that land?",
          ["N: Challenge two is fan-out, and the crux comes back: whatever you batch, an eviction must not wait behind it."])

stage("Challenge 2 of 5 · the trace", "One automation, fifty million queries", "seq-c2-storm", [
 "C: The trace.", P,
 "C: At nine, an automation sets the due date on ten thousand tasks.", P,
 "C: Ten thousand row changes reach the sync servers through the log.", P,
 "C: V1, per change, re-runs every affected subscription,", P,
 "C: ten thousand times five thousand: fifty million projection queries.", P,
 "C: On one shard that runs about ten thousand a second: five thousand seconds of work.", P,
 "C: Every other edit in the workspace waits behind it,", P,
 f"C: and updates arrive minutes late. {ps('L1')} broken for everyone in the workspace."],
 q=True, red=True, cap="Challenge 2 trace: re-running every subscription per change, on the shard that holds the workspace")

stage("Challenge 2 of 5 · the break", "V1 re-queries per change, per session", "v1-break", [
 "C: Version one, with the problem marked.", P,
 "C: The sync server does a query's worth of work per change per session,", P,
 "C: and the database pays for it."],
 cap="V1: the sync server and the database under fan-out")

S(plain("Challenge 2 of 5 · the options", "Four ways to fan out, one picked", table(["Approach", "Work per change", "Fails when"], [
  ["A · re-run each subscription's query (V1)", "one query per session", "50 M queries for one automation"],
  ["B · poll every N seconds", "one query per session per N", "the wait alone breaks 500 ms"],
  ["C · send each change to every session in the workspace", "a frame per session", "5,000 × 10,000 frames; and to sessions that can't see it"],
  ("pick", ["<b>D · invalidate by key, after-images, in-memory match</b>", "a lookup per holder", "a hot workspace still needs a budget: next"])], "bt xs mx") +
  line("The change is the data. Never read to find out what changed.", "a")), [
 "C: Four ways to fan out.", P,
 "C: A is V1: re-run each subscription's query. Fifty million queries.", P,
 "C: B, poll every few seconds. Fewer queries, and the wait alone breaks the half-second.", P,
 "C: C, broadcast every change to every session in the workspace. No queries, but fifty million frames, and frames to people who can't see the task.", P,
 "C: D, which I pick: invalidate by key. The change carries its after-image, the server matches it to the sessions holding that key, in memory.", P,
 "V: The change is the data. Never read to find out what changed."])

mech_slide(2, T, "Invalidate by key, coalesce, patch fields", pid("L1") + " at peak, without giving up " + pid("S1"),
           "An invalidator reads the log once, coalesces each object over 50 ms and routes after-images to the instances holding the workspace; each matches them to sessions in memory and sends field patches, one frame per session.",
           "A query per delivery; a frame per change; a session told about an object it can't reach.",
           "An index by project in memory; 50 ms on the path.", [
 "C: The mechanism: invalidate by key, coalesce, patch fields.", P,
 f"C: It protects {ps('L1')} at the peak, without giving up {ps('S1')}.", P,
 "C: A separate invalidator reads the change log once, keeps only the newest version of each object over a fifty-millisecond window, and routes the after-images to the sync servers holding that workspace. Each server looks them up by project and object in memory, compares versions with what each session holds, and sends field patches, one batched frame per session.", P,
 "C: It rules out a query per delivery, a frame per change, and a session told about an object it can't reach.", P,
 "C: It costs memory for an index by project, fifty milliseconds on the path, already in the budget, and versions that must be respected or patches go missing."], part="Mechanism")

stage("Challenge 2 of 5 · the fix", "An invalidator between the log and the servers", "v2", [
 "C: Version two. Everything from version one stays where it was.", P,
 "C: New: an invalidator, reading the change log once and routing coalesced changes to the sync servers that hold each workspace. The sync servers stop reading the whole log."],
 vtag="V2", cap="V2: the invalidator added; V1's boxes do not move")

stage("Mechanism 2 · as a sequence", "Ten thousand changes, one frame per session", "seq-fanout", [
 "C: As a sequence, on one sync server.", P,
 "C: Ten thousand row changes for w-one leave the database with their after-images.", P,
 "C: The invalidator keeps the newest version of each object over fifty milliseconds.", P,
 "C: It routes ten thousand invalidations once, only to the instances holding w-one.", P,
 "C: Sync server twelve reads them.", P,
 "C: Its index by project says: project five, nine hundred sessions here.", P,
 "C: For each session: is the held version older than the new one, and is the object still reachable?", P,
 "C: One batched frame per session, two thousand field patches,", P,
 "C: applied on the device in one transaction, one re-render."],
 cap="Fan-out as a sequence: coalesce once, route by workspace, match by key in memory, batch per session")

zoom("Challenge 2 of 5 · the fix, one level down", "Match in memory; batch per session", "fanout-fix", strip(("fixb", "Mechanism", "Feed reader: changes for this instance's workspaces, by project → sessions. Delta builder: held version &lt; new → patch the changed fields; enters the view → put; leaves → evict. One frame per session per window."),
                  ("whyb", "Covers, and does not", "50 M queries become 0, and 400 k deltas/s are lookups. Not a workspace whose burst is bigger than its budget: the lanes' job.")) + rejl(*ST.rej(2)), [
 "C: One level down, inside the sync server.", P, "C: The feed reader.", P, "C: And the delta builder.", P,
 "C: The feed reader takes only the workspaces this instance holds, indexed by project to sessions. The delta builder compares versions: older held version, patch the changed fields; an object entering a view, put; leaving it, evict. One frame per session per window.", P,
 "C: Fifty million queries become zero, and four hundred thousand deltas a second are memory lookups. It doesn't help a workspace whose burst is bigger than its whole budget. That's next.", P,
 "C: Rejected: re-running every affected subscription's query per change. Fifty million queries on the one shard that holds the workspace."], cap="C4 component zoom: the feed reader and the delta builder")

S(tech(**ST.tech("inval")), ST.say("inval"))

api_build("Challenge 2 of 5 · the API delta", "The client is told when it is behind", "delta", [
  ('{"op": "delta", "sub": 7, "seq": 9400,', (), "old"),
  (' "patch": [...],', (), "old"),
  (' "catching_up": true}', ("L1",))], [
 "C: The contract gains one field, marked new. A delta, as before, with its patches,", P,
 f"C: and catching up: true while this workspace is over its budget, so the board can say updating instead of pretending it's live. That keeps {ps('L1')} honest."],
 delta=True)

push("At 9:00:01, during that same burst, an admin makes project seven private. Does Lena's eviction wait behind 10,000 patches?")
stage("Challenge 2 of 5 · one level deeper", "Two lanes: access never waits", "seq-lanes", [
 "C: This is where batching would break the crux.", P,
 "C: At nine, ten thousand changes in w-one, on the data lane.", P,
 "C: A second later, project seven goes private, on the access lane.", P,
 "C: The access lane is read first, and never coalesced away.", P,
 "C: The access change reaches the sync server,", P,
 "C: and Lena's eviction goes out ahead of two thousand queued patches.", P,
 "C: A later patch for a project-seven task is checked for reach at send time, and dropped.", P,
 "C: And w-one, over its budget, gets a two-second window, labelled, so one workspace's burst doesn't slow the others."],
 cap="Priority lanes: access changes overtake data; a workspace over budget widens only its own window")

zoom("Challenge 2 of 5 · the second fix", "Lanes, budgets and a shed order", "lanes-fix", strip(("fixb", "Mechanism", "Two lanes: access before data, never coalesced. A per-workspace budget; over it, its window widens from 50 ms to 2 s and deltas say catching_up."),
                  ("amb", "Shed order", "First: presence and cursors. Then: field patches become one put per object. Never: evictions, or acks of a member's own edits.")), [
 "C: The second fix.", P, "C: The send lanes.", P,
 "C: Two lanes: access before data, never coalesced. Each workspace has a budget; past it, only its window widens, from fifty milliseconds to two seconds, and its deltas say catching up.",
 "C: And the shed order, decided in advance. First presence and cursors. Then field patches collapse into one put per object. Never evictions, and never the acknowledgement of a member's own edit."], cap="C4 component zoom: the send lanes")

say_slide(["Invalidate by key from after-images: no query per delivery",
           "Coalesce 50 ms, batch one frame per session",
           "Access lane first; per-workspace budgets; a shed order"], [
 P, "V: If asked, I'd say: changes carry their after-images, and an invalidator routes them by workspace, so each server matches them to sessions by key in memory, with no query per delivery.", P,
 "V: Each object's changes are coalesced over fifty milliseconds, and each session gets one batched frame of field patches.", P,
 "V: Access changes have their own lane that is never batched away, each workspace has a budget, and I've decided in advance what gets shed first.", "[pause: 1.0]",
 "N: That fix creates the next question: the server's order is now fast. What happens to a device that wasn't listening for five days?"])

# ───────── Challenge 3 · five days offline ─────────
challenge(3, T, "Five days offline, fifty edits", "A PM's phone was offline all week with fifty queued edits. Meanwhile a colleague moved one of those tasks into another project. The phone comes back. What happens?",
          ["N: Challenge three is conflicts. Not which algorithm is famous; which edits survive, and who decides."])

stage("Challenge 3 of 5 · the trace", "Fifty rows pushed back whole", "seq-c3-offline", [
 "C: The trace.", P,
 "C: Monday to Friday offline: fifty edits queued, cursor eight nine nine oh.", P,
 "C: On Wednesday a colleague moves task twelve into project nine, and sets the status of task thirty.", P,
 "C: On Friday the phone comes back. The naive client pushes each queued row, whole.", P,
 "C: Task thirty is overwritten with Monday's copy,", P,
 "C: and the colleague's status is gone, silently.", P,
 "C: Then: add a subtask under task twelve in project five.", P,
 f"C: But task twelve is in project nine now. Either the invariant breaks, or the edit vanishes. {ps('S2')}, broken twice."],
 q=True, red=True, cap="Challenge 3 trace: whole rows pushed back after five days")

stage("C4 level 3 · the client SDK", "Inside the client SDK", "comp-client", [
 "C: Before the fix, one level down: the client SDK's components.", P,
 "C: Live queries re-render only the keys that changed.", P,
 "C: The local store keeps rows with their versions.", P,
 "C: The mutation queue keeps pending edits, durable, by ID.", P,
 "C: The rebaser rebuilds what the screen shows: server state plus what's pending.", P,
 "C: The sync connection carries deltas in and pushes out.", P,
 "C: A tab bus tells other tabs to re-read, and a schema migrator owns the local schema. Both matter later."],
 cap="C4 component view: the client SDK, from a tap to the socket")

zoom("Challenge 3 of 5 · the break", "The queue holds rows, not intentions", "rebase-break", strip(("case", "Naive answer", "“Last write wins: push the queued rows; the newest timestamp wins.”"),
                  ("case", "Break", "A row is a snapshot: pushing it overwrites fields the user never touched, and a phone's clock picks the winner.")), [
 "C: The same picture, with the queue, the rebaser and the store in play.", P, "C: The rebaser is marked.", P,
 "C: The naive answer: last write wins. Push the queued rows; the newest timestamp wins.", P,
 "C: But a queued row is a snapshot. Pushing it overwrites every field the user never touched, and a phone's clock, which can be hours wrong, picks the winner."], q=True, red=True, cap="C4 component zoom: the rebaser has rows, not intentions")

S(plain("Challenge 3 of 5 · the options", "Five conflict policies, one picked", table(["Policy", "Keeps " + pid("S2"), "Fails when"], [
  ["A · last write wins, per object", "no", "~12 of 50 edits silently lost"],
  ["B · last write wins, per field", "mostly", "a move or a subtask that breaks an invariant still applies"],
  ["C · a CRDT for every object", "converges", "invariants and permissions can't be merged; for text, it's the right tool"],
  ["D · locks while editing", "yes", "offline for 30 days: nobody can hold a lock"],
  ("pick", ["<b>E · named mutators, server order, client rebase</b>", "yes", "a mutation can be rejected: shown, not silent"])], "bt xs mx")), [
 "C: Five conflict policies.", P,
 "C: A, last write wins per object: chapter two said about twelve of fifty edits lost.", P,
 "C: B, last write wins per field: most of those survive, but a move or a subtask that breaks an invariant still applies.", P,
 "C: C, a CRDT for every object. It converges, but a CRDT can't merge an invariant, like a task's parent being in the same project, or a permission. For the text of a description it's the right tool, and that's out of scope.", P,
 "C: D, locks. Nobody holds a lock for thirty days offline.", P,
 "C: E, which I pick: named mutators, ordered by the server, rebased on the client. A mutation can be rejected, but never silently."])

mech_slide(3, T, "Named mutators, server order, rebase", pid("S2"),
           "The client queues mutations by name and ID, not rows. The server runs each one against current rows, in the workspace's order, once per (client, mutation ID). The client shows server state plus pending mutations, re-applied on every new server state.",
           "An edit lost to a stale row; an edit applied twice; an invariant broken by an old intention.",
           "Mutators exist twice, on client and server; a rejection must be shown and explained.", [
 "C: The mechanism: named mutators, server order, rebase.", P,
 f"C: It protects {ps('S2')}.", P,
 "C: The client queues mutations by name and ID, never rows. The server runs each one against the current rows, in the workspace's order, exactly once per client and mutation ID. The client shows the server's state plus its pending mutations, re-applied on every new server state.", P,
 "C: It rules out an edit lost to a stale row, an edit applied twice, and an invariant broken by an old intention.", P,
 "C: It costs mutators written twice, on the client and the server, and a rejection that must be shown and explained."], part="Mechanism")

stage("Mechanism 3 · as a sequence", "Catch up, rebase, push by name", "seq-rebase", [
 "C: As a sequence.", P,
 "C: Hello, cursor eight nine nine oh.", P,
 "C: Patches up to nine thousand four hundred, including task thirty's status and task twelve's move.", P,
 "C: The client rebases: server rows, plus pending mutations forty-three to ninety-two re-applied.", P,
 "C: It pushes them by name: set title on task thirty, add subtask under task twelve.", P,
 "C: The server runs each mutator on the current rows, once per ID.", P,
 "C: Set title touches only the title. The colleague's status survives.", P,
 "C: Add subtask re-checks its invariant: task twelve is in project nine now, so the subtask goes there.", P,
 "C: Acknowledged up to ninety-two; fifty-seven rejected, because its task was deleted, and the phone shows why."],
 cap="Rebase as a sequence: the server's state first, then each named mutation re-run once")

zoom("Challenge 3 of 5 · the fix", "The queue holds intentions; the rebaser re-applies them", "rebase-fix", strip(("fixb", "Mechanism", "Queue: (client_id, mutation_id, name, args), durable before the UI updates. Rebaser: on each delta, rows = server rows; then re-run every pending mutation's client version."),
                  ("whyb", "Covers, and does not", "Concurrent edits to different fields, moves, invariants, replays. Not two people typing in one description: a text CRDT's job, out of scope.")) + rejl(*ST.rej(3)), [
 "C: The fix, on the zoom.", P, "C: The mutation queue.", P, "C: And the rebaser.", P,
 "C: The queue stores client ID, mutation ID, name and arguments, on disk before the UI updates. On every delta, the rebaser sets rows to the server's, then re-runs each pending mutation's client version on top.", P,
 "C: It covers concurrent edits to different fields, moves, invariants and replays. Not two people typing in the same description: that's a text CRDT's job, and out of scope.", P,
 "C: Rejected: last write wins on the whole object. About twelve of fifty offline edits silently lost, and a move that breaks an invariant still applied."], cap="C4 component zoom: the mutation queue and the rebaser")

S(plain("Mechanism 3 · the server's mutator, as pseudocode", "Idempotent by (client, mutation), ordered by the workspace",
  pseudo("push(client, muts):  -- ascending id\n  for m in muts:\n    if m.id <= last_mutation[client]: skip\n    tx: rows = read(m.args)    -- current\n      if !allowed(member, rows): reject\n      ok = MUTATORS[m.name](rows, m.args)\n      ok ? write(rows, seq = ws.next())\n         : reject(m.id, reason)\n      last_mutation[client] = m.id\n  ack(last_mutation[client])", hl=(3, 6, 9))), [
 "C: The server side, as pseudocode, key lines marked.",
 "C: Line three: anything at or below the client's last applied ID is skipped, so a replay after a reconnect is harmless. Line six: the named mutator runs on the current rows, after a permission check, and either writes with the next sequence number or rejects with a reason. Line nine: the last applied ID moves in the same transaction, so applied and recorded can't disagree."])

S(dia("Challenge 3 of 5 · the life of one mutation", "Queued, sent, applied or rejected; never lost", "state-mutation",
      cap="The lifecycle of a mutation: queued on disk, sent, applied once, or rejected and shown"), [
 "C: As a lifecycle, because this is where an edit gets lost if it's going to.", P,
 "C: A mutation starts queued, on disk, by ID.", "[+2]",
 "C: Pushing it makes it sent: maybe applied, maybe not.", "[+2]",
 "C: If the socket drops, it goes back to queued, and is sent again. The ID makes that safe.", P,
 "C: An acknowledgement at or above its ID: applied.", "[+2]",
 "C: Or an invariant fails, and it's rejected: rolled back on screen, with a reason shown. Never silently dropped."])

S(tech(**ST.tech("db")), ST.say("db"))

stage("Challenge 3 of 5 · the data delta", "Pending mutations on the device; the last applied on the server", "erd-c3", [
 "C: The data delta, marked new.", P,
 "C: Pending mutation, on the device: ID, name, arguments.", P,
 "C: And client state on the server: the last mutation applied per client. It's what makes a resend harmless."],
 cap="Data delta, challenge 3: pending_mutation on the device, client_state on the server")

api_build("Challenge 3 of 5 · the API delta", "The acknowledgement can say no", "ack", [
  ('{"op": "ack", "last_mutation": 92,', (), "old"),
  (' "rejected": [{"id": 57,', ("S2",)),
  ('   "reason": "task_deleted"}]}', ("S2",))], [
 "C: The acknowledgement gains a field, marked new. Still the last mutation applied,", P,
 f"C: and a list of rejected ones, by ID,", P,
 f"C: with a reason the UI can show. A rejected edit is visible, which is what {ps('S2')} asks for."],
 delta=True)

push("She has the app open in six browser tabs. Six queues, six sockets, six copies of the database?")
zoom("Challenge 3 of 5 · one level deeper", "One leader tab per device", "tabs-fix", strip(("fixb", "Mechanism", "One tab holds the socket and writes the store, elected with the Web Locks API; others send mutations to it and re-read changed keys on a BroadcastChannel signal."),
                  ("whyb", "Covers, and does not", "One queue, one cursor, one socket per device; a closed leader is replaced in milliseconds. Not two devices: those are two clients, by design.")), [
 "C: Six tabs is six clients by accident.", P, "C: The sync connection is held by one tab.", P, "C: And the tab bus tells the others.", P,
 "C: One leader tab, elected with the browser's Web Locks API, holds the socket and writes the store. The other tabs hand their mutations to it, and re-read changed keys when it signals on a BroadcastChannel.", P,
 "C: One queue, one cursor and one socket per device, and if the leader closes, another tab takes the lock in milliseconds. Two devices stay two clients, on purpose."], cap="C4 component zoom: the sync connection and the tab bus")

say_slide(["Queue intentions by name and ID, never rows",
           "The server orders and applies each once; the client rebases",
           "Rejections are shown; one leader tab per device"], [
 P, "V: If asked, I'd say: the client queues named mutations with an ID, not rows, and shows the server's state with its pending mutations re-applied on top.", P,
 "V: The server runs each mutator once, on current rows, in the workspace's order, so concurrent edits to different fields both survive and invariants are re-checked.", P,
 "V: A rejection comes back with a reason and is shown, and the browser keeps one leader tab, so a device is one client.", "[pause: 1.0]",
 "N: That fix creates the next question: every device now keeps a cursor and a socket. What happens when we deploy the servers holding two million of them?"])

# ───────── Challenge 4 · deploy at 10 a.m. ─────────
challenge(4, T, "Deploy at 10 a.m.", "It's ten in the morning and we need to ship a fix to the sync servers. Two million sockets are open. Walk me through the deploy.",
          ["N: Challenge four is operations: the tier that holds the sockets is the one you can't restart casually."])

stage("Challenge 4 of 5 · the trace", "One restart, 250 million row reads", "seq-c4-deploy", [
 "C: The trace.", P,
 "C: At ten, the deploy restarts sync server seven.", P,
 "C: Fifty thousand sockets close at once.", P,
 "C: Fifty thousand reconnects land on the other servers, in two seconds.", P,
 "C: Their caches are cold for those workspaces.", P,
 "C: Re-hydrating: fifty thousand sessions times five thousand rows, two hundred and fifty million row reads.", P,
 "C: Eight million rows a second for thirty seconds, against a million spare. Edits slow everywhere.", P,
 "C: Thirty seconds later, server eight restarts: again.", P,
 "C: Forty servers, forty storms, every deploy."],
 q=True, red=True, cap="Challenge 4 trace: a rolling restart of a tier that holds sockets and loads data")

stage("Challenge 4 of 5 · the break", "One tier holds sockets and loads rows", "v2-break", [
 "C: Version two, with the problem marked.", P,
 "C: The sync server holds two million sockets and also loads every row from the database. Restarting it is both a reconnect and a reload."],
 cap="V2: the sync server holds sockets and loads data")

mech_slide(4, T, "Brokers apart from loaders; resume by cursor", pid("L1") + " and " + pid("L2") + " through a deploy",
           "Split the sync server: brokers hold sockets, fingerprints and lanes; stateless loaders run queries and mutators behind an object cache keyed by version. Reconnects resume from the cursor; a drain tells clients when to come back.",
           "A deploy of query code moving a socket; a reconnect that reloads 5,000 rows; 50 k clients arriving in the same second.",
           "A second tier and a gRPC hop; a cache to size; drains take 30 minutes per broker.", [
 "C: The mechanism: brokers apart from loaders, and resume by cursor.", P,
 f"C: It protects {ps('L1')} and {ps('L2')} through a deploy.", P,
 "C: Split the sync server. Brokers hold sockets, fingerprints and lanes, and change rarely. Stateless loaders run queries and mutators, behind an object cache keyed by object and version. A reconnect resumes from the client's cursor, and a drain tells clients when to come back.", P,
 "C: It rules out a change to query code moving a single socket, a reconnect that reloads five thousand rows, and fifty thousand clients arriving in the same second.", P,
 "C: It costs a second tier and a gRPC hop, a cache to size, and drains that take thirty minutes per broker."], part="Mechanism")

stage("Challenge 4 of 5 · the fix", "Loaders and an object cache behind the brokers", "v3", [
 "C: Version three. The sync server keeps its place, now only a broker; its direct line to the database is gone.", P,
 "C: New: object loaders, stateless, which run projections and mutators against the database,", P,
 "C: and an object cache, Redis, keyed by object and version, so a reconnect wave reads memory, not the database."],
 vtag="V3", cap="V3: loaders and an object cache added; the broker no longer reads the database")

stage("Mechanism 4 · as a sequence", "Deploy loaders freely; drain brokers slowly", "seq-drain", [
 "C: As a sequence.", P,
 "C: At ten, loaders are deployed. Not one socket moves.", P,
 "C: At ten oh five, sync server seven starts a thirty-minute drain.", P,
 "C: It tells each client: reconnect after this many milliseconds, spread over thirty minutes, jittered.", P,
 "C: About twenty-eight a second arrive elsewhere, with hello, a cursor and their subscriptions.", P,
 "C: The new broker asks the loaders for rows changed since the cursor: cache hits.", P,
 "C: Seconds of patches, not five thousand rows each.", P,
 "C: At ten thirty-five server seven is empty, and restarts."],
 cap="Deploys as a sequence: loaders roll freely; a broker drains over 30 minutes; reconnects resume by cursor")

S(tech(**ST.tech("loader")), ST.say("loader"))
S(tech(**ST.tech("cache")), ST.say("cache"))

api_build("Challenge 4 of 5 · the API delta", "The server can say when to come back", "reconnect", [
  ('{"op": "reconnect",', ("L1",)),
  (' "after_ms": 734000}', ("L1", "L2"))], [
 "C: The contract gains one frame, marked new.", P,
 "C: Reconnect: a broker is going away.", P,
 f"C: After this many milliseconds, chosen per client across the drain window. Until then the client keeps its socket and stays live, so {ps('L1')} holds, and it reads from disk throughout, so {ps('L2')} does too."],
 delta=True)

push("Some phones haven't updated the app in months. You've changed the task schema twice since. What does their client send, and what do you send back?")
zoom("Challenge 4 of 5 · one level deeper", "Two schema versions back, then a reset", "mig-fix", strip(("fixb", "Mechanism", "hello carries schema_v. Servers speak N and N−2: projections translate rows down. Older than N−2, or a cursor older than the 7-day log: reset that subscription, keep the pending queue, rebase."),
                  ("whyb", "Covers, and does not", "Old apps keep working for two releases; a reset is a reload, never a lost edit. Not a new mutator an old client doesn't know: it can't send it.")), [
 "C: Version skew is a deploy problem too.", P, "C: The schema migrator.", P,
 "C: Hello carries the schema version. Servers speak the current version and the two before it, translating rows down in the projection. Older than that, or a cursor older than the seven-day log: reset that subscription, keep the pending queue, and rebase on top.", P,
 "C: Old apps keep working for two releases, and a reset is a reload, never a lost edit. An old client can't send a mutator it doesn't know, which is fine."], cap="C4 component zoom: the schema migrator")

stage("Challenge 4 of 5 · the data delta", "The device records its schema", "erd-c4", [
 "C: The data delta, one column.", P,
 "C: Schema version, on the device. The handshake sends it."],
 cap="Data delta, challenge 4: local_meta.schema_v")

api_build("Challenge 4 of 5 · the API delta for skew", "hello says which schema it speaks", "hello", [
  ('{"op": "hello", "client": "c-9f",', (), "old"),
  (' "cursor": 8990, "scope_v": 41,', (), "old"),
  (' "schema": 14}', ("FR4",))], [
 "C: And hello, one last time: the client, the cursor, and the scope version from challenge one,", P,
 "C: and the schema version, new."],
 delta=True)

say_slide(["Brokers hold sockets; loaders run queries",
           "Resume by cursor; drain with jitter over 30 minutes",
           "Serve schema N and N-2; reset past that, keep the queue"], [
 P, "V: If asked, I'd say: I split the brokers, which hold sockets and fingerprints and rarely change, from stateless loaders behind an object cache, so most deploys move no socket at all.", P,
 "V: A broker deploy is a thirty-minute jittered drain, and every reconnect resumes from the client's cursor instead of reloading.", P,
 "V: Servers speak two schema versions back; older clients reset a subscription but keep their pending edits.", "[pause: 1.0]",
 "N: That fix creates the last question. Every part now claims to be correct. How would you know a client isn't?"])

# ───────── Challenge 5 · how would you know a client is wrong? ─────────
challenge(5, T, "How would you know a client is wrong?", "A customer says: “a task someone closed yesterday still shows open on my phone.” Everything is green. How would you have known first?",
          ["N: Challenge five is observability, and here the failure is a confident, wrong screen."])

S(trace("Challenge 5 of 5 · the trace", "A missed patch, and a week of green", [
  ("Day 0", "a release drops patches for one field when a projection's filter changes"),
  ("Day 0 →", "socket uptime, error rate, p95 lag: green; every frame acknowledged"),
  ("Day 3", "thousands of phones show tasks open that were closed"),
  ("Day 7", B("a customer finds out in a meeting, from a colleague's screen"))],
  hedge=("What the dashboards saw", "Nothing. A missing frame produces no error."),
  why_table="seven days across a fleet of phones: nothing is exchanged that shows the fault, so a timeline, not a sequence"), [
 "C: The trace.", P, "C: A release drops patches for one field when a projection's filter changes.", P,
 "C: Socket uptime, error rates and lag stay green. Every frame that is sent is acknowledged.", P,
 "C: By day three, thousands of phones show closed tasks as open.", P,
 "C: On day seven a customer finds out in a meeting, from a colleague's screen.", P,
 "C: Nothing moved on any dashboard. A frame that was never sent produces no error."])

zoom("Challenge 5 of 5 · the fix", "A checker that compares copies, not machines", "audit-fix", rejl(*ST.rej(5)), [
 P, "C: The fix is a component in the sync server, because that's where the server knows what each client should hold: the audit checker.", P,
 "C: Rejected: socket uptime and error-rate dashboards. A client missing one update, or holding a revoked row, reports nothing; only checks with known answers see it."], cap="C4 component zoom: the audit checker")

S(plain("Challenge 5 of 5 · the fix, one level down", "Four checks with known answers", cards(
  ("grn", "Divergence audit", "Clients send a hash of each subscription's (id, version) pairs every few minutes; the server compares it with the fingerprints. A mismatch: a resync of that subscription, and a counter."),
  ("grn", "Revocation canaries", "Synthetic members removed from synthetic projects every minute, in every region: the eviction must arrive within 1 s."),
  ("grn", "Lag SLOs, end to end", "Commit to apply, measured on devices: p95 &lt; 500 ms; catch-up by cursor; reset rate."),
  ("", "Rebase health", "Rejection rate per mutator; queue age on devices; replays skipped."), cols=2)), [
 "C: One level down, four checks with known answers.", P,
 "C: A divergence audit: every few minutes a client sends a hash of each subscription's IDs and versions. The server compares it with its fingerprints. A mismatch resyncs that subscription and counts. That release would have shown up as a step change within the hour.", P,
 "C: Revocation canaries: every minute, in every region, a synthetic member is removed from a synthetic project, and the eviction must arrive within a second.", P,
 "C: Lag measured end to end, on devices: commit to apply, ninety-fifth percentile under five hundred milliseconds, plus catch-up and reset rates.", P,
 "C: And rebase health: the rejection rate per mutator, the age of queues on devices, and replays skipped."])

api_build("Challenge 5 of 5 · the API delta", "The client reports what it holds, as a hash", "audit", [
  ('{"op": "audit", "sub": 7,', ("S2",)),
  (' "hash": "9f3c…", "seq": 9400}', ("S1", "S2"))], [
 "C: The contract gains one frame, marked new.", P,
 "C: Audit, for one subscription,", P,
 f"C: with a hash of what it holds, as of a sequence number. Sixteen bytes that check {ps('S1')} and {ps('S2')} on the device itself."],
 delta=True)

S(plain("Challenge 5 of 5 · reading the signals", "Symptoms in pairs: what each one means", table(["Symptom", "Paired with", "Means"], [
  ["Audit mismatches up", "one release, one projection", "a delta bug: roll back, resync that projection"],
  ["Audit mismatches up", "one broker only", "fingerprints lost on that broker: drain it"],
  ["Revocation canary late", "access lane depth up", "the lane is starved: page"],
  ["Lag p95 up", "catching_up on one workspace", "a burst within its budget: no action"],
  ["Rejections up", "one mutator, one client version", "client and server mutators disagree"]], "bt sm")), [
 "C: Read symptoms in pairs; a number alone is not a diagnosis.", P,
 "C: Audit mismatches up, all from one release and one projection: a delta bug. Roll back and resync that projection.", P,
 "C: Audit mismatches up on one broker only: its fingerprints are wrong. Drain it.", P,
 "C: The revocation canary late, with the access lane's depth up: the lane is starved. That pages.", P,
 "C: Lag up, with one workspace catching up: a burst within its budget. No action.", P,
 "C: Rejections up for one mutator and one client version: the client and server versions of that mutator disagree."])

push("And if the audit itself is wrong, or silently stops running?")
S(plain("Challenge 5 of 5 · one level deeper", "Check the checker", cards(
  ("grn", "Inside canaries must see theirs", "A canary member who keeps access must still hold every object: a broken canary fails loudly, not quietly."),
  ("amb", "Silence is a failure", "No audit or canary result for 5 minutes pages: an alert that cannot fire is not an alert."), cols=2)), [
 P, "C: Canary members who keep their access must still hold every object. If the canary breaks, the inside check fails loudly, instead of the outside one passing quietly.", P,
 "C: And silence is a failure. No audit or canary result for five minutes pages too. An alert that cannot fire is not an alert."])

say_slide(["Clients hash what they hold; the server compares",
           "Revocation canaries every minute, in every region",
           "Lag measured on devices; silence pages"], [
 P, "V: If asked, I'd say: clients periodically send a hash of each subscription's IDs and versions, and the server compares it with what it believes they hold, so a missed patch shows up as a mismatch, not a complaint.", P,
 "V: Synthetic members are removed from synthetic projects every minute, in every region, and the eviction must arrive within a second.", P,
 "V: Lag is measured on devices from commit to apply, and a check that stops reporting pages like a check that fails.", "[pause: 1.0]"])
