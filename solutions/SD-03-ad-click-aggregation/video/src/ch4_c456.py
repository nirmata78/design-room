from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6

# ───────── Challenge 4 · one ad at two million a second ─────────
challenge(4, T, "One ad at 2 million a second", "A sports break puts one ad on every screen: two million impressions a second. What happens to your job?",
          ["N: Challenge four: overload, but not the kind more machines fix."])

stage("Challenge 4 of 6 · the case", "Ninety seconds of one ad", "seq-c4-case", [
 "C: The case, as a sequence.", P,
 "C: At twenty fourteen, the break: ad seventy-seven goes from three thousand to two million impressions a second.", P,
 "C: The window is keyed by ad, so all two million a second go to one subtask.", P,
 "C: Its capacity is about three hundred thousand a second, estimate four. Its buffers fill in five seconds.", P,
 "C: Backpressure: it stops accepting, so its upstream stops, and every source slows down.", P,
 "C: Every partition lags, not only ad seventy-seven's.", P,
 "C: Ninety seconds later every advertiser's dashboard is stale, and budget pacing is flying blind. Note what is not hot: the log is keyed by event ID, so its partitions are even. The hot spot is one thread."],
 q=True, red=True, cap="Challenge 4 case: one hot key stalls one subtask, and backpressure stalls the job")

zoom("Challenge 4 of 6 · the break", "One key is one subtask", "hot-break", strip(("case", "Naive answer", "“Key by ad, and add machines.”"),
                  ("case", "Break", "A key lives on exactly one subtask: it gets all 2 M/s, and its backpressure slows every partition.")), [
 "C: The middle of the live aggregator. The window counter is marked.", P,
 "C: The naive answer is the obvious one.", P,
 "C: Key by ad, and add machines.", P,
 "C: But a key lives on exactly one subtask. Machines don't help a single key. That subtask gets all two million a second, and its backpressure slows every partition."], q=True, red=True, cap="C4 component zoom: the window counter")

mech_slide(4, T, "Two-stage aggregation: sharded counters", pid("L2") + " under skew",
           "Sum locally where events already are, for a second; then merge the partial sums by key. Store a hot counter as N shard rows; sum on read.",
           "One hot key stalling one subtask, and with it the whole job.",
           "One more stage; a sum on every read; a second of delay (estimate 7).", [
 "C: The mechanism: two-stage aggregation, the sharded counter applied in time.", P, f"C: It protects {ps('L2')} when the load is skewed.", P,
 "C: Each subtask sums the events it already has, for one second, and only then sends a partial sum to be merged by key. In the store, a hot counter is N shard rows, summed on read.", P,
 "C: It rules out one hot key stalling one subtask, and with it the whole job.", P,
 "C: It costs one more stage, a sum on every read, and a second of delay. Estimate seven already set that second aside."], part="Mechanism")

zoom("Challenge 4 of 6 · the fix", "Sum where the events are, then merge", "hot-fix", strip(("fixb", "Mechanism", "Each of 512 dedup subtasks sums per (ad, minute) for 1 s, then sends one partial: the merge sees 512 updates a second. The store keeps up to 16 shard rows per ad-minute, summed on read."),
                  ("whyb", "Covers, and does not", "Any number of hot ads: the cost follows active keys, not events. It adds 1 s, inside the 10 s budget.")) + rejl(*ST.rej(4)), [
 "C: The fix, in the middle of the job.", P, "C: The combiner, chained to the deduplicator, the one from the job graph.", P, "C: And the window counter, which now merges partial sums.", P,
 "C: One level down. Each of the five hundred and twelve subtasks sums its own events per ad and minute for one second, then sends one partial sum through the shuffle. The window subtask for ad seventy-seven sees five hundred and twelve updates a second instead of two million. And the store keeps up to sixteen shard rows per ad and minute, summed when the dashboard reads.", P,
 "C: It covers any number of hot ads, because the cost now follows active keys, not events. It adds a second, inside the budget.", P,
 "C: Rejected: Redis increment-by on one counter key. One key is one shard's thread, about a hundred thousand operations a second against two million. And a replay increments again."], cap="C4 component zoom: the combiner and the window counter")

stage("Challenge 4 of 6 · the ERD delta", "live_minute gets a shard", "erd-c4", [
 "C: The store needs one more key column.", P,
 "C: Shard, in the live minute's key: up to sixteen rows for one hot ad-minute, written by different sink subtasks without contending, and summed on read. With the version from challenge two, each shard row is still replaced, never incremented."],
 cap="ERD delta, challenge 4: live_minute.shard")

