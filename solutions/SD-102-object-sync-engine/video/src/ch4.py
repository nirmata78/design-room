from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 3   # challenges


def mech4(kicker, title, protects, how, rules, costs, say):
    """A mechanism of V1 (not a challenge's): the same four blocks as mech_slide(), as cards."""
    S(plain(kicker, title, cards(("blu", "Protects", protects), ("grn", "How it works", how),
                                 ("red", "Rules out", rules), ("amb", "Costs", costs), cols=2)), say)


# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 carries what the two numbers forced; three challenges change it", [
 "C: The design. Version one is not a toy: it already carries what chapter two's two numbers forced, partial sync, many servers that decide in memory, and edits that survive days offline. I'll build it in three parts: the containers, how a change reaches a screen, and how an edit survives offline. Then the interviewer breaks it three times."])

stage("C4 level 2 · containers", "V1: a replica, a log keyed by workspace, push", "v1", [
 "C: Version one, in the order an edit travels.", P,
 "C: The member, on any device.", P,
 "C: The client SDK: a local store, a durable queue of pending mutations, and a rebaser, holding about forty megabytes.", P,
 "C: One WebSocket to a sync server: forty of them, each owning a slice of the change log, with sockets routed to the owner of their workspace. It runs mutators, loads snapshots and keeps held versions.", P,
 "C: The work graph database, PostgreSQL, sharded by workspace: the system of record, with a sequence per workspace.", P,
 "C: Change capture from its write-ahead log into one Kafka topic, keyed by workspace. Each sync server reads the partitions it owns. Search's indexer is the topic's other reader, outside this system.", P,
 "C: Automations send bulk mutations over HTTPS, through the same mutators.", P,
 "C: And search stays a separate service, for what isn't on the device."],
 vtag="V1", cap="V1: the C4 container view: a replica on the client, sync servers that own the log's partitions, the database's change feed")

stage("Flow · FR2 and FR3 on V1", "An edit on one device, live on another", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: the edit applies locally.", P,
 "C: Two: the mutation goes up the socket.", P,
 "C: Three: a transaction runs the mutator.", P,
 "C: Four: the commit lands in the workspace's partition.", P,
 "C: Five: the owning server reads it and patches every holder."],
 cap="V1 happy path: local apply, push, commit, change log, patch to every holder")

S(tech(**ST.tech("client")), ST.say("client"))
S(tech(**ST.tech("log")), ST.say("log"))

_h, _rows = ST.topology("log")
_tp = ST.topology_data("log")
S(plain("V1 · the change log, configured", "One topic, keyed by workspace, 256 partitions", table(_h, _rows, "bt xs") +
  cards(("blu", "Why the key is ws_id", _tp["key_why"]), ("amb", "Why 256 partitions", _tp["partitions_why"]), cols=2)), [
 "C: How the change log is configured, because an interviewer will ask.", P,
 "C: One topic, ws dot changes, fed by one Debezium connector per shard, keyed by workspace, two hundred and fifty-six partitions, three days kept. Each sync server reads the partitions assigned to it, not through a consumer group, so a rebalance never moves sockets. The search indexer is an ordinary consumer group.", P,
 "C: The key is the workspace because the order this design needs is per workspace: a task, its homes and its membership in commit order, with a cursor that is one number. No mutator spans workspaces.", P,
 "C: Two hundred and fifty-six partitions: about fifty for the peak, five times headroom, six per server."])

S(plain("V1 · keys I'd reject", "Why not task_id or project_id", table(["Key", "What breaks"], [
  ["<code>task_id</code>", _tp["keys_rejected"][0][1]],
  ["<code>project_id</code>", _tp["keys_rejected"][1][1]],
  ["one topic per table (Debezium's default)", "a membership change and the task changes it governs arrive on different topics, in no shared order"]], "bt sm")), [
 "C: And the keys I'd reject, said aloud.", P,
 "C: Task ID spreads a hot workspace nicely, but a membership change and the task it hides land on different partitions, so an eviction can overtake or trail the data it governs. And a cursor becomes two hundred and fifty-six offsets.", P,
 "C: Project ID: a task in three projects has no single key, and moving it changes its key, so its changes can reorder.", P,
 "C: And Debezium's default, a topic per table: the membership table and the task table would have no shared order at all. So the connector routes every table into one topic."])

# ═════════ V1, part 2: how a change reaches a screen ═════════
stage("C4 level 3 · the sync server", "Inside the sync server, as V1 has it", "comp-sync-v1", [
 "C: How a change reaches a screen, one level down: the sync server's components.", P,
 "C: The handshake checks the token and the client's cursor.", P,
 "C: The subscription registry keeps each session's projections.", P,
 "C: The feed reader reads the partitions this server owns, from the change log.", P,
 "C: A scope tracker keeps what each member may reach. It matters in challenge one.", P,
 "C: And the delta builder: it compares each change with the held versions, what each session has, and hands put, patch or del to the send lanes, which write frames to the sockets."],
 cap="C4 component view: the sync server in V1, from the handshake to the send lanes")

