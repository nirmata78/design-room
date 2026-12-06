from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 4 · the design, driven by challenges: V1 ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. I start directly with the container view, version one: the simplest thing that is correct. Then two of its boxes one level down, because an interviewer always asks about them. Then the interviewer breaks it, six times, and each fix is a change to this one picture, or a zoom into one of its boxes."])

stage("C4 level 2 · containers", "The simplest exact design: a log, a lake, an hourly job", "v1", [
 "C: Version one, in the order an event travels.", P,
 "C: Ad clients send batches of events.", P, "C: A collector validates them, stamps the server time, and appends them.", P,
 "C: To a partitioned, replicated event log. This is the one copy everything else is derived from: estimate one.", P,
 "C: Every five minutes the log is loaded into an event lake, partitioned by the hour each event happened.", P,
 "C: A billing job reads one closed hour, removes duplicates and counts. A batch job, in the sense of primer A.", P,
 "C: And writes billing tables, one version of each hour.", P, "C: A reporting API serves them.", P,
 "C: To the advertiser. It's exact and replayable, because every number is derived from the log. It's also two days late. Hold that thought."],
 vtag="V1", cap="V1: the C4 container view, exact and hourly")

stage("Flow · FR1 and FR3 on V1", "An event, from the phone to the bill", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: the SDK posts a batch to the collector.", P, "C: Two: the collector appends it, every in-sync replica acknowledging, then answers two-oh-two.", P,
 "C: Three: the lake loads it every five minutes into the partition of each event's hour.", P,
 "C: Four: at the cutoff, the billing job reads that hour at a pinned snapshot.", P,
 "C: Five: it writes the hour as a version.", P, "C: Six: the advertiser asks.", P,
 "C: Seven: the API reads the final hour. FR1 and FR3, end to end."], cap="V1 happy path: record, then bill")

# ═════════ V1 one level down · the event log ═════════
stage("V1 one level down · the event log", "The box every number is derived from", "v1-log", [
 "C: Before any challenge, two boxes one level down, because the interviewer's first follow-up is always about them. First the collector and the log.", P,
 "C: The collector: stateless, three jobs only. Validate, stamp the server time, append.", P,
 "C: And the event log. Kafka, eventually; but first its shape: how many partitions, what key, how many copies, and when a write counts as done."],
 cap="V1, the collector and the event log in focus")

S(dia("The event log · partitions and replicas", "One key, one partition, three zones", "log-partitions",
      cap="hash(event_id) mod 1,024 picks a partition; each partition has a leader and two followers in three zones"), [
 "C: One event's path into the log.", P,
 "C: Its key is the event ID the phone minted. The producer hashes it, murmur-two, Kafka's default, and takes it modulo one thousand and twenty-four: partition three hundred and eleven.", P,
 "C: One thousand and twenty-four partitions. At the peak, about thirty thousand events a second each.", P,
 "C: Each partition is replicated three times, one copy per zone. One replica is the leader: it takes the writes. The other two follow it, fetching what it appends.", P,
 "C: On the other side, the stream job's five hundred and twelve source subtasks read exactly two partitions each. And three thousand and seventy-two replicas spread over about eighty brokers is about thirty-eight per broker: small."])

S(plain("The event log · why 1,024", "Four reasons for one number, chosen once", cards(
  ("", "Throughput per partition", "30 M/s at peak ÷ ~30 k a consumer subtask can process with a state lookup each ≈ 1,000 (estimate 2)."),
  ("", "Parallelism", "Partitions cap the consumers: 1,024 lets 512 subtasks read exactly two each, with room to double."),
  ("amb", "Fixed from day one", "The key → partition map is hash mod N: change N and keys move. A power of two lets a later split to 2,048 halve every partition cleanly."),
  ("grn", "A ceiling, too", "Each partition costs files, replication fetchers and leader elections: 3,072 replicas ≈ 38 a broker; a broker loss moves ~13 leaders."), cols=2)), [
 "C: Why one thousand and twenty-four, exactly? Four reasons, and I'd give them in this order.", P,
 "C: Throughput: thirty million a second at the peak, divided by what one consumer subtask can process, about thirty thousand, is about a thousand. That's estimate two.", P,
 "C: Parallelism: the number of partitions is the maximum number of consumers that can share the work. A thousand and twenty-four lets five hundred and twelve subtasks read exactly two each, and leaves room to double the job without touching the log.", P,
 "C: It's fixed from day one. The partition is hash modulo N. Change N and most keys move to a different partition, which breaks anything that relied on where a key lives. A power of two softens that: going to two thousand and forty-eight splits each partition into exactly two.", P,
 "C: And it's a ceiling, not just a floor. Every partition costs open files, replication fetchers, and leader elections when a broker dies. Three thousand replicas is about thirty-eight a broker; losing a broker moves about thirteen leaders. More partitions would buy nothing and slow every failover."])

