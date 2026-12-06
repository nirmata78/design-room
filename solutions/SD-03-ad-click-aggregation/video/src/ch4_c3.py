from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 6

# ───────── Challenge 3 · late events, skewed clocks, watermarks ─────────
challenge(3, T, "Yesterday's events at 6 a.m.", "A phone was offline overnight. Three hundred impressions from Tuesday evening arrive on Wednesday at six. Another phone says it's 2031. Which hour gets billed, and what does your dashboard do?",
          ["N: Challenge three: time. Which clock decides the hour an event is billed in, and how does a job decide that an hour is finished? Primer B is the vocabulary."])

stage("Challenge 3 of 6 · the case", "A flight, a campaign that ended, and a clock in 2031", "seq-c3-case", [
 "C: The case, as a sequence.", P,
 "C: Tuesday evening, phone A shows three hundred impressions with no signal. The SDK buffers them.", P,
 "C: At midnight the campaign's flight ends.", P,
 "C: At six on Wednesday the phone reconnects and the three hundred arrive.", P,
 "C: Counted by arrival, they're billed on Wednesday at six: after the campaign ended. That's a dispute, and it's wrong.", P,
 "C: Meanwhile phone B has a broken clock: its impression says the first of January, twenty thirty-one.", P,
 "C: If we trust it, the largest event time the job has seen is now twenty thirty-one.", P,
 "C: And the watermark, the largest time seen minus two minutes, jumps to twenty thirty-one. Every real event from now on is below it: late. One phone has frozen every dashboard."],
 q=True, red=True, cap="Challenge 3 case: an offline phone and a phone with a clock in 2031")

zoom("Challenge 3 of 6 · the break", "Which clock decides the hour?", "late-break", strip(("case", "Naive answer", "“Count them when they arrive.” Or: “use the event's timestamp.”"),
                  ("case", "Break", "Arrival time bills Tuesday in Wednesday. The client's time, trusted blindly, lets one bad clock stall the watermark.")), [
 "C: The live aggregator again. The time assigner is marked.", P,
 "C: Two naive answers, and both are common.", P,
 "C: Count them when they arrive, or just use the event's own timestamp.", P,
 "C: Arrival time bills Tuesday's impressions on Wednesday. The client's time, trusted blindly, lets one broken clock stall the watermark for everyone."], q=True, red=True, cap="C4 component zoom: the time assigner")

S(plain("Challenge 3 of 6 · the three clocks again", "Which clock is for what", table(["Clock", "Says", "Trust", "Used for"], [
  ["<b>client time</b>", "when it happened", "low: a device's clock, maybe wrong", "<b>the hour</b>, once checked"],
  ["<b>server time</b>", "when we received it", "high: our clock, NTP-synced", "<b>the check</b>, and the fallback"],
  ["processing time", "when the job saw it", "irrelevant: changes on every replay", "never for counting"]], "bt sm") +
  line("Event time = the client's time, if it is plausible next to the server's time; otherwise the server's time, flagged.", "a")), [
 "C: The three clocks from primer B, now with a job each.", P,
 "C: Client time says when it happened. The only one that can put Tuesday's impressions in Tuesday. But it's a device's clock, and it can be wrong, or lied about.", P,
 "C: Server time says when we received it. It's our clock, synchronised, so we trust it. It can't say when the event happened, but it can say what's plausible: nothing happens after it was received, and nothing a phone buffered is older than the buffer.", P,
 "C: Processing time: when the job saw it. It changes on every replay. Never for counting.", P,
 "C: So the rule: the event time is the client's time if it's plausible next to the server's time. Otherwise it's the server's time, and the event is flagged."])

S(dia("Challenge 3 of 6 · the clamp rule", "Plausible means: within 72 hours before, 5 minutes after", "clamp",
      cap="The client's time is accepted inside [server − 72 h, server + 5 min]; outside, the server's time is used and the event is flagged"), [
 "C: The rule as a picture, around one server time: Wednesday at six.", P,
 "C: The green band is what's plausible: from seventy-two hours before the server time, to five minutes after. A client time inside it is accepted as the event time.", P,
 "C: Phone A: Tuesday at twenty-one ten. Inside the band. Its event time is Tuesday evening, and it's billed in Tuesday's hour.", P,
 "C: Phone B: twenty thirty-one. Outside. Its event time becomes the server time, and the event is flagged as clamped.", P,
 "C: And an event five days old: outside on the other side, also clamped to the server time and flagged.", P,
 "C: Why those bounds? Seventy-two hours back because the SDK keeps its offline buffer for three days and drops anything older. Only five minutes ahead, because the future is the dangerous side: a time in the future drags the watermark forward and makes every real event late. A time in the past only makes one event late."])

