from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct at a smaller scale, and I should say where the line is."])

zoom("Alternate path", "One ClickHouse cluster: buffer, truth and dashboard", "alt", strip(("fixb", "How it works", "Collectors insert batches with a dedup token; a materialised view keeps minutes; a nightly query bills each hour from the deduplicated table."),
                  ("case", "What it gives up", "No independent log to replay; a heavy query slows ingest; corrections are mutations; dedup is eventual.")), [
 "C: The alternate path: no log, no lake, no stream job, no billing job. No Kafka, no Flink, no Iceberg.", P,
 "C: One ClickHouse cluster does everything, marked alternate.", P,
 "C: Collectors insert batches with an insert dedup token. A materialised view keeps minute rollups for the dashboard. And a nightly query bills each hour from the events table, deduplicated by event ID.", P,
 "C: What it gives up, precisely: there is no independent log to replay, because the table is the only copy. A heavy query slows ingest. A correction is a mutation. And dedup happens on background merges, so it's eventual."], cap="The alternate: collectors insert straight into one ClickHouse cluster")

key("Alternate · the crossover", "One cluster ingests on the order of <em>1–2 million rows a second</em>. We average <em>10 million</em>. Below about <em>200,000 events a second</em>, I'd ship the one-cluster version, and say when I'd switch.", [
 "C: Where's the line? From chapter two, our average is ten million events a second. A cluster of about twenty ClickHouse nodes takes on the order of one to two million rows a second. We're past it by an order of magnitude.",
 "V: Below about two hundred thousand events a second, with room to spare, I'd ship the one-cluster version, and I'd say out loud the number where I'd switch.", "[pause: 0.8]"])

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the two jobs, the whole data model, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version three, the final design: version one's picture, with three boxes more. The collector keeps the ID the SDK minted; it never makes one up. The mechanisms go back on, one at a time.", P,
 "C: The live aggregator runs all four: one code run twice, dedup by ID, event time, and two-stage sums.", P,
 "C: The live store replaces by version. It never increments.", P,
 "C: The billing job runs the same code at the close, over a pinned snapshot, with the reconciler inside it.", P,
 "C: The billing tables hold versions, so a correction is a new row and an adjustment, never an edit.", P,
 "C: The reporting API always says provisional or final.", P,
 "C: The log: a thousand and twenty-four partitions, three replicas, a minimum of two in sync.", P,
 "C: And the lake: Iceberg snapshots that a billing run pins."], vtag="V3", cap="The final design with its mechanisms")

stage("Recap · inside the live aggregator", "Where the live numbers are made", "recap-stream", [
 "C: One level down, inside the live aggregator, the Flink job. Each component with the mechanism it ended up carrying.", P,
 "C: The time assigner counts by event time, clamped, with watermarks.", P,
 "C: The deduplicator drops a repeated event ID.", P,
 "C: The combiner sums in two stages, so one hot ad never sits on one thread.", P,
 "C: The window counter fires early, then final.", P,
 "C: The store sink replaces a minute by version, never increments it.", P,
 "C: And the checkpoints keep state and offsets together, so a restore counts nothing twice and loses nothing."],
 cap="C4 component view of the live aggregator, with the mechanism each component carries")

stage("Recap · inside the billing job", "Where the bill is made", "recap-billing", [
 "C: And inside the billing job: the same code, in batch mode.", P,
 "C: The hour closer waits out the late data, forty-eight hours, before an hour is billed.", P,
 "C: The writer commits a correction as a new version.", P,
 "C: The adjuster bills the difference, never edits an invoice.", P,
 "C: And the reconciler compares live against final, every hour."],
 cap="C4 component view of the billing job, with the mechanism each component carries")

stage("Recap · the data model", "The whole physical model, once, as the challenges left it", "erd-physical", [
 "C: The whole data model, once. Events, from chapter three, with the decided event time from challenge three. Live minute, from challenge one, with its version from challenge two and its shard from challenge four. Billing hour and its manifest, from chapter three. And invalidations and adjustments from challenge five. No column here arrived before the failure that needed it."],
 cap="The whole physical model: events, live_minute, billing_hour, manifest, invalidation, adjustment")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx") +
  grade("Naming a product is not the signal. Naming the property that rules out its rival is.")), ST.summary_say() + [P,
 "N: Naming a product is not the signal. Naming the property that rules out its rival is. Interviewers go one level down on whichever box you name, so name only what you can defend."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["<code>n = n + 1</code> per event, in a database", "a log first; counts derived from it"],
  ["“Exactly-once” said as a name", "at-least-once plus dedup on an ID minted at the source"],
  ["Counting by arrival time; trusting any clock", "event time, clamped; a watermark; a cutoff"],
  ["Lambda's two codebases, or Kappa's stream as the bill", "one code, run twice: provisional, then final"],
  ["Editing billed rows", "versions and adjustment lines"],
  ["No way to show the events behind a line", "a manifest per hour; canaries; conservation checks"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: n equals n plus one, per event, in a database. Instead, a log first, and counts derived from it.", P,
 "N: Exactly-once said as a name. Instead, at-least-once plus dedup on an ID minted at the source.", P,
 "N: Counting by arrival time, or trusting any clock blindly. Instead, event time, clamped, with a watermark and a cutoff.", P,
 "N: Lambda's two codebases, or Kappa's stream as the bill. Instead, one code, run twice.", P,
 "N: Editing billed rows. Instead, versions and adjustment lines.", P,
 "N: And no way to show the events behind an invoice line. Instead, a manifest per hour, canaries and conservation checks."])

followups([
  ("Unique reach per campaign, live: how, and how wrong?", "HyperLogLog per campaign-minute, ~1.6 % error, merged on read; never on the bill"),
  ("A second region: where does each box go?", "one log per region, billing per region of the event; invoicing merges finals"),
  ("An advertiser wants hourly totals by country", "a dimension in the window key: state and rows × countries; check the 10 s budget"),
  ("Retention drops to 30 days for privacy", "the bill is reproducible from billing rows after that, not from events: say so"),
  ("The log must grow from 1,024 to 2,048 partitions", "split each in two at a checkpoint; keys move, so dedup restarts its 10-minute window")], [
 "C: The follow-up questions an interviewer asks next, and where I'd start.", P,
 "C: Unique reach: a HyperLogLog sketch per campaign-minute, about one and a half percent off, never on the bill.", P,
 "C: A second region: a log per region, billing by the event's region.", P,
 "C: Totals by country: a dimension in the window key; re-check the budget.", P,
 "C: Thirty-day retention: the bill is then reproducible from billing rows, not events.", P,
 "C: Doubling the partitions: each one splits in two, at a checkpoint. Keys move, so the dedup window effectively restarts; the batch run's whole-hour dedup still catches what it misses."])

key("The close", "Count once, from <em>one log</em>, with <em>one piece of code run twice</em>. Never increment what you can recompute: <em>replace</em> it, and keep every version you billed.", [
 "V: Count once, from one log, with one piece of code run twice. Never increment what you can recompute. Replace it, and keep every version you billed.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."])
