from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: every major number as a causal chain ─────────────────────────
chapter(2, "Estimates", 1, "Seven numbers, each one ending in a decision", [
 "C: Numbers next. For each one I'll say what it's compared with, what the obvious design is, how that design breaks at this number, and what it forces. Seven numbers, all from the scale line, all illustrative, not any company's real figures."])

estimate("Estimates · 1 of 7 · what sits one call away", "1.7 M internal comments behind the largest agency's portals",
  "60 k shared tasks × 40 comments × 70% internal = <b>1.7 M</b> comments · 60 k × (15 − 2 shared) fields = <b>780 k</b> internal values",
  pid("S1") + ": <b>zero</b>, on every channel, including what the API returns but the page doesn't show",
  "Add guests to the internal project and hide tabs in the UI: <b>every one</b> of them one API call away",
  "A <b>server-side projection</b>, deny by default, and a <b>separate guest principal</b> that no internal endpoint accepts",
  ["V1", "C1", "R2"], [
 "C: The first number is what's at stake.", P,
 "C: The largest agency has sixty thousand shared tasks. With about forty comments a task, seventy percent of them internal, that's one point seven million internal comments. And with fifteen custom fields a task, two of them shared, seven hundred and eighty thousand internal field values.", P,
 f"C: The threshold isn't capacity, it's {ps('S1')}: zero. And zero includes what an API returns that the page doesn't display.", P,
 "C: So the naive design, add the client as a guest on the internal project and hide the tabs, puts every one of those one API call away from a curious client with browser developer tools.", P,
 "C: It forces a projection on the server, deny by default, and a guest principal that no internal endpoint accepts at all.", P,
 "C: V1 starts with the guest principal; challenge one adds the projection; and it's the number that breaks runner-up R2."],
 ref="E-leak")

estimate("Estimates · 2 of 7 · a copy", "350 copies a second; 60 k rewrites for one unshared field",
  "180 M shared changes ÷ 2.6 M s ≈ 70/s, × 5 at peak = <b>350/s</b> dual writes · unshare one field on 60 k tasks = <b>60 k rewrites</b> · 0.01% failed copies <i>(illustrative)</i> ≈ <b>18 k</b> drifted objects a month",
  pid("S1") + ": a drifted copy is either stale, or it still holds a field the agency has unshared",
  "A separate portal database fed by copying shared fields on each write",
  "<b>Project on read</b> from the one canonical object; a share policy changes with one row",
  ["R1", "C1"], [
 "C: Second: what if we copy the shared data somewhere safe?", P,
 "C: A hundred and eighty million changes a month on shared tasks is about seventy a second; five times that at peak, three hundred and fifty copies a second. If the agency unshares one field across its biggest portal, that's sixty thousand rewrites. And if one copy in ten thousand fails, illustratively, that's eighteen thousand drifted objects a month.", P,
 f"C: The threshold, again, is {ps('S1')}. A drifted copy is either stale, which is a support ticket, or it still holds a field the agency has just unshared, which is a leak.", P,
 "C: The naive design is a portal database fed by copying.", P,
 "C: It forces projection on read: the canonical object stays the only truth, and a policy change is one row.", P,
 "C: That's runner-up R1, and challenge one."],
 ref="E-copy")

estimate("Estimates · 3 of 7 · the version race", "About 5,000 approvals a day could land on the wrong version",
  "3 M approvals × 2.5 versions = <b>7.5 M</b> versions a month; 2% arrive while the client reviews the previous one <i>(illustrative)</i> ≈ <b>150 k</b> a month ≈ <b>5,000 a day</b>",
  pid("S2") + ": <b>zero</b> approvals recorded against a version the client did not see",
  "<code>approved = true</code> on the task, or “approve the latest version”",
  "Approval as <b>compare-and-set</b> on the version's content hash; versions immutable; an <b>append-only</b> ledger",
  ["C2", "R3"], [
 "C: Third, a contention estimate, because approvals are a race.", P,
 "C: Three million approvals a month, about two and a half versions per deliverable: seven and a half million versions. If two percent of new versions arrive while the client is reviewing the previous one, illustratively, that's a hundred and fifty thousand a month. About five thousand a day.", P,
 f"C: The threshold is {ps('S2')}: zero approvals recorded against a version the client didn't see.", P,
 "C: The naive design is a flag on the task, approved equals true, or an endpoint that approves the latest version. Both quietly approve whatever the deliverable has become.", P,
 "C: It forces compare-and-set: the click carries the hash of what was on screen, and the write succeeds only if that's still current. Versions are immutable, and the ledger is append-only.", P,
 "C: Challenge two, and runner-up R3."],
 ref="E-race", kind="contention")

