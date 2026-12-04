from dsl import *
P = "[+]"

title_slide("SD-26 · Staff reference solution", "Feature flags &amp; config delivery<br>for every service and phone",
  ["10,000 services", "100 M phones", "200 M checks/s", "≤ 5 s kill"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D twenty-six. Design the system that delivers feature flags and configuration, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "One flag, ten thousand services, a hundred million phones", [
 "C: A feature flag sounds like an if statement and a config file. It's asked at Meta, Netflix and Google because that if statement runs in every service in the company, and the one change that turns it off has to arrive faster than anything else."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions and row locks · HTTP caching with <code>ETag</code> and <code>304</code> · a CDN · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>What a feature flag is to an SDK</b> (a ruleset evaluated in order) and <b>server-sent events</b>: three slides at the end of this chapter. For more depth, the theory chapter <i>Feature flags and config delivery</i> (<code>theory/12-feature-flags-and-config-delivery.md</code>)."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions and row locks, HTTP caching with an ETag and a three-oh-four, what a CDN does, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: Two things are explained, because the numbers and the first design lean on them: what a feature flag looks like to the code that evaluates it, and server-sent events, the plain HTTP stream the delivery path will use. Three slides at the end of this chapter. The theory chapter on feature flags and config delivery goes deeper."])

qs("Interviewer · the prompt", "“Design the system that delivers feature flags and configuration to every service and client in the company.”", [
 "I: Design the system that delivers feature flags and configuration to every service and client in the company.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Three requirements that pull against each other", "tension",
      chip=chips("fast", "unbreakable", "urgent"), cap="Evaluate locally, never break the caller, and still kill a flag in seconds"), [
 "C: Here is the hook, in one picture. Three things the design has to do at once.",
 "C: Fast: every check reads a ruleset that is already in memory. Unbreakable: an outage of the flag system never stops a service from starting. Urgent: a kill switch reaches every server in seconds.",
 "C: Caches make the first two easy. The third has to beat every one of those caches. The round is that tension."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Structure</b>", "A network call per flag check", "Local evaluation against a pushed ruleset"],
  ["<b>Availability</b>", "“The flag service is highly available”", "Starts with it down: snapshot, disk, defaults"],
  ["<b>Correctness</b>", "Rollout by a random number", "A deterministic hash; a user never flips"],
  ["<b>Delivery</b>", "Poll every 30 s, for everything", "Versioned deltas pushed; a kill path with a stated worst case"],
  ["<b>Operations</b>", "Changes straight to 100 %", "Audited, staged, guarded; flags that expire"]], "bt xs sig") +
  grade("A flag system is a production-change system whose failure mode is a company-wide outage.")), [
 "N: What this question grades.", P,
 "N: Structure: is the check local, or a network call? That one decision shapes everything else.", P,
 "N: Availability: does a service start when the flag system is down?", P,
 "N: Correctness: does a user keep the variant they were given?", P,
 "N: Delivery: how fast does a change arrive, and how fast does a kill arrive, stated as numbers.", P,
 "N: Operations: who changed what, how it rolled out, and what happens to flags nobody deletes.", P,
 "C: And the rule I keep all round: this is a production-change system, and its failure mode is a company-wide outage."])

