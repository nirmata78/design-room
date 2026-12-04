from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 5   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. I start directly with the container view, version one: the simplest thing that works. Then the interviewer breaks it, five times, and each fix is a change to this one picture, or a zoom into one of its boxes."])

stage("C4 level 2 · containers", "The simplest flag system: an SDK that polls", "v1", [
 "C: Version one, in the order a check travels.", P,
 "C: Product services call the SDK, in process.", P,
 "C: The flag SDK evaluates against a ruleset in memory.", P,
 "C: It polls the flag service for that ruleset every thirty seconds.", P,
 "C: The flag service keeps every version in a flag store, PostgreSQL.", P,
 "C: Engineers and PMs edit flags there.", P,
 "C: And mobile apps ask the flag service to evaluate for them, at app open."],
 vtag="V1", cap="V1: the C4 container view, an SDK that polls the flag service")

stage("Flow · FR3, FR2 and FR1 on V1", "A change, its delivery, and a check", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: an engineer changes a flag.", P,
 "C: Two: the flag service writes a new version, with its audit row.", P,
 "C: Three: within thirty seconds, each SDK's poll picks up the new ruleset.", P,
 "C: Four: a service calls flag, and gets the answer from memory.", P,
 "C: Five: a phone asks the flag service for its values at app open. FR one, two and three, end to end."], cap="V1 happy path: change, poll, evaluate")

S(tech(**ST.tech("sdk")), ST.say("sdk"))
S(tech(**ST.tech("fdb")), ST.say("fdb"))

# ───────── Challenge 1 · the kill switch (the crux) ─────────
challenge(1, T, "Turn it off, now", "The new checkout is failing payments. On-call turns the flag off at 14:05:00. When is it off everywhere, and what's the worst case?",
          ["N: Challenge one is the crux. The flag system is only as good as its slowest path for the one change that matters."], crux=True)

stage("Challenge 1 of 5 · the trace", "A kill switch on V1, server by server", "seq-c1-kill", [
 "C: The trace, on version one.", P,
 "C: At two minutes past two the new checkout is at fifty percent, and payment errors climb to four percent.", P,
 "C: At five past, on-call kills it.", P,
 "C: The flag service commits environment version eight thirteen, rollout zero.", P,
 "C: Server A happened to poll last at four thirty-one, so it polls again one second later,", P,
 "C: and turns the checkout off after one second.", P,
 "C: Server B polled a tenth of a second before the kill. Its next poll is thirty seconds away.", P,
 "C: It polls at twenty-nine point nine seconds past,", P,
 "C: and only then stops failing payments. Half a minute, at half the traffic. Estimate two."],
 q=True, red=True, cap="Challenge 1 trace: a kill on V1 waits for the slowest 30 s poll")

stage("Challenge 1 of 5 · the break", "Every SDK asks the flag service, on its own clock", "v1-break", [
 "C: Version one, with the problem marked.", P,
 f"C: The flag service answers ten thousand polls and takes edits. A kill waits for the slowest poll, which breaks {ps('L1')}, and every poll ships a whole ruleset that almost never changed."],
 cap="V1 break: delivery is a 30 s poll of the flag service")

S(plain("Challenge 1 of 5 · the options", "Six ways to deliver a change, before picking one", table(["Approach", "Worst case", "Load", "Fails when"], [
  ["A · poll every 30 s (V1)", "30 s", "100 MB/s", "it is a kill: estimate 2"],
  ["B · full poll every 5 s", "5 s + jitter", "600 MB/s, 51.8 TB/day", "it ships unchanged bytes"],
  ["C · ETag poll every 5 s", "5–8 s", "2,000 304/s; 3 GB a change", "runner-up R1: next"],
  ["D · a broker consumer per instance", "&lt; 1 s", "low", "the broker joins every start-up, in every language"],
  ["E · a watch per instance on a consensus store", "&lt; 1 s", "10,000 watchers", "runner-up R2: fast, ordered, and the blast radius"],
  ("pick", ["<b>F · relays streaming versioned deltas</b>", "~2 s", "10 MB a change", "to be earned: after R1 and R2"])], "bt xs mx")), [
 "C: Six options. Fast on the ones that fail on one obvious axis, slow on the two an interviewer will argue for.", P,
 "C: A is version one. Estimate two already broke it.", P,
 "C: B, a full poll every five seconds: fifty-two terabytes a day, nearly all of it unchanged.", P,
 "C: C, the same poll with an ETag. It's the one an interviewer names first, and it nearly works. Runner-up R1.", P,
 "C: D, a broker consumer in every instance: fast, but the broker becomes a start-up dependency with a client library in every language we ship.", P,
 "C: E, a watch per instance on a consensus store, the kind that already runs leader elections. Fast and ordered: the strongest rival. Runner-up R2.", P,
 "C: And F, relays streaming versioned deltas. I won't assert it. Let me earn it against R1 and R2 first."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board. Nothing new to draw in: version one's boxes, exactly where they were.",
 "[+*]",
 "C: Two of them change behaviour, so they're coloured. The SDK now polls every five seconds with the version it holds, and the flag service answers most polls with a three-oh-four. Everything else is version one."],
  how=[
 "C: How it works, step by step.", P,
 "C: The SDK asks for its ruleset, with If-None-Match, version eight twelve.", P,
 "C: Nothing changed, so the flag service answers three-oh-four: a few hundred bytes.", P,
 "C: Five seconds later, the same. Across the fleet that's two thousand cheap requests a second. Estimate three.", P,
 "C: Then an edit commits eight thirteen.", P,
 "C: The next poll asks again with eight twelve,", P,
 "C: and gets two hundred: the whole three-hundred-kilobyte ruleset.", P,
 "C: The version doubles as the ETag. Unchanged is almost free."],
  breaks=[
 "C: Where it breaks: the same kill, at fourteen oh five.", P,
 "C: Server B polled a tenth of a second before, and got a three-oh-four.", P,
 "C: The kill commits at fourteen oh five exactly.", P,
 "C: B's next poll is due at four point nine seconds; a garbage-collection pause and jitter push it to six point three.", P,
 "C: Meanwhile, every other instance misses its ETag in the same five seconds,", P,
 "C: so nine thousand nine hundred and ninety-nine full rulesets are requested at once: three gigabytes, for a one-kilobyte change.", P,
 "C: Under that herd, B's request times out after a second, and the retry lands at eight point one.", P,
 f"C: Eight seconds against a five-second budget. Estimate three: an ETag fixes the idle cost, never the kill. {ps('L1')} is broken by the poll's own period.", "[+*]"],
  keeps=[
 "C: What does the pick keep from R1?", P,
 "C: The poll itself, as the fallback when a stream is gone, and the version as its ETag, so a fallback poll of an unchanged ruleset costs a three-oh-four.", P,
 "C: What it adds: push. A change travels as a one-kilobyte delta the moment it commits."]))