S(plain("The event log · the key", "Why key by event ID, not by ad, not by nothing", table(["Key", "Load", "Where a retry lands", "Verdict"], [
  ["none (round robin)", "even", "anywhere: which copy is “first” depends on timing", "no"],
  ["<code>ad_id</code>", "one partition takes the hot ad's 2 M/s (400 MB/s)", "beside its original", "no"],
  ["<b><code>event_id</code></b>", "even: 2 M/s of one ad spread over 1,024", "<b>beside its original, after it</b>", "<b>yes</b>"]], "bt sm") +
  line("Every copy of one event sits in one partition in offset order, so “the first copy” is the same on every replay.", "a")), [
 "C: The key. Three candidates.", P,
 "C: No key, round robin: even load. But a retried batch lands on a random partition, so which copy of an event is first depends on timing, and a replay could pick a different one.", P,
 "C: The ad: the natural grouping, and the hot ad's two million a second land on one partition. Four hundred megabytes a second: more than a broker.", P,
 "C: The event ID: even load, because the hot ad's events are spread over all thousand and twenty-four partitions. And every copy of one event lands in the same partition, after the original.", P,
 f"C: That last property is quietly important. Within a partition, offsets are ordered, so “the first copy of this event” is well defined, and it's the same copy on every replay. That's {ps('S3')} again, at the bottom of the stack."])

stage("The event log · when is a write done?", "acks=all: an acknowledgement means two zones have it", "seq-acks", [
 "C: When does the collector get to say two-oh-two? Step by step.", P,
 "C: The collector produces a batch to partition three hundred and eleven, with acks set to all.", P,
 "C: The leader, in zone a, appends it to its own log.", P,
 "C: The follower in zone b asks for everything from that offset,", P,
 "C: and gets the batch.", P,
 "C: The follower in zone c does the same,", P,
 "C: and gets it too.", P,
 "C: Now every replica in the in-sync set has it, so the leader moves the high watermark past it. Consumers can only read up to the high watermark: they never see a write that could still be lost.", P,
 "C: And only then the acknowledgement, and only then the two-oh-two.", P,
 "C: The subtle part: the in-sync set shrinks. If zone c falls thirty seconds behind, it's dropped from the set, and the acknowledgement waits only for a and b. That's why acks equals all is not enough on its own: it needs a floor."],
 cap="acks=all: the leader acknowledges once every in-sync replica has the batch")

S(plain("The event log · min.insync.replicas", "Why 2, with three replicas", table(["Replicas · min in-sync", "An ack means", "Lose one zone", "Verdict"], [
  ["3 · 1", "one copy, maybe only the leader's", "an acked batch can vanish with the zone", "breaks " + pid("S1")],
  ["<b>3 · 2</b>", "<b>at least two zones have it</b>", "<b>nothing acked lost; writes go on</b>", "<b>pick</b>"],
  ["3 · 3", "all three zones have it", "every partition with a replica there stops taking writes", "breaks 99.99 %"],
  ["5 · 3", "three of five zones", "fine, even two zones", "~67 % more replication traffic"]], "bt xs mx") +
  line("Plus unclean leader election off: a replica that missed writes may never become leader.", "a")), [
 "C: So, the floor: min in-sync replicas. Why two, with three replicas? Four options.", P,
 f"C: Three replicas, minimum one: an acknowledgement can mean only the leader has it. Lose the leader's zone before the followers fetch, and an acknowledged batch is gone. That breaks {ps('S1')}.", P,
 "C: Three and two: an acknowledgement means at least two zones have it. Lose any one zone: nothing acknowledged is lost, and the two survivors still make two, so writes go on. That's exactly the requirement: an acknowledged event survives a zone loss.", P,
 "C: Three and three: every write waits for all three. Lose a zone, or just have one slow broker, and every partition with a replica there stops accepting writes. That breaks four nines of ingest.", P,
 "C: Five and three survives two zones, for about two thirds more replication traffic. Nobody asked for two zones.", P,
 "C: And one more setting with it: unclean leader election off. A replica that missed writes may never become leader, because that would silently drop acknowledged data."])

