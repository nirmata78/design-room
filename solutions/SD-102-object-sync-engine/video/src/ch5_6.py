from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct for a smaller product, and I should say where the line is."])

zoom("Alternate path", "Pull since a version, poked; the whole workspace on the device", "alt", strip(("fixb", "How it works", "The client keeps the whole workspace and pulls “everything since version v” when the server pokes it over the socket. Last write wins per object; access changes force a full re-pull."),
                  ("case", "What it gives up", "Partial sync, field-level merging, evictions by scope, cheap reconnects. Every poke is a query per client; every access change is a full reload.")), [
 "C: The alternate path: one server, no owned partitions, no loaders, no held versions.", P,
 "C: The client keeps the whole workspace and, when the server pokes it, pulls everything since its version, marked alternate. Last write wins per object; any access change forces a full re-pull.", P,
 "C: It keeps what matters most: a local copy, a version per row, and one order per workspace.", P,
 "C: What it gives up, precisely: partial sync, field-level merging, evictions by scope and cheap reconnects. Every poke is a query per client, and every access change is a full reload."], cap="The alternate: pull since a version, with a poke, and the whole workspace on the device")

key("Alternate · the crossover", "The two deciding numbers of chapter 2 are the line: a whole workspace ships in under a minute below <em>N* ≈ 50 k objects</em>, and one server with a query per poke holds below about <em>50 k sessions</em>. Our largest workspace has <em>5 M objects</em> and the peak is <em>2 M sessions</em>.", [
 "C: Where is the line? It's chapter two's two deciding numbers. Equation four said a whole workspace ships in under a minute below about fifty thousand objects. And one server, re-querying on every poke, holds about fifty thousand sessions. Our largest workspace has five million objects and the peak is two million sessions: a hundred times past the first line and forty past the second.",
 "V: For a team product with small workspaces, I'd ship pull-since-a-version with a poke, and I'd say out loud the two numbers where I'd switch. Keeping versions and one order per workspace from day one is what makes the switch cheap.", "[pause: 0.8]"])

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the two containers the challenges opened, the copy's lifecycle whole, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version two, the final design: the same picture as version one, with the loaders and the cache added. The mechanisms go on one at a time.", P,
 "C: The client SDK shows the server's rows plus its pending edits, and rebases.", P,
 "C: The sync server owns its partitions, coalesces, tracks reach and evicts by scope.", P,
 "C: The loaders are stateless, so deploying them moves no socket.", P,
 "C: And the change log is one topic keyed by workspace: one order for data and access alike."], vtag="V2", cap="The final design with its mechanisms")

stage("Recap · inside the sync server", "Where every frame is decided", "recap-sync", [
 P, "C: One level down, inside the sync server, now a broker.", P,
 "C: The handshake purges before render.", P,
 "C: The registry keeps held objects, not results.", P,
 "C: The feed reader coalesces each object over fifty milliseconds, and never an access change.", P,
 "C: The scope tracker computes reach through any home.", P,
 "C: The delta builder sends put, patch, del or evict.", P,
 "C: The held versions know the version each session holds.", P,
 "C: The lanes send evictions first.", P,
 "C: And the audit checker compares what clients hold with what they should."],
 cap="C4 component view of the sync server, with the mechanism each component carries")

stage("Recap · inside the client SDK", "Where the latency is won", "recap-client", [
 "C: And inside the client SDK.", P,
 "C: Live queries re-render in one frame.", P,
 "C: The store keeps rows with versions.", P,
 "C: The queue is durable, by ID.", P,
 "C: The rebaser applies server state, then pending edits.", P,
 "C: One leader tab holds the socket.", P,
 "C: Other tabs re-read on a signal.", P,
 "C: And the migrator speaks two schema versions back."],
 cap="C4 component view of the client SDK, with the mechanism each component carries")

stage("Recap · the whole data model", "Every table, once, and the challenge that added it", "erd-physical", [
 "C: And the whole data model, once: chapter three's tables on the server, on the device and in broker memory; homes and scope versions from challenge one; a schema version from challenge two. Task home is the table the design hinges on: reach is a path through it."],
 cap="The physical model, complete")

S(dia("Recap · a copy's lifecycle, final", "Every state a device's copy can be in", "state-copy",
      cap="The lifecycle of a copy, final: absent, synced, pending, evicted, resetting"), [
 "C: And the lifecycle of a copy, final: what chapter three started and each stage added.",
 "C: Absent, synced and pending, from the requirements; a delta while pending rebases, and a rejection rolls back, from V1. Evicted, and purged before render, from challenge one. And resetting, when the cursor or schema is too old, keeping the queue, from challenge two. Five states; no transition loses an edit silently."])

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Sync the whole workspace to every device", "query-shaped replicas; search on the server"],
  ["Revocation as “stop sending updates”", "access as data; evictions by scope; purge before render"],
  ["Re-run every subscription's query per change", "after-images coalesced per object, matched in memory"],
  ["Last write wins on whole objects, by device clock", "named mutators in the server's order; rebase"],
  ["One tier that holds sockets and loads data", "brokers apart from loaders; resume by cursor; drain"],
  ["Socket uptime as the health signal", "divergence audits and revocation canaries"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: Syncing the whole workspace to every device. Instead, query-shaped replicas, and search on the server.", P,
 "N: Revocation as stop sending updates. Instead, access as data, evictions by scope, and purge before render.", P,
 "N: Re-running every subscription's query per change. Instead, after-images, coalesced per object, and matched in memory against held versions.", P,
 "N: Last write wins on whole objects, by the device's clock. Instead, named mutators in the server's order, and rebase.", P,
 "N: One tier that holds sockets and loads data. Instead, brokers apart from loaders, resume by cursor, and a drain.", P,
 "N: And socket uptime as the health signal. Instead, divergence audits and revocation canaries."])

followups([
  ("EU customers must keep data in region", "a cell per region: database, log, brokers and caches co-located; a workspace has one home"),
  ("Another team adds “goals” as an object type", "a schema, projections and named mutators; the sync engine and the SDK unchanged"),
  ("Export 50 k tasks to CSV", "a server job on the loaders, never through the client's replica"),
  ("A customer asks for end-to-end encryption", "the server can't compute reach or run mutators on ciphertext: a different product, said plainly"),
  ("How would you split this across three teams?", "sync platform (brokers, log, loaders), client SDK, feature teams (projections, mutators); the declarative contract between them")], [
 "C: The follow-up questions an interviewer asks next, and where I'd start.", P,
 "C: Data residency: a cell per region with everything co-located, and each workspace with one home.", P,
 "C: A new object type from another team: a schema, projections and named mutators. The sync engine and the SDK don't change. That's what makes it a platform.", P,
 "C: A fifty-thousand-task export: a server job on the loaders, never through the client's replica.", P,
 "C: End-to-end encryption: the server can't compute reach or run mutators on ciphertext. That's a different product, and I'd say so plainly.", P,
 "C: And three teams. The sync platform owns brokers, the log and the loaders; the client SDK team owns the store, the queue and the rebaser; feature teams own projections and mutators. The declarative contract is the seam, and the revocation canaries are a shared release gate."])

key("The close", ["Sync rows, not screens", "The server owns the order; the client owns the latency", "Losing access is a write that must reach the device"], [
 P, "V: Sync rows, not screens.", P,
 "V: Every client holds a permission-filtered, query-shaped replica; the server owns the order, and the client owns the latency.", P,
 "V: And losing access is a write that must reach the device.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="The close")
