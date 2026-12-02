from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct at a smaller scale, and I should say where the line is."])

zoom("Alternate path", "A config repo, a bucket, and a polling SDK", "alt", strip(("fixb", "How it works", "Flags are YAML in a repo, reviewed as pull requests; CI publishes a signed ruleset to a bucket; the SDK polls it every 30 s and keeps a copy on disk."),
                  ("case", "What it gives up", "A kill in 30 s plus a pipeline run, not 5 s; no staged rollout or guard; no phones; PMs need a pull request.")), [
 "C: The alternate path: no flag service, no relays, no edge cache.", P,
 "C: A config repo, marked alternate. Flags are YAML, changed by pull request, so review and audit come from the repository.", P,
 "C: CI publishes a signed ruleset to a bucket. The SDK polls it every thirty seconds, evaluates locally with the same stable hash, and keeps the last-known-good copy on disk.", P,
 "C: What it gives up, precisely: a kill takes a pipeline run plus thirty seconds, not five. No staged rollout and no guard. Nothing for phones. And a PM needs a pull request."], cap="The alternate: flags as YAML, a bucket, and a polling SDK")

key("Alternate · the crossover", [
 "<b>The cost of polling</b> (estimate 2): 300 KB every 30 s is <code>10 MB/s</code> at 1,000 instances, <code>100 MB/s</code> at 10,000",
 "<b>Repo and bucket are enough</b> below ~1,000 instances, a few dozen changes a week",
 "<b>Only with</b> no phones, and a kill that may take a minute"], [
 "[+]",
 "C: Where is the line? Estimate two again. Polling a three-hundred-kilobyte ruleset every thirty seconds is ten megabytes a second at a thousand instances, and a hundred at ten thousand. And thirty seconds is fine until a kill has to beat it.",
 "[+]",
 "V: Below about a thousand instances, with a few dozen changes a week,", "[+]",
 "V: no phones, and a kill that may take a minute, I'd ship the repo and the bucket, and say out loud the number where I'd switch.", "[pause: 0.8]"], heading="When the simpler design wins")

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the SDK and the flag service, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version five, the final design: the same picture as version one, with five boxes more. The mechanisms go on it one at a time.", P,
 "C: The SDK evaluates locally, with a stable hash.", P,
 "C: The relays stream versioned deltas.", P,
 "C: The flag store keeps every version and the audit, in one transaction.", P,
 "C: The snapshot store holds signed snapshots, so a service always starts.", P,
 "C: The flag service rolls every change out in steps, guarded.", P,
 "C: The edge cache serves one client ruleset per app and version.", P,
 "C: And monitoring gives the guard its SLOs, per variant."], vtag="V5", cap="The final design with its mechanisms")

stage("Recap · the whole data model", "Every table, and the challenge that added it", "erd-physical", [
 "C: The whole physical model, once. Chapter three built the flag, its immutable versions, the change log with its counter row, and the ruleset in memory. Challenge two added the signed snapshot and where a ruleset came from. Challenge three, the client ruleset and which flags may go into one. Challenge four, risk, approval and the rollout steps. Challenge five, the expiry date. Three tables are written by people; everything else is derived from them."],
 cap="The physical model, whole: three durable tables, a counter row, and the derived copies")

stage("Recap · inside the SDK", "Where every flag is evaluated", "recap-sdk", [
 "C: One level down, inside the SDK, where every flag is evaluated. The same components, each with what it ended up doing.", P,
 "C: The evaluator buckets users with a stable hash, so a refresh never flips a variant.", P,
 "C: The ruleset cache swaps a whole version at once, never edits one in place.", P,
 "C: The delta client streams versioned deltas, and polls when the stream is gone.", P,
 "C: The bootstrapper starts from what it has: a snapshot, the disk, or the defaults.", P,
 "C: The last-known-good file survives a control-plane outage.", P,
 "C: And the counters export the version each instance runs, and how old it is."],
 cap="C4 component view of the SDK, with the mechanism each component carries")

stage("Recap · inside the flag service", "Where every change is made safe", "recap-admin", [
 "C: And inside the flag service, where a change is made safe.", P,
 "C: Approvals are asked by a flag's risk, not for everything.", P,
 "C: The audit row commits in the same transaction as the version.", P,
 "C: The rollout scheduler ramps one, ten, fifty, a hundred percent.", P,
 "C: And the guard compares SLOs per variant, and reverts on a breach."],
 cap="C4 component view of the flag service, with the mechanism each component carries")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx") +
  grade("Naming a product is not the signal. Naming the property that rules out its rival is.")), ST.summary_say() + [P,
 "N: Naming a product is not the signal. Naming the property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["A network call per flag check", "a ruleset in memory, evaluated in process"],
  ["Rollout by a random number", "hash(salt + key) mod 10,000: sticky, only ever adding users"],
  ["Poll everything every few seconds", "versioned deltas, pushed; gaps detected"],
  ["Start-up waits for the flag service", "snapshot, disk, defaults: start from what you have"],
  ["Every change straight to 100 %", "ramped, one region first, guarded by SLOs per variant"],
  ["Health checks on the sender only", "version skew and a heartbeat flag, at the receiver"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: A network call per flag check. Instead, a ruleset in memory.", P,
 "N: Rollout by a random number. Instead, a stable hash that only ever adds users.", P,
 "N: Polling everything every few seconds. Instead, versioned deltas, pushed, with gaps detected.", P,
 "N: Start-up waiting for the flag service. Instead, snapshot, disk, defaults.", P,
 "N: Every change straight to a hundred percent. Instead, ramped, one region first, guarded.", P,
 "N: And health checks on the sender only. Instead, version skew and a heartbeat flag, measured where delivery lands."])

followups([
  ("Typed config: a timeout of 300 ms", "a flag with a schema; validated before publish"),
  ("Experiments and their statistics", "assign here; exposures go to analytics"),
  ("The flag system's own flags", "none on its own start-up path; static config"),
  ("Many tenants on one flag system", "an environment per tenant; per-tenant quotas"),
  ("Build or buy?", "a vendor gives V2–V4; build for the guard and the audit"),
  ("What would you ship in week one?", "SDK, stable hash, disk copy, ETag polling")], [
 "C: The follow-up questions an interviewer asks next, and where I'd start.", P,
 "C: Typed configuration, a timeout of three hundred milliseconds: a flag whose variant is a number, with a schema, validated before it's published.", P,
 "C: Experiments: the flag system assigns variants deterministically; exposures and statistics belong to the analytics pipeline.", P,
 "C: The flag system's own flags: none on its own start-up path. It runs on static config, or it can deadlock its own recovery.", P,
 "C: Many tenants: an environment per tenant, with its own version sequence and quotas.", P,
 "C: Build or buy: a vendor gives you most of versions two to four. I'd build the guard and the audit.", P,
 "C: And week one, at the manager layer: the SDK, the stable hash, the disk copy and ETag polling. The stream and the kill path in week four, phones when mobile asks."])

key("The close", [
 "<b>Evaluate in process</b>",
 "<b>Deliver on a path that cannot break the caller</b>",
 "<b>Treat every change like a deploy</b>, with a kill faster than all of it"], [
 "V: A flag system is a production-change system whose failure mode is a company-wide outage.", P,
 "V: Evaluate in process,", P,
 "V: deliver on a path that cannot break the caller,", P,
 "V: and treat every change like a deploy, with a kill switch faster than all of it.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="A production-change system: failure is a company-wide outage")