stage("V1 · a change, end to end", "Ten thousand changes, one frame per session", "seq-fanout", [
 "C: As a sequence, with the worst case: an automation at nine.", P,
 "C: Ten thousand changes for w-one, all into partition seventeen, in order.", P,
 "C: Server twelve owns partition seventeen and reads it, always; nobody asks it to.", P,
 "C: It coalesces: for fifty milliseconds, one entry per object, the newest after-image.", P,
 "C: Task five changed three times: one entry, with the union of the changed fields.", P,
 "C: Every fifty milliseconds the window goes to the delta builder, in order.", P,
 "C: Two indexes: object to the sessions holding it, project to subscriptions.", P,
 "C: Per session: put, patch, del or nothing.", P,
 "C: One frame per session per window,", P,
 "C: one transaction and one re-render on the device. No query ran."],
 cap="Fan-out in V1: the owning server reads its partition, coalesces per object, matches in memory, one frame per session")

S(plain("V1 · coalesce, exactly", "The feed reader keeps the newest version of each object", pseudo(
  "on record r from an owned partition:\n"
  "  if r.table in ACCESS: on_access(r); continue\n"
  "  w = window[r.ws]           # one per workspace\n"
  "  e = w.get(r.id)\n"
  "  if e is None or r.v > e.v:\n"
  "    w[r.id] = (after=r.after, v=r.v,\n"
  "               fields=(e.fields if e) | r.changed)\n"
  "every 50 ms per workspace:  # 2 s over its budget\n"
  "  route(sorted(w.values(), by v)); w.clear()\n"
  "  commit the partition's offset", hl=(2, 5, 9))), [
 "C: Coalescing, exactly, because it's easy to hand-wave.",
 "C: For each record from an owned partition: an access change, a membership row, is never coalesced; it goes straight on. That's line two, and challenge one.",
 "C: Everything else goes into a window per workspace, keyed by object. If the object isn't there, or this version is newer, keep the newest after-image, and remember the union of the fields that changed across the window, so a patch still carries every one of them.",
 "C: Every fifty milliseconds, the window is routed in version order and cleared, and only then is the partition's offset committed. If the server dies before that, it re-reads from the last commit; versions make the repeat harmless. And a workspace over its budget gets a two-second window instead, with catching up set in its frames, so one noisy workspace slows only itself."])

S(plain("V1 · route one change", "Decide per session from held versions, in memory", pseudo(
  "route(e):           # e: newest after-image\n"
  "  for s in held_by[e.id]:          # it is held\n"
  "    h = s.version[e.id]\n"
  "    if h >= e.v: continue          # a duplicate\n"
  "    if not s.matches(e.after): send(s, del)\n"
  "    else: send(s, patch(h, e.v, e.fields))\n"
  "  for sub in subs_of[e.after.homes]:  # may enter\n"
  "    if e.id not in sub.s.version \\\n       and sub.matches(e.after):\n"
  "      send(sub.s, put(e.after))\n"
  "flush: one frame per session"
  , hl=(4, 5, 8))), [
 "C: And the delta builder's decision, which is chapter three's table as code.",
 "C: For every session that holds the object: if it already has this version, nothing. If the new row no longer matches that session's view, a del. Otherwise a patch from the version it holds, with the changed fields. The after-image is what makes the match possible without a query: the whole row is in hand.",
 "C: Then the subscriptions that could take a new object, found by its projects: if the session doesn't hold it and it matches, a put of the whole row.",
 "C: And at the end of the window, one frame per session."])

zoom("V1 · the fan-out, one level down", "Match in memory; batch per session", "fanout-fix", strip(("fixb", "Mechanism", "Feed reader: owned partitions only; one entry per object per 50 ms window. Delta builder: held version &lt; new → patch the changed fields; enters the view → put; leaves → del. One frame per session per window."),
                  ("whyb", "Covers, and does not", "400 k deliveries a second become memory lookups; a burst costs one frame per session per window. Not access: a membership change is never coalesced (challenge 1).")) +
     rejl("Re-running every affected subscription's query per change", "10,000 changes × 5,000 sessions = 50 M queries on the one shard that holds the workspace."), [
 "C: The same thing on the component view.", P, "C: The feed reader.", P, "C: And the delta builder.", P,
 "C: The feed reader reads only its own partitions and keeps one entry per object per window. The delta builder compares versions and sends put, patch or del, one frame per session per window.", P,
 "C: Four hundred thousand deliveries a second become memory lookups. What it doesn't do: coalesce access. A membership change goes straight through, and challenge one is why.", P,
 "C: Rejected: re-running each affected subscription's query on every change. Ten thousand changes times five thousand sessions is fifty million queries on one shard."],
 cap="C4 component zoom: the feed reader and the delta builder")

stage("V1 · when the feed reader is used", "Subscribe: a snapshot, then the tail", "seq-subscribe", [
 "C: So when is the feed reader involved? Not when a client subscribes: a subscription never starts a Kafka consumer. It's a row in the registry's memory. Here's the hand-over.", P,
 "C: The phone subscribes to the board of project five.", P,
 "C: The registry marks subscription seven as loading, and from this moment holds on to any change for project five that the feed reader routes to it.", P,
 "C: It reads the board's rows in Lena's scope, and the workspace's sequence, in one database read.", P,
 "C: Two thousand rows, as of nine thousand.", P,
 "C: They go down as puts, at sequence nine thousand.", P,
 "C: The changes it held on to: anything at or below nine thousand is already in the snapshot and dropped; anything above is kept.", P,
 "C: And from nine thousand and one on, subscription seven is live, fed by the same feed reader as everything else."],
 cap="A subscription: a snapshot as of a sequence, then the changes above it from the feed reader that is already running")

