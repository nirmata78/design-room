from dsl import *
P = "[+]"

title_slide("SD-12 · Staff reference solution", "Notification &amp; push platform:<br>govern once, deliver with proof",
  ["1 B a day", "116k/s peak", "critical ≤ 3 s", "20 teams"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D twelve. Design the notification platform every product team in the company sends through, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Twenty teams, one phone, one person", [
 "C: A notification platform sounds like a queue in front of Apple, Google, an email service and an SMS vendor. The calls to those vendors are the small part. The hard part is that twenty product teams share one person's pocket, and somebody has to decide whether, when and how that person is disturbed."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions and a unique constraint · a partitioned log such as Kafka · a key-value cache with expiry · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>How a push actually reaches a phone</b>, and what each answer along the way proves: three slides at the end of this chapter. For connections and push more broadly, the theory chapter <i>Real-time and connections</i> (<code>theory/09-real-time-and-connections.md</code>)."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions and unique constraints, a partitioned log like Kafka, a cache with expiry, and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: One thing is explained, because the data model and half of the failure handling rest on it: how a push notification actually reaches a phone, and what each answer along the way does and does not prove."])

qs("Interviewer · the prompt", "“Design the platform that sends notifications to users across push, email and SMS — used by every product team in the company.”", [
 "I: Design the platform that sends notifications to users across push, email and SMS, used by every product team in the company.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One user, twenty teams, four channels", "hook",
      chip=chips("1 B a day", "500 M users", "$0 to $0.02"), cap="Twenty teams, one person, four channels whose unit price runs from nothing to two cents"), [
 "C: Here is the shape of the problem. Twenty product teams fire about a billion notifications a day at five hundred million people. Each person has one phone, one inbox, and one amount of patience. And the four channels differ in price by orders of magnitude: a push costs nothing, an SMS costs about two cents. So the interesting design is not how to call a vendor. It's the decision made just before the call."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Send a push to a user”", "Asks what must never happen to that user: twice, opted out, at 3 a.m."],
  ["<b>Estimates</b>", "One request rate", "How long a campaign takes to drain, and what the SMS bill is"],
  ["<b>Correctness</b>", "“Check whether it was sent, then send”", "One atomic claim, and honesty about what stays at-least-once"],
  ["<b>Depth</b>", "“Add a priority field”", "Separate lanes, a stop barrier at the socket, fallback that waits for proof"],
  ["<b>Operations</b>", "Queue lag and vendor 200s", "Delivery receipts per country, canaries, every intent accounted for"]], "bt xs sig") +
  grade("The vendor call is twenty lines. The decision to make it is the product.")), [
 "N: Five grading axes.", P,
 "N: Requirements: not how to send, but what must never happen to the person receiving.", P,
 "N: Estimates: the campaign drain time and the SMS bill, not just requests per second.", P,
 "N: Correctness: an atomic claim, and an honest statement of what remains at-least-once.", P,
 "N: Depth: separate lanes, a barrier that stops a campaign, and fallback that waits for evidence.", P,
 "N: Operations: knowing that phones are silent while every server says success.", P,
 "C: And the rule I keep all round: the vendor call is the easy part. The decision to make it is the product."])

key("The thesis", [
 "<b>Accepting an intent</b> and <b>delivering a message</b> are two different jobs",
 "<b>One central gate</b> decides dedup, consent, quiet hours and caps, once, for every team",
 "<b>Lanes, a kill switch and receipts</b> keep delivery fast, stoppable and affordable"], [
 P, "V: Accepting an intent and delivering a message are two different jobs.", P,
 "V: One central gate decides, once and for every team, whether this person may be disturbed: duplicate, consent, quiet hours, caps.", P,
 "V: And priority lanes, a kill switch and real delivery receipts keep delivery fast, stoppable and affordable.", "[pause: 0.8]"],
 heading="Notification platform: one sentence for the whole round")