S(tech(**ST.tech("live")), ST.say("live"))

push("Now five hundred ads are hot at once, in every break.")
S(plain("Challenge 4 of 6 · one level deeper", "Bounded by active keys, not by events", cards(
  ("grn", "Partial maps stay small", "One entry per active ad and minute per subtask: 500 hot ads are 500 entries, flushed every second."),
  ("amb", "The merge scales by key", "500 hot ads × 512 partials = 256,000 updates a second, spread over the window subtasks by key."),
  ("red", "Honest limit", "Every count arrives a second later. Worth it: the budget has the room."), cols=3)), [
 "C: Five hundred hot ads.", P,
 "C: Each subtask's partial map holds one entry per active ad and minute: five hundred entries, flushed every second. Small.", P,
 "C: The merge sees five hundred ads times five hundred and twelve partials: about two hundred and fifty-six thousand updates a second, spread over the window subtasks by key. That scales with machines, because now there are many keys.", P,
 "C: The honest limit: every count arrives a second later. The budget has the room."])

say_slide([
  "A hot key is a hot thread, not a hot partition: the log is keyed by event ID.",
  "Sum where the events are, once a second; merge 512 partials, not 2 M updates.",
  "On the read side, a hot counter is 16 shard rows, summed on read."], [
 P, "V: If asked, I'd say: a hot key is a hot thread, not a hot partition, because my log is keyed by event ID.", P,
 "V: So I sum where the events already are, once a second, and merge five hundred and twelve partial sums instead of two million updates.", P,
 "V: On the read side, a hot counter is sixteen shard rows, summed on read.", "[pause: 1.0]",
 "N: That fix creates the next question: if an hour can be re-run, what happens when its inputs change after it was billed?"])

# ───────── Challenge 5 · fraud after the invoice ─────────
challenge(5, T, "Fraud after the invoice", "Nine days after the invoices go out, fraud invalidates two percent of October's clicks for one advertiser. What happens?",
          ["N: Challenge five: the past changes. How you record that is the grade."])

stage("Challenge 5 of 6 · the case", "An invoice that no longer matches anything", "seq-c5-case", [
 "C: The case.", P,
 "C: On the first of November, invoicing pulls October's final hours.", P,
 "C: Advertiser A: a hundred and fifty-five million clicks, seventy-seven and a half million dollars. Invoiced.", P,
 "C: On the ninth, fraud flags botnet seventeen: three point one million of those clicks, two percent.", P,
 "C: The naive fix updates the billed rows in place.", P,
 "C: A week later A disputes a line.", P,
 "C: And we have no stored version that matches the invoice in their hand. So I need two things at once: a credit for the invalid clicks, and an untouched record of what was invoiced."],
 q=True, red=True, cap="Challenge 5 case: a correction applied in place leaves the invoice matching nothing")

stage("Challenge 5 of 6 · the C4 delta", "Invalidations arrive as events, into the billing job", "v3", [
 "C: This one changes the container view, so it's version three. Version two, carried, with one box new.", P,
 "C: The fraud system. Its invalidations arrive on the append-only topic from chapter three, each with its event's hour, and only the billing job consumes them. Nothing on the live path changes."],
 vtag="V3", cap="V3: the fraud system's invalidations reach the billing job")

zoom("Challenge 5 of 6 · the break", "Edit the past, or add to it?", "fraud-break", strip(("case", "Naive answer", "“Delete the invalid rows and re-send the invoice.”"),
                  ("case", "Break", "The writer edits billed hours: the invoice already sent now matches nothing stored.")), [
 "C: Inside the billing job: the invalid filter, the pricing step, the writer. The writer is marked.", P,
 "C: The naive answer is quick.", P,
 "C: Delete the invalid rows and re-send the invoice.", P,
 "C: Then the writer edits hours that were billed, and the invoice already sent matches nothing we have stored."], q=True, red=True, cap="C4 component zoom: the billing job's writer")