runner_up(1, ST.runner(1, "R2"), dict(
  view=[
 "C: Runner-up R2, the strongest rival, on the same board.", P,
 "C: Version one again. I've erased the poll arrow from the SDK to the flag service.", P,
 "C: R2 draws in one box, in the free cell between the snapshot slot and the flag service: a watch store, a consensus store like etcd, where each flag is a key.", P,
 "C: The SDK is coloured: it now watches a key prefix,", P,
 "C: and the watch store is coloured: the box version one doesn't have. The flag service writes each change into it as a key."],
  how=[
 "C: How it works.", P,
 "C: Every SDK opens a watch on its service's prefix, from the revision it has: eight twelve.", P,
 "C: The flag service writes new checkout, killed.", P,
 "C: The store commits it through consensus as revision eight thirteen. Revisions are global, ordered and gapless: exactly the property estimate five asked for.", P,
 "C: It pushes a watch event, revision eight thirteen, to every watcher.", P,
 "C: Applied in well under a second, in order, and a reconnect resumes from a revision. On correctness, R2 is excellent."],
  breaks=[
 "C: So where does it break?", P,
 "C: A network flap in zone b drops thirty-three hundred watches for twenty minutes.", P,
 "C: Meanwhile a bulk import runs, and the store compacts its history below nine hundred, as it must, to stay small.", P,
 "C: The SDKs come back and ask to watch from eight twelve.", P,
 "C: The store answers: that revision has been compacted.", P,
 "C: So every one of them re-lists its whole prefix: thirty-three hundred times three hundred kilobytes, a gigabyte, from a consensus leader.", P,
 "C: And that leader also serves the company's leader elections and lock renewals,", P,
 "C: which now slow down. Flag delivery has become a risk to every system that uses the coordination store.", P,
 "C: That's estimate four: ten thousand watchers on the most sensitive store we have. R2 is correct; it loses on blast radius."],
  keeps=[
 "C: What does the pick keep from R2?", P,
 "C: Its whole model. One ordered, gapless number per environment: our environment version. Watch from a number: Last-Event-ID. And when history is gone, a full re-list: a snapshot.", P,
 "C: What it adds: relays between the store and the fleet, so the database has nine readers, not ten thousand; and snapshots in a blob store, so a re-list never touches the database at all. So the pick is R2's model, delivered through relays, with R1's poll as the fallback."]))

mech_slide(1, 4, "A versioned delta stream", pid("L1") + " and " + pid("L2"),
           "Every change takes the next env_version in its own transaction. Relays tail the change log and stream each version as an SSE event with that ID. An SDK applies n only after n − 1; on a gap it reconnects with Last-Event-ID and resumes.",
           "R1's poll period and herd; R2's 10,000 watchers on the coordination store; a lost change nobody notices.",
           "A relay tier to run; streams through every proxy; a snapshot path for big gaps.", [
 "C: Now the mechanism, earned.", P,
 f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Every change takes the next environment version in its own transaction: R2's revision, kept in our own database. Relays tail the change log and stream each version as a server-sent event whose I-D is that number, the primer's stream. An SDK applies version n only after n minus one. On a gap it reconnects with Last-Event-ID and resumes.", P,
 "C: It rules out R1's poll period and herd, R2's ten thousand watchers on the coordination store, and a lost change that nobody notices.", P,
 "C: It costs a relay tier, streams that must survive every proxy in between, and a snapshot path for big gaps."], part="Mechanism")

stage("Challenge 1 of 5 · the C4 delta (V2)", "A relay tier holds the streams", "v2", [
 "C: Version two. Everything from version one stays where it was, and the poll arrow is gone.", P,
 "C: New: a relay tier, three relays per region. They tail the flag store's change log, hold every SDK's stream, and serve the polling fallback. The flag service now holds no connections, and the database sees nine readers."],
 vtag="V2", cap="V2: the relay tier added; V1's boxes do not move")

stage("Flow · a kill on V2", "From the click to every instance", "flow-v2", [
 "C: The kill, numbered.", P,
 "C: One: on-call flips the kill.", P,
 "C: Two: the flag service commits environment version eight thirteen.", P,
 "C: Three: each relay reads the rows after eight twelve.", P,
 "C: Four: and writes the event to every stream it holds.", P,
 "C: Five: the next check in every service reads the new ruleset. About two seconds end to end: estimate seven's bar."],
 cap="V2: a kill switch through the relays")

stage("C4 level 3 · the flag SDK", "Inside the SDK: seven components", "comp-sdk", [
 "C: The fix lives inside the SDK, so one level down, first: its components, whole.", P,
 "C: The flag API: the function services call, which never blocks and never throws.", P,
 "C: An evaluator walks the rules and computes the hash from chapter three, against a ruleset cache that holds one version at a time.", P,
 "C: A delta client keeps the stream to a relay, with polling as a fallback, and swaps in new versions.", P,
 "C: A bootstrapper loads the first version at start, and a last-known-good file on disk. Challenge two needs them.", P,
 "C: And counters, per flag, variant and version, exported to monitoring. Challenge five needs those."],
 cap="C4 component view: the flag SDK inside every service")

zoom("Challenge 1 of 5 · the fix", "Apply in order, swap whole", "stream-fix", strip(("fixb", "Mechanism", "The delta client applies event n only if the cache is at n − 1, builds a new immutable ruleset, and swaps one pointer. Checks in flight finish on the old one."),
                  ("whyb", "Covers, and does not", "Kills in about 2 s, and a reordered or lost event. Not a relay that is down for good: the fallback polls another relay, with an ETag.")) + rejl(*ST.rej(1)), [
 "C: The fix, in the SDK.", P, "C: The delta client.", P, "C: And the ruleset cache.", P,
 "C: One level down: the delta client applies event n only if the cache is at n minus one. It builds a new immutable ruleset and swaps one pointer, so a check in flight finishes on the old version and never sees half a change.", P,
 "C: It covers a kill in about two seconds, and a reordered or lost event. It doesn't cover a relay gone for good; then the fallback polls another relay, with R1's ETag, so an unchanged ruleset costs a three-oh-four.", P,
 "C: Rejected, in one line: polling the full ruleset every five seconds. Six hundred megabytes a second for nothing, and still five seconds plus jitter."], cap="C4 component zoom: the delta client and the ruleset cache")

stage("Mechanism 1 · as a sequence", "A kill, at the protocol level", "seq-kill", [
 "C: The kill as a sequence.", P, "C: On-call kills new-checkout, with a reason and an incident.", P,
 "C: The flag service commits environment version eight thirteen and its change row, in one transaction.", P,
 "C: The relay is woken by a notify.", P, "C: And reads the rows after eight twelve.", P,
 "C: It sends event eight thirteen to the SDK.", P,
 "C: Eight thirteen is eight twelve plus one, so the SDK applies it and swaps the ruleset.", P,
 "C: And acknowledges: applied at plus zero point nine seconds."],
 cap="A kill switch: committed, noticed, streamed, applied in order, acknowledged")

