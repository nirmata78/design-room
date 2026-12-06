from dsl import *
P = "[+]"

title_slide("SD-101 · Staff reference solution", "Universal reporting:<br>permission-aware dashboards",
  ["5 B tasks", "4,000 charts/s peak", "fresh in 5 s", "zero leakage"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D one-oh-one. Design universal reporting: permission-aware dashboards over a work graph, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Charts over everyone's work, inside each viewer's permissions", [
 "C: Dashboards sound like a front-end problem: pick a chart library, run a GROUP BY. In a work-management product they are a security problem and a data problem at the same time, because the same chart must show different numbers to different people, and every number must be right."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL <code>GROUP BY</code> and joins · Kafka topics and consumers · what a cache key is · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>Change capture into a columnar copy</b>: why a column store scans 30 × fewer bytes, and how a database's own log becomes events. Three slides at the end of this chapter; deeper in <code>theory/06-messaging-and-streams.md</code> and <code>theory/03-partitioning-and-storage.md</code>."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL GROUP BY and joins, Kafka topics and consumers, what a cache key is, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: One thing is explained, because the first design and two of the numbers lean on it: change capture into a columnar copy. Three slides at the end of this chapter, before any number uses it. The theory chapters on messaging and on storage go deeper."])

qs("Interviewer · the prompt", "“Design universal reporting: people build their own charts and dashboards over tasks, custom fields, projects and portfolios across their whole organisation, on web, desktop and mobile. Other product teams embed the same charts in their own pages.”", [
 "I: Design universal reporting. People build their own charts and dashboards over tasks, custom fields, projects and portfolios, across their whole organisation, on web, desktop and mobile. And other product teams embed the same charts in their own pages.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One dashboard URL, two correct numbers", "tension",
      chip=chips("same URL", "different scope", "different answer"), cap="One shared dashboard, two viewers, two correct numbers"), [
 "C: Here is the hook, as one picture.",
 "C: Monday at nine, two VPs open the same dashboard URL. VP A is in a private project about an acquisition. VP B is not. A must see two hundred and fourteen overdue tasks. B must see two hundred.",
 "C: Compute that chart once and cache it by its ID, and B is served two hundred and fourteen. Fourteen tasks B may not see, and worse, a group label with the project's name on it.",
 "C: So the whole design is about one rule: every number is computed inside the viewer's permissions, and cached by what the viewer can see."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Some charts”, one freshness for all", "Asks who views what size, how fresh, how private; names what is out"],
  ["<b>Correctness</b>", "Filters in the client; sums per project", "Scope inside the query; a task counted once; the bar equals its list"],
  ["<b>Trade-offs</b>", "Real-time everything", "Freshness tiers by scope size, labelled; what is cached, by which key"],
  ["<b>Depth</b>", "Stops at “Kafka and ClickHouse”", "The scope predicate, the cache key, intervals, epochs"],
  ["<b>Operations</b>", "Latency and uptime", "Leak canaries, change-capture lag, per-org cost guards"]], "bt xs sig") +
  grade("A count is data. So is a group label, and so is the list behind a bar.")), [
 "N: What this question grades.", P,
 "N: Requirements: who looks at how much work, how fresh it must be, and how private.", P,
 "N: Correctness: the viewer's scope inside the query, a task counted once, and a bar that matches the list behind it.", P,
 "N: Trade-offs: freshness by the size of what is charted, and a cache key that knows who is looking.", P,
 "N: Depth: the scope predicate, the cache key, history as intervals, and epochs.", P,
 "N: Operations: how you would know you leaked a number, not just that the service is up.", P,
 "C: And the rule I'll keep all round: a count is data. So is a group label, and so is the list behind a bar."])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>3 B · 1.3 B</b><span>task changes · chart loads a month</span></div>'
  '<div class="tile"><b>5 B tasks</b><span>in the work graph; 2 years charted</span></div>'
  '<div class="tile red"><b>4,000/s</b><span>Monday 9 a.m.; one org of 40 M tasks</span></div></div>' +
  line("Reads, not writes, are the load: 4,000 charts a second, one of them over 40 M tasks.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Three billion task changes and one point three billion chart loads a month. That includes widgets embedded in other pages.", P,
 "C: Five billion tasks in the work graph, and charts reach back two years.", P,
 "C: And the peak: four thousand chart loads a second on Monday at nine, when weekly reviews start in two regions. Inside it, one organisation with forty million tasks and four hundred thousand projects, whose executive dashboard spans all of it.", P,
 "C: So the load is reads, not writes. Four thousand charts a second, and one of them over forty million tasks."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Who looks at how much work?", "PMs chart one project of up to 5,000 tasks. Executives chart the whole organisation: up to 40 M tasks.",
     "Who looks at how much work?", "Product managers chart one project, up to five thousand tasks. Executives chart the whole organisation, up to forty million.",
     "Two regimes, four orders of magnitude apart. I'll keep asking which one a decision is for.")
