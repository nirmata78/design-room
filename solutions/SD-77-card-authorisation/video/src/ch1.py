from dsl import *
P = "[+]"

title_slide("SD-77 · Staff reference solution", "Card authorisation:<br>a hold, not a debit",
  ["8 M cards", "4,000/s peak", "p99 ≤ 300 ms", "7-year audit"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D seventy-seven. Design the system that approves or declines card purchases for a card issuer, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "A promise inside someone else's deadline", [
 "C: Card authorisation sounds like checking a balance and saying yes. It is a decision made inside a deadline that someone else sets, about money that does not move yet, for an amount that may change, while a fraud team rewrites the rules several times a day."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions and unique constraints · a partitioned log such as Kafka · an in-memory key-value store · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>The card authorisation lifecycle</b>: authorisation, hold, clearing, settlement and stand-in, in three slides at the end of this chapter. Deeper in the theory chapter <i>Card authorisation lifecycle</i> (<code>theory/17-card-authorisation-lifecycle.md</code>)."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions and unique constraints, a partitioned log like Kafka, an in-memory key-value store, and envelope arithmetic. Those aren't explained here.", P,
 "C: One thing is explained, because every number and every table leans on it: the life of a card payment, from the tap at the till to the money moving days later. Three slides at the end of this chapter."])

qs("Interviewer · the prompt", "“You're building a card issuer. Design the system that receives authorisation requests from the card network and approves or declines them.”", [
 "I: You're building a card issuer, a company that issues debit cards to its customers. Design the system that receives authorisation requests from the card network and approves or declines them.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One $60 dinner, three moments", "hook",
      chip=chips("90 ms", "$60 → $72", "stand-in"), cap="One dinner: approved at the till, cleared for a different amount days later, or decided by the network if we are late"), [
 "C: One dinner shows the whole problem. On Monday at the till, we approve sixty dollars in ninety milliseconds, inside the network's deadline. No money moves; we place a hold. On Thursday morning the network's clearing file says seventy-two: the tip arrived. And if we had been down on Monday, the network would have answered for us, and told us afterwards. Approving is the easy part. The promise, the real amount, and what others decided for us are the system."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Approve if the balance is enough”", "The deadline and who sets it, the message types, clearing"],
  ["<b>Correctness</b>", "Debit the balance at authorisation", "Holds; available = posted − holds; one effect per network reference"],
  ["<b>Trade-offs</b>", "“Call the fraud service”", "A budget per step, and a fail table with an exposure cap and owners"],
  ["<b>Depth</b>", "“Add a cache”", "Stand-in advices that overdraw by construction; counters read inline"],
  ["<b>Operations</b>", "CPU and error rate", "Approval rate by merchant type, stand-in count, a runbook for “declines doubled”"]], "bt xs sig") +
  grade("Saying yes is one line. Keeping the promise honest is the design.")), [
 "N: Five grading axes.", P,
 "N: Requirements: the deadline, who sets it, and which messages arrive besides the authorisation.", P,
 "N: Correctness: a hold instead of a debit, and every network message taking effect exactly once, in any order.", P,
 "N: Trade-offs: a latency budget per step, and a written policy for when a step is late.", P,
 "N: Depth: decisions the network makes for us, and counters that cannot lag behind a burst.", P,
 "N: Operations: watching decisions, not machines.", P,
 "C: And the rule I keep all round: saying yes is one line. Keeping the promise honest is the design."])

key("The thesis", [
 "<b>Answer in milliseconds with a hold</b>, not a debit",
 "<b>Every network message takes effect once</b>, in whatever order it arrives",
 "<b>Spend the deadline on what matters</b>, with a written answer for when a step is late",
 "<b>Let the ledger absorb</b> the decisions we did not make"], [
 P, "V: Card authorisation is a promise made inside someone else's deadline. Answer in milliseconds with a hold, not a debit.", P,
 "V: Make every network message take effect once, in whatever order it arrives.", P,
 "V: Spend the deadline on the signals that matter, and have a written answer for when one is late.", P,
 "V: And let the ledger absorb the decisions we did not make.", "[pause: 0.8]"],
 heading="Card authorisation: one sentence for the whole round")