S(plain("Requirements · the scale line", "Three facts every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>1 B · 20</b><span>notifications a day · product teams sending them, to 500 M users</span></div>'
  '<div class="tile"><b>1 : 4</b><span>transactional to marketing: 200 M and 800 M a day; 65 % push, 20 % in-app, 13 % email, 2 % SMS</span></div>'
  '<div class="tile red"><b>10 ×</b><span>campaign peak: 116,000/s while 400 M users are being messaged, plus 7,000/s transactional</span></div></div>' +
  line("Size for the campaign peak, and for the one critical message stuck behind it. History: 90 days.", "a")), [
 "C: The scale line first.", P,
 "C: A billion notifications a day, from twenty product teams, to five hundred million users.", P,
 "C: Two hundred million of them transactional, like a password reset or an order update. Eight hundred million marketing and engagement. Sixty-five percent go as mobile push, twenty to the in-app inbox, thirteen by email, and two percent by SMS.", P,
 "C: And the peak is ten times the average: about a hundred and sixteen thousand a second, while a campaign to four hundred million users drains, next to about seven thousand a second of transactional traffic. We keep ninety days of history.", P,
 "C: So we size for the campaign peak, and for the one critical message stuck behind it. All figures are given or illustrative."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 5</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Who calls us, and with what?", "About twenty product teams: single alerts to one user, and campaigns to hundreds of millions.",
     "Who calls this platform, and with what shape of request?", "About twenty product teams. Some send one alert to one user; marketing sends one campaign to four hundred million.",
     "Two very different workloads through one door, so they can't share one line.")
clar(2, "Which channels, and who actually delivers?", "Push through Apple and Google, email and SMS through vendors, plus our own in-app inbox.",
     "Which channels, and who does the last hop?", "Mobile push through Apple and Google, email and SMS through third-party vendors, and an in-app inbox that we own.",
     "Three of the four last hops belong to someone else, with their own limits and failures.")
clar(3, "How fast, and for which messages?", "Transactional in seconds; marketing may take minutes to hours.",
     "How fast is fast enough, and for what?", "Transactional notifications in seconds. Marketing can take minutes, or hours.",
     "So priority is a requirement, not a tuning knob.")
clar(4, "What must a user never experience?", "The same notification twice, a message they opted out of, or a marketing buzz while asleep.",
     "What must a user never experience?", "The same notification twice. Anything they've opted out of. And no team should be able to spam them, including at three in the morning.",
     "Those are the safety properties, and no single product team can enforce them alone.")
clar(5, "What if a campaign is wrong?", "It must be stoppable within seconds, and you should say what cannot be taken back.",
     "A campaign goes out with a mistake. What do you expect?", "We stop it within seconds. And tell me honestly what you can't take back.",
     "So the design needs a way to stop messages that are already queued.")

S(plain("Requirements · functional", "Five things the platform must do", cards(
  ("", "FR1 · Submit", "A team submits one notification or a campaign, safely retryable."),
  ("grn", "FR2 · Govern", "Apply the user's preferences, consent, quiet hours and caps, and render the template."),
  ("amb", "FR3 · Deliver", "Send over push, email, SMS or in-app, with a fallback channel where it matters."),
  ("red", "FR4 · Halt", "Stop a campaign that is already in flight."),
  ("blu", "FR5 · Inbox", "Serve each user's in-app notification feed."), cols=3)), [
 "C: Five functional requirements.", P,
 "C: FR1, submit: a team sends one notification or schedules a campaign, and can safely retry.", P,
 "C: FR2, govern: apply the user's preferences, consent, quiet hours and caps, and render the message from a template.", P,
 "C: FR3, deliver: push, email, SMS or in-app, with a fallback channel where it matters.", P,
 "C: FR4, halt: stop a campaign that is already going out.", P,
 "C: FR5, inbox: serve each user's in-app feed."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile red"><b>≤ 3 s</b><span>critical alert accepted to on the device, p99</span></div>'
  '<div class="tile blue"><b>116,000/s</b><span>peak intake and evaluation</span></div>'
  '<div class="tile"><b>≤ 5 s</b><span>from halt to no further sends</span></div>'
  '<div class="tile blue"><b>99.99 %</b><span>intake availability</span></div></div>' +
  line("One notification per team, user and retry key, remembered for 72 hours.", "a")), [
 "C: The non-functional targets.", P,
 "C: A critical alert, like a login code, on the device within three seconds at the ninety-ninth percentile.", P,
 "C: A hundred and sixteen thousand a second at peak.", P,
 "C: Five seconds from pressing halt until nothing more is sent.", P,
 "C: Four nines of availability for intake: if a team can't hand us a message, they'll build their own pipe.", P,
 "C: And a duplicate window: one notification per team, user and retry key, remembered for seventy-two hours."])

S(plain("Requirements · properties", "Safety and liveness, with the slugs every fix will cite", cards(
  ("red", pid("S1"), "The same key twice creates one notification."),
  ("red", pid("S2"), "No send against opt-out, quiet hours or the cap."),
  ("red", pid("S3"), "No new send 5 s after a campaign is halted."),
  ("grn", pid("L1"), "A critical alert on the device within 3 s."),
  ("grn", pid("L2"), "Every accepted intent ends in a recorded outcome."), cols=3)), [
 "C: As properties, so every fix names the one it protects.", P,
 f"V: {ps('S1')}: the same key from the same team for the same user creates one notification, never two.", P,
 f"V: {ps('S2')}: nothing goes out against an opt-out, during quiet hours, or over the daily cap.", P,
 f"V: {ps('S3')}: five seconds after a halt, nothing new is sent for that campaign.", P,
 f"C: Liveness. {ps('L1')}: a critical alert arrives within three seconds, campaign or no campaign.", P,
 f"C: And {ps('L2')}: every intent we accept ends in a recorded outcome. Nothing disappears."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Intake, governance, template rendering, priority, campaign expansion and halt, provider adapters, fallback, device-token hygiene, the in-app inbox, delivery observability."),
  ("red", "Out, on purpose", "Audience segmentation queries (the data warehouse hands us a list), the phone's notification tray, two-way chat (SD-09), presence (SD-13).")) +
  line("Segmentation is an upstream producer: it gives us an audience file and a template ID.", "")), [
 P, "C: In scope: intake, governance, rendering, priority, campaigns and halting them, provider adapters, fallback, token hygiene, the inbox, and knowing whether messages arrive.", P,
 "C: Out, on purpose: the queries that decide who is in a marketing audience, the phone's own notification tray, chat, and presence.", P,
 "C: One of those is worth saying aloud: segmentation lives upstream. The warehouse hands us an audience file and a template, and we deliver."])

