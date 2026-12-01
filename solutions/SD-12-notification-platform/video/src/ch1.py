from dsl import *
P = "[+]"

title_slide("SD-12 · Staff reference solution", "Notification &amp; push platform:<br>govern once, deliver across four channels",
  ["500 M users", "1 B notifications/day", "10× campaign peak", "4 channels"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D twelve. Design a company-wide notification and push platform, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Governance is the product; delivery is the plumbing", [
 "C: A notification service sounds like a queue in front of APNs, SES and Twilio. Candidates fail this round because they spend forty minutes on provider HTTP calls and miss why the company built one central platform in the first place: to stop twenty product teams from spamming the same user at three in the morning, starving a password reset behind a marketing blast, or sending forty million broken messages with no way to stop."])

qs("Interviewer · the prompt", "“Design the platform that sends notifications to users across push, email and SMS — used by every product team in the company.”", [
 "I: Design the platform that sends notifications to users across push, email and SMS — used by every product team in the company.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "Twenty product teams, one user's phone, and a 100× price cliff", "hook",
      chip=chips("20 teams → 1 B/day", "5 policy checks < 1 ms", "$0 push vs $0.02 SMS"), cap="Why a notification platform is a governance gate in front of four delivery channels"), [
 "C: Here is the whole problem on one picture.",
 "C: On the left, twenty product teams fire one billion notifications a day, spiking ten times to a hundred and sixteen thousand a second when marketing launches a campaign. Retries, promos and two-factor codes all arrive together.",
 "C: In the middle sits one user's phone, protected by our governance gate: seventy-two-hour deduplication, channel consent, local quiet hours, a rolling cap of three promos a day, and priority routing, all evaluated in under a millisecond.",
 "C: And on the right, four channels whose price spans orders of magnitude: push and in-app cost almost nothing, email is ten cents per thousand, and SMS is two cents a message, twelve million dollars a month from just two percent of our volume. The HTTP call to Twilio is twenty lines of code. The platform's real job is deciding whether, when, and on which channel we are allowed to make it."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "Treats every message as one queue and one vendor call", "Separates transactional from bulk, asks about consent, quiet hours and a campaign kill switch"],
  ["<b>Correctness</b>", "Retries or channel fallback send duplicates to the phone", "Atomic idempotency by user and key; receipt-gated fallback; halted campaigns stop in seconds"],
  ["<b>Trade-offs</b>", "“Put a priority number on the message”", "Physically isolated topic lanes and worker pools; fallback latency against duplicate risk and SMS cost"],
  ["<b>Depth</b>", "Draws boxes for push, email and SMS workers", "Lua dedup and rolling caps, wake-window buckets, pre-send cancel barriers, collapse-id overwrites"],
  ["<b>Cost and operations</b>", "Ignores SMS pricing, bounce cliffs and twenty-tenant on-call", "Prices SMS as 97 % of the bill, isolates IP reputation, and measures carrier delivery receipts"]], "bt xs sig") +
  grade("Whose job is it to say no? Every team wants their message sent right now.")), [
 "N: What this question grades.", P,
 "N: Requirements: separating critical transactional traffic from marketing campaigns, and asking upfront about consent, quiet hours, and stopping a bad campaign in flight.", P,
 "N: Correctness: neither a caller's retry loop nor our own channel fallback may deliver the same notification twice, and a cancelled campaign must stop dispatching within seconds.", P,
 "N: Trade-offs: physical priority isolation versus shared worker utilization, and how fast you fall back to email or SMS against the risk of duplicate sends and a runaway SMS bill.", P,
 "N: Depth: atomic dedup locks and rolling frequency counters, local timezone wake buckets, pre-send cancel barriers, and push collapse keys.", P,
 "N: Cost and operations: seeing that two percent SMS volume is ninety-seven percent of the dollar bill, isolating sender reputation across twenty tenant teams, and measuring real carrier receipts rather than HTTP two hundreds.", P,
 "C: The question I'll ask myself at every seam: whose job is it to say no when twenty teams all want their notification delivered right now?"])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>30 B / mo · 500 M</b><span>1 B notifications a day across 500 M users (65 % push, 20 % in-app, 13 % email, 2 % SMS)</span></div>'
  '<div class="tile"><b>90 days · forever</b><span>90-day delivery ledger (90 B rows); 500 M user preference &amp; token profiles kept forever</span></div>'
  '<div class="tile red"><b>10 × · 116,000/s</b><span>400 M-user marketing campaign draining over an hour alongside 7,000/s transactional peak</span></div></div>' +
  line("Size the governance gate and bulk lanes for 116,000/s; isolate the critical lane for 7,000/s.", "a")), [
 "C: First, the scale line.", P,
 "C: Thirty billion notifications a month, one billion a day across five hundred million users: two hundred million transactional and eight hundred million marketing or engagement. By channel, sixty-five percent mobile push, twenty percent in-app inbox, thirteen percent email, and two percent SMS.", P,
 "C: Retention: ninety days for the delivery ledger and audit history, ninety billion rows in all, while the five hundred million user preference and device-token profiles live forever.", P,
 "C: The peak is ten times the daily average: a hundred and sixteen thousand notifications a second when a four-hundred-million-user marketing campaign drains over an hour, while transactional traffic peaks at seven thousand a second.", P,
 "C: So we size the governance gate and bulk pipeline for a hundred and sixteen thousand a second, and physically isolate the critical lane for seven thousand a second."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Who calls the platform, and what workloads do they send?", "Twenty internal product teams: both 1:1 transactional events and 400 M-user marketing campaigns.",
     "Who are our callers, and are we handling both single transactional triggers and bulk marketing campaigns?",
     "Twenty internal product teams—auth, orders, social, marketing. They send both one-to-one transactional triggers and four-hundred-million-user campaigns.",
     "Then intake has two shapes—a single event call and a campaign fan-out—and governance has to be enforced centrally across all twenty teams.")