S(plain("Requirements · the scale line", "Three facts every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>8 M · 20 M</b><span>debit cards on 6 M accounts · authorisation messages a day, $45 on average</span></div>'
  '<div class="tile"><b>7 days · 7 years</b><span>a hold lives 7-30 days; every decision is kept 7 years for disputes and audit</span></div>'
  '<div class="tile red"><b>4,000/s</b><span>busiest shopping day; 1,500/s on a normal evening; one fleet account of 2,000 cards fuels at 07:00</span></div></div>' +
  line("Size for the busiest day, and for the one account that many cards share.", "a")), [
 "C: The scale line first.", P,
 "C: Eight million debit cards on six million accounts, producing about twenty million authorisation messages a day, forty-five dollars on average.", P,
 "C: A hold lives seven to thirty days. Every decision is kept for seven years, for disputes and audit.", P,
 "C: And the peak: fifteen hundred a second on a normal evening, four thousand on the busiest shopping day of the year. One business account with two thousand fleet cards buys fuel at seven in the morning.", P,
 "C: So we size for the busiest day, and for the one account that many cards share. All figures are given or illustrative."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 6</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "How many cards, and how fast?", "8 million debit cards; 1,500 a second in the evening, 4,000 on the busiest day.",
     "How many cards, and how many authorisations at peak?", "Eight million debit cards. Fifteen hundred a second on an evening, four thousand on the busiest shopping day.",
     "A small fleet by request rate. The difficulty will be the tail, not the throughput.")
clar(2, "What is the deadline?", "The network times out after about 2 seconds and then decides for you. Your own target is up to you.",
     "How long do we have to answer?", "The network times out after about two seconds, and then it decides for you. Your own target is up to you.",
     "Then I'll set ours at three hundred milliseconds at the ninety-ninth percentile, with room inside the network's two seconds.")
clar(3, "Which messages arrive?", "Authorisation, incremental authorisation, reversal, advice; clearing comes as a daily file.",
     "Is it only authorisations?", "No. Incremental authorisations, reversals, and advices, which tell you what the network decided while you couldn't. Clearing comes as a daily file.",
     "So one purchase is several messages, over days, and they can arrive in any order.")
clar(4, "How is fraud judged, and when do we learn?", "Losses about 8 basis points of volume; chargebacks arrive 30 to 90 days later; rules change several times a day.",
     "How does fraud work here, and when do we learn we were wrong?", "Losses are about eight basis points of volume. Chargebacks and customer reports arrive thirty to ninety days later. Analysts change rules several times a day.",
     "So rules are data, not code, and we can't wait for labels to judge a rule.")
clar(5, "Where does the money live?", "The posted balance is in your core ledger; clearing can differ from the authorisation; some never clear.",
     "Where does the balance live, and is the cleared amount the authorised amount?", "The posted balance lives in your core ledger. Clearing can differ from the authorisation, and some authorisations never clear.",
     "So the approval is a promise, and the file decides the money.")
clar(6, "Do we see card numbers?", "No: the processor's vault keeps full numbers; you receive a token. Keep it that way.",
     "Do we handle full card numbers?", "No. The processor in front of you keeps them in its vault; you receive a token. Keep it that way.",
     "Good: card data stays out of our scope, and I'll say so as a cut.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Authorise", "Approve or decline an authorisation or an incremental one, inside the deadline; an approval places a hold."),
  ("amb", "FR2 · Reverse and advise", "Reversals release holds; stand-in advices are recorded and posted."),
  ("grn", "FR3 · Clear", "Match each clearing record to its hold, post the real amount, expire holds that never clear."),
  ("blu", "FR4 · Change rules", "Analysts publish fraud rules as versioned data, without a deploy."), cols=2)), [
 "C: Four functional requirements.", P,
 "C: FR1, authorise: approve or decline an authorisation, or an incremental one, inside the deadline. An approval places a hold.", P,
 "C: FR2, reverse and advise: a reversal releases its hold, and an advice, a decision the network made for us, is recorded.", P,
 "C: FR3, clear: match each record of the daily file to its hold, post the real amount, and expire holds that never clear.", P,
 "C: FR4, change rules: analysts publish fraud rules as versioned data, without a deploy."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile red"><b>≤ 300 ms</b><span>p99 at our edge, inside the network\'s ~2 s</span></div>'
  '<div class="tile blue"><b>99.99 %</b><span>every minute down is stand-in for every card</span></div>'
  '<div class="tile"><b>by 09:00</b><span>the day\'s clearing posted</span></div>'
  '<div class="tile blue"><b>5 min</b><span>from an analyst\'s rule to live</span></div></div>' +
  line("One effect per network message; every decision reproducible for 7 years.", "a")), [
 "C: The non-functional targets.", P,
 "C: Three hundred milliseconds at the ninety-ninth percentile, measured at our edge, well inside the network's two seconds.", P,
 "C: Four nines, because every minute we are down, the network decides for every card with much less information.", P,
 "C: The day's clearing posted by nine in the morning.", P,
 "C: A new rule live within five minutes.", P,
 "C: And two correctness targets: one effect per network message, and every decision reproducible for seven years."])

