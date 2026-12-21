from dsl import *
P = "[+]"

title_slide("SD-103 · Staff reference solution", "Client portal and approvals:<br>share the work, not the workshop",
  ["2 M client guests", "400 k portals", "0 leaks", "approve a version"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D one-oh-three. Design an external client portal with deliverable approvals, for agencies running client work in a work-management product, at Staff level.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "One task, two audiences, and a signature that must mean something", [
 "C: This sounds like a permissions feature: add the client as a guest and hide a few tabs. It's really two hard guarantees. Nothing internal may ever reach the client, on any channel, and an approval must prove exactly what was approved."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams (context, container, component) · SQL transactions · Kafka topics and consumers · WebSockets · object storage · back-of-the-envelope arithmetic."),
  ("grn", "Explained here, before it is used", "<b>A projection and a receipt</b>: one object shown to two audiences through an allow-list, and a decision bound to the exact bytes it was about. Two slides at the end of this chapter; change feeds in <code>theory/06-messaging-and-streams.md</code>."))), [
 "C: Before we start, what this video assumes.", P,
 "C: You should know C4 diagrams, SQL transactions, Kafka topics and consumers, WebSockets, object storage and back-of-the-envelope arithmetic. Those aren't explained here.", P,
 "C: Two ideas are explained, because the data model and version one lean on them: a projection, one object shown to two audiences through an allow-list, and a receipt, a decision bound to the exact bytes it was about. Two slides at the end of this chapter."])

qs("Interviewer · the prompt", "“Our work-management product is used by agencies to run client work. Design a client portal: the agency shares some of a project with its client, the client follows progress live, comments and uploads files, and formally approves or requests changes on deliverables — without ever seeing the agency's internal work.”", [
 "I: Our work-management product is used by agencies to run client work. Design a client portal. The agency shares some of a project with its client, the client follows progress live, comments and uploads files, and formally approves or requests changes on deliverables, without ever seeing the agency's internal work.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One task, two audiences, three obligations", "tension",
      chip=chips("no signal", "one version", "revocable"), cap="One task at 10:02: an internal edit invisible to the client, an approval bound to v2, a departed contact cut off"), [
 "C: Here is the hook, as one picture.",
 "C: At ten oh two, on the task New logo, the agency writes an internal comment, client is slow to pay, push the date, and uploads version three of the logo. The client's portal must not change at all. Not the text, not a field, not even a new timestamp.",
 "C: The client, still looking at version two, clicks approve at ten fourteen. The receipt must say version two and its exact bytes. Never just the logo, and never version three.",
 "C: And a contact who left the client company on Friday still has the portal open on their laptop. After the agency removes them on Monday, that page must stop working within seconds.",
 "C: So the whole design is about one idea: the client never touches the agency's objects. It sees a projection, and it signs a receipt."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Add guests, hide tabs”", "Asks what a client may never see, what an approval is evidence of, what removal means"],
  ["<b>Correctness</b>", "Filters in the UI; approval as a flag", "No leak on any channel; approvals bound to a version; revocation in seconds"],
  ["<b>Trade-offs</b>", "A copy database, or checks per endpoint", "Projection on read vs a copy; one choke point vs many checks; lock vs compare-and-set"],
  ["<b>Depth</b>", "Stops at “RBAC”", "Allow-lists, project-then-hash, epochs, pre-signed URLs, an insert-only ledger"],
  ["<b>Operations</b>", "Error rates", "Canaries on every channel, projection contract tests, ledger verification"]], "bt xs sig") +
  grade("A leak is a 200 OK. Design so that it cannot happen, then prove that it didn't.")), [
 "N: What this question grades.", P,
 "N: Requirements: what a client may never see, what an approval is evidence of, and what it means to remove someone.", P,
 "N: Correctness: no leak on any channel, approvals bound to a version, and removal that takes effect in seconds.", P,
 "N: Trade-offs: a projection on read against a copy, one choke point against a check per endpoint, a lock against compare-and-set.", P,
 "N: Depth: allow-lists, project-then-hash, epochs, pre-signed URLs and an insert-only ledger.", P,
 "N: Operations: canaries on every channel, contract tests for the projection, and a ledger you can verify.", P,
 "C: And the rule I'll keep all round: a leak is a two hundred OK. Design so that it can't happen, then prove that it didn't."])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>600 M changes</b><span>a month by agencies; 30% on shared tasks</span></div>'
  '<div class="tile"><b>250 M receipts</b><span>3 M approvals a month, kept 7 years</span></div>'
  '<div class="tile red"><b>5 × · 100 k</b><span>Monday 9 a.m.: changes · open client sessions</span></div></div>' +
  line("Size for the peak and the biggest agency: 3,000 clients and 60 k shared tasks.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Six hundred million changes a month by agencies, about two hundred and thirty a second on average, and about thirty percent of them touch tasks that are shared with a client. Plus twenty million file uploads a month, eight megabytes on average.", P,
 "C: Three million approvals a month, kept seven years as evidence: about two hundred and fifty million receipts.", P,
 "C: And the peak: Monday at nine in each region, five times the average, when agencies publish weekly updates and a hundred thousand client sessions are open.", P,
 "C: So I size for the peak and for the biggest agency: three thousand clients and sixty thousand shared tasks."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 6</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Who is the client, technically?", "External people at the client company. No paid seat; they sign in with an emailed link or their company's SSO.",
     "Who is the client, technically? Are they users of our product?", "External people at the client company. They don't take a paid seat; they sign in with an emailed link, or with their own company's SSO.",
     "Then a client is a different kind of principal, not a cheaper agency user. Its token should open nothing but the portal.")
