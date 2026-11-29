from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. I start directly with the container view, version one: the simplest thing that works. Then the interviewer breaks it, six times, and each fix is a change to this one picture, or a zoom into one of its boxes."])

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

# ───────── Challenge 1 · the user who flips ─────────
challenge(1, T, "New checkout, refresh, old checkout", "You're rolling the new checkout out to 10 % of users. A user sees it, refreshes, and sees the old one. Why, and how do you stop it?",
          ["N: Challenge one is correctness. It sounds like a bug report; it is a question about how a percentage is computed."])

S(trace("Challenge 1 of 6 · the trace", "One user, three requests, two answers", [
  ("10:00:00", "new-checkout at 10 %: the SDK draws <code>random() &lt; 0.10</code>"),
  ("10:00:05", "user 4411, request 1 on server A: draws 0.07, " + B("new checkout")),
  ("10:00:09", "request 2 on server B: draws 0.62, " + B("old checkout, cart layout changed")),
  ("10:00:30", "a change to 20 % lands on A at :30, on B at :58: " + B("same user, two versions"))],
  hedge=("10 % of what?", "Of requests, not of users. And during a change, of servers too.")), [
 "C: The trace.", P, "C: The new checkout is at ten percent, and the SDK draws a random number per check.", P,
 "C: User forty-four eleven, first request on server A: it draws seven hundredths, and gets the new checkout.", P,
 "C: Second request, on server B: sixty-two hundredths. The old checkout, with a different cart.", P,
 "C: And when the rollout moves to twenty percent, A has it at thirty seconds past and B at fifty-eight. For half a minute, two servers disagree.", P,
 "C: Ten percent of requests, not ten percent of users."])

stage("C4 level 3 · the flag SDK", "Inside the SDK: seven components", "comp-sdk", [
 "C: One level down, before the fix: the SDK's components.", P,
 "C: The flag API: the function services call, which never blocks and never throws.", P,
 "C: An evaluator walks the rules and computes the hash, against a ruleset cache that holds one version at a time.", P,
 "C: A delta client keeps the stream to a relay, with polling as a fallback, and swaps in new versions.", P,
 "C: A bootstrapper loads the first version at start: a snapshot, the last-known-good file on disk, or defaults.", P,
 "C: And counters, per flag, variant and version, exported to monitoring."],
 cap="C4 component view: the flag SDK inside every service")

zoom("Challenge 1 of 6 · the break", "Inside the SDK: the evaluator rolls dice", "sticky-break", strip(("case", "Naive answer", "“Compare a random number with the percentage.”"),
                  ("case", "Break", "Every check is a new draw. A user is in 10 % of their requests, and a change to the percentage reshuffles everyone.")), [
 "C: The SDK's component view, with the evaluator marked.", P,
 "C: The naive answer.", P, "C: Compare a random number with the percentage.", P,
 "C: Every check is a new draw. A user is in ten percent of their own requests, and changing the percentage reshuffles everyone."], q=True, red=True,
 cap="C4 component zoom: the evaluator decides by chance")

S(plain("Challenge 1 of 6 · the options", "Four ways to pick the 10 %, one picked", table(["Approach", "Stable for a user", "Cost", "Fails when"], [
  ["A · random per check", "no", "none", "always: a user flips per request"],
  ["B · hash(user ID) mod 100", "yes", "none", "every flag picks the same 1 % of users"],
  ["C · a stored assignment per user", "yes", "a lookup per check", "100 M × 5,000 rows; a call per check"],
  ("pick", ["<b>D · hash(salt + user key) mod 10,000</b>", "yes, per flag", "one hash", "the key changes: logged out, then in"])], "bt xs mx") +
  line("The variant is a function of the rule and the user, never of the server or the moment.", "a")), [
 "C: Four ways to pick the ten percent.", P,
 "C: A, random per check: the bug we just saw.", P,
 "C: B, the user ID modulo a hundred: stable, but every flag picks the same unlucky one percent of users.", P,
 "C: C, a stored assignment per user: stable, and a lookup per check across a hundred million users. It brings back the network call.", P,
 "C: D, which I pick: a hash of a per-flag salt and the user key, modulo ten thousand. One hash, stable, and a different ten percent for every flag.", P,
 "V: The variant is a function of the rule and the user, never of the server or the moment."])

mech_slide(1, 5, "Deterministic bucketing", pid("S3") + ", with " + pid("S1"),
           "bucket = hash(flag salt + user key) mod 10,000. A rule serves the buckets below its rollout_bp (10 % = 1,000). Raising it only adds buckets; nobody already in leaves.",
           "Flips between requests and servers; one cohort in every experiment.",
           "The bucketing key is a product decision: user, device or account.", [
 "C: The mechanism, just in time.", P,
 f"C: It protects {ps('S3')}, and keeps {ps('S1')}: the hash is computed in process.", P,
 "C: The bucket is a hash of the flag's salt and the user key, modulo ten thousand. A rule stores its rollout in basis points, hundredths of a percent, and serves the buckets below that number. Raising the percentage only adds buckets, so nobody who has the new checkout loses it.", P,
 "C: It rules out flips between requests and servers, and the same cohort in every experiment.", P,
 "C: It costs a decision: what the key is. A user, a device, or for a business product, the account, so a whole team sees the same thing."], part="Mechanism")

S(dia("Mechanism 1 · as a picture", "A rollout only ever adds users", "bucketing", cap="Ten thousand buckets: 10 % is buckets 0 to 999; 20 % keeps them and adds a thousand more"), [
 "C: As a picture. Ten thousand buckets. At ten percent, buckets zero to nine hundred ninety-nine get the new checkout. At twenty percent, those stay, and a thousand more join. User forty-four eleven hashes to bucket seven thirty-one: in at ten percent, in at twenty, on every server and after every restart."])