S(plain("Requirements · the scale line", "Four numbers every estimate starts from", '<div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>5,000 · 12 k</b><span>flags · changes a month (400 a day)</span></div>'
  '<div class="tile"><b>10,000 · 3</b><span>service instances · regions</span></div>'
  '<div class="tile"><b>100 M · 30 M</b><span>mobile installs · daily active</span></div>'
  '<div class="tile red"><b>200 M/s · 50 k/s</b><span>flag checks at peak · phone fetches in a push campaign</span></div></div>' +
  line("Retention: every change and approval kept 7 years; ruleset versions 90 days.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Five thousand flags, and about four hundred changes a day: twelve thousand a month.", P,
 "C: Ten thousand service instances in three regions.", P,
 "C: A hundred million mobile installs, thirty million active every day.", P,
 "C: And the peaks: two hundred million flag checks a second inside the services at the daily peak, and fifty thousand phones a second fetching flags when a marketing push lands.", P,
 "C: Every change and approval is kept for seven years."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Can a flag check make a network call?", "No: zero network calls per evaluation.",
     "Can a flag check make a network call?", "No. Evaluation must be in process, with zero network calls.",
     "Then every service holds a ruleset in memory, and the whole design is about getting it there.")
clar(2, "How fast must a change arrive?", "Servers: under 10 seconds. Phones: minutes.",
     "How fast must a change reach a server, and a phone?", "Under ten seconds for servers. Minutes for mobile.",
     "So propagation has an SLO per client class, and a kill switch gets a tighter one than an ordinary change.")
clar(3, "What can a rule target?", "User attributes, segments, and percentage rollouts.",
     "What can a rule target?", "User attributes, named segments, and percentage rollouts.",
     "Percentages mean a user must land in the same bucket every time, on every server.")
clar(4, "Who changes flags, and how often?", "Engineers and PMs, hundreds of changes a day.",
     "Who makes changes, and how many?", "Engineers and PMs. Hundreds a day.",
     "Then a change is a production change made by people who don't deploy code, so it needs an audit trail and a rollout of its own.")
clar(5, "Flags only, or configuration too?", "Both: on/off flags and typed values, like timeouts.",
     "Flags only, or configuration values too?", "Both. On and off, variants, and typed values like timeouts.",
     "Same delivery path; a typed value is just a flag whose variant is a number, validated against a schema.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Evaluate", "flag(key, user, default) in process: rules, segments, percentages."),
  ("grn", "FR2 · Deliver", "Every change to every server and phone, within its class's SLO."),
  ("amb", "FR3 · Change", "Edit, approve, roll out by percentage, schedule, and kill."),
  ("red", "FR4 · Audit and explain", "Who changed what and why; which version an instance runs; why a user got a variant."))), [
 "C: Four functional requirements.", P,
 "C: One, evaluate: a function call with a flag key, a user and a default. Rules, segments and percentages, in process.", P,
 "C: Two, deliver: every change to every server and phone, within that class's SLO.", P,
 "C: Three, change: edit, approve, roll out by percentage, schedule, and kill.", P,
 "C: Four, audit and explain: who changed what and why, which version each instance runs, and why a user got a variant."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>~1 µs</b><span>per check, no network, at 200 M/s</span></div>'
  '<div class="tile red"><b>≤ 5 s</b><span>a kill switch on 99 % of servers</span></div>'
  '<div class="tile"><b>≤ 10 s</b><span>any change on servers; ≤ 5 min on phones in use</span></div>'
  '<div class="tile"><b>0</b><span>starts blocked by a flag-system outage</span></div></div>' +
  line("Every change audited; a high-risk change approved by a second person.", "a")), [
 "C: The numbers, as initial targets.", P,
 "C: About a microsecond per check, with no network, at two hundred million a second.", P,
 "C: A kill switch on ninety-nine percent of servers within five seconds.", P,
 "C: Any other change on servers within ten seconds, and on phones in use within five minutes.", P,
 "C: Zero service starts blocked by a flag-system outage.", P,
 "C: And every change audited, with a second approver when the change is risky."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "A flag check never waits on the network."),
  ("red", pid("S2"), "A flag-system outage never stops a service from starting or serving."),
  ("red", pid("S3"), "A user's variant changes only when the rule changes."),
  ("grn", pid("L1"), "A kill reaches 99 % of servers within 5 s."),
  ("grn", pid("L2"), "Every server converges on the latest version within 10 s."), cols=3)), [
 "C: As properties, so every fix can say which one it protects. Safety first.", P,
 f"V: {ps('S1')}: a flag check never waits on the network.", P,
 f"V: {ps('S2')}: an outage of the flag system never stops a service from starting or serving.", P,
 f"V: {ps('S3')}: a user's variant changes only when the rule changes.", P,
 f"C: Liveness. {ps('L1')}: a kill reaches ninety-nine percent of servers in five seconds.", P,
 f"C: {ps('L2')}: every server converges on the latest version within ten seconds. Notice the tension: the first two want caches; the last two want those caches to be fresh."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Evaluation SDKs, delivery to servers and phones, the change workflow with rollouts and kills, audit and observability."),
  ("red", "Out, on purpose", "Experiment statistics. Secrets. Code deploys. The analytics pipeline for exposures.")) +
  line("Experiments read exposures from the analytics pipeline; the flag system only assigns variants, deterministically.", "")), [
 P, "C: In scope: the SDKs, delivery to servers and phones, the change workflow with rollouts and kills, and audit and observability.", P,
 "C: Out, on purpose: experiment statistics, secrets, code deploys, and the analytics pipeline.", P,
 "C: One I'd say aloud: experiments. The flag system assigns variants deterministically. Measuring them is another system's job."])

stage("C4 level 1 · system context", "The flag system in its context, one box for now", "c4-context", [
 "C: Before any boxes inside it, the system in its context. I draw this first, in every round.", P,
 "C: Product services: ten thousand instances. They evaluate flags in process, through our SDK.", P,
 "C: In the middle, the flag delivery system, one box for now.", P,
 "C: Engineers and PMs change flags and flip kill switches, over HTTPS.", P,
 "C: Mobile apps fetch their rulesets.", P,
 "C: A push service, Apple's and Google's, can wake an app to refresh.", P,
 "C: And monitoring, whose SLOs tell us whether a change hurt anyone."],
 cap="C4 system context: who evaluates, who changes, and the two platforms we lean on")