S(plain("V1 · what a server keeps, and what it doesn't", "Nothing is buffered for a device that isn't listening", cards(
  ("blu", "Always", "The feed reader reads every record of its owned partitions, whether or not anyone holds the object; an unheld object costs one hash lookup and is dropped."),
  ("grn", "Per open session", "Its subscriptions and held versions (object → version): about 4 GB per server. Rebuilt from a snapshot when a session arrives."),
  ("red", "For a disconnected device", "Nothing. When the socket closes, its state is dropped. The rows in the database, with their versions and 30 days of tombstones, are the buffer."),
  ("amb", "On reconnect", "hello with the cursor: the rows of its views changed since, as puts and dels, in sequence order. Then the tail, live."), cols=2)), [
 "C: Two questions an interviewer will ask.", P,
 "C: Does the server read every event? Every event of its partitions; an object nobody here holds costs one hash lookup.", P,
 "C: Per open session: subscriptions and held versions, rebuilt from a snapshot.", P,
 "C: For an offline device: nothing. No queue of changes waits for it; the rows, their versions and thirty days of tombstones are the buffer.", P,
 "C: On return, hello carries the cursor: the rows changed since, then the live tail."])

S(tech(**ST.tech("sync")), ST.say("sync"))

# ═════════ V1, part 3: how an edit survives offline — rebase ═════════
stage("C4 level 3 · the client SDK", "Inside the client SDK", "comp-client", [
 "C: How an edit survives days offline, one level down into the client SDK.", P,
 "C: Live queries re-render only the keys that changed.", P,
 "C: The local store keeps the server's rows with their versions.", P,
 "C: The mutation queue keeps pending edits, durable, by ID.", P,
 "C: The rebaser rebuilds what the screen shows: the server's rows plus what's pending.", P,
 "C: The sync connection carries frames in and pushes out. In a browser only one tab holds it, the leader; other tabs send their edits through it.", P,
 "C: The tab bus tells the other tabs to re-read, and a schema migrator owns the local schema, for challenge two."],
 cap="C4 component view: the client SDK, from a tap to the socket")

S(plain("V1 · the conflict policy", "Five policies; the contention number picks one", table(["Policy", "Keeps " + pid("S2"), "Fails when"], [
  ["A · last write wins, per object", "no", "~12 of 50 offline edits silently lost"],
  ["B · last write wins, per field", "mostly", "a move or a subtask that breaks an invariant still applies"],
  ["C · a CRDT for every object", "converges", "invariants and permissions can't be merged; for text, it's the right tool"],
  ["D · locks while editing", "yes", "offline for 30 days: nobody can hold a lock"],
  ("pick", ["<b>E · named mutators, server order, client rebase</b>", "yes", "a mutation can be rejected: shown, not silent"])], "bt xs mx")), [
 "C: First the policy, because rebase only makes sense once you've picked it.", P,
 "C: A, last write wins per object: about twelve of fifty offline edits lost.", P,
 "C: B, per field: most survive, but a broken invariant still applies.", P,
 "C: C, a CRDT for every object: it converges, but can't merge an invariant or a permission. Right for description text, which is out of scope.", P,
 "C: D, locks: nobody holds a lock for thirty days offline.", P,
 "C: E, which I pick: named mutators, ordered by the server, rebased on the client. A mutation can be rejected, but never silently."])

mech4("V1 · mechanism: rebase", "Named mutators in the server's order; the client rebases",
      pid("S2") + " and " + pid("L2"),
      "Queue mutations by name. The server runs each on current rows, in order, once per (client, id); the client re-runs pending ones on the server's rows.",
      "A lost edit, a double apply, a broken invariant, a device clock picking the winner.",
      "Mutators written twice; a rejection must be shown.", [
 "C: The mechanism: rebase on named mutators.", P,
 f"C: It protects {ps('S2')}, and {ps('L2')}: the screen never waits for the server.", P,
 "C: The client queues mutations by name, never rows. The server runs each on current rows, in order, once per client and ID. The client shows the server's rows with pending mutations re-run on top, whenever those rows move: the rebase, like rebasing local commits onto a new upstream.", P,
 "C: It rules out a lost edit, a double apply, a broken invariant and a device clock picking the winner.", P,
 "C: It costs mutators written twice, and rejections that must be shown."])

stage("V1 · rebase on the client", "Throw away the overlay, move the base, re-run my edits", "seq-rebase-client", [
 "C: Rebase on the client, step by step.", P,
 "C: Two edits pending: a title on task thirty, a subtask under task twelve.", P,
 "C: The screen shows server rows at eight nine nine oh, with both on top.", P,
 "C: A delta: task thirty is done, task twelve moved to project nine.", P,
 "C: It's applied to the server rows only; the base moves to nine thousand four hundred.", P,
 "C: The old overlay is thrown away, never patched in place.", P,
 "C: Both pending mutations re-run on the new base.", P,
 "C: The screen shows done with the new title, and the subtask in project nine.", P,
 "C: Later the ack for fifty-seven arrives,", P,
 "C: and both leave the queue: the server's rows now say what they said."],
 cap="Client rebase: the delta moves the base; the overlay is rebuilt by re-running the pending mutations")