stage("The event log · a zone dies mid-write", "What survives, and what the collector does", "seq-zoneloss", [
 "C: Now break it. A zone dies in the middle of a write.", P,
 "C: The collector produces batch forty-two, with its producer ID and sequence number.", P,
 "C: The leader in zone a appends it, zone b has copied it, zone c hasn't fetched yet.", P,
 "C: Zone a fails before the acknowledgement. The collector heard nothing.", P,
 "C: The controller makes zone b the leader: it's in the in-sync set.", P,
 "C: The collector times out and retries batch forty-two, with the same producer ID and sequence number.", P,
 "C: The new leader already has sequence forty-two from that producer, so it acknowledges without writing a second copy. That's Kafka's idempotent producer: it removes duplicates made by the producer's own retries.", P,
 "C: Zone c catches up from the new leader.", P,
 "C: The in-sync set is b and c: two, which meets the minimum, so writes go on. Nothing acknowledged was lost, and nothing was written twice. Remember the idempotent producer; challenge two asks what it does not cover."],
 cap="A zone fails mid-write: a replica from the in-sync set leads; the idempotent producer's retry adds no copy")

S(plain("The event log · Kafka, against its rivals", "What the log must give the rest of the design", table(["Needs", "Kafka", "Google Pub/Sub", "Amazon Kinesis"], [
  ["<b>an offset</b> to checkpoint with the job's state", "yes: partition + offset", "no: per-message acks", "yes: shard + sequence"],
  ["<b>placement</b> we choose: one key, one place", "yes: hash mod N", "no: no visible partitions", "yes"],
  ["<b>replay</b> for days, by position", "yes: 3 days on brokers", "seek to a time or snapshot", "yes: up to 7 days, 365 extended"],
  ["<b>6 GB/s</b> of writes", "~80 brokers", "yes, managed", "1 MB/s a shard: ~6,000 shards"]], "bt xs mx") +
  line("Pub/Sub with Dataflow is an honest equal on Google Cloud; it loses here on offsets, placement and one engine on any cloud.", "a")), [
 "C: The interviewer will ask: why Kafka? Why not Pub/Sub, if we're on Google Cloud? Here's what the rest of the design needs from the log.", P,
 "C: An offset. The stream job will save its state and its position in the log together, as one checkpoint. Kafka's position is a partition and an offset, a number you can store and rewind to. Pub/Sub has no offsets: a subscriber acknowledges messages one by one, and on restart it gets whatever is unacknowledged. There's no position to pin beside the state, so Flink's Pub/Sub source is at-least-once.", P,
 "C: Placement. We chose where a key lives: every copy of an event in one partition, in order. Pub/Sub has no visible partitions; ordering keys exist, but we can't say which subscriber sees a key.", P,
 "C: Replay by position. Kafka keeps three days on the brokers and rewinds to any offset. Pub/Sub can seek a subscription to a time or a snapshot: coarser, but workable. Kinesis keeps up to a week.", P,
 "C: And six gigabytes a second. Pub/Sub absorbs it, fully managed: a real advantage. Kinesis caps a shard at one megabyte a second of writes: six thousand shards to manage.", P,
 "C: So, said honestly: on Google Cloud, Pub/Sub with Dataflow is an equal, because Dataflow deduplicates and checkpoints in its own way. I reject it here because the design leans on offsets and placement, and on one engine that runs the same on any cloud. In a smaller system, without a platform team for Kafka, I'd take Pub/Sub and Dataflow and say why."])

S(tech(**ST.tech("collector")), ST.say("collector"))
S(tech(**ST.tech("log")), ST.say("log"))