S(plain("Mechanism 1 · the math", "Why this hash, 10,000 buckets and a salt",
  tex(r"b = \mathrm{murmur3}(\mathit{salt} + \mathit{key}) \bmod 10000 \qquad \mathit{on} \iff b < \mathit{rollout\_bp}") +
  table(["Choice", "Why", "Without it"], [
  ["<b>murmur3</b>", "avalanche: any key spreads evenly over 0 … 2³² − 1, in about 10 ns", "sequential IDs and e-mails cluster"],
  ["<b>10,000</b> buckets", "1 bucket = 0.01 % = 10,000 installs: <code>b &lt; 5</code> is 0.05 %", "mod 100: the first step is 1 M installs, 300 k a day"],
  ["<b>salt</b> per flag", "buckets independent across flags: P(A and B) = P(A) · P(B)", "one unlucky cohort gets every canary"],
  ["<b>b &lt; rollout_bp</b>", "b ignores the rollout: [0, 999] sits inside [0, 1999]", "10 → 20 % flips users back"]], "bt xs mx")), [
 "C: The same mechanism as math, because each piece is there for a reason.", P,
 "C: Why a hash like Murmur three? User keys are not uniform: sequential I-Ds, time-ordered U-U-I-Ds, e-mail addresses. Its avalanche property means a one-bit change in the key changes about half the output bits, so any kind of key spreads evenly over the thirty-two bit range, in about ten nanoseconds. It isn't cryptographic, and doesn't need to be. Taking it modulo ten thousand adds a bias of a few parts in a million.", P,
 "C: Why ten thousand and not a hundred? With a hundred, the smallest step is one percent: a million installs, three hundred thousand of them active today. That's far too big for a first canary. With ten thousand, one bucket is a basis point, ten thousand installs. Below five is five hundredths of a percent; below ten, a tenth; below a hundred, one percent; below two thousand, twenty.", P,
 "C: Why a salt? Without it, a user's bucket is the same for every flag in the company. User forty-four eleven would be in bucket seven thirty-one everywhere, so the same early cohort would get every buggy canary, and two experiments would always pick the same people. With a salt per flag, the buckets of two flags are independent: the chance of being in both is the product of the two. And I can re-randomize an experiment by changing its salt in the database, without renaming the flag in code. That moves users, so it counts as a change to the rule.", P,
 "C: And why is it monotonic? The bucket doesn't depend on the rollout at all. Ten percent is the interval zero to nine ninety-nine; twenty percent is zero to nineteen ninety-nine, which contains it. Raising the number only adds users."])

S(plain("Mechanism 1 · where the 20 % lives", "The number is data: no code changes for a rollout", table(["Layer", "What it holds", "10 → 20 %"], [
  ["<b>Service code</b>", "<code>flag(\"new-checkout\", user, default=False)</code>", "unchanged: no number in it"],
  ["<b>SDK library</b>", "a generic loop: rules, then hash, then compare", "unchanged: never redeployed"],
  ["<b>Flag data</b>", "<code>flag_version.rules</code> in PostgreSQL, copied into the SDK's in-memory ruleset", "<code>rollout_bp: 1000 → 2000</code>"]], "bt sm") +
  line("A rollout is a new row of data, delivered to the SDK: a poll in V1, a pushed delta after the next challenge.", "a")), [
 "C: And where does ten or twenty percent get written? Not in any code.", P,
 "C: The service asks for a flag by name, with a default. There is no percentage in it, and it doesn't change from the first percent to the last.", P,
 "C: The SDK is a generic evaluation loop. It has never heard of the new checkout, and it's never updated or redeployed for a rollout.", P,
 "C: The number is data: rollout basis points, one thousand becoming two thousand, in the rules column of a new flag version in PostgreSQL, copied into the SDK's ruleset in memory.", P,
 "V: A rollout is a new row of data delivered to the SDK. In version one a poll carries it. After the next challenge, a pushed delta does."])

zoom("Challenge 1 of 6 · the fix", "A stable hash in the evaluator", "sticky-fix", strip(("fixb", "Mechanism", "Rules first (attributes, segments), then the percentage: <code>murmur3(salt + key) % 10000 &lt; rollout_bp</code>. The salt is stored with the flag version."),
                  ("whyb", "Covers, and does not", "Flips across requests, servers and restarts. Not two servers on two versions during a change: that is delivery.")) + rejl(*ST.rej(1)), [
 "C: The fix, in the evaluator.", P, "C: The evaluator, marked.", P,
 "C: One level down: rules on attributes and segments first, then the percentage, as a hash of the salt and the key modulo ten thousand. The salt is stored with the flag version, so every SDK computes the same bucket.", P,
 "C: It covers flips across requests, servers and restarts. It doesn't cover two servers running two versions during a change. That's delivery.", P,
 "C: Rejected: a random number per evaluation. Ten percent of requests, not of users."], cap="C4 component zoom: the evaluator, deterministic")

S(plain("Challenge 1 of 6 · evaluation, as pseudocode", "Rules, then the hash: no I/O anywhere",
  pseudo("def flag(key, user, default):\n    f = ruleset.get(key)          # one immutable map\n    if f is None: return default\n    for rule in f.rules:\n        if rule.matches(user):\n            return rule.variant\n    b = murmur3(f.salt + user.key) % 10000\n    if b < f.rollout_bp:      # 10 % = 1000\n        return f.on\n    return f.off", hl=(2, 7, 8))), [
 "C: As pseudocode, the key lines marked.",
 "C: Line two: one immutable map, read without a lock. Line seven: the bucket, from the salt and the user key. Line eight: the rollout, in basis points, as a threshold on the bucket.",
 "C: No input but the rule and the user, and no I/O: the same answer anywhere, any time."])