api_build("Challenge 1 of 5 · a new contract", "GET /v1/stream: delivery becomes a stream", "GET /v1/stream", [
  ("GET /v1/stream?env=prod&service=checkout", ("FR2",)),
  ("Last-Event-ID: 812", ("L2",)),
  ("HTTP/1.1 200 OK  (text/event-stream)", ("L1",)),
  ("id: 813\nevent: patch", ("sdk", "L2")),
  ('data: {"flag": "new-checkout", "v": 15,\n       "state": "killed", "rollout_bp": 0}', ("FR1", "FR4")),
  ("id: 814\nevent: skip", ("sdk", "L2"))], [
 "C: The mechanism needs one new contract: the stream itself. Field by field.", P,
 "C: GET v1 stream, for one environment and service: the same scope as the ruleset it replaces.", P,
 f"C: Last-Event-ID: the last environment version this SDK applied. A cold start sends none. On a reconnect, the relay resumes right after it. That's {ps('L2')}.", P,
 f"C: A two hundred that never ends: the primer's event stream. No polling period, so a kill isn't waiting on one: {ps('L1')}.", P,
 "C: Each event's I-D is the environment version, and its type is patch.", P,
 "C: The data is one flag's whole new definition, never a diff inside a flag, with the flag's own version for explain.", P,
 "C: And a skip: version eight fourteen changed a flag this service doesn't use, so only the number is sent. Next slide says why that matters."], label="SSE", lang="pseudo")

S(plain("Mechanism 1 · why order matters", "Version 814 means: everything up to 814", cards(
  ("red", "If 814 applied without 813", "The SDK reports 814, and <code>new-checkout</code> is still on. The kill is lost, and skew reads zero."),
  ("grn", "So it waits", "Held 812, got 814: apply nothing, reconnect with <code>Last-Event-ID: 812</code>."),
  ("amb", "A flag this service does not use", "The relay sends the number alone, <code>event: skip</code>, so every stream sees every version."), cols=3) +
  line("The version is a claim about the whole ruleset, so it may only advance without holes.", "a")), [
 "C: Why not just apply whatever arrives?", P,
 "C: Say eight thirteen is lost and eight fourteen is applied. The SDK's version now says eight fourteen. The kill never happened there, new checkout is still on, and every dashboard says that instance is up to date. That's the worst failure this system has.", P,
 "C: So an SDK that holds eight twelve and receives eight fourteen applies nothing. It reconnects, saying eight twelve.", P,
 "C: The skip event makes that rule workable. A service holds only the flags it uses, so for any other flag the relay sends the number alone. Every stream sees every number. At about fifty bytes each, across ten thousand instances and four hundred changes a day, that's about two hundred megabytes a day.", P,
 "V: The version is a claim about the whole ruleset, so it may only advance without holes."])

S(plain("Mechanism 1 · what a relay reads", "Tail every change, or only the latest per flag",
  code("-- live tail: every change after 812, in order\nSELECT c.env_version, v.*\n  FROM change_log c JOIN flag_version v\n USING (flag_key, env, version)\n WHERE c.env = 'prod' AND c.env_version > 812\n ORDER BY c.env_version;\n-- catch-up: each changed flag once, latest wins\nSELECT DISTINCT ON (c.flag_key) c.env_version, v.*\n  FROM change_log c JOIN flag_version v\n USING (flag_key, env, version)\n WHERE c.env = 'prod' AND c.env_version > 812\n ORDER BY c.flag_key, c.env_version DESC;", "sql", hl=(6, 8, 12))), [
 "C: And what a relay actually reads from the flag store. The live tail is every change after the relay's position, in version order: a range scan on the change log's primary key.",
 "C: The catch-up read keeps only the newest row for each flag. That's safe because a flag version holds the flag's whole rule, not a diff, so the newest one makes every older one irrelevant. The push needs it.",
 "C: Because the counter row from chapter three commits versions in order, a relay that has read eight thirteen can never later find an eight twelve appearing behind it."])

S(tech(**ST.tech("relay")), ST.say("relay"))

push("You deploy the relays: 3,300 streams drop at once. And one SDK missed event 813 while it reconnected.")
stage("Challenge 1 of 5 · one level deeper", "Resume by version: compact, or snapshot", "seq-resume", [
 "C: Both answers are in the version number.", P,
 "C: The old relay pod is gone. SDKs reconnect after a random zero to two seconds, so thirty-three hundred reconnects arrive spread out, not at once, and inside estimate seven's spare.", P,
 "C: The SDK says the last version it applied: Last-Event-ID eight twelve.", P,
 "C: The new relay compares it with the latest, eight thirty-five. Twenty-three behind is a small gap, so it compacts: of everything after eight twelve, only the newest rule per flag. If new checkout changed eight times in between, seven of those are never sent.", P,
 "C: It sends one batch, from eight twelve to eight thirty-five. The SDK applies it only if it holds eight twelve, and swaps once, so no check ever sees a half-applied ruleset. Applying them one by one would walk the service through old states, perhaps switching a killed feature back on for a moment.", P,
 "C: A large gap is different. Take an instance two hundred and thirty-five versions behind. Beyond fifty, the relay doesn't replay. It sends resync snapshot: R2's re-list, but not from the database.", P,
 "C: The SDK fetches the pre-built snapshot for its service, about forty kilobytes compressed.", P,
 "C: And then resumes the stream from the snapshot's version.", "[+*]"],
 cap="A relay restart: reconnect after jitter, then a compacted batch for a small gap or a snapshot for a large one")

S(plain("Challenge 1 of 5 · one level deeper", "Why not always merge, and why not always replay", table(["Gap", "What the relay sends", "Why"], [
  ["next version", "<code>patch</code> or <code>skip</code>", "the live path"],
  ["2 to 50 behind", "one <code>batch</code>: latest rule per flag", "each event is a whole rule, so older ones are dead"],
  ["more than 50", "<code>resync_snapshot</code>", "~40 KB, built once, served by a blob store"]], "bt sm") +
  line("The limit of 50 is a tuning knob: the point where building a batch per stream costs more than a shared file.", "a")), [
 "C: So there are three cases.", P,
 "C: The next version is the live path.", P,
 "C: A small gap is merged on the server, latest wins. It's safe only because each event carries a flag's whole rule.", P,
 "C: A large gap gets the snapshot. Two hundred and thirty-five raw deltas at a kilobyte each, to thirty-three hundred streams, is about seven hundred and eighty megabytes, built by the relays. The snapshot is about forty kilobytes each, built once. The snapshot store that serves it arrives in the next challenge, for a bigger reason.", P,
 "V: Fifty is a tuning knob: where building a batch for every stream costs more than serving one shared file. And relays are rolled one at a time, so a reconnect always fits the spare."])