clar(2, "How fresh must a chart be?", "A PM moves a task: their project chart within 5 s. Org-wide charts may lag 15 s if they say so.",
     "How fresh must a chart be after someone edits a task?", "A PM moves a task: their project chart within five seconds. Org-wide charts can lag fifteen seconds, if they say so.",
     "So freshness is tiered by scope, and staleness is labelled on the chart, not hidden.")
clar(3, "How private is private?", "Private projects and teams. Zero leakage: counts and labels included. Shared dashboards are common.",
     "How strict are the permissions?", "Private projects and private teams exist. Zero leakage, and that includes counts and labels. Dashboards are shared all the time.",
     "That's the crux. Two people on one dashboard see different numbers, by design.")
clar(4, "What about history?", "Burn-up and trend charts over two years: how many open tasks on any past day.",
     "Do charts need history?", "Yes. Burn-up and trend charts over two years: how many tasks were open on any past day.",
     "The current state can't answer that. I'll need a history of changes, and I'll size it.")
clar(5, "Who else uses it?", "Portfolios, goals and project pages embed charts. An assistant is planned later.",
     "Who else will call this, besides the dashboard page?", "Other product teams: portfolios, goals and project pages embed charts. And an assistant is planned later.",
     "Then the contract is a declarative chart spec, and every caller goes through one engine. Otherwise each team re-implements permissions.")

S(plain("Requirements · functional", "Five things the system must do", cards(
  ("", "FR1 · Build", "Author charts over any entity and custom field; arrange dashboards. Full builder on web and desktop."),
  ("grn", "FR2 · View", "Load a dashboard chart by chart, inside the viewer's permissions, on any device."),
  ("amb", "FR3 · Drill down", "Click a bar: the exact tasks behind that number."),
  ("", "FR4 · History", "Burn-up and trends: state on any day of the last two years."),
  ("grn", "FR5 · Embed", "Other teams render widgets from the same spec, through an SDK."), cols=3)), [
 "C: Five functional requirements.", P,
 "C: One, build: author charts over tasks, projects, portfolios and goals, including custom fields, and arrange them into dashboards. The full builder lives on web and desktop.", P,
 "C: Two, view: load a dashboard chart by chart, inside the viewer's permissions, on any device. Mobile views and filters, it doesn't author.", P,
 "C: Three, drill down: click a bar, get exactly the tasks behind that number.", P,
 "C: Four, history: burn-up and trend charts, the state on any day of the last two years.", P,
 "C: Five, embed: other teams render widgets from the same spec, through an SDK."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>800 ms · 2.5 s</b><span>chart p95: project · org-wide</span></div>'
  '<div class="tile blue"><b>5 s · 15 s</b><span>fresh after an edit: project · org</span></div>'
  '<div class="tile"><b>4,000/s</b><span>chart loads at peak; 99.9 % reads</span></div>'
  '<div class="tile red"><b>0 leaks</b><span>counts, labels and lists included</span></div></div>' +
  line("Reporting may degrade; task editing must never slow down because of it.", "a")), [
 "C: The numbers, as initial targets.", P,
 "C: A chart at the ninety-fifth percentile in eight hundred milliseconds for a project, two and a half seconds org-wide.", P,
 "C: Fresh within five seconds of an edit for a project, fifteen org-wide.", P,
 "C: Four thousand chart loads a second at peak, and three nines on reads.", P,
 "C: Zero leaks. Not low: zero, and counts, labels and drill-down lists all count.", P,
 "C: And one constraint from outside: reporting may degrade, but task editing must never slow down because of it."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "No number, label or list reflects a task the viewer cannot see."),
  ("red", pid("S2"), "A bar's number equals the length of its drill-down list; each task counted once."),
  ("grn", pid("L1"), "An edit reaches an open project chart within 5 s, org-wide within 15 s."),
  ("grn", pid("L2"), "The dashboard frame paints at once; each chart arrives on its own."), cols=2)), [
 "C: As properties, so every fix can say which one it protects. Safety first.", P,
 f"V: {ps('S1')}: no number, label or list ever reflects a task the viewer cannot see.", P,
 f"V: {ps('S2')}: a bar's number equals the length of its drill-down list, and each task is counted once.", P,
 f"C: Liveness. {ps('L1')}: an edit reaches an open project chart within five seconds, org-wide within fifteen.", P,
 f"C: {ps('L2')}: the dashboard's frame paints at once, and each chart arrives on its own, so one slow chart never blocks seven fast ones."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "The chart spec and its engine, the analytical copy, permissions in queries, caching, freshness, history, embedding, the assistant's path."),
  ("red", "Out, on purpose", "Task editing itself. Defining the permission model. Scheduled exports. The language model itself.")) +
  line("Exports share the store: they get their own compute pool, so they never slow a dashboard.", "")), [
 P, "C: In scope: the chart spec and the engine that runs it, the analytical copy of the work graph, permissions inside queries, caching, freshness, history, embedding, and the assistant's path into all of it.", P,
 "C: Out, on purpose: task editing, which is the work graph's own system. Defining who can see what, which another team owns; I consume it. Scheduled exports. And the language model itself.", P,
 "C: One of those I'd say aloud: exports read the same store, so they get their own compute pool and can never slow a dashboard."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any boxes inside it, the system in its context.", P,
 "C: The viewer, on web, desktop or mobile, builds and views charts over HTTPS.", P,
 "C: In the middle, the system: universal reporting, one box for now.", P,
 "C: Product surfaces owned by other teams, portfolios, goals, project pages, embed widgets, also over HTTPS.", P,
 "C: The permission service answers who can see what. We call it, synchronously, to resolve a viewer's scope.", P,
 "C: And the work graph, the transactional system of record. We never query it for reports. Its row changes reach us as events, asynchronously. That dashed line is the most important decision on this slide."],
 cap="C4 system context: viewers and product surfaces call in; permissions are resolved; the work graph streams changes")