push("The PM rolls back from 20 % to 10 %. And a user browses logged out, then logs in.")
S(plain("Challenge 1 of 6 · one level deeper", "Stable, until someone changes the question", cards(
  ("grn", "Rolling back", "20 % → 10 % removes buckets 1,000–1,999: exactly the users who joined last. Said in the change review."),
  ("amb", "The key changes", "Logged out, bucket by device ID; on login, the account. Sticky across login needs the device kept as the key."),
  ("red", "Honest limit", "During a change, two servers can disagree for as long as delivery takes: the next challenge.")) ), [
 P, "C: Rolling back from twenty to ten removes exactly the users who joined last.", P,
 "C: The key changing: logged out, I bucket by device. After login, by account. If the experience must survive login, the flag's key is the device.", P,
 "C: The honest limit: while a change is being delivered, two servers can disagree. With a thirty-second poll, that window is thirty seconds."])

say_slide([
 "<b>A variant is a function of rule and user</b>, never of server or moment",
 "<b><code>hash(salt + key) mod 10,000 &lt; rollout_bp</code></b>: raising it only adds users",
 "<b>One spec, shared test vectors</b>: every SDK computes the same bucket"], [
 "[+]", "V: If asked, I'd say: a variant is a function of the rule and the user.",
 "[+]", "V: A hash of a per-flag salt and the user key, modulo ten thousand, compared with the rollout in basis points. Raising it only adds users.",
 "[+]", "V: And every SDK computes the same bucket, checked by shared test vectors.",
 "[pause: 1.0]",
 "N: That fix creates the next question. Thirty seconds of disagreement is harmless for a rollout. It isn't, for a kill switch."])

# ───────── Challenge 2 · the kill switch (the crux) ─────────
challenge(2, T, "Turn it off, now", "The new checkout is failing payments. On-call turns the flag off at 14:05:00. When is it off everywhere, and what's the worst case?",
          ["N: Challenge two is the crux. The flag system is only as good as its slowest path for the one change that matters."])

S(trace("Challenge 2 of 6 · the trace", "A kill switch on V1", [
  ("14:02", "new-checkout at 50 %: payment errors climb to 4 %"),
  ("14:05:00", "on-call flips the kill; the flag service commits version 813"),
  ("14:05:29", "the last SDKs poll: " + B("29 s of failed payments, at 50 % of traffic")),
  ("14:05:30", "meanwhile, 10,000 polls every 30 s: " + B("100 MB/s of rulesets that had not changed"))],
  hedge=("What V1 became", "Slow for the change that matters, and expensive for every change that doesn't.")), [
 "C: The trace.", P, "C: At two minutes past two the new checkout is at fifty percent, and payment errors climb to four percent.", P,
 "C: At five past, on-call flips the kill. The flag service commits version eight thirteen.", P,
 "C: The last SDKs pick it up twenty-nine seconds later. Half a minute of failed payments.", P,
 "C: And all day, ten thousand polls move a hundred megabytes a second of rulesets that hadn't changed.", P,
 "C: Slow when it matters, expensive when it doesn't."])

stage("Challenge 2 of 6 · the break", "Every SDK asks the flag service, on its own clock", "v1-break", [
 "C: Version one, with the problem marked.", P,
 f"C: The flag service answers ten thousand polls and takes edits. A kill waits for the slowest poll, which breaks {ps('L1')}, and every poll is a whole ruleset."],
 cap="V1: delivery is a poll of the flag service")

S(plain("Challenge 2 of 6 · the options", "How a change reaches 10,000 instances", table(["Approach", "Worst case", "Load", "Fails when"], [
  ["A · poll every 30 s (V1)", "30 s", "100 MB/s", "it is a kill"],
  ["B · full poll every 5 s", "5 s + jitter", "600 MB/s, 51.8 TB/day", "it ships unchanged bytes"],
  ["C · ETag poll every 5 s", "5–8 s", "2,000 req/s of 304; up to 3 GB a change", "a kill; a herd per change"],
  ["D · a broker consumer per instance", "< 1 s", "low", "the broker is a start-up dependency in every language"],
  ["E · a watch on a consensus store", "< 1 s", "10,000 watchers", "the coordination store is the blast radius"],
  ("pick", ["<b>F · relays streaming versioned deltas</b>", "~2 s", "10 MB a change", "a relay restarts: resume by version"])], "bt xs mx") +
  line("Push the change, version it, and make every gap detectable.", "a")), [
 "C: Six ways to deliver.", P,
 "C: A, the thirty-second poll: version one.", P,
 "C: B, a five-second full poll: six hundred megabytes a second, fifty-two terabytes a day, nearly all of it unchanged.", P,
 "C: C, the same poll with an ETag. Cheap while idle, but its worst case, five to eight seconds, misses the kill budget, and a widely used change brings up to three gigabytes of misses inside one window.", P,
 "C: D, a broker consumer in every instance: fast, and the broker becomes a start-up dependency with a client in every language.", P,
 "C: E, a watch on a consensus store: fast, and ten thousand watchers on the store that also holds the company's locks.", P,
 "C: F, which I pick: relays that stream versioned deltas. About two seconds, ten megabytes a change.", P,
 "V: Push the change, version it, and make every gap detectable."])

mech_slide(2, 5, "A versioned delta stream", pid("L1") + " and " + pid("L2"),
           "Every change gets the next version of its environment. Relays tail the change log and stream each version as an event with that ID. An SDK applies n only after n − 1; on a gap it reconnects and resumes.",
           "A kill waiting on a poll; a lost change that nobody notices.",
           "A relay tier to run; streams through every proxy; a snapshot path for gaps.", [
 "C: The mechanism: a versioned delta stream.", P,
 f"C: It protects {ps('L1')} and {ps('L2')}.", P,
 "C: Every change gets the next version number of its environment. Relays tail the change log and stream each change as an event whose I-D is that version. An SDK applies version n only after n minus one. On a gap it reconnects and resumes.", P,
 "C: It rules out a kill waiting on a poll, and a lost change that nobody notices.", P,
 "C: It costs a relay tier, streams that have to survive every proxy in between, and a snapshot path for gaps."], part="Mechanism")

stage("Challenge 2 of 6 · the C4 delta", "A relay tier holds the streams", "v2", [
 "C: Version two. Everything from version one stays where it was, and the poll arrow is gone.", P,
 "C: New: a relay tier, three relays per region. They tail the flag store's change log, hold every SDK's stream, and serve the polling fallback. The flag service now holds no connections."],
 vtag="V2", cap="V2: the relay tier added; V1's boxes do not move")