clar(2, "Which channels are in scope, and who runs the last mile?", "Mobile push (iOS/Android), email, SMS and in-app inbox. Third-party providers for push, email and SMS; we own the inbox.",
     "Which channels are we delivering to, and do we use external providers?",
     "Mobile push for iOS and Android, email, SMS, and an in-app notification inbox. External providers for push, email and SMS, each with its own rate limits and failure modes; we own the in-app inbox.",
     "So we need per-provider adapters with rate pacing and circuit breakers for APNs, FCM, SES and Twilio, plus our own low-latency store for the in-app inbox.")
clar(3, "How fast must notifications be delivered?", "Transactional alerts like password resets or 2FA within a few seconds; marketing campaigns can take minutes to hours.",
     "What is the latency target for transactional versus marketing messages?",
     "Transactional notifications like a password reset must arrive in seconds. Marketing can take minutes or hours.",
     "That rules out a single shared queue. A four-hundred-million-user campaign must never sit in front of a password reset.")
clar(4, "What are the rules on duplicates, preferences, and quiet hours?", "Never send the same notification twice. Users set per-channel opt-ins and local quiet hours; email and SMS require legal consent.",
     "What are our guarantees on duplicates, user preferences, and quiet hours?",
     "A user must never receive the same notification twice. Users configure per-channel preferences and local quiet hours, and marketing email or SMS has strict legal opt-out rules.",
     "So deduplication by user and key, consent checks, local quiet hours, and per-user daily caps belong in a blocking governance gate before any message reaches a dispatcher.")
clar(5, "What if a team launches a campaign with a typo or wrong audience?", "We need a kill switch to halt an in-flight campaign within seconds, and honesty about what is already out.",
     "If a team launches a bad campaign to four hundred million users and catches a typo three minutes in, what must happen?",
     "We need a kill switch to stop an in-flight campaign immediately, though obviously you cannot recall messages already delivered to a phone.",
     "Then cancelling a database row isn't enough—workers draining millions of already-queued messages must check a fast cancel bit right before the provider socket, and we'll state clearly what each channel can and cannot retract.")

S(plain("Requirements · functional", "Five things the platform must do", cards(
  ("", "FR1 · Submit &amp; schedule", "Accept 1:1 intents and campaigns with template ID and idempotency key (202)."),
  ("grn", "FR2 · Govern &amp; render", "Enforce 72h dedup, consent, quiet hours and caps; render localised templates."),
  ("amb", "FR3 · Deliver &amp; fall back", "Dispatch across push, email, SMS and inbox with receipt-gated fallback."),
  ("red", "FR4 · Halt in flight", "Cancel an active campaign within 5 s and report sent vs halted counts."),
  ("", "FR5 · Inbox &amp; prefs", "Serve the in-app feed and update opt-ins, quiet hours and device tokens."), cols=3)), [
 "C: Five functional requirements.", P,
 "C: FR1: accept one-to-one intents and campaigns with a template ID, variables, and an idempotency key, returning two-oh-two Accepted.", P,
 "C: FR2: enforce seventy-two-hour deduplication, consent, local quiet hours, and per-user frequency caps, then render the template.", P,
 "C: FR3: dispatch across push, email, SMS, and the in-app inbox through rate-paced adapters with receipt-gated fallback.", P,
 "C: FR4: halt an active campaign across all workers within five seconds and report exact sent versus halted counts.", P,
 "C: And FR5: serve the user's in-app inbox and apply preference, quiet-hour, and device-token updates immediately."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile blue"><b>116,000/s</b><span>peak throughput (11,600/s average; 7,000/s peak critical)</span></div>'
  '<div class="tile blue"><b>≤ 3 s p99</b><span>critical transactional delivery; &lt; 5 min high; hours bulk</span></div>'
  '<div class="tile"><b>≤ 5 s</b><span>campaign kill-switch propagation across every dispatcher</span></div>'
  '<div class="tile red"><b>0 duplicates</b><span>per (user_id, idempotency_key) across a 72-hour window</span></div></div>' +
  line("99.99 % intake availability; every accepted intent reaches a terminal, auditable ledger state.", "a")), [
 "C: Our non-functional targets, labelled as initial targets.", P,
 "C: Throughput: eleven thousand six hundred notifications a second on average, scaling to a hundred and sixteen thousand a second during a campaign peak, with up to seven thousand a second in the critical transactional class.", P,
 "C: Latency: under three seconds at p99 end-to-end for critical transactional alerts like a password reset or 2FA code, under five minutes for high-priority engagement, and hours for bulk campaigns.", P,
 "C: Kill-switch propagation: at most five seconds from the cancel API call to zero messages leaving any dispatcher worker.", P,
 "C: Zero duplicate sends for the same user ID and idempotency key across a seventy-two-hour window,", P,
 "C: and four nines of availability at intake so calling services never block."])