# ── Background: what the numbers and V1 lean on (sources: the OpenFeature specification, a CNCF project, for the shape of
#    a flag evaluation; the WHATWG HTML standard's section on server-sent events) ──
stage("Background · flags 1 of 3", "To an SDK, a flag is an ordered list of rules", "ff-anatomy", [
 "C: Before the numbers, the background this design leans on. First: what a flag is, to the code that evaluates it. The vocabulary follows the OpenFeature specification, an open CNCF standard for flag SDKs.", P,
 "C: A flag has a key, new-checkout, a kind, release here, and a separate definition per environment.", P,
 "C: Its rules are evaluated top to bottom. Rule one: users in the beta-testers segment get it on.", P,
 "C: Rule two: users in Brazil and India get it off, say for a payments partner that isn't ready.", P,
 "C: Rule three: ten percent of everyone else get it on. How the ten percent is chosen is a decision we'll derive in chapter three.", P,
 "C: And everyone else gets the default: off.", P,
 "C: A service holds all the flags it uses, about three hundred, as data in its memory. That's its ruleset.", P,
 "C: The first rule that matches decides, so evaluation is a short loop, with no input but the rules and the user.", P,
 "C: And the default is defined as what the code did before the flag existed. Remember that: it's what a service falls back to when everything else is gone."],
 cap="A flag as an SDK sees it: ordered rules, a percentage, and a default that is the old behaviour")

stage("Background · flags 2 of 3", "Server-sent events: one HTTP response that never ends", "sse-wire", [
 "C: Second: server-sent events, the stream the delivery path will use. It's defined in the HTML standard, and it is nothing more exotic than HTTP.", P,
 "C: The client sends an ordinary GET,", P,
 "C: with a header, Last-Event-ID, naming the last event it applied. On a reconnect, the server resumes after it.", P,
 "C: The server answers two hundred with the event-stream content type, and simply never ends the response.", P,
 "C: When there's nothing to say, it writes a comment line every five seconds. Clients ignore it; proxies and NATs see traffic and keep the connection open, and a client that hears nothing for ten seconds knows the socket is dead.", P,
 "C: And each event is a few lines: an I-D, a type, the data, and a blank line. One direction only, server to client, which is all delivery needs."],
 cap="Server-sent events on the wire: a GET with Last-Event-ID, a 200 that stays open, keepalives and events")

S(plain("Background · flags 3 of 3", "The words this video uses, and where", table(["Term", "Meaning", "Used in"], [
  ["<b>ruleset</b>", "the flags one service uses, compiled, in its memory", "chapter 2; V1"],
  ["<b>kill switch</b>", "a flag whose job is to turn a feature off, fast", "the 5 s target; challenge 1"],
  ["<b>rollout</b>", "the share of users a rule serves, raised in steps", "chapter 3; challenge 4"],
  ["<b>env_version</b>", "one counter per environment, +1 per change", "chapter 3; challenge 1"],
  ["<b>last-known-good</b>", "the last ruleset a service applied, kept on disk", "challenge 2"],
  ["<b>ETag · 304</b>", "“has it changed since v812?” “no”: a few hundred bytes", "chapter 2; runner-up R1"]], "bt sm")), [
 "C: Six words, so nothing later is new vocabulary.", P,
 "C: A ruleset: the flags one service uses, compiled, in its memory. Chapter two sizes it.", P,
 "C: A kill switch: a flag whose job is to turn something off, fast. The five-second target is about it.", P,
 "C: A rollout: the share of users a rule serves, raised in steps.", P,
 "C: The environment version: one counter per environment, plus one for every change. Chapter three introduces it, and challenge one leans on it.", P,
 "C: Last-known-good: the last ruleset a service applied, kept on its disk.", P,
 "C: And an ETag with a three-oh-four: the cheap way to ask whether something changed.",
 "N: These are background. Which delivery path to build, and why, is the round. That is derived, not assumed."])

key("The core", [
 "<b>Evaluate in process</b>: a ruleset in memory, zero network calls (<code>~1 µs</code>)",
 "<b>Deliver on a path that cannot break the caller</b>: snapshot → disk → defaults",
 "<b>Treat every change as a deploy</b>: staged, SLO-guarded, with a <code>≤ 5 s</code> kill switch"], [
 "V: The core is three things.", P,
 "V: Evaluation in process, from a ruleset in memory.", P,
 "V: Delivery that cannot break the caller.", P,
 "V: And every change treated as a deploy, with a kill switch faster than all of it.", "[pause: 0.8]",
 "N: Notice the candidate fixed the scale, the propagation targets per client class and the properties before drawing a box inside the system. That is the scoping signal."], heading="Feature flags: system scope and core thesis")