stage("Flow · a kill on V2", "From the click to every instance", "flow-v2", [
 "C: The kill, numbered.", P,
 "C: One: on-call flips the kill.", P,
 "C: Two: the flag service commits version eight thirteen and notifies.", P,
 "C: Three: each relay reads the rows after eight twelve.", P,
 "C: Four: and writes the event to every stream it holds.", P,
 "C: Five: the next check in every service reads the new ruleset. About two seconds end to end."],
 cap="V2: a kill switch through the relays")

S(tech(**ST.tech("relay")), ST.say("relay"))

zoom("Challenge 2 of 6 · the fix", "Apply in order, swap whole", "stream-fix", strip(("fixb", "Mechanism", "The delta client applies event n only if the cache is at n − 1, builds a new immutable ruleset, and swaps one pointer. Checks in flight finish on the old one."),
                  ("whyb", "Covers, and does not", "Kills in about 2 s, and a reordered or lost event. Not a relay that is down for good: the fallback polls another relay.")) + rejl(*ST.rej(2)), [
 "C: The fix, in the SDK.", P, "C: The delta client.", P, "C: And the ruleset cache.", P,
 "C: One level down: the delta client applies event n only if the cache is at n minus one. It builds a new immutable ruleset and swaps one pointer, so a check in flight finishes on the old version and never sees half a change.", P,
 "C: It covers a kill in about two seconds, and a reordered or lost event. It doesn't cover a relay gone for good; then the fallback polls another relay, with an ETag, so an unchanged ruleset costs a three-oh-four.", P,
 "C: Rejected: polling the full ruleset every five seconds. Six hundred megabytes a second for nothing, and still five seconds plus jitter."], cap="C4 component zoom: the delta client and the ruleset cache")

S(dia("Mechanism 2 · as a sequence", "A kill, at the protocol level", "seq-kill", cap="A kill switch: committed, noticed, streamed, applied in order, acknowledged"), [
 "C: The kill as a sequence.", P, "C: On-call kills new-checkout, with a reason and an incident.", P,
 "C: A kill flag is pre-approved: the flag service commits version eight thirteen and its audit row, in one transaction.", P,
 "C: The relay is woken by a notify.", P, "C: And reads the rows after eight twelve.", P,
 "C: It sends event eight thirteen to the SDK.", P,
 "C: Eight thirteen is eight twelve plus one, so the SDK applies it and swaps the ruleset.", P,
 "C: And acknowledges: applied at plus zero point nine seconds."])

S(plain("Mechanism 2 · the events", "Each event replaces one flag's whole rule",
  code('id: 813\nevent: patch\ndata: {"flag":"new-checkout","v":15,"state":"killed",\n       "rules":{"rollout_bp":0},"salt":"9c1e"}\nid: 814\nevent: patch\ndata: {"flag":"search-timeout","v":8,\n       "rules":{"value_ms":300},"salt":"41ab"}', "http", hl=(3, 7)) +
  code("ruleset = ruleset.with_flag(d.flag, d, env_version=813)", "pseudo")), [
 "C: What actually arrives. Event eight thirteen carries new checkout, version fifteen, killed. Event eight fourteen is an unrelated change: a search timeout, now three hundred milliseconds.",
 "C: An event is never a diff inside a flag. It carries one flag's complete rule entry. The SDK builds a new immutable ruleset, with that one entry replaced and the environment version advanced, and swaps one pointer."])

S(plain("Mechanism 2 · why order matters", "Version 814 means: everything up to 814", cards(
  ("red", "If 814 applied without 813", "The SDK reports 814, and <code>new-checkout</code> is still on. The kill is lost, and skew reads zero."),
  ("grn", "So it waits", "Held 812, got 814: apply nothing, reconnect with <code>Last-Event-ID: 812</code>."),
  ("amb", "A flag this service does not use", "The relay sends the number alone, <code>event: skip</code>, so every stream sees every version."), cols=3) +
  line("The version is a claim about the whole ruleset, so it may only advance without holes.", "a")), [
 "C: Why not just apply whatever arrives?", P,
 "C: Say eight thirteen is lost and eight fourteen is applied. The SDK's version now says eight fourteen. The kill never happened there, new checkout is still on, and every dashboard says that instance is up to date. That's the worst failure this system has.", P,
 "C: So an SDK that holds eight twelve and receives eight fourteen applies nothing. It reconnects, saying eight twelve.", P,
 "C: One detail makes that rule workable. A service holds only the flags it uses, so for any other flag the relay sends the version number alone, a skip event. Every stream sees every number. At about fifty bytes each, across ten thousand instances and four hundred changes a day, that's about two hundred megabytes a day.", P,
 "V: The version is a claim about the whole ruleset, so it may only advance without holes."])

push("You deploy the relays: 3,300 streams drop at once. And one SDK missed event 813 while it reconnected.")
S(dia("Challenge 2 of 6 · one level deeper", "Resume by version: compact, or snapshot", "seq-resume",
      cap="A relay restart: reconnect after jitter, then a compacted batch for a small gap or a snapshot for a large one"), [
 "C: Both answers are in the version number.", P,
 "C: The old relay pod is gone. SDKs reconnect after a random zero to five seconds, so three thousand reconnects arrive spread out, not at once.", P,
 "C: The SDK says the last version it applied: Last-Event-ID eight twelve.", P,
 "C: The new relay compares it with the latest, eight thirty-five. Twenty-three behind is a small gap, so it compacts: of everything after eight twelve, only the newest rule per flag. If new checkout changed eight times in between, seven of those are never sent.", P,
 "C: It sends one batch, from eight twelve to eight thirty-five. The SDK applies it only if it holds eight twelve, and swaps once, so no check ever sees a half-applied ruleset. Applying them one by one would walk the service through old states, perhaps switching a killed feature back on for a moment.", P,
 "C: A large gap is different. Take an instance two hundred and thirty-five versions behind: cut off through a burst of bulk edits, or for about half a day at four hundred changes a day. Beyond fifty, the relay doesn't replay. It sends resync snapshot.", P,
 "C: The SDK fetches the pre-built snapshot for its service from the snapshot store, about forty kilobytes compressed.", P,
 "C: And then resumes the stream from the snapshot's version.", "[+*]"])

