from dsl import *
P = "[+]"

# ───────────────────────── 2 · back-of-the-envelope: two deciding numbers, derived; the rest in one table (spec 3.1) ─────────────────────────
chapter(2, "Estimates", 1, "Two numbers decide this design; the rest get one line", [
 "C: Numbers next. In a real round I have time to work out one or two numbers carefully, so I pick the two that decide the shape of the design. Here they're the size of a workspace against a device, and the peak number of sessions against one server. Below both lines, a much simpler design is right; above them, it's the design in this video. I'll derive those two step by step, and give every other number one line. All of them are illustrative."])

# ── deciding number 1: objects per workspace against one device ──
derive("Estimates · deciding number 1 of 2", "Does a workspace fit on a device?", [
  (r"N_{ws}", "5 × 10⁶ objects", "scale line: the largest workspace"),
  (r"s", "≈ 1 KB per object", "a task and its fields (illustrative)"),
  (r"N_{m}", "20 projects × 2,000 tasks", "clarifying question 1: what a member opens"),
  (r"B", "10 Mbit/s", "a phone on a mobile link (illustrative)")], [
  (r"S_{ws} = N_{ws}\, s = 5\times10^{6} \times 1\,\mathrm{KB} \approx 5\,\mathrm{GB}", "the workspace, on one device"),
  (r"t_{ws} = \frac{8\,S_{ws}}{B} = \frac{4\times10^{10}\,\mathrm{bit}}{10^{7}\,\mathrm{bit/s}} \approx 67\,\mathrm{min}", "before the first screen"),
  (r"S_{m} = N_{m}\, s = 4\times10^{4} \times 1\,\mathrm{KB} = 40\,\mathrm{MB}", "what a member opens: about 32 s"),
  (r"N^{*} = \frac{t^{*} B}{8\,s} = \frac{40\,\mathrm{s} \times 10^{7}}{8\times10^{3}} = 5\times10^{4}", "the line: whole workspace below")], [
 "C: The first deciding number: does a workspace fit on a device? What I'm given, each from the scale line or a clarifying answer.", P,
 "C: N w s, the largest workspace: five million objects.", P,
 "C: s, about a kilobyte per object: a task and its fields. Illustrative.", P,
 "C: N m, what a member actually opens: about twenty projects of two thousand tasks.", P,
 "C: And B, a phone on a mobile link: ten megabits a second, also illustrative.", P,
 "C: Equation one: the whole workspace is N w s times s, five million kilobytes: about five gigabytes on one device.", P,
 "C: Equation two: how long that takes to download. Eight bits a byte, so forty billion bits over ten million bits a second: about four thousand seconds, sixty-seven minutes before the first screen.", P,
 "C: Equation three: the member's working set instead. Forty thousand objects, forty megabytes: about thirty-two seconds the first time, then only changes.", P,
 "C: And equation four turns it around: if I accept about forty seconds for a first full download, t star, the largest workspace I can ship whole is t star times B over the size of one object in bits: about fifty thousand objects. That's the line I'll come back to in chapter five."],
 ref="E-store")

estimate("Estimates · deciding number 1 of 2", "A workspace is 25 × a phone's budget: sync what the member opens",
  "<b>5 GB</b> and <b>67 min</b> for the workspace; <b>40 MB</b> and 32 s for a member's working set; the line at <b>N* ≈ 50 k objects</b>",
  "A phone app's local store is comfortable at about <b>200 MB</b>, and a first screen within a minute <i>(illustrative)</i>",
  "Replicate the whole workspace to every device: <b>25 ×</b> the budget, an hour before the first screen",
  "<b>Partial sync by declarative projections</b>: a device holds what its member opens; search runs on the server. Below <b>50 k objects</b>, the whole workspace (chapter 5)",
  ["V1", "ch5"], [
 "C: As a causal chain, briefly, because the derivation is on the previous slide.", P,
 "C: Five gigabytes and an hour, against forty megabytes and half a minute.", P,
 "C: A phone's store is comfortable around two hundred megabytes.", P,
 "C: So shipping the workspace is twenty-five times the budget.", P,
 "C: That forces partial sync: a device holds what its member opens, and search runs on the server.", P,
 "C: It shapes V1, and it's half of chapter five's line."],
 ref="E-store", deciding=True)