estimate("Estimates · 4 of 7 · removal", "A token lifetime is about 1,000 guest-hours a day of access after removal",
  "2 M guests × 3% leave a month ≈ <b>60 k</b> ≈ <b>2,000 a day</b> · a 1-hour session token leaves ≈ <b>30 min</b> on average ≈ <b>1,000 guest-hours a day</b>",
  pid("S3") + ": within <b>5 s</b>, open pages included",
  "Let the session token expire: removal becomes a waiting game",
  "A <b>guest epoch</b> per membership, bumped on removal, <b>pushed</b> on a priority lane and <b>checked</b> on every request and frame",
  ["C3"], [
 "C: Fourth, removal.", P,
 "C: Two million guests; if three percent leave their company each month, that's sixty thousand removals, two thousand a day. With a one-hour session token, the average removed guest keeps access for about thirty minutes: a thousand guest-hours a day of access the agency believes it revoked.", P,
 f"C: The threshold is {ps('S3')}: five seconds, open pages included.", P,
 "C: The naive design waits for the token to expire.", P,
 "C: It forces an epoch on each membership: removal bumps it, the change is pushed on a lane ahead of data, and every request and every frame checks it.", P,
 "C: Challenge three."],
 ref="E-revoke")

estimate("Estimates · 5 of 7 · files", "Files are most of the bytes: 2.5 Gbit/s up, 7.5 down",
  "160 TB ÷ 2.6 M s ≈ 62 MB/s, × 5 at peak ≈ 310 MB/s ≈ <b>2.5 Gbit/s</b> up; downloads about 3 × ≈ <b>7.5 Gbit/s</b>",
  "One API node passes about <b>1 Gbit/s</b> of useful bytes <i>(illustrative)</i>",
  "Stream files through the portal API: about <b>10 nodes</b> doing nothing but copying bytes, and a scan inline",
  "<b>Pre-signed URLs</b> straight to a <b>regional bucket</b>; a <b>quarantine</b> until scanned",
  ["C4"], [
 "C: Fifth, files.", P,
 "C: A hundred and sixty terabytes a month is sixty-two megabytes a second on average; five times that at peak is three hundred and ten megabytes a second, two and a half gigabits, up. Downloads, about three times that: seven and a half gigabits.", P,
 "C: One API node passes roughly a gigabit a second of useful bytes, illustrative.", P,
 "C: So streaming files through the portal API costs about ten nodes that do nothing but copy bytes, and a virus scan sitting inside the request.", P,
 "C: It forces pre-signed URLs straight to a bucket in the agency's region, and a quarantine until each file is scanned.", P,
 "C: Challenge four."],
 ref="E-files")

estimate("Estimates · 6 of 7 · silence", "245 frames a second that only say “the agency is busy”",
  "350 shared-task changes/s at peak × <b>70%</b> internal-only (a private field, an internal comment) = <b>245/s</b> · × ~3 open client sessions ≈ <b>735 frames/s</b>",
  pid("S1") + " includes metadata: a moved <code>updated_at</code> tells the client someone is working on their task",
  "Diff the canonical row and push; stamp <code>updated_at</code> on every write",
  "<b>Project, then hash</b>: push only when the projected object changes; a <b>projected</b> <code>changed_at</code>",
  ["C5"], [
 "C: Sixth, a quieter leak.", P,
 "C: Of the three hundred and fifty changes a second on shared tasks at peak, about seventy percent touch only internal things: a private field, an internal comment. Two hundred and forty-five a second. With about three client sessions open per portal, seven hundred and thirty-five frames a second.", P,
 f"C: The threshold is still {ps('S1')}, because it covers metadata. A timestamp that moves tells the client that someone at the agency is working on their task, at nine on a Monday, or isn't.", P,
 "C: The naive design diffs the canonical row and pushes, and stamps updated at on every write.", P,
 "C: It forces project, then hash: compute what the client would see, and push only if that changed. The client gets a projected changed at that moves only when their view does.", P,
 "C: Challenge five."],
 ref="E-silence")