S(plain("V1 · rebase, as code", "Server rows first, then my pending edits, every time", pseudo(
  "on frame f:                       # delta or ack\n"
  "  tx:\n"
  "    base.apply(f.put, f.patch, f.del)  # server rows\n"
  "    queue.drop(id <= f.last_mutation)\n"
  "    for r in f.rejected: queue.drop(r.id); toast(r)\n"
  "    keys = f.keys | queue.keys\n"
  "    view = base.read(keys)            # discard overlay\n"
  "    for m in queue (ascending id):\n"
  "      view = CLIENT_MUTATORS[m.name](view, m.args)\n"
  "  render(changed(keys))", hl=(3, 7, 9))), [
 "C: The client side as code, key lines marked.",
 "C: Line three: the frame changes the server rows, and only them. Line seven: the view is rebuilt from those rows, so the old optimistic result is thrown away. Line nine: every pending mutation is re-run, in order, by name. Acked mutations leave the queue first, rejected ones leave with a message on screen, and only the keys that changed re-render."])

stage("V1 · rebase on the server", "Each intention re-run on current rows, once", "seq-rebase-server", [
 "C: The server's side, with three edits made offline.", P,
 "C: Wednesday: a colleague closes thirty, moves twelve, deletes forty-four.", P,
 "C: Friday: hello, the rows since the cursor, and a client rebase.", P,
 "C: Then three mutations by name: title on thirty, subtask under twelve, due date on forty-four.", P,
 "C: Each runs on current rows, in order, once per ID.", P,
 "C: Set title writes only the title. The colleague's status survives: two edits to different fields both win.", P,
 "C: Add subtask re-checks its invariant: task twelve is in project nine now, so the subtask is homed in project nine.", P,
 "C: Set due date finds task forty-four deleted: rejected, with a reason.", P,
 "C: The ack says sixty-one, with sixty-one rejected, and the phone shows why."],
 cap="Server rebase: named mutations re-run on current rows; different fields both survive, invariants are re-checked, a dead target is rejected")

S(plain("V1 · the server's mutator, as code", "Idempotent by (client, mutation), ordered by the workspace",
  pseudo("push(client, muts):  -- ascending id\n  for m in muts:\n    if m.id <= last_mutation[client]: skip\n    tx: rows = read(m.args)    -- current\n      if !allowed(member, rows): reject\n      ok = MUTATORS[m.name](rows, m.args)\n      ok ? write(rows, seq = ws.next())\n         : reject(m.id, reason)\n      last_mutation[client] = m.id\n  ack(last_mutation[client])", hl=(3, 6, 9))), [
 "C: The server side, key lines marked.",
 "C: Line three: anything at or below the client's last applied ID is skipped, so a replay after a reconnect is harmless. Line six: the named mutator runs on the current rows, after a permission check, and either writes with the next sequence number or rejects with a reason. Line nine: the last applied ID moves in the same transaction, so applied and recorded can't disagree."])

S(plain("V1 · who wins, case by case", "The conflict cases, and what decides each", table(["Case", "Example", "Outcome"], [
  ["different fields of one object", "my title, their status", "both kept: a mutator writes only its fields"],
  ["the same field", "both set the due date", "the one the server applies later; never a device clock"],
  ["an invariant", "a subtask under a task that moved", "the mutator re-checks and adapts, or rejects"],
  ["the target is gone", "edit a deleted task", "rejected, with a reason on screen"],
  ["a replay", "the same mutation sent twice", "skipped: its id ≤ last_mutation"]], "bt sm")), [
 "C: So, who wins, case by case.", P,
 "C: Different fields of one object: both. A mutator writes only its own fields.", P,
 "C: The same field: whichever the server applies later. Arriving after five days offline, that's usually the phone's, and that's a product decision I'd state; a mutator that must not overwrite can carry the version it expects and be rejected instead.", P,
 "C: An invariant: the mutator re-checks it on current rows, and adapts or rejects.", P,
 "C: A deleted target: rejected, with a reason on screen.", P,
 "C: And a replay: skipped, by ID."])

S(dia("V1 · the copy's lifecycle, updated", "Rebase adds two transitions", "state-copy-v1",
      cap="The lifecycle of a copy, stage 2: a delta while pending rebases; a rejection rolls back"), [
 "C: And the copy's lifecycle from chapter three, with what rebase adds, marked new.", P,
 "C: While pending, a delta doesn't end the state: the base moves and my edits are re-run on top. It stays pending.", P,
 "C: And a rejection rolls the copy back to the server's version, synced, with the reason shown."])

S(tech(**ST.tech("db")), ST.say("db"))

say_slide(["Partial sync by projection; one topic keyed by workspace",
           "Owned partitions, coalesced per object, matched in memory",
           "Named mutators in server order; the client rebases"], [
 P, "V: If asked, I'd say: each device holds only what its member opens, and every commit flows through one log keyed by workspace, so each workspace has one order and one sync server that owns it.", P,
 "V: That server coalesces each object over fifty milliseconds and decides put, patch or delete against held versions in memory, one frame per session, with no query per delivery.", P,
 "V: Edits are named mutators applied once, in the server's order; the client shows the server's rows with its pending edits re-run on top, and a rejection is shown, never silent.", "[pause: 1.0]",
 "N: That's a mature V1. Now the interviewer breaks it, starting with the crux: taking back what was already sent."])

# ───────── Challenge 1 · removed, but still on the laptop ─────────
challenge(1, T, "Removed, but still on the laptop", "Lena has the M&A project open on her laptop. At 10:02 an admin removes her from it. What's on her screen at 10:02 and five seconds, and what's on her disk tonight?",
          ["N: Challenge one is the crux of this question. Most answers say “stop sending updates”. The grade is for taking back what was already sent."], crux=True)

