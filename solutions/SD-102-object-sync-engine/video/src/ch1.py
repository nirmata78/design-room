from dsl import *
P = "[+]"

title_slide("SD-102 · Staff reference solution", "Reactive object sync:<br>local-first, live, revocable",
  ["2 M live sessions", "50 k writes/s", "500 ms p95", "revoked = gone"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D one-oh-two. Design a reactive, multi-platform object sync engine: local-first state sync for a work graph, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "A replica of the work graph on every device, kept live", [
 "C: Sync sounds like a transport problem: open a socket, send changes. For a work graph it's three problems at once. Reads must be local, edits must be instant and still end up in one order, and when someone loses access, the data must leave their device."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions · Kafka topics and consumers · WebSockets · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>Local-first sync</b>: what the screen shows is the server's rows plus your pending edits, and a client follows one ordered change feed by a cursor. Three slides at the end of this chapter; deeper in <code>theory/14-local-first-sync.md</code> and <code>theory/06-messaging-and-streams.md</code>."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions, Kafka topics and consumers, WebSockets, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: One thing is explained, because the data model, version one and two of the estimates lean on it: local-first sync. What the screen shows is the server's rows plus your own pending edits, and a client follows one ordered change feed by a cursor. Three slides at the end of this chapter, before any number uses it."])

qs("Interviewer · the prompt", "“We build a work-management product — workspaces, projects, tasks, comments — on web, mobile and desktop. Design the sync engine underneath it, so the app reads from a local copy, edits feel instant, and everyone sees everyone else's changes live.”", [
 "I: We build a work-management product: workspaces, projects, tasks, comments, on web, mobile and desktop. Design the sync engine underneath it, so the app reads from a local copy, edits feel instant, and everyone sees everyone else's changes live.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One task, three devices, three obligations", "tension",
      chip=chips("instant", "live", "revocable"), cap="One task at 10:02: instant on the editor's laptop, live on a colleague's phone, gone from a removed member's laptop"), [
 "C: Here is the hook, as one picture.",
 "C: At ten oh two, a task in a private project is marked done. On the editor's laptop it must change in the same frame, before any server replies.",
 "C: On a colleague's phone, with that board open, it must arrive while they're looking: under half a second.",
 "C: And a member removed from the project a minute earlier still has that task on disk. On their laptop the obligation is the opposite: it must disappear, within a second, and if they're offline, before anything renders when they come back.",
 "C: So the whole design is about one idea: every device holds a replica, and the replica has to follow both the data and the access, in one order."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Sync everything”, one freshness", "Asks what fits on a phone, how fresh, how long offline, what revocation means"],
  ["<b>Correctness</b>", "Stops sending updates on revoke; whole-row last write wins", "Eviction pushed to the device; no lost edit; one order per workspace"],
  ["<b>Trade-offs</b>", "Full replica, or REST polling", "Partial sync by query; fan-out by key, not by re-query; a stated conflict policy"],
  ["<b>Depth</b>", "Stops at “WebSockets and Kafka”", "Held versions, cursors, the partition key, rebase, scope evictions"],
  ["<b>Operations</b>", "Socket uptime", "Deploys without storms, lag SLOs, divergence audits, revocation canaries"]], "bt xs sig") +
  grade("Losing access is a write. It has to reach the device like any other.")), [
 "N: What this question grades.", P,
 "N: Requirements: what fits on a phone, how fresh it must be, how long a device can be offline, and what it means to lose access.", P,
 "N: Correctness: an eviction pushed to the device, no edit lost silently, and one order that every client agrees on.", P,
 "N: Trade-offs: partial sync by query instead of a full replica, fan-out by key instead of re-running queries, and a conflict policy you state out loud.", P,
 "N: Depth: what the server knows each device holds, cursors, why the log is keyed the way it is, rebase, and evictions by scope.", P,
 "N: Operations: deploying the tier that holds two million sockets, and knowing a client is wrong before its user does.", P,
 "C: And the rule I'll keep all round: losing access is a write. It has to reach the device like any other."])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>40 B writes</b><span>a month, from 10 M daily members</span></div>'
  '<div class="tile"><b>30 B objects</b><span>in all; the largest workspace 5 M</span></div>'
  '<div class="tile red"><b>50 k/s · 2 M</b><span>writes · open sessions, Monday 9 a.m.</span></div></div>' +
  line("Size for the peak and the biggest workspace: 2 M sockets, and 5,000 of them on one workspace.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Forty billion object writes a month, from ten million daily members. About fifteen thousand a second on average.", P,
 "C: Thirty billion objects in all, about thirty terabytes. The largest workspace holds five million objects and twenty thousand members.", P,
 "C: And the peak: fifty thousand writes a second and two million open sessions on Monday at nine, when two regions' mornings overlap and automations fire on the hour. Inside it, five thousand members of one workspace online, while an automation can touch ten thousand tasks at once.", P,
 "C: So I size for the peak and for the biggest workspace: two million sockets, and five thousand of them looking at the same data."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "How big is a workspace, and what is on a phone?", "Most hold a few thousand objects; the largest 5 M. A member works in about 20 projects.",
     "How big does a workspace get, and what does a member actually look at?", "Most hold a few thousand objects. The largest holds five million. A typical member works in about twenty projects.",
     "Then the device holds what the member uses, not the workspace. Partial sync, by query.")
clar(2, "How fresh is live?", "Others see an edit within 500 ms, p95, when online. Your own edit: instantly.",
     "How fast must other people see an edit?", "Within five hundred milliseconds at the ninety-fifth percentile, when they're online. And your own edit appears instantly.",
     "So a held connection and a push, and the local write comes first, before any server.")
clar(3, "How long offline?", "Hours to days; up to 30. Read everything you had, keep editing.",
     "How long can a device be offline, and what must still work?", "Hours to days, up to thirty. They read everything they had and keep editing.",
     "So the queue of edits is durable, the client keeps a cursor, and very old clients need a reset path.")
clar(4, "What happens when access is removed?", "The data must leave the device: within 1 s online; before anything renders on reconnect.",
     "When someone is removed from a private project, what must happen?", "The data must leave their device. Within a second if they're online, and before anything renders when they reconnect.",
     "That's the crux. Not stop sending updates: take back what was sent.")
clar(5, "Who else writes, and who adds object types?", "Automations: one rule can touch 10,000 tasks. Other teams add object types.",
     "Who writes besides people, and who adds new kinds of objects?", "Automations and integrations. One rule can touch ten thousand tasks. And other product teams add object types all the time.",
     "So bursts are normal, and the contract with product teams is declarative: a projection to read, a named mutator to write.")

S(plain("Requirements · functional", "Five things the system must do", cards(
  ("", "FR1 · Read locally", "Open any view from the device's own copy, instantly, online or not."),
  ("grn", "FR2 · Edit", "Edits apply on the device at once, then are confirmed, adjusted or rolled back."),
  ("amb", "FR3 · Live updates", "Others' edits arrive on every open view of them."),
  ("", "FR4 · Offline", "Queue edits for days; catch up and reconcile on reconnect."),
  ("grn", "FR5 · Search", "Find anything in the workspace, beyond the local copy."), cols=3)), [
 "C: Five functional requirements.", P,
 "C: One, read locally: open any view from the device's own copy, instantly, online or not.", P,
 "C: Two, edit: an edit applies on the device at once, then the server confirms it, adjusts it or rolls it back.", P,
 "C: Three, live updates: other people's edits arrive on every open view of them.", P,
 "C: Four, offline: queue edits for days, then catch up and reconcile.", P,
 "C: Five, search: find anything in the workspace, even what isn't on this device."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>500 ms · 16 ms</b><span>others, p95 · your own edit (one frame)</span></div>'
  '<div class="tile"><b>2 M · 50 k/s</b><span>open sessions · writes at peak</span></div>'
  '<div class="tile red"><b>≤ 1 s</b><span>revocation online; before render offline</span></div>'
  '<div class="tile"><b>30 days</b><span>offline, editing</span></div></div>' +
  line("A sync outage never blocks reading what is already on the device.", "a")), [
 "C: The numbers, as initial targets.", P,
 "C: Others see an edit within five hundred milliseconds at the ninety-fifth percentile. Your own edit within one frame, sixteen milliseconds.", P,
 "C: Two million open sessions and fifty thousand writes a second at peak.", P,
 "C: Revocation within one second online, and before anything renders after a reconnect.", P,
 "C: Thirty days offline, still editing.", P,
 "C: And one constraint I'd add: a sync outage never blocks reading what is already on the device."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "No device keeps or shows an object its member can no longer see, beyond the revocation target."),
  ("red", pid("S2"), "Every edit is applied once or visibly rejected; every copy converges to the server's version."),
  ("grn", pid("L1"), "A remote edit reaches every open view of it within 500 ms, p95."),
  ("grn", pid("L2"), "Reads and your own edits render from the device, without a round trip."), cols=2)), [
 "C: As properties, so every fix can say which one it protects. Safety first.", P,
 f"V: {ps('S1')}: no device keeps or shows an object its member can no longer see, beyond the revocation target.", P,
 f"V: {ps('S2')}: every edit is applied exactly once or visibly rejected, and every copy converges to the server's version.", P,
 f"C: Liveness. {ps('L1')}: a remote edit reaches every open view of it within half a second.", P,
 f"C: {ps('L2')}: reads and your own edits render from the device, without a round trip."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "The client store and mutation queue, subscriptions, the change feed, fan-out, deltas, revocation, offline, deploys."),
  ("red", "Out, on purpose", "Rich-text co-editing inside a description. Attachment bytes. Notifications. Defining the permission model. Reporting.")) +
  line("A description is one field here; character-level merging is a different question.", "")), [
 P, "C: In scope: the client store and its mutation queue, subscriptions, the change feed, fan-out, deltas, revocation, offline, and how this all deploys.", P,
 "C: Out, on purpose: rich-text co-editing inside a description, attachment bytes, notifications, defining who may see what, and reporting. Memberships are data I sync; I don't design the policy.", P,
 "C: One of those I'd say aloud: a description is one field here. Merging characters inside it is a different question, with different answers."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any boxes inside it, the system in its context.", P,
 "C: The member, on web, mobile or desktop. Reads, edits and live updates, all over one WebSocket.", P,
 "C: In the middle, the object sync engine, one box for now.", P,
 "C: A workspace admin changes who sees what, through the same system. Those changes are data too.", P,
 "C: Automations and integrations send bulk mutations over HTTPS.", P,
 "C: And a search service, owned by another team: the member searches it directly, and it's fed by our change feed as events, asynchronously. That dashed boundary is the escape hatch for what isn't on the device."],
 cap="C4 system context: members and admins over WebSocket, automations over HTTPS, search fed by events")