S(plain("Requirements · properties", "Safety and liveness, with the slugs every fix will cite", cards(
  ("red", pid("S1"), "Our own approvals never take available balance below zero."),
  ("red", pid("S2"), "A network message takes effect once: one hold, one posting."),
  ("red", pid("S3"), "Every decision's inputs and versions are recorded."),
  ("grn", pid("L1"), "Every authorisation gets our answer before the deadline."),
  ("grn", pid("L2"), "Every hold ends: cleared, reversed or expired."), cols=3)), [
 "C: As properties, so every fix names the one it protects.", P,
 f"V: {ps('S1')}: our own approvals never take an account's available balance below zero. Note the word our.", P,
 f"V: {ps('S2')}: a network message takes effect once: one hold per authorisation, one posting per clearing record.", P,
 f"V: {ps('S3')}: every decision records its inputs, features and versions, so it can be replayed.", P,
 f"C: Liveness. {ps('L1')}: every authorisation gets our answer before the deadline, degraded if need be, never silence.", P,
 f"C: And {ps('L2')}: every hold ends, by clearing, reversal or expiry."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "The decision, holds, reversals and advices, fraud rules and model scoring, online features, the fail policy, clearing match and posting, decision events."),
  ("red", "Out, on purpose", "Card issuing and manufacturing, the network and the processor, disputes and chargebacks, statements, model training, credit products, the 3-D Secure challenge.")) +
  line("Card numbers stay in the processor's vault: we see tokens, so card data is out of our scope.", "")), [
 P, "C: In scope: the decision, holds, reversals and advices, rules and model scoring, online features, the fail policy, clearing and posting, and decision events.", P,
 "C: Out, on purpose: issuing cards, the network and processor themselves, disputes, statements, model training, credit, and the 3-D Secure challenge, whose result simply arrives as an input field.", P,
 "C: One of those is worth saying aloud: we never see a card number. The processor's vault keeps it, and we receive a token, which keeps card data out of our scope."])

stage("C4 level 1 · system context", "The system in its context: network, analysts, clearing and ledger", "c4-context", [
 "C: Before any boxes inside it, the system in its C4 level-one context.", P,
 "C: The card network, through the processor's link, sends authorisations, reversals and advices as ISO 8583 messages. That one is synchronous: the network waits for our answer.", P,
 "C: Issuer authorisation sits in the middle.", P,
 "C: Fraud analysts write and roll out rules over HTTPS.", P,
 "C: The network's clearing side publishes a daily file, which we fetch over SFTP. That one is batch, days after the purchase.", P,
 "C: And the core ledger, owned by another team, holds posted money and statements. We post to it and read its changes."],
 cap="C4 system context: synchronous ISO 8583 from the network; the clearing file in batch; postings to the core ledger")