mech_slide(3, T, "Event time, clamped, with watermarks", pid("S2") + " and, with early firings, " + pid("L2"),
           "Count by the event's time, clamped against the server's. Each source's watermark is its latest event time − 2 min; an operator's is the minimum over its inputs; a window fires early, on time when the watermark passes, late within 1 h.",
           "A late or replayed event landing in the hour it arrived; one bad clock stalling everyone.",
           "Waiting; state for open windows; a cutoff after which a late event becomes a correction.", [
 "C: The mechanism: event time, clamped, with watermarks.", P, f"C: It protects {ps('S2')}, and with early firings, {ps('L2')}.", P,
 "C: Count by the event's own time, clamped against the server's. Each source subtask's watermark is the latest event time it has seen, minus two minutes. An operator with several inputs takes the minimum of their watermarks, because it can only be as sure as its least sure input. A window fires early, on time when the watermark passes its end, and late within an hour.", P,
 "C: It rules out a late or replayed event landing in the hour it happened to arrive in, and one bad clock stalling everyone.", P,
 "C: It costs waiting, state for every window still open, and a cutoff. After the cutoff, a late event becomes a correction, not a count."], part="Mechanism")

stage("Mechanism 3 · at protocol level", "A watermark, then early, on-time and late results", "seq-watermark", [
 "C: At protocol level: one window, ad seventy-seven, the minute starting at fourteen hundred, fed by two partitions.", P,
 "C: Partition one delivers an impression with event time fourteen hundred and fifty-eight seconds.", P,
 "C: Partition two, one at fourteen-oh-one thirty.", P,
 "C: The watermark is the minimum over the partitions of the latest time minus two minutes: partition one's, thirteen fifty-eight fifty-eight. The minute is still open.", P,
 "C: But the dashboard shouldn't wait, so the window fires early: twelve hundred and twelve, version one.", "[+2]",
 "C: Later events arrive, from both partitions.", P,
 "C: Now the slower partition's latest is fourteen-oh-three-oh-five, so the watermark is fourteen-oh-one-oh-five. It has passed the end of the minute.", P,
 "C: So the on-time result fires: thirteen eighteen, version two. It replaces version one; it doesn't add to it.", P,
 "C: Then a late event for that minute, event time fourteen hundred and forty, within the allowed hour.", P,
 "C: Version three, thirteen nineteen. No lock and no wall clock: event times, a minimum, and a version."],
 cap="One window fed by two partitions: versions 1, 2 and 3 of one minute")

zoom("Challenge 3 of 6 · the fix", "Event time, clamped; a watermark for the dashboard", "late-fix", strip(("fixb", "Mechanism", "Event time = client time if within [server − 72 h, server + 5 min]; else server time, clamped = true. Watermark = min over inputs of latest − 2 min; 1 h of allowed lateness."),
                  ("whyb", "Covers, and does not", "Late and skewed events up to the bill's cutoff. After it, a new version of the hour: challenge 5.")) + rejl(*ST.rej(3)), [
 "C: The fix, one level down.", P, "C: The time assigner.", P, "C: And the window counter.", P,
 "C: The event time is the client's time inside the band, otherwise the server's time with the clamped flag set. The watermark is the minimum over inputs of the latest event time minus two minutes, and a minute window accepts an hour of lateness after that.", P,
 "C: It covers late and skewed events up to the bill's cutoff. After the cutoff, an event changes a closed hour, and that's challenge five.", P,
 "C: Rejected: processing-time windows. They bill a phone's Tuesday evening in Wednesday's six o'clock hour, and a replay moves every event to the hour of the replay."], cap="C4 component zoom: the time assigner and the window counter")

S(plain("Challenge 3 of 6 · the rule, as pseudocode", "Clamp, then let the slowest input set the pace",
  pseudo("event_time(e):\n    lo = e.server_ts - 72h\n    hi = e.server_ts + 5min\n    if lo <= e.client_ts <= hi:\n        return e.client_ts, clamped=false\n    return e.server_ts, clamped=true\n\nwatermark(source) = max_event_time - 2min\nwatermark(op) = min(watermark(input) for input)\n    # an input idle 30 s is left out", hl=(4, 6, 9))), [
 "C: As pseudocode, the key lines marked.",
 "C: Line four: the client's time is used only inside the band. Line six: otherwise the server's time, and the flag. That flag is a column, and a metric: challenge six alerts on it.",
 "C: Line nine: an operator's watermark is the minimum over its inputs. The comment under it is the push that's coming."])

stage("Challenge 3 of 6 · the ERD delta", "events gets the decided time", "erd-c3", [
 "C: The data model needs the decision, not just the evidence.", P,
 "C: Event time, the hour it's billed in, and clamped, the flag. The client and server times stay: the raw evidence, so an auditor can re-check the rule. The lake is partitioned by event time, the decided one."],
 cap="ERD delta, challenge 3: events.event_time and events.clamped")

