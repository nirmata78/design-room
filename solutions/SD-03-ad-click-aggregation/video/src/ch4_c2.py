from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6

# ───────── Challenge 2 · the same click, three times (the crux) ─────────
challenge(2, T, "The same click, three times", "A retrying client sends the same click three times, two seconds apart. Walk me through it.",
          ["N: Challenge two is the crux of this question. Most answers name a guarantee here, usually exactly-once. The grade is for the mechanism, and for knowing where the guarantee ends."], crux=True)

stage("Challenge 2 of 6 · the case", "One click, a lost answer, two retries", "seq-c2-case", [
 "C: The case, step by step.", P,
 "C: At ten o'clock the SDK sends batch B17, with click e7f3.", P,
 "C: The collector appends it at offset eighty-one two twenty.", P,
 "C: Kafka acknowledges.", P,
 "C: And the two-oh-two is lost on the cell network.", P,
 "C: Two seconds later the SDK retries: the same batch, the same IDs.", P,
 "C: Offset eighty-one nine seventy-seven: a second copy.", P,
 "C: Two seconds later, again.", P,
 "C: A third copy.", P,
 "C: Counted three times, on the dashboard and on the bill. Nobody did anything wrong: at three tenths of a percent of batches, estimate five, that's three hundred and seventy-five million dollars a month."],
 q=True, red=True, cap="Challenge 2 case: a lost acknowledgement makes three copies of one click")

zoom("Challenge 2 of 6 · the break", "Inside the live aggregator: who notices a repeat?", "dd-break", strip(("case", "Naive answer", "“Kafka is exactly-once, so duplicates can't happen.”"),
                  ("case", "Break", "The copies were made before Kafka: nothing remembers an ID, so three are counted.")), [
 "C: The live aggregator's components, with the source, the time assigner and the deduplicator in play. The deduplicator is marked.", P,
 "C: In the naive design it isn't there, because of the naive answer.", P,
 "C: Kafka is exactly-once, so duplicates can't happen.", P,
 "C: But the copies were made before Kafka. Three copies arrive, nothing remembers an ID, and three are counted."], q=True, red=True, cap="C4 component zoom: the live aggregator's first three components")

S(plain("Challenge 2 of 6 · the options", "Five ways to remove a repeat, before picking one", table(["Approach", "Keeps " + pid("S1"), "Fails when"], [
  ["A · trust delivery: Kafka exactly-once", "inside Kafka only", "runner-up R4"],
  ["B · a central store of seen IDs: Redis <code>SET NX</code>", "almost", "runner-up R3: next"],
  ["C · a unique key on <code>event_id</code> in a database", "yes", "30 M inserts a second (estimate 1)"],
  ["D · a Bloom filter of seen IDs", "no", "a false positive drops a real click: lost money"],
  ["E · keyed state by event ID in the job + whole-hour dedup in batch", "yes", "to be earned: after R3 and R4"]], "bt xs mx")), [
 "C: Five ways to remove a repeat.", P,
 "C: A, trust delivery: Kafka's exactly-once. It's the answer most people give. Runner-up four.", P,
 "C: B, a central store of every ID seen in the last ten minutes: Redis, set if not exists. The answer the second most people give. Runner-up three, first.", P,
 "C: C, a unique key on the event ID in a database: correct, and estimate one already priced thirty million inserts a second.", P,
 f"C: D, a Bloom filter: compact, but a false positive says “seen” for an event that wasn't, and drops a real click. Silent lost money breaks {ps('S1')} just as a duplicate does.", P,
 "C: And E: keyed state by event ID inside the job, plus a whole-hour dedup in the batch run. To be earned."])

runner_up(2, ST.runner(2, "R3"), dict(
  view=[
 "C: Runner-up three, drawn on the board.", P,
 "C: Version two as we left it: every box in its place.", P,
 "C: Drawn in, in a free cell: a dedup store. Redis, holding every event ID seen in the last ten minutes. The live aggregator asks it about every event.", P,
 "C: Coloured: the live aggregator, which now makes a network call per event.", P,
 "C: And the dedup store itself."],
  how=[
 "C: How it works.", P,
 "C: A subtask sees click e7f3 and asks Redis: set this key if it doesn't exist, expiring in six hundred seconds.", P,
 "C: OK: first time.", P,
 "C: So it counts it.", P,
 "C: The retry arrives, the same ID, the same question.", P,
 "C: Nil: already seen.", P,
 "C: So it drops it. Simple, and every engineer has written it.", P,
 "C: And the cost, from estimate three: thirty million round trips a second, and point seven terabytes of IDs in memory. Three hundred shards. Expensive, but not yet wrong."],
  breaks=[
 "C: Where it's wrong. A crash, at the worst moment.", P,
 "C: The job's last checkpoint was at offset eighty-one thousand.", P,
 "C: Click e7f3 arrives, at eighty-one two twenty.", P,
 "C: The subtask asks Redis,", P,
 "C: and gets OK: the ID is now recorded in Redis.", P,
 "C: Before the next checkpoint, the subtask crashes.", P,
 "C: Flink restores, exactly as we saw: state and offsets rewound to eighty-one thousand.", P,
 "C: Click e7f3 is replayed.", P,
 "C: The subtask asks Redis again,", P,
 "C: and Redis says: seen. Drop it.", P,
 f"C: The only copy of that click is never counted. Lost, silently. Redis is outside the checkpoint, so it isn't rolled back with the job. {ps('S1')} breaks in the other direction."],
  keeps=[
 "C: What does the pick keep from runner-up three?", P,
 "C: A set of seen event IDs with a ten-minute lifetime, consulted before anything is counted.", P,
 "C: What it adds: the set lives inside the job's keyed state, snapshotted with the Kafka offsets. A restore rolls both back together, so a replayed event is never mistaken for a duplicate. And it's local: no network hop per event."]))