say_slide([
 "<b>Every change takes the environment's next version</b>, in its own transaction",
 "<b>Relays stream it</b>; the SDK applies in order and swaps an immutable ruleset",
 "<b>A kill lands in about 2 s</b>; a gap is detected, never missed"], [
 "[+]", "V: If asked, I'd say: every change gets the next version of its environment, in its own transaction.",
 "[+]", "V: Relays tail the change log and stream each change as an event with that version as its I-D; the SDK applies them in order and swaps an immutable ruleset. A poll with an ETag is only the fallback, and a watch on the consensus store was the model, not the transport.",
 "[+]", "V: A kill arrives in about two seconds, and a gap is detected, never missed.",
 "[pause: 1.0]",
 "N: That fix makes delivery fast. The next question is what happens when delivery isn't there at all."])

# ───────── Challenge 2 · everything upstream is down ─────────
challenge(2, T, "The flag system is down, and you deploy", "The flag store's primary is gone and the relays can't start. Meanwhile 2,000 checkout instances are restarting in a deploy. Do they start? With what?",
          ["N: Challenge two is failure. Most candidates make the flag system highly available. The question is whether a service starts without it."])

stage("Challenge 2 of 5 · the trace", "A deploy, during a flag-system outage", "seq-c2-deploy", [
 "C: The trace.", P,
 "C: At nine the flag store's primary fails, and the failover is stuck.", P,
 "C: A minute later a relay restarts and tries to load the changes after eight twelve,", P,
 "C: and is refused.", P,
 "C: At four past, checkout deploys: two thousand new instances start.", P,
 "C: Each SDK asks a relay for a stream, with no version yet.", P,
 "C: It waits for a first ruleset, so its readiness probe fails.", P,
 "C: Two minutes later checkout has no healthy pods, and the old ones are already gone. An outage caused by a flag system nobody touched. The dependency wasn't the check; it was the start."],
 q=True, red=True, cap="Challenge 2 trace: new pods wait for a first ruleset from a control plane that is down")

stage("Challenge 2 of 5 · the break", "Every start waits on three boxes", "down-break", [
 "C: Version two, with the problem marked.", "[+3]",
 f"C: The flag service, the store and the relays are all on the start-up path. If any of them is down, a deploy becomes an outage. That breaks {ps('S2')}."],
 cap="V2: the control plane is on every service's start-up path")

mech_slide(2, 4, "Static stability: start from what you have", pid("S2") + ", keeping " + pid("S1"),
           "Start-up never waits more than 200 ms for the stream. Then, in order: a signed snapshot from the blob store, the last-known-good file on disk, the defaults compiled into the service. Serve, and keep trying in the background.",
           "A flag outage that becomes a deploy outage.",
           "A service may start stale, so staleness is exported and alerted on.", [
 "C: The mechanism: static stability. Start from what you have.", P,
 f"C: It protects {ps('S2')}, and keeps {ps('S1')}.", P,
 "C: Start-up never waits more than two hundred milliseconds for the stream. Then, in order: a signed snapshot from a blob store, the last-known-good file on local disk, and finally the defaults compiled into the service. It serves at once, and keeps trying in the background.", P,
 "C: It rules out a flag outage becoming a deploy outage.", P,
 "C: It costs freshness: a service may start on an old ruleset, so how old is exported and alerted on."], part="Mechanism")

stage("Challenge 2 of 5 · the C4 delta", "A snapshot store, outside the control plane", "v3", [
 "C: Version three: version two carried, one box new.", P,
 "C: A snapshot store, in object storage, replicated to every region. The flag service publishes a signed snapshot per service on every change; the SDK reads it at start-up."],
 vtag="V3", cap="V3: the snapshot store added")

S(tech(**ST.tech("snap")), ST.say("snap"))

zoom("Challenge 2 of 5 · the fix", "A bootstrapper with an order, and a file", "boot-fix", strip(("fixb", "Mechanism", "Each applied version is written to <code>/var/lib/flags/prod.json</code> with its version and signature; start-up loads the newest valid of snapshot and file, else the defaults."),
                  ("whyb", "Covers, and does not", "Starts during any control-plane outage. Not a fresh machine in a region whose blob store is down: that is the push.")) + rejl(*ST.rej(2)), [
 "C: The fix, inside the SDK.", P, "C: The bootstrapper.", P, "C: And the last-known-good file.", P,
 "C: One level down: every version the SDK applies is written to a local file with its version and signature. At start, it loads the newest valid one of the snapshot and the file, and the compiled defaults if it has neither.", P,
 "C: It covers a start during any control-plane outage. It doesn't cover a brand-new machine in a region whose blob store is down. That's the push.", P,
 "C: Rejected: blocking start-up until the flag service answers. A flag outage becomes a fleet-wide outage at the next deploy."], cap="C4 component zoom: the bootstrapper and the last-known-good file")

S(dia("Mechanism 2 · as a sequence", "Two hundred milliseconds, then the next source", "seq-boot", cap="Start-up with the control plane down: stream, snapshot, disk"), [
 "C: Start-up as a sequence.", P, "C: The bootstrapper asks a relay to stream from its version: no answer in two hundred milliseconds.", P,
 "C: It fetches the snapshot.", P, "C: This region's blob store is unreachable, so it tries the replica region.", P,
 "C: Meanwhile it reads the last-known-good file: version seven ninety, forty minutes old.", P,
 "C: The signature is valid, so it loads it.", P,
 "C: And serves now, retrying the stream and the snapshot in the background. The deploy completes."])

stage("Challenge 2 of 5 · the data delta", "A signed snapshot, and where a ruleset came from", "erd-c2", [
 "C: Static stability needs two things the model didn't have. They arrive now, marked new.", P,
 "C: A snapshot in the blob store: one object per environment, service and version, with the compiled flags and a signature. It's derived from the flag store, so losing one costs a rebuild, never data.", P,
 "C: And on the ruleset in memory, where it was loaded from: stream, snapshot, disk or defaults. Challenge five will count it."],
 cap="Data delta, challenge 2: snapshot (blob store) and ruleset.loaded_from")