S(plain("Challenge 2 of 6 · one level deeper", "Why not always merge, and why not always replay", table(["Gap", "What the relay sends", "Why"], [
  ["next version", "<code>patch</code> or <code>skip</code>", "the live path"],
  ["2 to 50 behind", "one <code>batch</code>: latest rule per flag", "each event is a whole rule, so older ones are dead"],
  ["more than 50", "<code>resync_snapshot</code>", "~40 KB, built once, served by the blob store"]], "bt sm") +
  line("The limit of 50 is a tuning knob: the point where building a batch per stream costs more than a shared file.", "a")), [
 "C: So there are three cases.", P,
 "C: The next version is the live path.", P,
 "C: A small gap is merged on the server, latest wins. It's safe only because each event carries a flag's whole rule.", P,
 "C: A large gap gets the snapshot. Two hundred and thirty-five raw deltas at a kilobyte each, to three thousand three hundred streams, is about seven hundred and eighty megabytes, built by the relays. The snapshot is about forty kilobytes each, built once, and served by the blob store.", P,
 "V: Fifty is a tuning knob: where building a batch for every stream costs more than serving one shared file. And one honest limit stays: during the jitter, a kill can take up to five seconds more, so relays are rolled one at a time."])

say_slide([
 "<b>Every change takes the environment's next version</b>, in its own transaction",
 "<b>Relays stream it</b>; the SDK applies in order and swaps an immutable ruleset",
 "<b>A kill lands in about 2 s</b>; a gap is detected, never missed"], [
 "[+]", "V: If asked, I'd say: every change gets the next version of its environment.",
 "[+]", "V: Relays tail the change log and stream each change as an event with that version as its I-D. The SDK applies them in order and swaps an immutable ruleset.",
 "[+]", "V: A kill arrives in about two seconds, and a gap is detected, never missed.",
 "[pause: 1.0]",
 "N: That fix makes delivery fast. The next question is what happens when delivery isn't there at all."])

# ───────── Challenge 3 · everything upstream is down ─────────
challenge(3, T, "The flag system is down, and you deploy", "The flag store's primary is gone and the relays can't start. Meanwhile 2,000 checkout instances are restarting in a deploy. Do they start? With what?",
          ["N: Challenge three is failure. Most candidates make the flag system highly available. The question is whether a service starts without it."])

S(trace("Challenge 3 of 6 · the trace", "A deploy, during a flag-system outage", [
  ("09:00", "the flag store's primary fails; failover is stuck; relays restart and cannot load"),
  ("09:04", "checkout deploys: 2,000 new instances start"),
  ("09:04", "the SDK waits for its first ruleset: " + B("readiness probes fail; old pods already gone")),
  ("09:06", B("checkout has no healthy pods: an outage caused by a flag system nobody touched"))],
  hedge=("The real dependency", "Not the flag check. The start-up.")), [
 "C: The trace.", P, "C: At nine the flag store's primary fails, the failover is stuck, and restarting relays can't load.", P,
 "C: At four past, checkout deploys: two thousand new instances start.", P,
 "C: Each SDK waits for its first ruleset, so readiness probes fail, and the old pods are already gone.", P,
 "C: Two minutes later checkout has no healthy pods. An outage caused by a flag system nobody touched.", P,
 "C: The dependency wasn't the check. It was the start."])

stage("Challenge 3 of 6 · the break", "Every start waits on three boxes", "down-break", [
 "C: Version two, with the problem marked.", "[+3]",
 f"C: The flag service, the store and the relays are all on the start-up path. If any of them is down, a deploy becomes an outage. That breaks {ps('S2')}."],
 cap="V2: the control plane is on every service's start-up path")

mech_slide(3, 5, "Static stability: start from what you have", pid("S2") + ", keeping " + pid("S1"),
           "Start-up never waits more than 200 ms for the stream. Then, in order: a signed snapshot from the blob store, the last-known-good file on disk, the defaults compiled into the service. Serve, and keep trying in the background.",
           "A flag outage that becomes a deploy outage.",
           "A service may start stale, so staleness is exported and alerted on.", [
 "C: The mechanism: static stability. Start from what you have.", P,
 f"C: It protects {ps('S2')}, and keeps {ps('S1')}.", P,
 "C: Start-up never waits more than two hundred milliseconds for the stream. Then, in order: a signed snapshot from a blob store, the last-known-good file on local disk, and finally the defaults compiled into the service. It serves at once, and keeps trying in the background.", P,
 "C: It rules out a flag outage becoming a deploy outage.", P,
 "C: It costs freshness: a service may start on an old ruleset, so how old is exported and alerted on."], part="Mechanism")

stage("Challenge 3 of 6 · the C4 delta", "A snapshot store, outside the control plane", "v3", [
 "C: Version three: version two carried, one box new.", P,
 "C: A snapshot store, in object storage, replicated to every region. The flag service publishes a signed snapshot per service on every change; the SDK reads it at start-up."],
 vtag="V3", cap="V3: the snapshot store added")

S(tech(**ST.tech("snap")), ST.say("snap"))