stage("Challenge 1 of 3 · the trace", "Removed at 10:02, still readable tonight", "seq-c1-leak", [
 "C: Trace what V1 does.", P,
 "C: Lena's laptop holds the board of project seven, the M and A project: two thousand tasks on disk.", P,
 "C: At ten oh two the admin removes her.", P,
 "C: The sync server deletes the membership row.", P,
 "C: V1 routes it like any change: who holds this member row? No session does.", P,
 "C: And no task changed, so there's no put, no patch, no del.", P,
 "C: Five seconds later the board still shows project seven, from disk,", P,
 f"C: and tonight, offline, it's still readable and searchable. {ps('S1')} broken, with every server healthy."],
 q=True, red=True, cap="Challenge 1 trace: access removed, nothing sent, the rows stay on the device")

zoom("Challenge 1 of 3 · the break", "The delta builder only knows about changed objects", "revoke-break", strip(("case", "Naive answer", "“When access is removed, the next query returns nothing, so the client stops getting updates.”"),
                  ("case", "Break", "The delta builder reacts to objects that changed. Losing access changes no task, so it produces no frame, and nothing tells the device to delete.")), [
 "C: The same component view, with the feed reader, the delta builder and the held versions in play.", P, "C: The delta builder is marked.", P,
 "C: The naive answer: when access is removed, the next query returns nothing, so the client stops getting updates.", P,
 "C: But the delta builder reacts to objects that changed, and losing access changes no task. No frame. Stopping the updates leaves every row already sent exactly where it was."], q=True, red=True, cap="C4 component zoom: the delta builder emits nothing for a lost scope")