api_build("Challenge 2 of 5 · a new contract", "GET a snapshot: plain HTTP from a bucket", "GET snapshot", [
  ("GET /v1/snapshots/prod/checkout/latest", ("FR2", "S2")),
  ('If-None-Match: "v790"', ("sdk",)),
  ("HTTP/1.1 200 OK", ("S2",)),
  ('ETag: "v813"', ("L2",)),
  ("X-Signature: ed25519:9f3a…", ("S2",)),
  ('{"env_version": 813, "flags": [...]}', ("FR1",))], [
 "C: And one new contract: the snapshot, which is just an object in a bucket. Field by field.", P,
 f"C: GET the latest snapshot for an environment and service. No flag service and no database behind it, which is the whole point: {ps('S2')}.", P,
 "C: If-None-Match, with the version on disk, so a service that already holds the latest gets a three-oh-four.", P,
 "C: A two hundred, served by the blob store.", P,
 f"C: The ETag is the environment version, so the SDK knows where to resume its stream: {ps('L2')}.", P,
 "C: A signature. A file read from disk or from another region's replica is only trusted if it was signed by the publisher.", P,
 "C: And the ruleset itself, in the same shape the stream's batch uses."], lang="pseudo", label="HTTP")

push("A brand-new region: fresh machines, no disk, and its blob store is the thing that's down. And a kill was flipped during the outage.")
S(plain("Challenge 2 of 5 · one level deeper", "Defaults are the safe branch; staleness is a number", cards(
  ("grn", "Replicated snapshots", "Every region reads its own replica first, then another region's; a snapshot is the same signed bytes everywhere."),
  ("grn", "Defaults are the old behaviour", "A flag's compiled default is the branch that ran before it existed: starting on defaults is safe, never new."),
  ("red", "Honest limit", "A kill flipped during the outage reaches a cold start only when a source does: ruleset age is exported, and a service can refuse to start above a maximum age.")) ), [
 P, "C: Snapshots are replicated: every region reads its own replica first, then another region's. They're the same signed bytes everywhere.", P,
 "C: And defaults are defined as the old behaviour: the branch that ran before the flag existed. A service that starts on defaults runs as it did last month. Never something new.", P,
 "C: The honest limit: a kill flipped during the outage reaches a cold-started service only when one of its sources does. So ruleset age is exported, and a service that must not run stale can refuse to start above a maximum age."])

say_slide([
 "<b>Never wait on the flag system</b>: 200 ms for the stream",
 "<b>Then</b> signed snapshot → last-known-good file → compiled defaults (the old behaviour)",
 "<b>Serve at once</b>, and report how old the ruleset is"], [
 "[+]", "V: If asked, I'd say: a service never waits on the flag system to start. Two hundred milliseconds for the stream.",
 "[+]", "V: Then a signed snapshot from a replicated blob store, then the last-known-good file, then compiled defaults that are the old behaviour.",
 "[+]", "V: It serves at once, and reports how old its ruleset is.",
 "[pause: 1.0]",
 "N: That fix keeps ten thousand servers standing. The next question is a hundred million phones."])

# ───────── Challenge 3 · a hundred million phones ─────────
challenge(3, T, "A hundred million phones", "Mobile is 100 million installs. Marketing sends a push to 30 million users at 10:00. Same design?",
          ["N: Challenge three is scale, and a different kind of client: one you cannot redeploy."])

stage("Challenge 3 of 5 · the trace", "A campaign against the evaluate endpoint", "seq-c3-campaign", [
 "C: The trace.", P,
 "C: At ten a marketing push lands, and three million apps open in the first minute: fifty thousand a second. Estimate six.", P,
 "C: Each calls the flag service's evaluate endpoint, with the user's details in it.", P,
 "C: The flag service's p99 goes from forty milliseconds to two seconds: every answer is per user, so nothing can be cached.", P,
 "C: An engineer tries to change a flag,", P,
 "C: and the edit times out.", P,
 "C: And the apps give up and open on their defaults, so the campaign's own banner flag is off. The obvious fix, shipping the server ruleset to phones, would ship a segment of forty thousand tester e-mails with it."],
 q=True, red=True, cap="Challenge 3 trace: 50,000 uncachable evaluate calls a second take down the control plane")

stage("Challenge 3 of 5 · the break", "Phones call the control plane", "mob-break", [
 "C: Version three, with the problem marked.", P,
 "C: Every app open is a call to the flag service, with the user's details in it. The control plane is on a hundred million phones' start-up path, which is challenge two again, at fifty thousand a second."],
 cap="V3: mobile evaluation goes through the flag service")

mech_slide(3, 4, "Client rulesets, evaluated on the device", pid("S2") + " and " + pid("S3") + " on phones",
           "Per app and schema version, compile the rules that use only what the device knows: app version, OS, country, a hashed user key. One object per version, behind a CDN; the app refreshes on foreground, and a silent push asks it to refresh now.",
           "The control plane in the app's start-up; user data on phones.",
           "Minutes, not seconds, on phones; rules needing server data stay on the server.", [
 "C: The mechanism: client rulesets, evaluated on the device.", P,
 f"C: It carries {ps('S2')} and {ps('S3')} to phones.", P,
 "C: Per app and schema version, compile only the rules that use what the device already knows: app version, OS, country, and a hashed user key for percentages. That's one object per version, behind a CDN. The app refreshes it when it comes to the foreground, and a silent push asks it to refresh now.", P,
 "C: It rules out the control plane in the app's start-up, and user data on phones.", P,
 "C: It costs minutes, not seconds, on phones, and any rule that needs server data stays on the server: the backend evaluates it and returns a value in its own responses."], part="Mechanism")

stage("Challenge 3 of 5 · the C4 delta", "An edge cache and the push service", "v4", [
 "C: Version four: version three carried, two boxes new, and the evaluate call is gone.", P,
 "C: An edge cache: the CDN, with the snapshot store as its origin. Mobile apps fetch their client ruleset there, with an ETag.", P,
 "C: And the push service, Apple's and Google's. The flag service sends a silent refresh when a client flag is killed."],
 vtag="V4", cap="V4: the edge cache and the push service added")

S(tech(**ST.tech("cdn")), ST.say("cdn"))

S(plain("Challenge 3 of 5 · the fix", "One cached object per app and version", strip(("fixb", "Mechanism", "The publisher compiles <code>client/ios/prod?schema=3</code> on every change to a client flag: client-safe rules only, 18 KB, <code>ETag</code> = version, edge TTL 60 s, purged on a kill."),
                  ("whyb", "Covers, and does not", "50,000/s as edge hits and 304s; no user lists on phones. Not an app that stays in the background: it updates on next open.")) + rejl(*ST.rej(3))), [
 P, "C: One level down: on every change to a client flag, the publisher compiles the client ruleset for each app and schema version. Client-safe rules only, eighteen kilobytes, the ETag is the version, and the edge holds it for sixty seconds, or until a kill purges it.", P,
 "C: It covers fifty thousand fetches a second as edge hits and three-oh-fours, and no user lists ever reach a phone. It doesn't reach an app sitting in the background; that one updates when it next opens.", P,
 "C: Rejected: shipping the server ruleset to phones. User lists in every app, and an old app crashes on a rule type it doesn't know."])