S(dia("Challenge 3 of 6 · three horizons", "How long each path waits, and what happens after", "horizons",
      cap="Three lateness horizons: 2 minutes, 1 hour, 48 hours; after that, a new version"), [
 "C: Put together, three horizons, from estimate six.", P,
 "C: Two minutes: the watermark's bound. The live minute's on-time result.", P,
 "C: One hour: the live path's allowed lateness. After it, late events no longer change the dashboard.", P,
 "C: Forty-eight hours: the bill's cutoff. The hour is read from a snapshot and billed as version one. By estimate six, that catches ninety-nine point nine nine percent. An initial target, to be measured.", P,
 "C: And anything later: a new version of the hour, and an adjustment line. That's challenge five's machinery."])

zoom("Challenge 3 of 6 · the bill's half", "The bill waits for the hour to be complete", "close-fix", strip(("fixb", "At H + 48 h", "The hour closer pins a snapshot of hour H's partition: every file landed so far, late ones included, because the lake is partitioned by event time."),
                  ("whyb", "Why 48 hours", "An initial target, to measure: if 99.99 % of events arrive within 36 h, the rest become version 2 at the cost of one adjustment.")), [
 "C: The bill's side of this, inside the billing job.", P,
 "C: The hour closer.", P,
 "C: At forty-eight hours it pins a snapshot of that hour's partition: every file landed so far, the late ones included, because the lake is partitioned by event time, not by arrival. The run reads exactly that snapshot, and nothing that lands later.", P,
 "C: Why forty-eight hours: it's an initial target, to be measured. If ninety-nine point nine nine percent arrive within thirty-six hours, the rest become a version two, at the cost of one adjustment."], cap="C4 component zoom: the billing job's hour closer")

push("One partition goes quiet for an hour. And separately, a bad SDK release sends every clock a day off.")
stage("Challenge 3 of 6 · a quiet partition", "The minimum waits for the slowest input", "seq-idle", [
 "C: The quiet partition first. The watermark is a minimum, and a minimum waits for the slowest input.", P,
 "C: Partition seventeen keeps flowing: event time fourteen-oh-three-oh-five.", P,
 "C: Partition eighteen has had no traffic since fourteen hundred and forty seconds. A small region's night.", P,
 "C: The minimum is partition eighteen's: thirteen fifty-eight forty. Stuck. Every window waits, and the dashboard shows only early firings.", P,
 "C: So after thirty seconds of silence, partition eighteen is marked idle and left out of the minimum.", P,
 "C: The watermark moves to fourteen-oh-one-oh-five, and minute fourteen hundred fires.", P,
 "C: When partition eighteen gets an event again, it rejoins the minimum. Its late events, if any, are within the allowed hour."],
 cap="An idle partition is left out of the watermark's minimum after 30 seconds")

S(plain("Challenge 3 of 6 · a bad SDK clock", "Clamped, flagged, and found in minutes", cards(
  ("amb", "Clamped", "A day ahead is outside the band: those events take the server time. They may land an hour or a day early in the bill's eyes, but they cannot move the watermark."),
  ("grn", "Measured", "The clamped share is a metric, by SDK version. Above 0.1 % it pages, so a bad release is found in minutes, not at the invoice."),
  ("red", "Honest limit", "An event past the cutoff does change a closed hour: version 2 and an adjustment, never a silent edit."), cols=3)), [
 "C: The bad SDK release.", P,
 "C: A day ahead is outside the band, so those events take the server time. They can't move the watermark: the band was built for exactly this.", P,
 "C: And the clamped share is a metric, broken down by SDK version. Above a tenth of a percent it pages, so the release is found in minutes.", P,
 "C: The honest limit: an event past the cutoff does change a closed hour. It becomes version two and an adjustment, never a silent edit."])

say_slide([
  "The event's own time decides its hour, clamped to 72 h before and 5 min after the server's.",
  "The watermark is the minimum over inputs of latest − 2 min; idle inputs leave after 30 s.",
  "Live waits 2 min and accepts 1 h of lateness; the bill closes at 48 h; later is a new version."], [
 P, "V: If asked, I'd say: the event's own time decides its hour, clamped against the server's time, seventy-two hours back and five minutes ahead, so a broken or hostile clock can't move it far, and can never drag the watermark into the future.", P,
 "V: The watermark is the minimum over inputs of the latest event time minus two minutes, and an idle input is left out after thirty seconds.", P,
 "V: The dashboard fires early, waits two minutes for on-time, and accepts an hour of lateness. The bill closes at forty-eight hours from a snapshot, and anything later becomes a new version.", "[pause: 1.0]",
 "N: That fix creates the next question: the windows are keyed by ad. What if one ad is the whole stream?"])