key("The core", "The core is three things: a <em>query-shaped replica</em> on each client with an overlay of pending edits; <em>one ordered change feed per workspace</em> that everything follows by cursor; and <em>access as data</em> in that same feed.", [
 "V: The core is three things. A query-shaped replica on each client, with an overlay of pending edits. One ordered change feed per workspace, that everything follows by cursor. And access as data, in that same feed.", "[pause: 0.8]",
 "N: Notice the candidate settled what fits on a phone, the freshness, the offline window and the meaning of revocation before drawing anything inside the box. That is the scoping signal."])

# ── Background: local-first sync, before any estimate or box uses it
#    (sources: Ink & Switch, "Local-first software", 2019; the PostgreSQL documentation on logical decoding) ──
stage("Background · local-first sync 1 of 3", "The screen shows server state plus your pending edits", "primer-overlay", [
 "C: Before the numbers, the one piece of background this design leans on: local-first sync. Ink and Switch's essay on local-first software is the classic statement of the idea.", P,
 "C: A member marks task seventy-seven done.", P,
 "C: The UI doesn't call a server. It appends a mutation to a pending queue on the device: number forty-two, set status, task seventy-seven, done.", P,
 "C: What the screen shows is the server's rows with the pending mutations applied on top. An overlay. So the change is visible in the same frame.", P,
 "C: The queue pushes mutation forty-two to the server when it can.", P,
 "C: The server commits it: task seventy-seven is now at version nine thousand and one.", P,
 "C: The change comes back as a delta, with an acknowledgement of forty-two.", P,
 "C: And forty-two leaves the queue, because the server's state now says the same thing. The overlay is empty again."],
 cap="The optimistic overlay: server rows plus pending mutations, until the server's version says the same")