S(dia("Mechanism 3 · as a sequence", "A foreground check, and a kill", "seq-mobile", cap="A phone: a 304 on foreground; a silent push, then the new version"), [
 "C: As a sequence.", P, "C: The app comes to the foreground and asks the edge, with the version it has.", P,
 "C: Three-oh-four, not modified. Ninety-nine percent of calls end here.", P,
 "C: Then a kill publishes version eight thirteen, and the edge object is replaced.", P,
 "C: The flag service sends a silent push: refresh flags.", P,
 "C: The app asks again.", P,
 "C: And gets version eight thirteen, eighteen kilobytes, evaluated on the device."])

stage("Challenge 3 of 5 · the data delta", "A client ruleset, and which flags may go into one", "erd-c3", [
 "C: Two additions to the model.", P,
 "C: The client ruleset on the CDN: one object per app, environment and schema version, with its ETag, holding client-safe rules only.", P,
 "C: And on the flag, client safe: a flag is compiled into a phone's ruleset only if its owner marks it so, and only rules on device-known attributes survive the compile. A segment of tester e-mails never does."],
 cap="Data delta, challenge 3: client_ruleset (CDN) and flag.client_safe")

api_build("Challenge 3 of 5 · a new contract", "GET a client ruleset, replacing POST /v1/evaluate", "GET client ruleset", [
  ("GET /v1/client/ios/prod?schema=3", ("mobile", "FR2")),
  ('If-None-Match: "v812"', ("mobile",)),
  ('HTTP/1.1 200 OK   ETag: "v813"', ("FR2",)),
  ("Cache-Control: max-age=60", ("mobile",)),
  ('{"flags": [{"key": "promo-banner",', ("FR1",)),
  ('   "rules": [...], "rollout_bp": 5000,', ("FR1",)),
  ('   "salt": "77aa"}]}', ("S3",))], [
 "C: And the new contract that replaces evaluate. Field by field.", P,
 "C: GET the client ruleset for an app, an environment and a schema version. No user in the request, so every phone of that app version asks for the same bytes.", P,
 "C: If-None-Match with the version it holds: ninety-nine percent of calls end in a three-oh-four at the edge.", P,
 "C: A two hundred with the new version as its ETag.", P,
 "C: Sixty seconds at the edge, purged at once on a kill.", P,
 "C: The client-safe flags, by key,", P,
 "C: with their rules and rollout,", P,
 f"C: and the salt, so the phone computes the same bucket the servers would, from the hashed user key: {ps('S3')}, on the device."], lang="pseudo", label="HTTP")

push("Version 4.2 of the app is two years old and still has 5 million users. You add a new rule operator.")
S(plain("Challenge 3 of 5 · one level deeper", "Clients you cannot redeploy get a schema", table(["Client class", "Path", "Propagation SLO", "Worst case"], [
  ["Servers, kill", "stream", "99 % in 5 s", "a relay restart: + 5 s"],
  ["Servers, change", "stream", "99 % in 10 s", "polling fallback: 30 s"],
  ["Phones in use", "foreground + silent push", "95 % in 5 min", "push not delivered: next foreground"],
  ["Phones in background", "next open", "—", "next open, on the last ruleset"]], "bt xs mx") +
  line("Old apps get rules compiled for their schema; a rule they cannot read becomes their default.", "a")), [
 "C: Two answers. First, schema versions. Each app version declares the rule schema it understands. The publisher compiles a ruleset per schema, and a rule an old app can't read becomes that flag's default for it.", P,
 "C: Second, say the SLO per client class. Servers, a kill: ninety-nine percent in five seconds.", P,
 "C: Servers, any change: ninety-nine percent in ten.", P,
 "C: Phones in use: ninety-five percent in five minutes; worst case, the next foreground.", P,
 "C: Phones in the background: the next open, on the last ruleset they had.", P,
 "V: Old apps get rules compiled for their schema; a rule they can't read becomes their default."])

say_slide([
 "<b>Phones never call the control plane</b>",
 "<b>One compiled ruleset per app and schema</b>, at the edge; refreshed on foreground and on a kill",
 "<b>An SLO per client class</b>: seconds for servers, minutes for phones in use"], [
 "[+]", "V: If asked, I'd say: phones never call the control plane.",
 "[+]", "V: Each app and schema version gets one compiled client ruleset of device-known rules, cached at the edge by version, refreshed on foreground, and by a silent push on a kill.",
 "[+]", "V: And I'd state the SLO per client class: seconds for servers, minutes for phones in use.",
 "[pause: 1.0]",
 "N: Every change now arrives everywhere, fast. The next question: what if the change itself is the outage?"])

# ───────── Challenge 4 · the curveball: change control ─────────
challenge(4, T, "The change was the outage", "A PM moves a targeting rule to 100 %, in every region, at 11:00. Payments fail everywhere at 11:00:02. This is the highest-blast-radius system you own. What's the change process?",
          ["N: Challenge four is the curveball, and the manager-level question. Delivery is now so good that a bad change is everywhere in two seconds."])

stage("Challenge 4 of 5 · the trace", "Two seconds to everywhere", "seq-c4-change", [
 "C: The trace.", P,
 "C: At eleven, a PM edits payments version two: the segment goes from EU to everyone, at a hundred percent.", P,
 "C: It's saved as environment version twelve oh seven, and it's live at once.", P,
 "C: The relays get it,", P,
 "C: and two seconds later every instance in every region has it.", P,
 "C: Payments version two has a bug for non-EU cards. Card payments fail in all three regions at once.", P,
 "C: Nine minutes later support spots it. The kill takes two seconds; finding it took nine minutes. The fastest delivery path ships the worst change fastest."],
 q=True, red=True, cap="Challenge 4 trace: one edit, live everywhere in two seconds")

stage("Challenge 4 of 5 · the break", "A change is live everywhere the moment it is saved", "roll-break", [
 "C: Version four, with the problem marked.", P,
 "C: The flag service saves a change and publishes it to everyone, everywhere. A config change has a bigger blast radius than any code deploy, and none of a deploy's safety."],
 cap="V4: the flag service publishes every change everywhere at once")

mech_slide(4, 4, "A guarded, staged rollout", pid("S1") + " and " + pid("L1") + ", with a smaller blast radius",
           "Approval by risk, not for everything. Every change ramps 1 → 10 → 50 → 100 %, one region first, baking at each step. A guard compares the services' SLOs for the new variant against the old one and reverts on a breach.",
           "One edit, everywhere, at once; a bad change found by customers.",
           "Minutes to reach 100 %; a guard that can be wrong; per-variant metrics.", [
 "C: The mechanism: a guarded, staged rollout.", P,
 f"C: It keeps {ps('S1')} and {ps('L1')}, and shrinks the blast radius of every change.", P,
 "C: Approval by risk: flags tagged payments or auth need a second person; most don't. Every change ramps one, ten, fifty, a hundred percent, one region first, baking at each step. A guard compares the services' SLOs for users on the new variant against users on the old one, and reverts on a breach.", P,
 "C: It rules out one edit reaching everyone at once, and a bad change found by customers.", P,
 "C: It costs minutes to reach a hundred percent, metrics split by variant, and a guard that can itself be wrong."], part="Mechanism")