key("The core", "The core is three things: <em>one chart spec, compiled by one engine</em>; a <em>scan-shaped copy</em> of the work graph fed by change capture; and the <em>viewer's scope inside every query and every cache key</em>.", [
 "V: The core is three things. One chart spec, compiled by one engine. A scan-shaped copy of the work graph, fed by change capture. And the viewer's scope, inside every query and every cache key.", "[pause: 0.8]",
 "N: Notice the candidate settled the two regimes, the freshness tiers and the privacy rule before drawing anything inside the box. That is the scoping signal."])

# ── Background: change capture into a columnar copy, before any estimate or box uses it
#    (sources: the Debezium documentation; the ClickHouse documentation) ──
stage("Background · change capture 1 of 3", "A column store reads only the columns a chart asks for", "primer-columnar", [
 "C: Before the numbers, the one piece of background this design leans on: a columnar copy, fed by change capture.", P,
 "C: A transactional database stores each row whole. A chart over forty million tasks needs three columns, the due date, the department and whether it's done, but a row store reads all twenty: about eight gigabytes.", P,
 "C: A column store keeps each column apart, sorted by organisation and compressed to about two bytes a value. The same chart reads three columns: about two hundred and forty megabytes, some thirty times fewer bytes. That's why analytics engines like ClickHouse are built this way, as their documentation explains."],
 cap="Row store vs column store: one chart needs 3 columns of 20")

stage("Background · change capture 2 of 3", "The database's own log, read as events", "primer-cdc", [
 "C: How does the copy stay current without touching the database that people edit in? Change data capture.", P,
 "C: An editor marks task seventy-seven done.", P,
 "C: MySQL commits it and appends the change to its binlog, at position nine thousand and one. It does this anyway, for its own replicas.", P,
 "C: A connector, Debezium for example, reads the binlog just like a replica would, from where it left off.", P,
 "C: For every changed row it gets a before image and an after image: completed was false, now it's true.", P,
 "C: It publishes that event to a Kafka topic, keyed by the task, in commit order.", P,
 "C: A consumer reads it, in order for each key.", P,
 "C: And applies it: a newer position replaces an older version. Replay the log, and you get the same rows again. The Debezium documentation describes exactly this."],
 cap="Change data capture: the binlog becomes an ordered stream of before and after images")

S(plain("Background · change capture 3 of 3", "The words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>binlog</b>", "MySQL's ordered log of committed changes; a position names a point in it", "V1; the freshness budget"],
  ["<b>change data capture</b>", "reading that log and publishing each row change as an event", "V1; chapter 2"],
  ["<b>before / after image</b>", "the row as it was, and as it is now, in one event", "challenge 3: history"],
  ["<b>column store</b>", "each column stored apart, compressed; scans read only what they need", "chapter 2: the big-org chart"],
  ["<b>sort key</b>", "the order rows are stored in: organisation first, so a query touches one org", "chapter 3"],
  ["<b>epoch</b>", "the last position whose changes are visible in the copy", "challenges 2 and 4"]], "bt xs")), [
 "C: Six words, so nothing later is new vocabulary.", P,
 "C: The binlog: MySQL's ordered log of committed changes. A position names a point in it. V1 reads it, and the freshness budget starts there.", P,
 "C: Change data capture: reading that log and publishing each row change as an event.", P,
 "C: Before and after images: the row as it was, and as it is, in one event. Challenge three builds history from them.", P,
 "C: A column store: each column apart, compressed. Chapter two's big-organisation chart is sized with it.", P,
 "C: The sort key: organisation first, so a query only touches its own organisation's rows. Chapter three.", P,
 "C: And an epoch: the last position whose changes are visible in our copy. Challenges two and four are about it."])