S(plain("Challenge 1 of 3 · the options", "Five ways to take data back, before picking one", table(["Approach", "Keeps " + pid("S1"), "Fails when"], [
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
 "C: Each re-reads forty megabytes: about two hundred gigabytes, from the one shard that holds the workspace. That's chapter two's revocation line.", P,
 "C: Two hundred gigabytes re-sent, to remove two thousand tasks from each device.", P,
 "C: And task five-oh-one is also in project one, so it vanishes from four thousand screens and comes back.", P,
 "C: And all of that again, for every membership change in the workspace today. R2 fails on a number, not on correctness."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: Correctness by recomputing reach from current access, never trusting what was sent before.", P,
 "C: What it adds: only the difference. One eviction per lost scope, objects still reachable through another home kept, on a lane that overtakes data."]))

mech_slide(1, T, "Access as data, evicted by scope", pid("S1"),
           "Memberships are rows in the same ordered feed, never coalesced. On an access change, recompute reach for held objects; send one eviction per lost scope, minus what is still reachable, ahead of queued data.",
           "A revoked object kept on a device; an update sent after its eviction; a multi-homed task wrongly removed.",
           "A homes index per held object in memory; a priority lane; a scope version per member.", [
 "C: Now the mechanism, earned: access as data, evicted by scope.", P,
 f"C: It protects {ps('S1')}.", P,
 "C: Memberships are rows, and their changes travel in the same partition, in the same order, as the tasks they govern; the feed reader never coalesces them. On an access change, the server recomputes reach for the objects each affected session holds, through any of their homes. It sends one eviction per lost scope, minus what's still reachable, on a lane ahead of queued data. And it checks reach again just before sending anything.", P,
 "C: It rules out a revoked object kept on a device, an update sent after its eviction, and a multi-homed task removed by mistake.", P,
 "C: It costs a homes index per held object in the server's memory, a priority lane, and a scope version per member."], part="Mechanism")

stage("Mechanism 1 · as a sequence", "One membership row, one eviction", "seq-evict", [
 "C: As a sequence.", P,
 "C: At ten oh two the admin deletes Lena's membership. The same transaction bumps her scope version to forty-two: sequence nine thousand one hundred and twenty.", P,
 "C: It's a row change like any other, in w-one's partition, in order.", P,
 "C: The feed reader sees a member row: an access change, handled at once, never coalesced.", P,
 "C: It finds Lena's held objects whose homes no longer meet her projects.", P,
 "C: Task five-oh-one is also in project one: still reachable, so it's kept.", P,
 "C: It sends one frame, on the priority lane: evict scope p7, keep task five-oh-one, at sequence nine one two oh. During a burst, it overtakes the patches already queued for her.", P,
 "C: Four tenths of a second later, the rows are deleted and the views re-render."],
 cap="Eviction as a sequence: the membership change travels in order; one frame removes a scope, keeping multi-homed objects")

zoom("Challenge 1 of 3 · the fix", "Reach tracked per held object; evictions first", "revoke-fix", strip(("fixb", "Mechanism", "session_object.homes ∩ member's projects = ∅ → evict. One frame per lost scope with a keep list; the lane drains evictions before patches; reach re-checked at send time."),
                  ("whyb", "Covers, and does not", "Online removal within 1 s, multi-homed tasks kept. Not a screenshot or a copy the member already made: that is policy, not sync.")) + rejl(*ST.rej(1)), [
 "C: The fix, on the same zoom.", P, "C: The scope tracker.", P, "C: And the send lanes.", P,
 "C: One level down: each held object carries its homes, and if none of them meets the member's projects any more, it's evicted. One frame per lost scope, with a keep list. The lane drains evictions before any patch, and reach is re-checked at send time, so a patch queued before the eviction is dropped.", P,
 "C: It covers removal within a second online, with multi-homed tasks kept. It doesn't cover a screenshot or a copy the member already made. That's policy, not sync, and I'd say so.", P,
 "C: Rejected: stop sending updates and let the copy go stale. The rows the member lost stay on the device, readable offline, for as long as it keeps them."], cap="C4 component zoom: the scope tracker and the send lanes")

stage("Challenge 1 of 3 · the data delta", "Homes per held object; a scope version per member", "erd-c1", [
 "C: That needs columns chapter three didn't have, marked new.", P,
 "C: Homes, on each held object in the server's memory: the projects through which this session reaches it.", P,
 "C: Member scope on the server: a scope version per member, bumped in the same transaction as any change to their access.", P,
 "C: And scope version on the device: the last one it applied. It matters in a moment."],
 cap="Data delta, challenge 1: session_object.homes, member_scope, and local_meta.scope_v")

api_build("Challenge 1 of 3 · the API delta", "evict: a scope, a keep list, a place in the order", "evict", [
  ('{"op": "evict", "scope": "p7",', ("S1",)),
  (' "keep": ["t-501"], "seq": 9120}', ("S1", "FR4")),
  ('{"op": "hello", "client": "c-9f",', (), "old"),
  (' "cursor": 8990, "scope_v": 41}', ("S1", "FR4"))], [
 "C: The contract gains one frame and one field, marked new.", P,
 f"C: Evict, by scope: one message instead of two thousand. That's {ps('S1')} at chapter two's price.", P,
 "C: With a keep list and a sequence, so the eviction sits in the same order as the data around it.", P,
 "C: And hello gains the scope version. You'll see why now."],
 delta=True)

push("Lena's laptop was offline since Monday. She was removed on Tuesday. She opens it on Friday, on a plane, with no network. What does she see?")
stage("Challenge 1 of 3 · one level deeper", "Purge before render", "seq-purge", [
 "C: This is the hard half of the crux.", P,
 "C: The laptop has been offline since Monday, with project seven on disk and scope version forty-one.", P,
 "C: On Tuesday, Lena was removed: her member scope on the server became forty-two.", P,
 "C: On Friday, with a network, hello carries cursor eight nine nine oh and scope version forty-one.", P,
 "C: Forty-one isn't forty-two, so the server works out which projects she lost, before anything else.", P,
 "C: The eviction is the first frame.", P,
 "C: The client purges, and only then renders. Project seven is never painted.", P,
 "C: Then the rows changed since eight nine nine oh, in order."],
 cap="Reconnect after a removal: the scope check runs first, and the client purges before it renders")

zoom("Challenge 1 of 3 · the second fix", "The handshake checks scope before any data", "purge-fix", strip(("fixb", "Mechanism", "hello carries scope_v; a mismatch sends evictions before any data, and the client renders nothing until they are applied. Rows on disk are encrypted with a key the server re-issues per session."),
                  ("hedge", "The honest limit", "Fully offline, the device can't learn anything. A key with a lifetime (days, by policy) bounds how long the rows stay readable; remote wipe is the device-management team's.")), [
 "C: The second fix, on the zoom.", P, "C: The handshake.", P,
 "C: Hello carries the scope version. A mismatch sends evictions before any data, and the client renders nothing from the store until they're applied. The rows on disk are encrypted with a key the server re-issues each session.", P,
 "C: And the honest limit, which I'd say out loud: on the plane, fully offline, the device can't learn anything. A key with a lifetime, days, by policy, bounds how long those rows stay readable; wiping a lost device is the device-management team's job. Sync can only promise before render on reconnect."], cap="C4 component zoom: the handshake checks the scope version first")

S(dia("Challenge 1 of 3 · the copy's lifecycle, updated", "Eviction adds a state", "state-copy-c1",
      cap="The lifecycle of a copy, stage 3: evicted by scope, purged before anything is painted"), [
 "C: The copy's lifecycle again, with what challenge one adds, marked new.", P,
 "C: Evicted: an eviction by scope takes a synced copy out. If it had pending edits, they're rejected locally, with no access as the reason.", P,
 "C: An evicted copy's rows are purged before the next render,", P,
 "C: and it's absent."])

say_slide(["Access is data, in the same ordered partition",
           "One eviction per lost scope, minus what's still reachable",
           "Purge before render on reconnect; a key with a lifetime offline"], [
 P, "V: If asked, I'd say: memberships are rows in the same partition as the tasks, so an access change reaches the server in order with the data it governs, and it's never coalesced.", P,
 "V: The server recomputes reach for what each session holds and sends one eviction per lost scope, keeping what is still reachable through another project, on a lane that overtakes queued data.", P,
 "V: On reconnect the scope version is checked first and the client purges before it renders; fully offline, a key with a lifetime is the bound, and I'd say so.", "[pause: 1.0]",
 "N: That fix creates the next question: every server now holds sockets, held versions and scope for fifty thousand sessions. What happens when we deploy it?"])

# ───────── Challenge 2 · deploy at 10 a.m. ─────────
challenge(2, T, "Deploy at 10 a.m.", "It's ten in the morning and we need to ship a fix to the sync servers. Two million sockets are open. Walk me through the deploy.",
          ["N: Challenge two is operations: the tier that holds the sockets is the one you can't restart casually."])

stage("Challenge 2 of 3 · the trace", "One restart, 250 million row reads", "seq-c2-deploy", [
 "C: The trace.", P,
 "C: At ten, the deploy restarts sync server seven.", P,
 "C: Fifty thousand sockets close at once.", P,
 "C: Fifty thousand reconnects land on the other servers, in two seconds.", P,
 "C: Nothing is held for those sessions there, so each one needs a snapshot again.", P,
 "C: Re-hydrating: fifty thousand sessions times five thousand rows, two hundred and fifty million row reads.", P,
 "C: Eight million rows a second for thirty seconds, against a million spare. Edits slow everywhere.", P,
 "C: Thirty seconds later, server eight restarts: again.", P,
 "C: Forty servers, forty storms, every deploy."],
 q=True, red=True, cap="Challenge 2 trace: a rolling restart of a tier that holds sockets and loads data")

stage("Challenge 2 of 3 · the break", "One tier holds sockets and loads rows", "v1-break", [
 "C: Version one, with the problem marked.", P,
 "C: The sync server holds fifty thousand sockets each and also loads every snapshot and runs every mutator against the database. Restarting it is both a reconnect and a reload, and every product team's projection change is a restart of it."],
 cap="V1: the sync server holds sockets and loads data")

mech_slide(2, T, "Brokers apart from loaders; resume by cursor", pid("L1") + " and " + pid("L2") + " through a deploy",
           "Brokers hold sockets and partitions; stateless loaders run snapshots and mutators behind a cache keyed by version. Reconnects resume from the cursor; a drain hands partitions over.",
           "A query-code deploy moving sockets; a reconnect reloading 5,000 rows; 50 k clients in one second.",
           "A second tier, a gRPC hop, a cache, 30-minute drains.", [
 "C: The mechanism: brokers apart from loaders, and resume by cursor.", P,
 f"C: It protects {ps('L1')} and {ps('L2')} through a deploy.", P,
 "C: Split the sync server. Brokers hold sockets, held versions, their partitions and the lanes, and change rarely. Stateless loaders run snapshots and mutators, behind an object cache keyed by object and version. A reconnect resumes from the client's cursor, and a drain hands the broker's partitions to others and tells its clients when to come back.", P,
 "C: It rules out a change to query code moving a single socket, a reconnect that reloads five thousand rows, and fifty thousand clients arriving in the same second.", P,
 "C: It costs a second tier and a gRPC hop, a cache to size, and drains that take thirty minutes per broker."], part="Mechanism")

stage("Challenge 2 of 3 · the fix", "Loaders and an object cache behind the brokers", "v2", [
 "C: Version two. The sync server keeps its place, now only a broker; its direct line to the database is gone.", P,
 "C: New: object loaders, stateless, which run snapshots and mutators against the database,", P,
 "C: and an object cache, Redis, keyed by object and version, so a reconnect wave reads memory, not the database."],
 vtag="V2", cap="V2: loaders and an object cache added; the broker no longer reads the database")

stage("Mechanism 2 · as a sequence", "Deploy loaders freely; drain brokers slowly", "seq-drain", [
 "C: As a sequence.", P,
 "C: At ten, loaders are deployed. Not one socket moves.", P,
 "C: At ten oh five, broker seven starts a thirty-minute drain. The routing table gives its six partitions to three other brokers, which start reading them too; broker seven keeps reading them for the clients it still holds. Manual assignment allows two readers.", P,
 "C: It tells each client: reconnect after this many milliseconds, spread over thirty minutes, jittered.", P,
 "C: About twenty-eight a second arrive, routed by workspace to the new owners, with hello and a cursor.", P,
 "C: The new broker asks the loaders for the rows changed since the cursor: cache hits.", P,
 "C: Seconds of rows, not five thousand each.", P,
 "C: At ten thirty-five broker seven is empty; it stops reading and restarts."],
 cap="Deploys as a sequence: loaders roll freely; a broker hands over its partitions and drains over 30 minutes; reconnects resume by cursor")

S(tech(**ST.tech("loader")), ST.say("loader"))
S(tech(**ST.tech("cache")), ST.say("cache"))

api_build("Challenge 2 of 3 · the API delta", "The server can say when to come back", "reconnect", [
  ('{"op": "reconnect",', ("L1",)),
  (' "after_ms": 734000}', ("L1", "L2"))], [
 "C: The contract gains one frame, marked new.", P,
 "C: Reconnect: a broker is going away.", P,
 f"C: After this many milliseconds, chosen per client across the drain window. Until then the client keeps its socket and stays live, so {ps('L1')} holds, and it reads from disk throughout, so {ps('L2')} does too."],
 delta=True)

push("Some phones haven't updated the app in months. You've changed the task schema twice since. What does their client send, and what do you send back?")
zoom("Challenge 2 of 3 · one level deeper", "Two schema versions back, then a reset", "mig-fix", strip(("fixb", "Mechanism", "hello carries schema_v. Servers speak N and N−2: projections translate rows down. Older than N−2, or a cursor older than 30 days of tombstones: reset that subscription, keep the pending queue, rebase."),
                  ("whyb", "Covers, and does not", "Old apps keep working for two releases; a reset is a reload, never a lost edit. Not a new mutator an old client doesn't know: it can't send it.")), [
 "C: Version skew is a deploy problem too.", P, "C: The schema migrator.", P,
 "C: Hello carries the schema version. Servers speak the current version and the two before it, translating rows down in the projection. Older than that, or a cursor older than thirty days of tombstones: reset that subscription, keep the pending queue, and rebase on top.", P,
 "C: Old apps keep working for two releases, and a reset is a reload, never a lost edit. An old client can't send a mutator it doesn't know, which is fine."], cap="C4 component zoom: the schema migrator")

stage("Challenge 2 of 3 · the data delta", "The device records its schema", "erd-c2", [
 "C: The data delta, one column.", P,
 "C: Schema version, on the device. Hello now carries it, next to the cursor and the scope version."],
 cap="Data delta, challenge 2: local_meta.schema_v")

S(dia("Challenge 2 of 3 · the copy's lifecycle, updated", "A reset path, that keeps my edits", "state-copy-c2",
      cap="The lifecycle of a copy, stage 4: a reset when the cursor or the schema is too old, with the queue kept"), [
 P, "C: The copy's lifecycle, with what challenge two adds, marked new.", P,
 "C: Resetting: when the cursor is older than thirty days of tombstones, or the schema older than two versions, the copy is reloaded,", P,
 "C: and when the reload lands, the pending queue is re-applied on top, and it's synced. A reset is a reload, never a lost edit."])

say_slide(["Brokers hold sockets; loaders run queries",
           "Hand over partitions, drain with jitter, resume by cursor",
           "Serve schema N and N-2; reset past that, keep the queue"], [
 P, "V: If asked, I'd say: I split the brokers, which hold sockets, held versions and their partitions and rarely change, from stateless loaders behind an object cache, so most deploys move no socket at all.", P,
 "V: A broker deploy hands its partitions over and drains its clients over thirty minutes, jittered, and every reconnect resumes from the client's cursor instead of reloading.", P,
 "V: Servers speak two schema versions back; older clients reset a subscription but keep their pending edits.", "[pause: 1.0]",
 "N: That fix creates the last question. Every part now claims to be correct. How would you know a client isn't?"])

# ───────── Challenge 3 · how would you know a client is wrong? ─────────
challenge(3, T, "How would you know a client is wrong?", "A customer says: “a task someone closed yesterday still shows open on my phone.” Everything is green. How would you have known first?",
          ["N: Challenge three is observability, and here the failure is a confident, wrong screen."])

S(trace("Challenge 3 of 3 · the trace", "A missed patch, and a week of green", [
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

zoom("Challenge 3 of 3 · the fix", "A checker that compares copies, not machines", "audit-fix", rejl(*ST.rej(3)), [
 P, "C: The fix is a component in the broker, because that's where the server knows what each client should hold, its held versions: the audit checker.", P,
 "C: Rejected: socket uptime and error-rate dashboards. A client missing one update, or holding a revoked row, reports nothing; only checks with known answers see it."], cap="C4 component zoom: the audit checker")

S(plain("Challenge 3 of 3 · the fix, one level down", "Four checks with known answers", cards(
  ("grn", "Divergence audit", "Clients send a hash of each subscription's (id, version) pairs every few minutes; the broker compares it with its held versions. A mismatch: a resync of that subscription, and a counter."),
  ("grn", "Revocation canaries", "Synthetic members removed from synthetic projects every minute, in every region: the eviction must arrive within 1 s."),
  ("grn", "Lag SLOs, end to end", "Commit to apply, measured on devices: p95 &lt; 500 ms; catch-up by cursor; reset rate."),
  ("", "Rebase health", "Rejection rate per mutator; queue age on devices; replays skipped."), cols=2)), [
 "C: One level down, four checks with known answers.", P,
 "C: A divergence audit: every few minutes a client sends a hash of each subscription's IDs and versions. The broker compares it with its held versions. A mismatch resyncs that subscription and counts. That release would have shown up as a step change within the hour.", P,
 "C: Revocation canaries: every minute, in every region, a synthetic member is removed from a synthetic project, and the eviction must arrive within a second.", P,
 "C: Lag measured end to end, on devices: commit to apply, ninety-fifth percentile under five hundred milliseconds, plus catch-up and reset rates.", P,
 "C: And rebase health: the rejection rate per mutator, the age of queues on devices, and replays skipped."])

api_build("Challenge 3 of 3 · the API delta", "The client reports what it holds, as a hash", "audit", [
  ('{"op": "audit", "sub": 7,', ("S2",)),
  (' "hash": "9f3c…", "seq": 9400}', ("S1", "S2"))], [
 "C: The contract gains one frame, marked new.", P,
 "C: Audit, for one subscription,", P,
 f"C: with a hash of what it holds, as of a sequence number. Sixteen bytes that check {ps('S1')} and {ps('S2')} on the device itself."],
 delta=True)

push("And if the audit itself is wrong, or silently stops running?")
S(plain("Challenge 3 of 3 · one level deeper", "Check the checker", cards(
  ("grn", "Inside canaries must see theirs", "A canary member who keeps access must still hold every object: a broken canary fails loudly, not quietly."),
  ("amb", "Silence is a failure", "No audit or canary result for 5 minutes pages: an alert that cannot fire is not an alert."), cols=2)), [
 P, "C: Canary members who keep their access must still hold every object. If the canary breaks, the inside check fails loudly, instead of the outside one passing quietly.", P,
 "C: And silence is a failure. No audit or canary result for five minutes pages too. An alert that cannot fire is not an alert."])

say_slide(["Clients hash what they hold; the broker compares",
           "Revocation canaries every minute, in every region",
           "Lag measured on devices; silence pages"], [
 P, "V: If asked, I'd say: clients periodically send a hash of each subscription's IDs and versions, and the broker compares it with the versions it believes they hold, so a missed patch shows up as a mismatch, not a complaint.", P,
 "V: Synthetic members are removed from synthetic projects every minute, in every region, and the eviction must arrive within a second.", P,
 "V: Lag is measured on devices from commit to apply, and a check that stops reporting pages like a check that fails.", "[pause: 1.0]"])