runner_up(2, ST.runner(2, "R4"), dict(
  view=[
 "C: Runner-up four: trust Kafka's exactly-once. Runner-up three's box is erased.", P,
 "C: Version two again.", P,
 "C: Coloured: the collector, as an idempotent producer.", P,
 "C: The log, with transactions.", P,
 "C: And the live aggregator, reading and writing transactionally."],
  how=[
 "C: How it works. There are really two mechanisms behind the name.", P,
 "C: One: the idempotent producer, from the zone-loss sequence. The collector produces with a producer ID and a sequence number.", P,
 "C: A network blip; the producer retries on its own.", P,
 "C: The same producer ID and sequence.", P,
 "C: The broker already has sequence forty-one from producer seven, so it acknowledges without a second copy.", P,
 "C: Two: transactions. A job reads, processes and writes in one transaction with its consumer offsets,", P,
 "C: committed on each checkpoint, so its output and its position move together. Inside Kafka, that's genuinely exactly-once."],
  breaks=[
 "C: Where it breaks: at the edge of Kafka.", P,
 "C: The SDK sends batch B17 over HTTPS.", P,
 "C: Collector pod one produces it, producer seven, sequence forty-one.", P,
 "C: Acknowledged.", P,
 "C: Pod one's two-oh-two is lost.", P,
 "C: The SDK retries: a new HTTP request, and the load balancer sends it to pod two.", P,
 "C: Pod two is a different producer: producer nine, sequence three.", P,
 "C: To the broker, a new producer ID is a new write. Appended. Exactly-once saw two different writes, and was right to keep both.", P,
 "C: The duplicates in this system are made before Kafka: by phones retrying over HTTPS. Three tenths of a percent of batches, three hundred and seventy-five million dollars a month. No setting inside Kafka can see them."],
  keeps=[
 "C: What does the pick keep from runner-up four?", P,
 "C: The idempotent producer stays on: it removes the collector's own retries for free. And the job's checkpointed, exactly-once state.", P,
 "C: What it adds: an ID minted at the source, when the event happens, and dedup keyed by it end to end. It's the only thing that recognises a phone's retry."]))

mech_slide(2, T, "Idempotency by event ID", pid("S1"),
           "The SDK or ad server mints an ID when the event happens. The stream drops repeats in checkpointed keyed state for 10 minutes; the batch run keeps the first row per ID over the whole hour.",
           "A retry, a redelivery or a replay counted twice; and a restore mistaking a replayed event for a repeat.",
           "An ID minted upstream; 0.72 TB of state for the window (estimate 3).", [
 "C: Now the mechanism, earned: idempotency by event ID.", P, f"C: It protects {ps('S1')}, in both directions: never twice, never lost.", P,
 "C: The SDK or the ad server mints an ID when the event happens. The stream job drops repeats using keyed state, checkpointed with the offsets, for ten minutes. The batch run keeps the first row per ID over the whole hour.", P,
 "C: It rules out a retry, a redelivery or a replay being counted twice, and a restore mistaking a replayed event for a repeat.", P,
 "C: It costs an ID minted upstream, in code we don't fully control, and point seven terabytes of state for the window."], part="Mechanism")

S(dia("Mechanism 2 · as a sequence", "Three copies in, one count out", "seq-retry", cap="The retry as a sequence: the deduplicator drops the second copy"), [
 "C: As a sequence.", P, "C: Batch B17.", P, "C: Appended.", P, "C: Acknowledged.", P,
 "C: The answer is lost.", P, "C: The retry, same IDs.", P, "C: Appended again, on the same partition, after the original, because the log is keyed by event ID.", P,
 "C: Both reach the deduplicator.", P, "C: e7f3 is already in state: the second copy is dropped.", P,
 "C: And the billing run keeps the first row per ID in the hour. Once, by construction."])