# ── Background: the card authorisation lifecycle (sources: ISO 8583; card networks' public issuer documentation) ──
stage("Background · the lifecycle 1 of 3", "Two passes: a decision now, money later", "parties", [
 "C: Before the numbers, the one piece of background. This follows the ISO 8583 message standard and the card networks' public documentation for issuers.", P,
 "C: The merchant's till asks to be paid.", P,
 "C: The acquirer, the merchant's bank, forwards the request.", P,
 "C: The card network routes it by card number, and sets the deadline.", P,
 "C: And we, the issuer, the cardholder's bank, say yes or no.", P,
 "C: The answer goes back with an approval code inside about two seconds. That is pass one: a decision and a hold. No money moves.", P,
 "C: Pass two comes days later: the network's clearing file says what each merchant actually charged, and that moves the money. And if we are late in pass one, the network answers for us. That is stand-in, and it tells us afterwards with an advice."],
 cap="Card authorisation in two passes: a decision and a hold at the till; money moves days later from the clearing file")

stage("Background · the lifecycle 2 of 3", "One purchase, from the till to settlement", "timeline", [
 "C: The same purchase on a time line.", P,
 "C: Days run from left to right.", P,
 "C: Monday, twenty fourteen: authorise sixty dollars. We hold sixty.", P,
 "C: Two minutes later the restaurant adds the tip as an incremental authorisation: the hold becomes seventy-two.", P,
 "C: Thursday morning: the clearing record says seventy-two. We post seventy-two and release the hold.", P,
 "C: Then settlement: the network moves funds between the banks. That part is not ours.", P,
 "C: And if no clearing record ever arrives, the hold expires after its merchant category's lifetime: about seven days, thirty for hotels and car hire."],
 cap="One purchase: hold, incremental, clearing, settlement; expiry when nothing clears")

S(plain("Background · the lifecycle 3 of 3", "The words this design uses", table(["Term", "Meaning", "Where it is used"], [
  ["<b>Authorisation</b>", "the question at the till: may this be charged?", "FR1; challenges 1, 3, 4"],
  ["<b>Hold</b>", "money reserved, not moved; lowers available balance", "data model; challenges 1, 2"],
  ["<b>Incremental</b>", "a later authorisation that raises an existing hold", "challenge 2"],
  ["<b>Reversal</b>", "the merchant cancels: release the hold", "challenge 1"],
  ["<b>Advice</b>", "what the network decided for us while we were late", "challenge 5"],
  ["<b>Clearing record</b>", "one line of the daily file: the real amount", "FR3; challenges 2, 5"],
  ["<b>Network reference</b>", "the network's ID for one message, our idempotency key", "API; challenge 1"]], "bt xs")), [
 "C: The vocabulary, once.", P,
 "C: Authorisation: the question at the till.", P,
 "C: Hold: money reserved, not moved. It lowers the available balance, not the posted one.", P,
 "C: Incremental: a later authorisation that raises an existing hold, like a tip or a longer hotel stay.", P,
 "C: Reversal: the merchant cancels, and the hold is released.", P,
 "C: Advice: the network telling us what it decided while we were late or down.", P,
 "C: Clearing record: one line of the daily file, with the real amount.", P,
 "C: And network reference: the network's own ID for each message. It becomes our idempotency key. Settlement and the merchant category code complete the set, and I'll use them as they come."])

key("The core", [
 "<b>A decision path</b> that always answers inside the deadline",
 "<b>A hold ledger</b> where each network message takes effect once",
 "<b>A clearing path</b> that turns promises into posted money, and absorbs what we did not decide"], [
 "V: The core is three things.", P,
 "V: A decision path that always answers inside the deadline.", P,
 "V: A hold ledger where each network message takes effect exactly once.", P,
 "V: And a clearing path that turns promises into posted money, and absorbs what we did not decide.", "[pause: 0.8]",
 "N: What was graded here: the prompt asks for yes or no, and a strong answer asks about the deadline, the other messages and the file before drawing anything."], heading="The core, in three lines")