stage("Challenge 4 of 5 · the C4 delta", "The flag service reads the SLOs", "v5", [
 "C: Version five: version four carried, one box new.", P,
 "C: Monitoring. The flag service reads each service's SLOs, split by flag variant, while a rollout is in progress. The SDK adds the variant as a metric label for flags under rollout."],
 vtag="V5", cap="V5: the flag service reads SLOs per variant")

stage("C4 level 3 · the flag service", "Inside the flag service: six components", "comp-admin", [
 "C: First time inside the flag service, so its components, whole.", P,
 "C: A console and API where every edit is a proposal, with a reason.", P,
 "C: Approvals, by the flag's risk, and an audit log of every step, in the flag store.", P,
 "C: A rollout scheduler that moves each change through its steps, and a publisher that writes versions and snapshots.", P,
 "C: And a rollout guard that reads monitoring before each step."],
 cap="C4 component view: the flag service")

zoom("Challenge 4 of 5 · the fix", "A scheduler that asks the guard", "guard-fix", strip(("fixb", "Mechanism", "Each step publishes a new version with a larger bucket range. After the bake (5 min at 1 %), the guard compares error rate and p99 for the variant against control; worse by more than the threshold → revert."),
                  ("whyb", "Covers, and does not", "A bad change caught at 1 % of one region. Not a harm SLOs don't see: wrong prices look healthy.")) + rejl(*ST.rej(4)), [
 "C: The fix, in the flag service.", P, "C: The rollout scheduler.", P, "C: And the guard.", P,
 "C: One level down: each step publishes a new version with a larger range of buckets. After the bake, five minutes at one percent, the guard compares the error rate and p99 of users on the new variant against users on the old. Worse by more than the threshold, and it publishes the previous version.", P,
 "C: It covers a bad change caught at one percent of one region. It doesn't cover a harm the SLOs don't see. Wrong prices look perfectly healthy.", P,
 "C: Rejected: an approval on every change. Four hundred a day get rubber-stamped, and a kill would wait for a reviewer."], cap="C4 component zoom: the rollout scheduler and the guard")

S(plain("Challenge 4 of 5 · the guard, as pseudocode", "Compare the variant with its control, not with yesterday",
  pseudo("for step in [1, 10, 50, 100]:      # % of buckets\n    publish(flag, pct=step, region=plan.next)\n    sleep(bake[step])                   # 5 min at 1 %\n    new = slo(service, variant=\"on\")\n    old = slo(service, variant=\"off\")\n    if new.errors > old.errors * 1.5 \\\n       or new.p99 > old.p99 + 50:\n        publish(previous_version)\n        page(flag.owner); stop", hl=(4, 6, 8))), [
 "C: As pseudocode, key lines marked.",
 "C: Line four: the SLO for users on the new variant, from the variant label. Line six: compared with users on the old variant at the same moment, so a traffic spike affects both sides equally. Line eight: revert by publishing the previous version, then page the owner.",
 "C: The two groups differ only by the flag, so a difference between them is the flag."])

stage("Challenge 4 of 5 · the data delta", "Risk, approval, and the steps of a rollout", "erd-c4", [
 "C: The guarded rollout needs state the model didn't have.", P,
 "C: On the flag, its risk; on each change, who approved it. Approval is asked by risk, not for everything.", P,
 "C: And a rollout table: one row per step of a change, with the share of buckets, the region, and the guard's verdict. It's how a revert knows where it was, and the audit shows every step."],
 cap="Data delta, challenge 4: flag.risk, change_log.approved_by, and rollout")

api_build("Challenge 4 of 5 · the API delta", "A change becomes a proposal with a plan", "change-kill", [
  ("PUT /v1/flags/payments-v2/envs/prod\nIf-Match: \"14\"  {rules, reason}", (), "old"),
  (' "plan": {"steps": [1, 10, 50, 100],', ("FR3", "guard")),
  ('          "regions": ["eu-west", "*"]}', ("FR3", "guard")),
  ('202 Accepted  {"proposal": "p-5531",', ("FR3",)),
  ('              "status": "awaiting_approval"}', ("FR4",))], [
 "C: And the change contract shifts. The old lines stay as they were.", P,
 "C: New: a plan. The steps, one, ten, fifty, a hundred percent,", P,
 "C: and the regions, one first, then the rest. The rollout guard reads it.", P,
 "C: The answer is no longer a two hundred with a live version. It's two-oh-two: a proposal, accepted but not yet live.", P,
 "C: With its status, awaiting approval or rolling out, so the console and the audit can show where it is. The kill call doesn't change at all: it stays a two hundred, live at once."], lang="pseudo", label="HTTP", delta=True)

push("It's 3 a.m., checkout is down, and the kill for a payments flag needs an approver who is asleep.")
zoom("Challenge 4 of 5 · one level deeper", "A kill is pre-approved; its audit is not optional", "kill-fix", cards(
  ("grn", "Kill flags, approved at creation", "A flag of kind kill is reviewed when it is created; flipping it off needs no approver, ever."),
  ("amb", "Break-glass for the rest", "Any on-call can bypass approval with an incident ID; the change is published and the owner paged."),
  ("red", "Audited either way", "The audit row commits with the version; a bypass is reviewed the next day."), cols=3), [
 "C: Approvals and audit are the boxes in play.", P, "C: Approvals.", P, "C: And the audit log.", P,
 "C: A flag of kind kill is reviewed once, when it's created. Turning it off never needs an approver.", P,
 "C: For any other flag, on-call can break glass with an incident ID: the change is published at once and its owner is paged.", P,
 "C: Either way, the audit row commits in the same transaction as the version, and every bypass is reviewed the next day."], cap="C4 component zoom: approvals and the audit log")

say_slide([
 "<b>A flag change is a deploy</b>: approved by risk, 1 → 10 → 50 → 100 %, one region first",
 "<b>Guarded by SLOs split by variant</b>, with an automatic revert",
 "<b>Kills are pre-approved</b>; every change is audited in its own transaction"], [
 "[+]", "V: If asked, I'd say: a flag change is a deploy, with a bigger blast radius than most.",
 "[+]", "V: Approved by risk, ramped one, ten, fifty, a hundred percent, one region first, and guarded by the services' SLOs split by variant, with an automatic revert.",
 "[+]", "V: Kills are pre-approved, and every change is audited in the same transaction.",
 "[pause: 1.0]",
 "N: That fix creates the last question. Everything can now be right. How would you know when delivery quietly isn't?"])

