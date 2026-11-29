from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope ─────────────────────────
chapter(2, "Estimates", 1, "Each number from the scale line, and the constraint it forces", [
 "C: Numbers next. Each starts from the scale line and ends in a constraint: what it rules out, and what it forces. They are illustrative, not anyone's real figures."])

S(plain("Estimates · checks and rulesets", "Two hundred million checks a second, a few hundred kilobytes each", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Checks", "peak", "10,000 instances × 20,000/s = <b>200 M/s</b>; ~10 per request", "no call per check: in process"],
  ["Per instance", "peak", "20,000/s × ~1 µs = <b>2 %</b> of a core", "cheap, if the ruleset is immutable and lock-free"],
  ["Ruleset", "flags", "5,000 × ~1 KB = <b>5 MB</b>; ~300 per service ≈ <b>300 KB</b>", "memory is not the problem; ship per service"]])), [
 "C: Checks first.", P,
 "C: Ten thousand instances, each checking twenty thousand flags a second at peak: two hundred million a second, about ten per request. As remote calls, that's a second fleet, and a millisecond added to every request. So evaluation is in process.", P,
 "C: In process, twenty thousand checks at about a microsecond each is two percent of a core, as long as the ruleset is immutable, so no check takes a lock.", P,
 "C: The ruleset: five thousand flags at about a kilobyte is five megabytes. A service only needs the three hundred or so it uses: three hundred kilobytes. Memory is not the problem."])

S(plain("Estimates · delivery", "Why polling is ruled out, and what a change really weighs", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Poll every 30 s", "instances", "10,000 × 300 KB ÷ 30 s = <b>100 MB/s</b>; worst case <b>30 s</b>", "six times the kill budget, to ship nothing"],
  ["Poll every 5 s", "instances", "10,000 × 300 KB ÷ 5 s = <b>600 MB/s</b>", "fast enough only by being wasteful"],
  ["A pushed delta", "changes", "~1 KB × 10,000 = <b>10 MB</b> a change; × 400 = 4 GB a day", "versioned deltas, pushed; poll only as a fallback"],
  ["Streams", "instances", "10,000 ÷ 3 regions ≈ <b>3,300</b> per region", "a relay tier, not the flag service, holds them"]])), [
 "C: Delivery decides the shape.", P,
 "C: Polling the whole ruleset every thirty seconds is a hundred megabytes a second, almost all of it unchanged, and the worst case is thirty seconds: six times the kill budget.", P,
 "C: Every five seconds meets the budget only by moving six hundred megabytes a second.", P,
 "C: A change is about a kilobyte. Pushed to ten thousand instances it's ten megabytes, four gigabytes a day. So: versioned deltas, pushed, and polling only as a fallback.", P,
 "C: Pushing means holding streams: about three thousand three hundred per region. Something has to hold them, and it shouldn't be the service that takes edits."])

S(plain("Estimates · phones and the audit", "Fifty thousand fetches a second, and an audit that fits on a laptop", table(["Number", "From", "Arithmetic", "Forces"], [
  ["Phone fetches", "daily active", "30 M × 10 opens ÷ 86,400 s ≈ <b>3,500/s</b>; a push campaign: 10 % of 30 M in 1 min = <b>50,000/s</b>", "cacheable: one object per app and version"],
  ["Client ruleset", "flags", "~200 client flags ≈ 100 KB; <b>18 KB</b> compressed", "a 304 for most checks; an edge cache"],
  ["Audit", "changes", "12,000/month × 2 KB = <b>24 MB</b>/month; 7 years ≈ 2 GB", "relational: one transaction with the change"],
  ["Bucket size", "installs", "100 M users ÷ 10,000 buckets = <b>10,000</b> per bucket", "0.01 % steps; a stable hash"]])), [
 "C: Phones and the audit.", P,
 "C: Thirty million daily users opening the app ten times a day is about thirty-five hundred fetches a second. A push campaign that gets a tenth of them to open in one minute is fifty thousand a second. Evaluating per user at origin would be fifty thousand uncachable calls a second. If every phone of an app version fetches the same bytes, it's one cached object.", P,
 "C: Those bytes: about two hundred client flags, eighteen kilobytes compressed, and most checks are a three-oh-four.", P,
 "C: The audit is tiny: twenty-four megabytes a month, two gigabytes in seven years. It belongs in the same relational transaction as the change itself.", P,
 "C: And buckets: ten thousand of them over a hundred million users is ten thousand users each. Rollouts move in steps of a hundredth of a percent."])

S(dia("Estimates · the kill budget", "Five seconds, if the change is pushed", "budget", chip=chips("illustrative", "p99"),
      cap="A kill on a stream against the 5 s budget; a 30 s poll is six times over"), [
 "C: The kill budget. Committing the change and waking the relays, about half a second. Fanning out to every stream, about a second. Applying it in the SDK, half a second. Two seconds of a five-second budget.",
 "C: A thirty-second poll is six times over before anything else goes wrong."])