stage("C4 level 1 · system context", "The system in its context: teams, users and channel providers", "c4-context", [
 "C: Before any boxes inside it, the system in its C4 level-one context.", P,
 "C: Product teams submit notifications, schedule campaigns and halt them, synchronously over HTTPS.", P,
 "C: The notification platform sits in the middle.", P,
 "C: The user reads the inbox, sets preferences, and their app acknowledges what arrived.", P,
 "C: And the channel providers, Apple and Google for push, email and SMS vendors, are external. We call them over HTTPS, and they answer a second time, later: receipts, bounces and opt-outs come back asynchronously."],
 cap="C4 system context: synchronous HTTPS calls in; provider outcomes return asynchronously")

# ── Background: push delivery, before any number or box leans on it (sources: Apple APNs and Firebase Cloud Messaging docs) ──
stage("Background · push delivery 1 of 3", "We never talk to the phone: a gateway does, later", "push-chain", [
 "C: Before the numbers, the one piece of background. This follows Apple's documentation for its push notification service, and Google's for Firebase Cloud Messaging.", P,
 "C: Our app, on the phone, asks the operating system to register, and gets back a device token.", P,
 "C: It sends that token to us. We store it against the user. We have no connection to the phone ourselves.", P,
 "C: To notify, we send the message and the token to the vendor's gateway, Apple's or Google's. A two hundred answer means the gateway accepted it. Nothing more.", P,
 "C: The gateway delivers it later, if and when the phone is reachable. That may be in a second, or in hours.", P,
 "C: And the provider gets no per-message delivery receipt from Apple. If we want proof of arrival, our own app has to send an acknowledgement back."],
 cap="Push delivery: the app registers, we send to the vendor gateway, 200 means accepted; proof of arrival is the app's own ack")

stage("Background · push delivery 2 of 3", "A device token changes without telling anyone", "token-life", [
 "C: Second: that token is not stable.", P,
 "C: Reinstalling the app or restoring a phone issues a new token, and the old one dies.", P,
 "C: If the app is uninstalled, we find out only when we next send: Apple answers four-ten, Google answers unregistered.", P,
 "C: And logging out and in as someone else leaves the same phone, with the same token, belonging to a different person.", P,
 "C: So a token is a lease on an installation, not a property of a user. That sentence comes back in the data model and in challenge five."],
 cap="Device token lifecycle: reinstall, uninstall, change of login")

S(plain("Background · push delivery 3 of 3", "Five words this design uses", table(["Term", "Meaning", "Where it is used"], [
  ["<b>Device token</b>", "the gateway's address for one app installation", "data model; challenge 5"],
  ["<b>Collapse ID</b>", "a later push with the same ID replaces the earlier one", "challenges 3 and 4"],
  ["<b>Expiry</b>", "after this time the gateway stops trying to deliver", "challenge 4"],
  ["<b>Vendor receipt</b>", "email bounce or SMS delivery report, sent back later", "challenges 4, 5, 6"],
  ["<b>App ack</b>", "our own app reporting that a push arrived", "challenges 4 and 6"]], "bt sm")), [
 "C: The vocabulary, once.", P,
 "C: Device token: the gateway's address for one installation of our app.", P,
 "C: Collapse ID: a label on a push, so that a later one with the same label replaces it.", P,
 "C: Expiry: the time after which the gateway gives up delivering.", P,
 "C: Vendor receipt: what email and SMS vendors send back later, a bounce or a delivery report.", P,
 "C: And app ack: our own app telling us a push arrived, because the gateway won't."])

key("The core", [
 "<b>Intake separated from delivery</b>: a team gets an answer at once; vendors never sit on its thread",
 "<b>One central gate</b> on atomic per-user state: dedup, consent, quiet hours, caps",
 "<b>Isolated lanes, a stop barrier and receipts</b>: urgent never waits; bad campaigns stop; silence is seen"], [
 "V: The core is three things.", P,
 "V: Intake separated from delivery: a team gets its answer at once, and a vendor never sits on its request thread.", P,
 "V: One central gate on atomic per-user state, deciding duplicate, consent, quiet hours and caps.", P,
 "V: And isolated priority lanes, a stop barrier and delivery receipts: urgent messages never wait, bad campaigns stop, and silence gets noticed.", "[pause: 0.8]",
 "N: What was graded here: the prompt asks how to send, and a strong answer reframes it as who decides whether to send."], heading="The core, in three lines")