zoom("Challenge 3 of 6 · the fix", "A bootstrapper with an order, and a file", "boot-fix", strip(("fixb", "Mechanism", "Each applied version is written to <code>/var/lib/flags/prod.json</code> with its version and signature; start-up loads the newest valid of snapshot and file, else the defaults."),
                  ("whyb", "Covers, and does not", "Starts during any control-plane outage. Not a fresh machine in a region whose blob store is down: that is the push.")) + rejl(*ST.rej(3)), [
 "C: The fix, inside the SDK.", P, "C: The bootstrapper.", P, "C: And the last-known-good file.", P,
 "C: One level down: every version the SDK applies is written to a local file with its version and signature. At start, it loads the newest valid one of the snapshot and the file, and the compiled defaults if it has neither.", P,
 "C: It covers a start during any control-plane outage. It doesn't cover a brand-new machine in a region whose blob store is down. That's the push.", P,
 "C: Rejected: blocking start-up until the flag service answers. A flag outage becomes a fleet-wide outage at the next deploy."], cap="C4 component zoom: the bootstrapper and the last-known-good file")

S(dia("Mechanism 3 · as a sequence", "Two hundred milliseconds, then the next source", "seq-boot", cap="Start-up with the control plane down: stream, snapshot, disk"), [
 "C: Start-up as a sequence.", P, "C: The bootstrapper asks a relay to stream from its version: no answer in two hundred milliseconds.", P,
 "C: It fetches the snapshot.", P, "C: This region's blob store is unreachable, so it tries the replica region.", P,
 "C: Meanwhile it reads the last-known-good file: version seven ninety, forty minutes old.", P,
 "C: The signature is valid, so it loads it.", P,
 "C: And serves now, retrying the stream and the snapshot in the background. The deploy completes."])