# ───────── Challenge 5 · stale, and nobody knew ─────────
challenge(5, T, "Stale for forty minutes, and green", "Last Tuesday, 300 instances in one zone stopped receiving changes for forty minutes. A kill didn't reach them. Every dashboard was green. How would you have known?",
          ["N: Challenge five is observability, and in this system the worst failure is silent: a server that is simply behind."])

stage("Challenge 5 of 5 · the trace", "Forty minutes behind, and nothing red", "seq-c5-stale", [
 "C: The trace.", P,
 "C: At half past one a proxy change in zone b cuts every connection after sixty seconds, idle or not.", P,
 "C: The SDKs reconnect, but a typo in the fallback URL means they never reach a relay.", P,
 "C: Three hundred instances stop advancing at environment version seven ninety.", P,
 "C: At ten past two the kill of new search reaches every stream a relay holds,", P,
 "C: except these three hundred, which hold none.", P,
 "C: And the flag service, the relays and the store are all green. Nobody measured how far behind each instance was."],
 q=True, red=True, cap="Challenge 5 trace: 300 instances stuck at version 790 while every sender is healthy")

stage("Challenge 5 of 5 · the break", "The relays are healthy; their clients are not", "stale-break", [
 "C: Version five, with the problem marked.", P,
 f"C: Every health check is about the relays and the flag service. None is about the ten thousand SDKs, so {ps('L2')} can fail with everything green."],
 cap="V5: delivery is measured at the sender, not at the receiver")

zoom("Challenge 5 of 5 · the fix", "Measure at the receiver", "obs-fix", strip(("fixb", "Mechanism", "Counters per instance: the applied version and its age, the source it came from, defaults served, and evaluations per flag, variant and version, exported every minute."),
                  ("whyb", "Covers, and does not", "Any instance behind, by zone and service, within a minute. Not why: the delta client's log says that.")) + rejl(*ST.rej(5)), [
 "C: The fix, inside the SDK.", P, "C: The counters.", P,
 "C: One level down: every instance exports, every minute, the version it has applied and how old it is, the source it came from, stream, poll, snapshot, disk or defaults, how often it served a default, and evaluations per flag, variant and version.", P,
 "C: It covers any instance behind, by zone and service, within a minute.", P,
 "C: Rejected: alerting on the flag service's own health. It was green while three hundred instances ran a ruleset an hour old."], cap="C4 component zoom: the counters")

S(plain("Challenge 5 of 5 · the signals", "Three signals about delivery, measured at the receiver", cards(
  ("grn", "Propagation SLI", "A heartbeat flag flipped every minute; each SDK reports when it applied it. SLO: 99 % within 10 s."),
  ("grn", "Version skew", "Share of instances more than 60 s behind, per zone and service. Alert above 0.5 %."),
  ("grn", "Fallback rate", "Defaults served and ruleset age. A service on defaults is running last month's product."), cols=3) +
  strip(("whyb", "Tuesday, with these", "13:32: version skew in zone b at 3 %, paged; the heartbeat flag stuck at 13:31 for 300 instances."), cols="one")), [
 "C: Three signals about delivery, measured where it lands.", P,
 f"C: A propagation SLI. A heartbeat flag is flipped every minute, and each SDK reports when it applied it. The SLO: ninety-nine percent within ten seconds. That's {ps('L2')}, made measurable.", P,
 "C: Version skew: the share of instances more than sixty seconds behind, per zone and service, alerting above half a percent.", P,
 "C: And the fallback rate: defaults served, and ruleset age. A service on defaults is running last month's product.", P,
 "C: On Tuesday, with these: at one thirty-two, version skew in zone b hits three percent and pages. The heartbeat is stuck at one thirty-one for exactly those three hundred instances."])

S(plain("Challenge 5 of 5 · reading the signals", "Symptoms in pairs: what each one means", table(["Symptom", "Paired with", "Means"], [
  ["Skew up in one zone", "relays healthy", "a path problem: proxy, DNS, network"],
  ["Skew up everywhere", "relay errors", "the relays, or the store behind them"],
  ["Defaults served up", "after a deploy", "start-up found no source: check snapshots"],
  ["SLO breach on one variant", "a rollout in progress", "the change: the guard should already have reverted"],
  ["A branch never evaluated", "for 30 days", "dead code behind a flag: cleanup"]], "bt sm")), [
 "C: Read symptoms in pairs; a number alone isn't a diagnosis.", P,
 "C: Skew up in one zone, relays healthy: a path problem. A proxy, DNS, the network.", P,
 "C: Skew up everywhere, with relay errors: the relays, or the store behind them.", P,
 "C: Defaults served rising after a deploy: start-up found no source. Check the snapshots.", P,
 "C: An SLO breach on one variant during a rollout: the change itself. The guard should already have reverted it.", P,
 "C: And a branch never evaluated for thirty days: dead code behind a flag."])

push("Five thousand flags, and nobody deletes them.")
S(plain("Challenge 5 of 5 · one level deeper", "The counters also find the debt", cards(
  ("grn", "Expiry at birth", "Every release flag has an owner and an expiry date; past it, the console nags, then blocks new flags for that team."),
  ("grn", "Evidence, not reminders", "100 % for 30 days and the other branch never evaluated: a cleanup change is opened against the code."),
  ("amb", "Kills and config are exempt", "A kill switch is meant to live; it is tested by a scheduled game-day flip instead."), cols=3)), [
 P, "C: Every release flag is born with an owner and an expiry date. Past it, the console nags, and then blocks that team from creating new flags.", P,
 "C: And evidence, not reminders. The counters show a flag at a hundred percent for thirty days whose other branch hasn't been evaluated anywhere. A cleanup change is opened against the code, with the dead branch named.", P,
 "C: Kill switches and config are exempt: they're meant to live. A kill switch is tested instead, by a scheduled game-day flip, because a kill that has never been flipped is a guess."])

stage("Challenge 5 of 5 · the data delta", "A flag is born with an expiry date", "erd-c5", [
 "C: One column, for the debt.", P,
 "C: On the flag, an expiry date, required for a release flag when it's created. The console reads it; the counters supply the evidence."],
 cap="Data delta, challenge 5: flag.expires_at")

say_slide([
 "<b>Measure delivery where it lands</b>: a heartbeat flag, timed at each SDK",
 "<b>Version skew per zone</b> and the rate of defaults served",
 "<b>The same counters find dead flags</b>, which expire by design"], [
 "[+]", "V: If asked, I'd say: I'd measure delivery where it lands. A heartbeat flag flipped every minute, and the time each SDK applies it.",
 "[+]", "V: Version skew per zone, and how often defaults are served. Tuesday would have paged at thirteen thirty-two.",
 "[+]", "V: And the same counters find dead flags, which expire by design.",
"[pause: 1.0]"])