# ═════════ V1 one level down · the event lake ═════════
stage("V1 one level down · the event lake", "Where the bill reads from", "v1-lake", [
 "C: The second box one level down: where the bill reads from.", P,
 "C: The event lake: every event, by the hour it happened, kept six months.", P,
 "C: The billing job, which reads one hour of it.", P,
 "C: And the billing tables it writes. Both stores are Iceberg tables. Here's what that means, because “Iceberg” is the word an interviewer will push on."],
 cap="V1, the lake, the billing job and the billing tables in focus")

S(dia("The event lake · what an Iceberg table is", "Files that never change, and one pointer that does", "iceberg-layers",
      cap="An Iceberg table: a catalog pointer → metadata → snapshot → manifests → immutable Parquet files"), [
 "C: An Iceberg table is not a database server. It's a set of files on object storage, plus a little metadata, and the trick is in the layers. Top down.", P,
 "C: A catalog holds one pointer per table: the events table is at metadata version eight hundred and thirteen.", P,
 "C: That metadata file holds the schema, the partitioning, here by event hour, and the list of snapshots: every committed version of the table.", P,
 "C: A snapshot is the table at one commit: a list of manifests.", P,
 "C: Each manifest lists data files, with their partition and statistics, so a reader of hour fourteen hundred skips every other hour without opening a file.", P,
 "C: And the data: Parquet files, columnar, compressed, written once and never changed.", P,
 "C: So a commit writes new files and new metadata, and then swaps one pointer, atomically. A reader that pinned an older snapshot keeps reading exactly that snapshot. And replacing an hour is one commit."])

stage("The event lake · one commit, step by step", "New files first; the pointer swap is the commit", "seq-iceberg-commit", [
 "C: One commit, as a sequence. The lake sink has five minutes of events.", P,
 "C: It writes new Parquet files for hour fourteen hundred. New files only; nothing is overwritten.", P,
 "C: It writes a manifest listing them, with their statistics.", P,
 "C: It writes new metadata: snapshot eight-thirteen is eight-twelve plus that manifest.", P,
 "C: Then it asks the catalog to swap the pointer from eight-twelve to eight-thirteen, only if it still says eight-twelve. A compare-and-swap.", P,
 "C: One atomic step. Before it, every reader sees eight-twelve; after it, new readers see eight-thirteen. No reader ever sees half an hour.", P,
 "C: A billing run that pinned eight-twelve keeps reading eight-twelve, even while new files land.", P,
 "C: And if another writer committed first, the swap fails, and the sink re-reads the new metadata and tries again. Optimistic concurrency, on one pointer."],
 cap="An Iceberg commit: write files, a manifest and metadata, then compare-and-swap the catalog pointer")

S(plain("The event lake · what that buys the bill", "Three properties, and the rivals they rule out", cards(
  ("grn", "Pin a snapshot", "A billing run reads snapshot S and records S in its manifest: re-run it in March and it reads the same files. " + pid("S3") + "."),
  ("grn", "Replace an hour atomically", "Version n + 1 of an hour is one commit: readers see the old hour or the new, never half."),
  ("grn", "Late files land in their hour", "An event from Tuesday arriving Wednesday is a new file in Tuesday's partition, in a new snapshot: “hour H as of the cutoff” is a snapshot, not a guess."),
  ("red", "Rejected", "Plain Parquet folders: no atomic swap, no snapshot. BigQuery as the record: re-runs paid per query, truth in one vendor's format."), cols=2)), [
 "C: What that buys the bill, concretely.", P,
 f"C: Pin a snapshot. A billing run reads snapshot S and writes S into its manifest. Re-run it next March and it reads exactly the same files. That's {ps('S3')}.", P,
 "C: Replace an hour atomically. A correction, version n plus one, is one commit. A reader sees the old hour or the new one, never half of each.", P,
 "C: Late files land in their own hour. A Tuesday event arriving on Wednesday is a new file in Tuesday's partition, in a new snapshot. So “hour H as it stood at the cutoff” is a precise snapshot, not a guess.", P,
 "C: And what it rules out. Plain Parquet folders: no atomic swap and no snapshots, so a reader can see half an hour being rewritten. BigQuery as the system of record: a good choice on Google Cloud, but re-running months is paid per query, and the truth lives in one vendor's format. Delta Lake would be an honest equal."])

S(tech(**ST.tech("lake")), ST.say("lake"))