# ── deciding number 2: peak sessions against one server ──
derive("Estimates · deciding number 2 of 2", "How many servers, and what does each change cost?", [
  (r"C", "2 × 10⁶ open sessions", "scale line: Monday 9 a.m."),
  (r"\lambda_w", "5 × 10⁴ writes/s", "scale line: the peak"),
  (r"h", "≈ 8 sessions hold a changed object", "a team on one board (illustrative)"),
  (r"H", "≈ 5,000 objects held per session", "a few open views (illustrative)")], [
  (r"n = \frac{C}{5\times10^{4}\ \mathrm{sockets/server}} = \frac{2\times10^{6}}{5\times10^{4}} = 40", "servers: a change must find its one"),
  (r"\lambda_d = \lambda_w\, h = 5\times10^{4} \times 8 = 4\times10^{5}\,/\mathrm{s}", "deliveries, each a decision"),
  (r"\frac{\lambda_d}{10^{4}\ \mathrm{queries/s\ per\ shard}} = 40\ \mathrm{shards}", "if each re-ran a query"),
  (r"M = C\,H \times 16\,\mathrm{B} = 160\,\mathrm{GB} \Rightarrow 4\,\mathrm{GB/server}", "held versions, in memory")], [
 "C: The second deciding number: the peak number of sessions. What I'm given.", P,
 "C: C, two million open sessions on Monday at nine, from the scale line.", P,
 "C: Lambda w, fifty thousand writes a second at the same peak.", P,
 "C: h, how many open sessions hold a changed object: about eight, a team looking at the same board. Illustrative.", P,
 "C: And H, about five thousand objects held per session: a few open views.", P,
 "C: Equation one: at about fifty thousand sockets per server, two million sessions is forty servers. So this is a distributed system from day one, and a change has to find the server that holds its readers.", P,
 "C: Equation two: deliveries. Fifty thousand writes a second times eight holders: four hundred thousand a second, and each one is a decision: send the whole object, a patch, a delete, or nothing.", P,
 "C: Equation three: if each of those decisions re-ran the view's query, at about ten thousand projection queries a second per database shard, that's forty shards' worth of reads, on top of the writes.", P,
 "C: Equation four: so the decision has to be made in memory. Each server remembers, for each session, which objects it holds at which version: sixteen bytes per pair. Two million times five thousand times sixteen bytes is a hundred and sixty gigabytes, four gigabytes on each of forty servers. That fits."],
 ref="E-sessions")

estimate("Estimates · deciding number 2 of 2", "40 servers, 400 k decisions a second: decide in memory",
  "<b>40</b> servers; <b>400 k</b> deliveries/s; <b>4 GB</b> of held versions per server",
  "One server: about <b>50 k sockets</b>; one database shard: about <b>10 k projection queries/s</b> <i>(illustrative)</i>",
  "One server that re-queries a view on every change: 2 M sockets on one box, <b>400 k queries/s</b>",
  "<b>Servers that own the log by workspace</b>; after-images matched against <b>held versions in memory</b>, no query per delivery. Below <b>50 k sessions</b>: one server (ch. 5)",
  ["V1", "C2", "ch5"], [
 "C: As a causal chain.", P,
 "C: Forty servers, four hundred thousand decisions a second, four gigabytes of held versions each.", P,
 "C: One server holds about fifty thousand sockets; one shard, about ten thousand projection queries a second.", P,
 "C: So one server that re-queries a view on every change fails twice: on sockets and on reads.", P,
 "C: That forces V1: servers that each own a slice of the log by workspace, after-images instead of queries, and the decision in memory. Challenge two restarts them.", P,
 "C: And fifty thousand sessions is the other half of chapter five's line."],
 ref="E-sessions", deciding=True)

# ── every other number: one line each (also the chapter's summary) ──
brief("Estimates · the other numbers", "One line each: the number, and what it decides", [
  dict(number="2 deciding numbers", calc="5 GB vs 40 MB per device · 2 M sessions ÷ 50 k = 40 servers", decides="partial sync; push after-images, decide in memory", used_in=["V1"]),
  dict(number="4,950 evictions, not 9.9 M", calc="p7 private: 4,950 sessions × 2,000 tasks = 9.9 M; a resync: × 40 MB ≈ 200 GB",
       decides="one eviction per lost scope, ahead of data", used_in=["R2", "C1"], ref="E-revoke"),
  dict(number="~12 → ~1.6 collisions", calc="50 offline edits × 25 % changed in 5 days ≈ 12; × 2 of 15 fields",
       decides="field-level mutators in server order; rebase", used_in=["V1"], ref="E-conflict", kind="contention"),
  dict(number="500 ms → 150 spare", calc="500 − 100 CDC − 50 window − 20 match − 150 socket − 30 apply",
       decides="push on a held socket; no read on the path", used_in=["V1", "R1"], ref="E-budget", kind="budget"),
  dict(number="256 partitions", calc="50 k/s × 1 KB = 50 MB/s ÷ ~1 MB/s ≈ 50; × 5 headroom",
       decides="one topic keyed by workspace; ~6 per server", used_in=["V1"], ref="E-parts"),
  dict(number="250 M rows a restart", calc="50 k sessions × 5 k rows in ~30 s ≈ 8 M rows/s vs ~1 M spare",
       decides="sockets apart from loaders; cursors; a drain", used_in=["C2"], ref="E-reconnect")], [
 "C: Every other number gets one line. In the round I'd say them, not derive them.", P,
 "C: The two deciding numbers, once more.", P,
 "C: Revocation: four thousand nine hundred and fifty evictions by scope, not ten million deletes or two hundred gigabytes of resync. Challenge one.", P,
 "C: Conflicts: of fifty offline edits, about twelve touch a changed object, and one or two the same field. So field-level named mutators, and a rebase.", P,
 "C: The latency budget leaves a hundred and fifty milliseconds spare, if the push goes on an open socket with no database read on the way.", P,
 "C: The log: fifty megabytes a second needs about fifty partitions; two hundred and fifty-six leaves headroom, about six per server.", P,
 "C: And a restart: a server that also loads data sends fifty thousand sessions to reload five thousand rows each, two hundred and fifty million rows. Challenge two.",
 "N: Notice the choice. Two numbers derived carefully, the rest stated with their consequence. Under time pressure, choosing which number to compute is the skill."])