mech_slide(5, T, "Versions and adjustments", pid("S2") + " and " + pid("S3"),
           "A correction re-runs the hour with a newer manifest and commits version n + 1; version n stays. The difference from what was invoiced becomes an adjustment line.",
           "An edited invoice; an audit trail that ends at the edit; a correction computed by different code.",
           "Storage for every version (≈ 15 TB over 7 years); a second line on an invoice.", [
 "C: The mechanism: versions and adjustments.", P,
 f"C: It protects {ps('S2')}: an invoice is never edited. And {ps('S3')}: every version can still be recomputed.", P,
 "C: A correction re-runs the hour, with a newer manifest, and commits version n plus one. Version n stays. The difference from what was invoiced becomes an adjustment line.", P,
 "C: It rules out an edited invoice, an audit trail that ends at the edit, and a correction computed by different code from the bill.", P,
 "C: It costs storage for every version, about fifteen terabytes over seven years, and a second line on an invoice."], part="Mechanism")

stage("Mechanism 5 · as a sequence", "From an invalidation to an adjustment line", "seq-correct", [
 "C: As a sequence.", P,
 "C: The fraud system invalidates three point one million clicks from botnet seventeen, each with its hour.", P,
 "C: The hour closer marks every affected hour, from the fourth of October at thirteen hundred on, as dirty.", P,
 "C: It re-runs each dirty hour, with a new manifest that pins the new invalidation snapshot.", P,
 "C: The billing job writes version two of each hour. Version one stays.", P,
 "C: Version two minus the invoiced version one: minus one point five five million dollars.", P,
 "C: Adjustment lines, on the next invoice."],
 cap="A correction: dirty hours re-run as version 2; the difference becomes adjustment lines")

zoom("Challenge 5 of 6 · the fix", "A new version, and an adjustment line", "fraud-fix", strip(("fixb", "Mechanism", "The closer marks invalidated hours dirty and re-runs each as version n + 1; version n stays. The adjuster sends v(n + 1) − invoiced as a credit line."),
                  ("whyb", "Covers, and does not", "Fraud, events past the cutoff and rate-card fixes: one path. Every invoice line still matches a stored row.")) + rejl(*ST.rej(5)), [
 "C: The fix, at the end of the billing job.", P,
 "C: The adjuster, between the writer and invoicing.", P,
 f"C: One level down. The closer marks the invalidated hours dirty and re-runs each as the next version. The adjuster sends the new version minus what was invoiced as a credit line. {ps('S2')}: a sent invoice is never edited.", P,
 "C: One path covers fraud, events past the cutoff, and rate-card fixes. And because the invoiced version is never touched, every invoice line still matches a stored row.", P,
 "C: Rejected: updating billed rows in place. The invoice then matches no stored version, and the audit trail ends at the edit."], cap="C4 component zoom: the writer, the adjuster and invoicing")

S(plain("Challenge 5 of 6 · the re-run, as pseudocode", "Dirty hours become new versions; differences become lines",
  pseudo("on invalidations(b): mark_dirty(hours(b))\nrerun(h):\n    m = manifest(h, events_snap, rates_v, invalid_snap)\n    v = latest_version(h) + 1\n    rows = price(dedup(read(h, m)) - invalid(m))\n    commit(h, v, rows, m)          # version v - 1 stays\n    for r in rows:\n        d = r.cost - invoiced(r.key)\n        if d != 0: adjustment(r.key, v, d)", hl=(3, 6, 9))), [
 "C: As pseudocode, key lines marked.",
 "C: Line three: a new manifest pins the new invalidation snapshot. Line six: the commit writes version v, one Iceberg commit, and version v minus one stays. Line nine: any difference from what was invoiced becomes an adjustment.",
 f"C: Why it works, and why it protects {ps('S3')}: a correction is the billing job with a newer manifest. There's no second code path, so a correction can't be computed differently from a bill."])

stage("Challenge 5 of 6 · the ERD delta", "Invalidations, adjustments, and what a run used", "erd-c5", [
 "C: The data model for it.", P,
 "C: Invalidation: the event, its hour, the reason and the rule version. Append only.", P,
 "C: Adjustment: per campaign, hour and version, the difference that invoicing applies.", P,
 "C: And on the manifest, the invalidation snapshot a run used. So version two says exactly which invalidations made it different from version one."],
 cap="ERD delta, challenge 5: invalidation, adjustment, manifest.invalid_snapshot")