S(plain("Requirements · properties", "Safety and liveness, each with a slug", cards(
  ("red", pid("S1"), "Never two deliveries for one (user_id, idempotency_key) within 72 hours."),
  ("red", pid("S2"), "No send bypasses opt-out, legal STOP, quiet hours, or the 24h cap."),
  ("red", pid("S3"), "No worker dispatches a cancelled campaign after the 5-s window."),
  ("grn", pid("L1"), "Critical transactional alerts dispatch in ≤ 3 s p99 during blasts."),
  ("grn", pid("L2"), "Every accepted intent ends in delivered, suppressed, halted, or failed."), cols=3)), [
 "C: Five explicit properties—three safety and two liveness.", P,
 f"V: {ps('S1')}: never two deliveries for the same user ID and idempotency key within seventy-two hours.", P,
 f"V: {ps('S2')}: no message bypasses opt-out, legal STOP, local quiet hours, or the daily cap.", P,
 f"V: {ps('S3')}: once a campaign is cancelled, no worker dispatches another message for it after five seconds.", P,
 f"C: {ps('L1')}: critical alerts dispatch within three seconds at p99, even during a four-hundred-million-user blast.", P,
 f"C: And {ps('L2')}: every accepted intent reaches an auditable terminal state in the ledger."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Intent intake, central governance (dedup, consent, quiet hours, caps), template rendering, priority lanes, kill switch, provider adapters, channel fallback, token hygiene, inbox, observability."),
  ("red", "Out, on purpose", "Data-warehouse SQL segmentation that builds marketing audiences. Mobile OS lock-screen UI. Two-way chat messaging (SD-09). Live presence heartbeats (SD-13).")) +
  line("Marketing segmentation is an upstream producer: it hands us an audience reference and a template ID.", "")), [
 P, "C: In scope: intent intake, the central governance gate, localised template rendering, priority lanes, the campaign kill switch, per-channel provider adapters, receipt-gated fallback, token and bounce hygiene, the in-app inbox, and carrier observability.", P,
 "C: Out of scope on purpose: the data-warehouse segmentation SQL that builds marketing lists, the mobile OS push tray UI, two-way chat threads, and online presence.", P,
 "C: Worth saying aloud: audience segmentation lives upstream in the data warehouse or customer data platform. It hands our campaign API a precomputed audience file or stream and a template ID."])

stage("C4 level 1 · system context", "Twenty internal callers on one side, four delivery channels on the other", "c4-context", [
 "C: Before looking inside, here is the C4 level-one system context.", P,
 "C: On the top, twenty product teams and campaign tools. They submit single intents, schedule campaigns, and trigger the kill switch over HTTPS.", P,
 "C: In the centre, our notification platform: one box at level one that governs, prioritizes, and delivers.", P,
 "C: At the bottom, the user, who reads the in-app inbox and updates channel preferences, quiet hours, and device tokens over HTTPS.", P,
 "C: And on the right, external channel providers—APNs and FCM for mobile push, SES and SendGrid for email, Twilio and Sinch for SMS—which we call over HTTPS and which call us back with delivery receipts, bounces, and STOP webhooks."],
 cap="C4 system context: twenty product teams, the user, and external channel providers")

key("The core", [
 "<b>Intent intake separated from delivery</b>: callers get <code>202 Accepted</code>; vendors never sit on the caller's thread",
 "<b>One central governance gate</b>: 72h dedup, consent, local quiet hours, and per-user caps in under 1 ms",
 "<b>Isolated priority lanes &amp; closed-loop adapters</b>: 2FA never waits behind bulk; receipts drive fallback and hygiene"], [
 "V: The core of the design is three things.", P,
 "V: First, intent intake separated from delivery: callers get a fast two-oh-two Accepted, and external providers never sit on an internal service's request thread.", P,
 "V: Second, one central governance gate: deduplication, consent, local quiet hours, and per-user frequency caps enforced in under a millisecond before any message is queued for dispatch.", P,
 "V: Third, physically isolated priority lanes and closed-loop provider adapters: password resets never wait behind marketing blasts, and real delivery receipts drive fallback, cost control, and token hygiene.", "[pause: 0.8]",
 "N: Notice how the candidate reframed the prompt from 'how to call Twilio' to 'how to govern twenty teams sharing one user's phone'. That is the Staff scoping signal."], heading="Notification platform: the core, in three lines")