stage("Background · local-first sync 2 of 3", "One order per workspace, followed by a cursor", "primer-cursor", [
 "C: The second idea: one order per workspace.", P,
 "C: Every commit in workspace w-one takes the next number, eight thousand nine hundred and ninety, and so on. And every row keeps the number of the commit that last wrote it: its version. The database already keeps its changes in that order in its write-ahead log; PostgreSQL's logical decoding, in its documentation, is how you read that log as a stream of changes.", P,
 "C: A phone goes offline with its cursor at eight thousand nine hundred and ninety.", P,
 "C: When it's back it says: hello, my cursor is eight nine nine oh.", P,
 "C: The server asks for the rows in this phone's views with a version above that number.", P,
 "C: Eleven rows. Task seventy-seven changed three times while the phone was away, but it's one row, the newest.", P,
 "C: They go down in order, and the cursor moves to nine thousand and one.", P,
 "C: And if a row is sent twice, nothing breaks: a version never goes backwards."],
 cap="One order per workspace and a cursor: catch-up is 'the rows changed after N'")

S(plain("Background · local-first sync 3 of 3", "The words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>local store</b>", "the device's database of rows, each with its server version", "FR1; chapter 3"],
  ["<b>mutation</b>", "a named, idempotent edit: <code>setStatus(t-77, done)</code>, not a row", "FR2; V1"],
  ["<b>overlay · rebase</b>", "pending mutations shown on top; re-applied on the newest server state", "V1"],
  ["<b>sequence · cursor</b>", "the workspace's commit order; the last one a client has", "FR4; challenge 2"],
  ["<b>projection · subscription</b>", "a named query a client asks for; the objects it holds because of it", "chapter 3; V1"],
  ["<b>after-image · coalesce</b>", "a row as the commit left it; keep only the newest per object in a window", "V1"],
  ["<b>held versions · eviction</b>", "what the server knows each session holds; an order to delete some of it", "V1; challenge 1"]], "bt xs")), [
 "C: Seven terms, so nothing later is new vocabulary.", P,
 "C: The local store: the device's database of rows, each with the version the server gave it.", P,
 "C: A mutation: a named, idempotent edit, set status of task seventy-seven to done. Not a row. V1 depends on that.", P,
 "C: The overlay and the rebase: pending mutations shown on top, and re-applied on the newest server state when it arrives.", P,
 "C: The sequence and the cursor: the workspace's commit order, and the last number a client has.", P,
 "C: A projection is a named query a client asks for, like the board of a project. A subscription is that request, and the objects the client holds because of it.", P,
 "C: An after-image is the row exactly as a commit left it: every column, not only the ones that changed. Change capture gives it to us for free. To coalesce is to keep only the newest after-image of each object over a short window: three changes to one task in fifty milliseconds become one.", P,
 "C: And held versions: for every open session, which objects it holds and at which version. Some people call this the session's fingerprint. An eviction is an order to delete some of what a session holds. Challenge one is about that."])