estimate("Estimates · 7 of 7 · the freshness budget", "Five seconds, stage by stage, with room to coalesce",
  "5,000 − 50 commit − 500 change capture − 300 projector − 50 broker − 200 socket − 100 render = <b>3,800 ms</b> spare",
  pid("L1") + ": a shared change on an open portal within <b>5 s</b>, p95",
  "Poll every 5 s: 100 k sessions = <b>20 k requests/s</b>, and the wait alone averages 2.5 s",
  "<b>Push</b> on an open socket; the spare buys a <b>2 s coalescing window</b> per portal",
  ["V1", "C5"], [
 "C: The last number is a derived budget.", P,
 "C: Start from five seconds. The commit, fifty milliseconds. Change capture to the log, five hundred. The projector, three hundred. The broker, fifty. The socket to a laptop or a phone, two hundred. Render, a hundred. Three point eight seconds are spare.", P,
 f"C: The threshold is the requirement: {ps('L1')}.", P,
 "C: The naive design polls every five seconds: a hundred thousand sessions is twenty thousand requests a second, and the wait alone averages two and a half seconds of the five.", P,
 "C: So it's a push on a socket that's already open, and the spare buys something useful: a two-second window per portal to coalesce bursts into one frame.", P,
 "C: V1 polls anyway, because it's simple; challenge five is where the push arrives."],
 ref="E-budget", kind="budget")

S(dia("Estimates · the budget as one bar", "Five seconds, stage by stage, with the spare named", "budget", chip=chips("initial target", "p95"),
      cap="The freshness budget for a shared change: 550 + 300 + 350 = 1,200 ms of 5,000; 3,800 ms spare"), [
 "C: The same budget as one bar, grouped: five hundred and fifty from the commit through change capture, three hundred in the projector, three hundred and fifty from the broker to the screen, and three point eight seconds spare."])

S(plain("Estimates · summary", "Eight numbers and the decision each one made", table(["Number", "Arithmetic", "Decision it forced"], [
  ["<b>1.7 M comments</b>", "60 k × 40 × 70%", "projection, deny by default; guest principal"],
  ["<b>350/s · 60 k</b>", "180 M ÷ 2.6 M s × 5; one field unshared", "project on read, never a copy"],
  ["<b>5,000 a day</b>", "7.5 M versions × 2%", "compare-and-set on the hash; append-only ledger"],
  ["<b>1,000 guest-hours</b>", "2,000 a day × 30 min", "guest epoch, pushed and checked"],
  ["<b>2.5 · 7.5 Gbit/s</b>", "160 TB ÷ 2.6 M s × 5", "pre-signed URLs; quarantine"],
  ["<b>245 frames/s</b>", "350/s × 70% internal-only", "project, then hash; projected changed_at"],
  ["<b>75 GB in 7 years</b>", "250 M receipts × 300 B", "the ledger is small; immutability is the hard part"]], "bt xs mx")), [
 "C: On one slide, as I'd leave it on the whiteboard.", P,
 "C: One point seven million internal comments: a projection, deny by default, and a guest principal.", P,
 "C: Three hundred and fifty copies a second: project on read, never a copy.", P,
 "C: Five thousand races a day: compare-and-set on the hash, and an append-only ledger.", P,
 "C: A thousand guest-hours a day: a guest epoch, pushed and checked.", P,
 "C: Two and a half and seven and a half gigabits: pre-signed URLs and a quarantine.", P,
 "C: Two hundred and forty-five frames a second of pure signal: project, then hash.", P,
 "C: And one I haven't said: two hundred and fifty million receipts at about three hundred bytes is seventy-five gigabytes over seven years. Small. The hard part of the ledger is that nobody can change it, not its size.",
 "N: Every row ends in a decision, not a number. That's what is graded in this chapter."])