clar(2, "What may a client never see?", "Internal comments, custom fields beyond the shared ones, search, the inbox, other clients, the AI assistant.",
     "What exactly must a client never see?", "Internal comments, custom fields except the ones the agency shares, search, the inbox, other clients and their people, and the AI assistant.",
     "So the default is no. Everything visible is on an allow-list, and that's the crux.")
clar(3, "What is an approval?", "Evidence for the contract: who approved which version, when. Kept seven years; exportable.",
     "What does an approval mean, legally and practically?", "It's evidence for the contract: who approved which version, and when. Kept seven years, exportable on request.",
     "Then it binds to the exact bytes of one version, and it's never edited. An append-only ledger.")
clar(4, "How fresh must the portal be?", "A shared change visible to the client within 5 seconds. The agency's own app is already real-time.",
     "How fresh does the client's view need to be?", "A shared change should reach the client within five seconds. The agency's own app is already real-time; that's not ours.",
     "Five seconds is generous. It buys a coalescing window, but it still means a push, not a page refresh.")
clar(5, "What happens when someone leaves the client?", "The agency removes them; they must lose access within 5 seconds, open pages included.",
     "When a contact leaves the client company, what must happen?", "The agency removes them, and they must lose access within five seconds, including pages they already have open.",
     "So removal is pushed, not waited out. A token lifetime is not a revocation.")
clar(6, "Where does the data live?", "In the agency's chosen residency region, files included.",
     "Where must the data live?", "In the agency's chosen data-residency region. Files included.",
     "Then every store, bucket and broker of a portal sits in the agency's region.")

S(plain("Requirements · functional", "Five things the system must do", cards(
  ("", "FR1 · Share", "The agency shares projects, tasks and chosen fields with one client's portal."),
  ("grn", "FR2 · Follow live", "The client sees shared progress, overview and timeline, as it changes."),
  ("amb", "FR3 · Comment", "Both sides comment; agency comments are internal unless marked for the client."),
  ("", "FR4 · Approve", "The client approves or requests changes on a deliverable version."),
  ("grn", "FR5 · Files", "Both sides upload and download files on shared tasks."), cols=3)), [
 "C: Five functional requirements.", P,
 "C: One, share: the agency shares projects, tasks and chosen fields with one client's portal.", P,
 "C: Two, follow live: the client sees shared progress, the overview and the timeline, as they change.", P,
 "C: Three, comment: both sides comment, and an agency comment is internal unless it's marked for the client.", P,
 "C: Four, approve: the client approves, or requests changes on, a version of a deliverable.", P,
 "C: Five, files: both sides upload and download files on shared tasks."])