api_build("Challenge 5 of 6 · the API delta", "What invoicing reads now: adjustments", "GET /v1/billing/adjustments", [
  ("GET /v1/billing/adjustments?since=…", ("FR4", "invoicing")),
  ('200 OK\n{"adjustments": [{"campaign_id": 42,', ("FR4",)),
  ('  "hour": "2026-10-04T13:00Z",', ("FR4",)),
  ('  "to_version": 2,', ("S2",)),
  ('  "delta_micros": -1550000000000}]}', ("FR4",))], [
 "C: And one new read for invoicing.", P,
 "C: The endpoint.", P,
 "C: Adjustments since its last pull.", P,
 "C: Per campaign and hour.", P,
 f"C: The version the hour moved to. Invoicing can always say which version it billed: {ps('S2')}.", P,
 "C: And the difference, in micros. Negative here: a credit."], delta=True)

S(dia("Challenge 5 of 6 · the lifecycle, complete", "The hour's lifecycle, with dirty and re-run", "state-hour",
      cap="The lifecycle of one billing hour: open, final, dirty, final again"), [
 "C: The billing hour's lifecycle from chapter three, now complete.", P,
 "C: It starts open: live counts only, marked provisional.", "[+2]",
 "C: At forty-eight hours a snapshot is pinned and it becomes final, version one. That's what gets invoiced.", "[+2]",
 "C: If fraud flags events in it, it becomes dirty.", "[+2]",
 "C: And a re-run makes it final again, as the next version, with an adjustment sent.", P,
 "C: It can loop: another invalidation, another version. It never goes back to open, and it's never edited."])

push("Fraud invalidates an event from seven months ago.")
S(plain("Challenge 5 of 6 · one level deeper", "A contract, not a mechanism", cards(
  ("amb", "Past the raw retention", "Events are kept six months; the dispute window is 90 days. Older invalidations are refused, and the refusal is logged."),
  ("grn", "Inside the window", "Any hour, any number of versions; the adjustment is always against what was invoiced."),
  ("", "Who may do it", "Only the fraud system, with a rule version on every invalidation; the manifest pins the list."), cols=3)), [
 P, "C: Seven months is past the raw retention. Events are kept six months and the dispute window is ninety days, so an older invalidation is refused, and the refusal is logged. That's a contract, not a mechanism, and I'd say so.", P,
 "C: Inside the window: any hour, any number of versions, and the adjustment is always computed against what was actually invoiced.", P,
 "C: And only the fraud system may invalidate, with a rule version on every record, so a manifest can say which rules a version used."])

say_slide([
  "Nothing billed is ever edited: a correction is the hour re-run as a new version.",
  "The difference from what was invoiced becomes an adjustment line.",
  "One path for fraud, late events and rate-card fixes; every invoice matches a stored version."], [
 P, "V: If asked, I'd say: nothing billed is ever edited. A correction re-runs the hour as a new version, with a manifest that pins the new invalidation list.", P,
 "V: The difference from what was invoiced becomes an adjustment line on the next invoice.", P,
 "V: The same path carries fraud, events past the cutoff and rate-card fixes, so every invoice still matches a stored version.", "[pause: 1.0]",
 "N: That fix creates the last question. Every part can now be right. How would you know when one of them isn't?"])

# ───────── Challenge 6 · a wrong number nobody notices ─────────
challenge(6, T, "“Your numbers are 3 % high”", "An advertiser says our clicks are three percent higher than their own logs. What do you do, and how would you have known first?",
          ["N: Challenge six is observability, and in this question it's about a wrong number, not a down server."])

stage("Challenge 6 of 6 · the case", "A units typo, three days of green", "seq-c6-case", [
 "C: The case.", P,
 "C: Monday at nine, a config push sets the dedup lifetime to ten seconds instead of ten minutes. A units typo.", P,
 "C: Retries that arrive more than ten seconds apart now count twice on the live path.", P,
 "C: Lag, CPU and errors: all normal. Nothing watches the ratio of clicks to impressions.", P,
 "C: On Wednesday, Monday's final hours are right, because the billing run deduplicates the whole hour. One codebase, two dedup windows: exactly the gap from challenge one's push.", P,
 "C: On Thursday an advertiser compares their screenshots with their logs, and calls. Every system was healthy. One number was wrong for three days."],
 q=True, red=True, cap="Challenge 6 case: a config typo doubles retries on the live path; every health metric stays green")