zoom("Challenge 2 of 6 · the fix", "Drop a repeat by the ID minted at the source", "dd-fix", strip(("fixb", "Mechanism", "Keyed state by event ID in RocksDB, TTL 10 min, checkpointed with the offsets. The billing run keeps the first row per ID over the whole hour."),
                  ("whyb", "Covers, and does not", "Every retry, redelivery and replay of one event. Not a client minting new IDs per click: that is fraud's job.")) + rejl(*ST.rej(2)), [
 "C: The fix, on the same zoom.", P, "C: The deduplicator.", P, "C: And the checkpoints that keep its state.", P,
 "C: One level down: state keyed by event ID, in RocksDB, with a ten-minute lifetime. A record whose ID is already there is dropped. The state is checkpointed together with the Kafka offsets, so a restore can never forget what it has counted, nor remember what it hasn't.", P,
 "C: It covers every retry, redelivery and replay of one event. Not a client that mints a new ID per click: that's fraud's job.", P,
 "C: Rejected, from the options: a Bloom filter. A false positive drops a real click, and lost money breaks count-once as surely as a duplicate."], cap="C4 component zoom: the deduplicator and its checkpointed state")

S(plain("Challenge 2 of 6 · the rule, as pseudocode", "Seen, or count it; and the batch run's version",
  pseudo("on event e:              # keyed by e.event_id\n    if seen.value() != null:\n        return               # a repeat: drop it\n    seen.update(true)        # TTL 10 min, RocksDB\n    emit(e)\n# checkpoint: seen + offsets, one cut\n\nbatch, hour H:\n    first row per event_id\n    ordered by (partition, offset)", hl=(2, 4, 10))), [
 "C: As pseudocode, the key lines marked.",
 "C: Line two: the state for this ID, and only this ID, because the stream is keyed by event ID. If it's set, it's a repeat. Line four: set it, with a ten-minute lifetime, in RocksDB. And the checkpoint holds that state with the offsets, as one cut.",
 "C: Line ten, the batch run: the first row per event ID, ordered by partition and offset. Because every copy of an event is in one partition in offset order, that's the same row on every run."])

push("You find a bug, redeploy, and replay the stream from four hours ago. Is anyone billed twice?")
stage("Challenge 2 of 6 · the replay", "Four hours, emitted twice", "seq-replay", [
 "C: The replay, as a sequence. Exactly-once state doesn't cover this: a replay is a second run.", P,
 "C: On-call redeploys and rewinds the offsets to ten o'clock.", P,
 "C: Flink emits minutes ten to fourteen again, with higher versions.", P,
 "C: ClickHouse sees the same key with a higher version: it replaces, it doesn't add.", P,
 "C: For the bill, on-call re-runs hour ten with its manifest.", P,
 "C: Identical rows: the commit changes nothing. A replay rewrites the same rows."],
 cap="A replay: same keys, higher versions; a re-run with the same manifest commits identical rows")

zoom("Challenge 2 of 6 · one level deeper", "Replace by key and version", "replay-fix", strip(("fixb", "Mechanism", "Live rows are keyed (ad, minute) with a version: a newer version replaces, never adds. A billing hour is committed whole, a pure function of its manifest."),
                  ("whyb", "Covers, and does not", "Replays, restarts and re-runs with new code. It does not make a buggy run right: it makes the next run safe.")), [
 "C: The fix is at the end of the job.", P,
 "C: The store sink.", P, "C: And the live store.", P,
 "C: A live row is keyed by ad and minute, with a version; ClickHouse keeps the highest. A re-emitted minute replaces the old row. A billing hour is committed whole, a pure function of its manifest.", P,
 "C: It covers replays, restarts and re-runs with new code. It doesn't make a buggy run right; it makes the next one safe."], cap="C4 component zoom: the store sink and the live store")

stage("Challenge 2 of 6 · the ERD delta", "live_minute gets a version", "erd-c2", [
 "C: The data model needs one column for that.", P,
 "C: Version, on the live minute: the window's end and an emit sequence. A row with a higher version replaces a lower one. That's the column that turns “never increment” into a rule the store enforces."],
 cap="ERD delta, challenge 2: live_minute.version")

say_slide([
  "Every event carries an ID minted where it happened: a retry is recognisable.",
  "The stream drops repeats in checkpointed state; the bill dedups the whole hour.",
  "Never increment: rows are replaced by key and version, so a replay rewrites the same rows."], [
 P, "V: If asked, I'd say: every event carries an ID minted where it happened, so a retry is recognisable. Kafka's exactly-once can't see a phone's retry; it happens before Kafka.", P,
 "V: The live path drops repeats in keyed state for ten minutes, checkpointed with the offsets, so a restore never loses or doubles one. The billing run drops them over the whole hour.", P,
 "V: And I never increment a number I can recompute: rows are replaced by key and version, so a replay rewrites the same rows.", "[pause: 1.0]",
 "N: That fix creates the next question: the ID says which event it is. It doesn't say when it happened."])