S(plain("Requirements · non-functional", "The numbers, and what each is for", '<p class="chips">all initial targets, not measurements</p><div class="tiles" style="--n:4">'
  '<div class="tile red"><b>0</b><span>internal fields, comments, people or timing on any client channel</span></div>'
  '<div class="tile blue"><b>5 s · 1 s</b><span>a shared change to the client · portal page p95</span></div>'
  '<div class="tile"><b>≤ 5 s</b><span>removal takes effect, open pages included</span></div>'
  '<div class="tile"><b>7 years</b><span>approvals immutable, exportable</span></div></div>' +
  line("99.9% portal availability; every byte in the agency's region.", "a")), [
 "C: The numbers, as initial targets.", P,
 "C: Zero: no internal field, comment, person or timing signal on any channel a client can see. Not a small number. Zero.", P,
 "C: Five seconds for a shared change to reach the client, and a portal page in a second at the ninety-fifth percentile.", P,
 "C: Removal effective within five seconds, including pages already open.", P,
 "C: Approvals immutable and exportable for seven years.", P,
 "C: And ninety-nine point nine percent availability, with every byte in the agency's region."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "No client channel (page, feed, email, export, search, AI) carries internal data or a signal of it."),
  ("red", pid("S2"), "Every decision names one version by its content hash; a decision is never edited, only superseded."),
  ("red", pid("S3"), "A removed guest's sessions stop working within 5 s, open pages included."),
  ("grn", pid("L1"), "A shared change reaches every open portal of it within 5 s, p95."), cols=2)), [
 "C: As properties, so every fix can say which one it protects. Three safety properties.", P,
 f"V: {ps('S1')}: no client channel, a page, the live feed, an email, an export, search or the assistant, carries internal data, or a signal of it.", P,
 f"V: {ps('S2')}: every decision names one version by its content hash, and is never edited, only superseded.", P,
 f"V: {ps('S3')}: a removed guest's sessions stop working within five seconds, open pages included.", P,
 f"C: And one liveness property. {ps('L1')}: a shared change reaches every open portal of it within five seconds."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Sharing, the projection, the portal API and live feed, comments, approvals, files, removal, client notifications."),
  ("red", "Out, on purpose", "The agency's own app and its sync. Billing and seats. Rich-text co-editing. Reporting. The agency's internal permission model.")) +
  line("The agency's sync engine is a different system: guests never connect to it.", "")), [
 P, "C: In scope: sharing, the projection, the portal API and its live feed, comments, approvals, files, removal, and notifications to clients.", P,
 "C: Out, on purpose: the agency's own app and its sync engine, billing and seats, rich-text co-editing, reporting, and how permissions work inside the agency.", P,
 "C: One of those I'd say aloud: the agency's real-time sync engine is a different system, and guests never connect to it. That decision comes back in challenge five."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any boxes inside it, the system in its context.", P,
 "C: The agency member shares work and writes, over HTTPS.", P,
 "C: In the middle, the client portal, one box for now.", P,
 "C: The client guest views, comments, uploads and approves.", P,
 "C: The client's own SSO, when they have one: the portal verifies their sign-in with OIDC.", P,
 "C: And an email service, for notifications. Email is a client channel too; I'll come back to that."],
 cap="C4 system context: agency members and client guests over HTTPS, the client's SSO, email")

key("The core", "The core is three things: <em>one canonical object, seen through a deny-by-default projection</em> at one choke point; <em>approvals as an append-only ledger</em> bound to a content hash; and <em>access for guests as an epoch</em> that every session checks.", [
 "V: The core is three things. One canonical object, seen through a deny-by-default projection at one choke point. Approvals as an append-only ledger, bound to a content hash. And access for guests as an epoch that every session checks.", "[pause: 0.8]",
 "N: Notice the candidate settled what a client is, what it may never see, and what an approval means before drawing anything inside the box. That is the scoping signal."])

# ── Background: a projection and a receipt, before any estimate or box uses them
#    (sources: OWASP API Security Top 10, 2023, API3 broken object property level authorization; the eIDAS notion of a
#     signature bound to the signed data) ──
stage("Background · projection and receipt 1 of 2", "One object, two audiences, an allow-list between", "primer-projection", [
 "C: Before the numbers, the two ideas this design leans on. First, a projection. The OWASP API Security Top Ten has a whole entry for getting this wrong: broken object property level authorization, returning an object with fields the caller shouldn't see.", P,
 "C: Here's the canonical task forty-one: a title, a status, a due date, fifteen custom fields and forty comments.", P,
 "C: The whole row is read, but only inside our service.", P,
 "C: The allow-list for portal p-acme keeps the title, the status, the due date and the two shared fields,", P,
 "C: and the comments marked client-visible: twelve of forty.", P,
 "C: It drops thirteen fields, twenty-eight internal comments, and anything about other clients.", P,
 "C: What leaves is a projected task. One object, two views of it, and no copy."],
 cap="A projection: the canonical row stays inside; an allow-list decides what one portal may see")

stage("Background · projection and receipt 2 of 2", "A decision bound to the bytes it was about", "primer-receipt", [
 "C: Second, a receipt. The idea is old; European e-signature law, eIDAS, describes a signature as bound to the data it signs, so that any later change is detectable.", P,
 "C: Ana, at the client, is looking at logo version two. Its bytes hash to nine f three c.", P,
 "C: She approves version two, nine f three c.", P,
 "C: The portal appends a row: version two, the hash, Ana, approved, ten fourteen.", P,
 "C: That row is never updated. Version three, later, gets rows of its own.", P,
 "C: So the receipt says what, which bytes, who and when. That's what makes it evidence."],
 cap="A receipt: an append-only decision naming one version by its content hash")