mech_slide(6, T, "Checks on the numbers", pid("S1") + ", checked, not assumed",
           "Conservation at every hop; live against final for every closed hour; canary events with known IDs; a trail from every invoice line to its event IDs.",
           "A wrong number that every health metric calls healthy.",
           "Canary traffic; an hourly comparison job; storage for manifests.", [
 "C: The mechanism: checks on the numbers themselves.", P,
 f"C: It protects {ps('S1')}, checked rather than assumed.", P,
 "C: Conservation at every hop. Live against final for every closed hour. Canary events with known IDs. And a trail from every invoice line to its event IDs.", P,
 "C: It rules out a wrong number that every health metric calls healthy.", P,
 "C: It costs canary traffic, an hourly comparison job, and storage for manifests."], part="Mechanism")

zoom("Challenge 6 of 6 · the fix", "A reconciler that checks numbers, not machines", "recon-fix", rejl(*ST.rej(6)), [
 "C: The fix is a component in the billing job, because that's where the final number is known.", P,
 "C: The reconciler.", P,
 "C: Rejected: lag and CPU dashboards. They stay green while the pipeline counts wrong. Only checks on the numbers see a wrong number."], cap="C4 component zoom: the reconciler inside the billing job")

S(plain("Challenge 6 of 6 · the fix, one level down", "Three checks on the numbers, and a trail for every line", cards(
  ("grn", "Conservation per hop", "Per minute: accepted = appended = landed − duplicates."),
  ("grn", "Live against final", "Every closed hour, per campaign: alert above 0.5 %."),
  ("grn", "Canaries", "Events with known IDs every minute: exactly once in both."), cols=3) +
  strip(("whyb", "Answering the advertiser", "Invoice line → hour version → manifest → the event IDs, exportable for their line."), cols="one")), [
 "C: One level down, three checks on the numbers themselves.", P,
 "C: Conservation at every hop, per minute: accepted equals appended equals landed, minus duplicates.", P,
 "C: Live against final for every closed hour, alerting above half a percent. That one would have fired on Wednesday, two days before the call.", P,
 "C: And canary events with known IDs every minute, each expected exactly once in the live store and in the final hour.", P,
 "C: And to answer the advertiser: the invoice line points to an hour version, the version to its manifest, the manifest to the event IDs. We can export the IDs behind their line and compare."])

S(plain("Challenge 6 of 6 · reading the signals", "Symptoms in pairs: what each one means", table(["Symptom", "Paired with", "Means"], [
  ["Live clicks up 3 %", "final for the same hour flat", "duplicates on the live path"],
  ["Live and final both up", "impressions up too", "real traffic"],
  ["Accepted above landed", "log lag flat", "the lake loader is losing files"],
  ["A canary seen twice", "—", "a duplicate path, wherever it is"],
  ["Clamped share above 0.1 %", "one SDK version", "a client clock bug"]], "bt sm")), [
 "C: Read symptoms in pairs; a number alone is not a diagnosis.", P,
 "C: Live up three percent, final flat: duplicates on the live path. Our case.", P,
 "C: Both up, impressions too: real traffic.", P,
 "C: Accepted above landed, lag flat: the lake loader is losing files.", P,
 "C: A canary seen twice: a duplicate path.", P,
 "C: A clamped share above a tenth of a percent from one SDK version: a client clock bug. The flag from challenge three."])

push("And if the reconciler itself is wrong?")
S(plain("Challenge 6 of 6 · one level deeper", "Check the checker", cards(
  ("grn", "Canaries check the checker", "A known number of canaries a minute: the reconciler must count exactly that many, or it pages about itself."),
  ("amb", "Silence is a failure", "No comparison for 15 minutes pages: an alert that cannot fire is not an alert."), cols=2)), [
 P, "C: The canaries check the checker. A known number of them a minute, so the reconciler must count exactly that many, or it pages about itself.", P,
 "C: And silence is a failure. If no comparison has run for fifteen minutes, that pages too. An alert that cannot fire is not an alert."])

say_slide([
  "Answer with the event IDs behind the line: invoice line → version → manifest → events.",
  "Conservation at every hop; live against final every hour, above 0.5 % pages.",
  "Canaries with a known count, so a wrong number pages while every system is healthy."], [
 P, "V: If asked, I'd say: I'd answer the advertiser with the event IDs behind their line: invoice line, hour version, manifest, events.", P,
 "V: And I'd want to have seen it first: conservation at every hop, and live against final every hour, paging above half a percent.", P,
 "V: And canary events whose count I know, so a wrong number pages even when every system is healthy.", "[pause: 1.0]"])