push("A brand-new region: fresh machines, no disk, and its blob store is the thing that's down. And a kill was flipped during the outage.")
S(plain("Challenge 3 of 6 · one level deeper", "Defaults are the safe branch; staleness is a number", cards(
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

# ───────── Challenge 4 · a hundred million phones ─────────
challenge(4, T, "A hundred million phones", "Mobile is 100 million installs. Marketing sends a push to 30 million users at 10:00. Same design?",
          ["N: Challenge four is scale, and a different kind of client: one you cannot redeploy."])

S(trace("Challenge 4 of 6 · the trace", "A campaign against the evaluate endpoint", [
  ("10:00:00", "the push lands; 3 M apps open in the first minute: <b>50,000/s</b>"),
  ("10:00:05", "each calls the flag service to evaluate: " + B("p99 from 40 ms to 2 s; edits time out")),
  ("10:00:20", "apps time out and open on their defaults: the campaign's banner flag is off"),
  ("audit", B("the ruleset has a segment of 40,000 tester e-mails: not shippable to phones"))],
  hedge=("Two problems", "A load the flag service should never see, and data a phone should never hold.")), [
 "C: The trace.", P, "C: At ten the push lands, and three million apps open in the first minute: fifty thousand a second.", P,
 "C: Each calls the flag service to evaluate. Its p99 goes from forty milliseconds to two seconds, and engineers' edits time out.", P,
 "C: Apps give up and open on their defaults, so the campaign's own banner flag is off.", P,
 "C: And the obvious fix, shipping the ruleset to phones, would ship a segment of forty thousand tester e-mails to every phone.", P,
 "C: A load the flag service should never see, and data a phone should never hold."])

stage("Challenge 4 of 6 · the break", "Phones call the control plane", "mob-break", [
 "C: Version three, with the problem marked.", P,
 "C: Every app open is a call to the flag service, with the user's details in it. The control plane is on a hundred million phones' start-up path, which is challenge three again, at fifty thousand a second."],
 cap="V3: mobile evaluation goes through the flag service")

mech_slide(4, 5, "Client rulesets, evaluated on the device", pid("S2") + " and " + pid("S3") + " on phones",
           "Per app and schema version, compile the rules that use only what the device knows: app version, OS, country, a hashed user key. One object per version, behind a CDN; the app refreshes on foreground, and a silent push asks it to refresh now.",
           "The control plane in the app's start-up; user data on phones.",
           "Minutes, not seconds, on phones; rules needing server data stay on the server.", [
 "C: The mechanism: client rulesets, evaluated on the device.", P,
 f"C: It carries {ps('S2')} and {ps('S3')} to phones.", P,
 "C: Per app and schema version, compile only the rules that use what the device already knows: app version, OS, country, and a hashed user key for percentages. That's one object per version, behind a CDN. The app refreshes it when it comes to the foreground, and a silent push asks it to refresh now.", P,
 "C: It rules out the control plane in the app's start-up, and user data on phones.", P,
 "C: It costs minutes, not seconds, on phones, and any rule that needs server data stays on the server: the backend evaluates it and returns a value in its own responses."], part="Mechanism")

stage("Challenge 4 of 6 · the C4 delta", "An edge cache and the push service", "v4", [
 "C: Version four: version three carried, two boxes new, and the evaluate call is gone.", P,
 "C: An edge cache: the CDN, with the snapshot store as its origin. Mobile apps fetch their client ruleset there, with an ETag.", P,
 "C: And the push service, Apple's and Google's. The flag service sends a silent refresh when a client flag is killed."],
 vtag="V4", cap="V4: the edge cache and the push service added")

S(tech(**ST.tech("cdn")), ST.say("cdn"))

S(plain("Challenge 4 of 6 · the fix", "One cached object per app and version", strip(("fixb", "Mechanism", "The publisher compiles <code>client/ios/prod?schema=3</code> on every change to a client flag: client-safe rules only, 18 KB, <code>ETag</code> = version, edge TTL 60 s, purged on a kill."),
                  ("whyb", "Covers, and does not", "50,000/s as edge hits and 304s; no user lists on phones. Not an app that stays in the background: it updates on next open.")) + rejl(*ST.rej(4))), [
 P, "C: One level down: on every change to a client flag, the publisher compiles the client ruleset for each app and schema version. Client-safe rules only, eighteen kilobytes, the ETag is the version, and the edge holds it for sixty seconds, or until a kill purges it.", P,
 "C: It covers fifty thousand fetches a second as edge hits and three-oh-fours, and no user lists ever reach a phone. It doesn't reach an app sitting in the background; that one updates when it next opens.", P,
 "C: Rejected: shipping the server ruleset to phones. User lists in every app, and an old app crashes on a rule type it doesn't know."])

S(dia("Mechanism 4 · as a sequence", "A foreground check, and a kill", "seq-mobile", cap="A phone: a 304 on foreground; a silent push, then the new version"), [
 "C: As a sequence.", P, "C: The app comes to the foreground and asks the edge, with the version it has.", P,
 "C: Three-oh-four, not modified. Ninety-nine percent of calls end here.", P,
 "C: Then a kill publishes version eight thirteen, and the edge object is replaced.", P,
 "C: The flag service sends a silent push: refresh flags.", P,
 "C: The app asks again.", P,
 "C: And gets version eight thirteen, eighteen kilobytes, evaluated on the device."])

push("Version 4.2 of the app is two years old and still has 5 million users. You add a new rule operator.")
S(plain("Challenge 4 of 6 · one level deeper", "Clients you cannot redeploy get a schema", table(["Client class", "Path", "Propagation SLO", "Worst case"], [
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

# ───────── Challenge 5 · the curveball: change control ─────────
challenge(5, T, "The change was the outage", "A PM moves a targeting rule to 100 %, in every region, at 11:00. Payments fail everywhere at 11:00:02. This is the highest-blast-radius system you own. What's the change process?",
          ["N: Challenge five is the curveball, and the manager-level question. Delivery is now so good that a bad change is everywhere in two seconds."])

S(trace("Challenge 5 of 6 · the trace", "Two seconds to everywhere", [
  ("11:00:00", "a PM edits payments-v2: segment “EU” → “everyone”, 100 %"),
  ("11:00:02", "every region has version 1,207: " + B("payments-v2 has a bug for non-EU cards")),
  ("11:00:02", B("card payments fail in all three regions at once")),
  ("11:09", "found by a customer-support spike; the kill takes 2 s, the search took 9 min")],
  hedge=("What the stream made worse", "No canary, no ramp, no region first. The fastest delivery path ships the worst change fastest.")), [
 "C: The trace.", P, "C: At eleven, a PM edits payments version two: the segment goes from EU to everyone, at a hundred percent.", P,
 "C: Two seconds later every region has the new version, and payments version two has a bug for non-EU cards.", P,
 "C: Card payments fail in all three regions at once.", P,
 "C: Nine minutes later support spots it. The kill takes two seconds. Finding it took nine minutes.", P,
 "C: The fastest delivery path ships the worst change fastest."])

stage("Challenge 5 of 6 · the break", "A change is live everywhere the moment it is saved", "roll-break", [
 "C: Version four, with the problem marked.", P,
 "C: The flag service saves a change and publishes it to everyone, everywhere. A config change has a bigger blast radius than any code deploy, and none of a deploy's safety."],
 cap="V4: the flag service publishes every change everywhere at once")

mech_slide(5, 5, "A guarded, staged rollout", pid("S1") + " and " + pid("L1") + ", with a smaller blast radius",
           "Approval by risk, not for everything. Every change ramps 1 → 10 → 50 → 100 %, one region first, baking at each step. A guard compares the services' SLOs for the new variant against the old one and reverts on a breach.",
           "One edit, everywhere, at once; a bad change found by customers.",
           "Minutes to reach 100 %; a guard that can be wrong; per-variant metrics.", [
 "C: The mechanism: a guarded, staged rollout.", P,
 f"C: It keeps {ps('S1')} and {ps('L1')}, and shrinks the blast radius of every change.", P,
 "C: Approval by risk: flags tagged payments or auth need a second person; most don't. Every change ramps one, ten, fifty, a hundred percent, one region first, baking at each step. A guard compares the services' SLOs for users on the new variant against users on the old one, and reverts on a breach.", P,
 "C: It rules out one edit reaching everyone at once, and a bad change found by customers.", P,
 "C: It costs minutes to reach a hundred percent, metrics split by variant, and a guard that can itself be wrong."], part="Mechanism")

stage("Challenge 5 of 6 · the C4 delta", "The flag service reads the SLOs", "v5", [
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

zoom("Challenge 5 of 6 · the fix", "A scheduler that asks the guard", "guard-fix", strip(("fixb", "Mechanism", "Each step publishes a new version with a larger bucket range. After the bake (5 min at 1 %), the guard compares error rate and p99 for the variant against control; worse by more than the threshold → revert."),
                  ("whyb", "Covers, and does not", "A bad change caught at 1 % of one region. Not a harm SLOs don't see: wrong prices look healthy.")) + rejl(*ST.rej(5)), [
 "C: The fix, in the flag service.", P, "C: The rollout scheduler.", P, "C: And the guard.", P,
 "C: One level down: each step publishes a new version with a larger range of buckets. After the bake, five minutes at one percent, the guard compares the error rate and p99 of users on the new variant against users on the old. Worse by more than the threshold, and it publishes the previous version.", P,
 "C: It covers a bad change caught at one percent of one region. It doesn't cover a harm the SLOs don't see. Wrong prices look perfectly healthy.", P,
 "C: Rejected: an approval on every change. Four hundred a day get rubber-stamped, and a kill would wait for a reviewer."], cap="C4 component zoom: the rollout scheduler and the guard")

S(plain("Challenge 5 of 6 · the guard, as pseudocode", "Compare the variant with its control, not with yesterday",
  pseudo("for step in [1, 10, 50, 100]:      # % of buckets\n    publish(flag, pct=step, region=plan.next)\n    sleep(bake[step])                   # 5 min at 1 %\n    new = slo(service, variant=\"on\")\n    old = slo(service, variant=\"off\")\n    if new.errors > old.errors * 1.5 \\\n       or new.p99 > old.p99 + 50:\n        publish(previous_version)\n        page(flag.owner); stop", hl=(4, 6, 8))), [
 "C: As pseudocode, key lines marked.",
 "C: Line four: the SLO for users on the new variant, from the variant label. Line six: compared with users on the old variant at the same moment, so a traffic spike affects both sides equally. Line eight: revert by publishing the previous version, then page the owner.",
 "C: The two groups differ only by the flag, so a difference between them is the flag."])

push("It's 3 a.m., checkout is down, and the kill for a payments flag needs an approver who is asleep.")
zoom("Challenge 5 of 6 · one level deeper", "A kill is pre-approved; its audit is not optional", "kill-fix", cards(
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

# ───────── Challenge 6 · stale, and nobody knew ─────────
challenge(6, T, "Stale for forty minutes, and green", "Last Tuesday, 300 instances in one zone stopped receiving changes for forty minutes. A kill didn't reach them. Every dashboard was green. How would you have known?",
          ["N: Challenge six is observability, and in this system the worst failure is silent: a server that is simply behind."])

S(trace("Challenge 6 of 6 · the trace", "Forty minutes behind, and nothing red", [
  ("13:30", "a proxy change in zone b cuts every connection after 60 s; the SDKs reconnect"),
  ("13:31", "a typo in the fallback URL: " + B("300 instances stop advancing at version 790")),
  ("14:10", "the kill of new-search reaches every instance " + B("except those 300")),
  ("14:10", "flag service, relays, store: green. Error rate in zone b: +2 %")],
  hedge=("What nobody measured", "How far behind each instance was.")), [
 "C: The trace.", P, "C: At half past one a proxy change in zone b cuts every connection after sixty seconds, idle or not, and the SDKs reconnect.", P,
 "C: A typo in the fallback URL means three hundred instances stop advancing, at version seven ninety.", P,
 "C: At ten past two the kill of new search reaches every instance except those three hundred.", P,
 "C: The flag service, the relays and the store are all green. Zone b's error rate is up two percent.", P,
 "C: Nobody measured how far behind each instance was."])

stage("Challenge 6 of 6 · the break", "The relays are healthy; their clients are not", "stale-break", [
 "C: Version five, with the problem marked.", P,
 f"C: Every health check is about the relays and the flag service. None is about the ten thousand SDKs, so {ps('L2')} can fail with everything green."],
 cap="V5: delivery is measured at the sender, not at the receiver")

zoom("Challenge 6 of 6 · the fix", "Measure at the receiver", "obs-fix", strip(("fixb", "Mechanism", "Counters per instance: the applied version and its age, the source it came from, defaults served, and evaluations per flag, variant and version, exported every minute."),
                  ("whyb", "Covers, and does not", "Any instance behind, by zone and service, within a minute. Not why: the delta client's log says that.")) + rejl(*ST.rej(6)), [
 "C: The fix, inside the SDK.", P, "C: The counters.", P,
 "C: One level down: every instance exports, every minute, the version it has applied and how old it is, the source it came from, stream, poll, snapshot, disk or defaults, how often it served a default, and evaluations per flag, variant and version.", P,
 "C: It covers any instance behind, by zone and service, within a minute.", P,
 "C: Rejected: alerting on the flag service's own health. It was green while three hundred instances ran a ruleset an hour old."], cap="C4 component zoom: the counters")

S(plain("Challenge 6 of 6 · the signals", "Three signals about delivery, measured at the receiver", cards(
  ("grn", "Propagation SLI", "A heartbeat flag flipped every minute; each SDK reports when it applied it. SLO: 99 % within 10 s."),
  ("grn", "Version skew", "Share of instances more than 60 s behind, per zone and service. Alert above 0.5 %."),
  ("grn", "Fallback rate", "Defaults served and ruleset age. A service on defaults is running last month's product."), cols=3) +
  strip(("whyb", "Tuesday, with these", "13:32: version skew in zone b at 3 %, paged; the heartbeat flag stuck at 13:31 for 300 instances."), cols="one")), [
 "C: Three signals about delivery, measured where it lands.", P,
 f"C: A propagation SLI. A heartbeat flag is flipped every minute, and each SDK reports when it applied it. The SLO: ninety-nine percent within ten seconds. That's {ps('L2')}, made measurable.", P,
 "C: Version skew: the share of instances more than sixty seconds behind, per zone and service, alerting above half a percent.", P,
 "C: And the fallback rate: defaults served, and ruleset age. A service on defaults is running last month's product.", P,
 "C: On Tuesday, with these: at one thirty-two, version skew in zone b hits three percent and pages. The heartbeat is stuck at one thirty-one for exactly those three hundred instances."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptoms in pairs: what each one means", table(["Symptom", "Paired with", "Means"], [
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
S(plain("Challenge 6 of 6 · one level deeper", "The counters also find the debt", cards(
  ("grn", "Expiry at birth", "Every release flag has an owner and an expiry date; past it, the console nags, then blocks new flags for that team."),
  ("grn", "Evidence, not reminders", "100 % for 30 days and the other branch never evaluated: a cleanup change is opened against the code."),
  ("amb", "Kills and config are exempt", "A kill switch is meant to live; it is tested by a scheduled game-day flip instead."), cols=3)), [
 P, "C: Every release flag is born with an owner and an expiry date. Past it, the console nags, and then blocks that team from creating new flags.", P,
 "C: And evidence, not reminders. The counters show a flag at a hundred percent for thirty days whose other branch hasn't been evaluated anywhere. A cleanup change is opened against the code, with the dead branch named.", P,
 "C: Kill switches and config are exempt: they're meant to live. A kill switch is tested instead, by a scheduled game-day flip, because a kill that has never been flipped is a guess."])

say_slide([
 "<b>Measure delivery where it lands</b>: a heartbeat flag, timed at each SDK",
 "<b>Version skew per zone</b> and the rate of defaults served",
 "<b>The same counters find dead flags</b>, which expire by design"], [
 "[+]", "V: If asked, I'd say: I'd measure delivery where it lands. A heartbeat flag flipped every minute, and the time each SDK applies it.",
 "[+]", "V: Version skew per zone, and how often defaults are served. Tuesday would have paged at thirteen thirty-two.",
 "[+]", "V: And the same counters find dead flags, which expire by design.",
"[pause: 1.0]"])
