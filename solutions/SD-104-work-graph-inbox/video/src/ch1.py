from dsl import *
P = "[+]"

title_slide("SD-104 · Staff reference solution", "Work-graph inbox:<br>one story, not eight buzzes",
  ["10 M members", "15 k items/s", "@mention in 3 s", "read everywhere"], "A system design round, driven by an interviewer's challenges · L6 / L7", [
 "N: S-D one-oh-four. Design the inbox and activity notifications of a work-management product, at Staff level. A short cut: about forty-five minutes.", "[pause: 1.2]"])

# ───────────────────────── 1 · prompt, clarifying questions, C4 context ─────────────────────────
chapter(1, "Prompt, questions and context", 0, "Who hears about a change, once, on the right device", [
 "C: This sounds like fan-out: find the followers, send each one a push. The hard part is everything around that: one colleague's eight edits, the phone that buzzes while you read the laptop, and the person removed a minute ago."])

S(plain("Before you watch", "What this video assumes, and what it explains", cards(
  ("blu", "Assumed: you know these", "C4 diagrams · Kafka topics, partitions and consumer groups · change data capture · Redis keys with a TTL · a wide-column store · mobile push (APNs, FCM)."),
  ("grn", "Explained here, where it is used", "<b>Folding</b>: many events about one task become one inbox story inside a short window: forced by a chapter-2 number, built in challenge 1. The delivery platform itself (channels, vendors, receipts) is SD-12."))), [
 "C: Before we start, what this video assumes.", P,
 "C: C4, Kafka partitions and consumer groups, change data capture, Redis, a wide-column store, and mobile push.", P,
 "C: One idea is explained where it's used: folding, many events about one task becoming one story. And the delivery platform itself, channels, vendors and receipts, is S-D twelve."])

qs("Interviewer · the prompt", "“People assign tasks, comment, @mention each other and edit tasks all day. Design the inbox and activity notifications: when something happens on a task you care about, you find out — in the inbox on web, desktop and mobile, by push, or in a digest.”", [
 "I: People assign tasks, comment, mention each other and edit tasks all day. Design the inbox and activity notifications. When something happens on a task you care about, you find out: in the inbox on web, desktop and mobile, by push, or in a digest.", "[pause: 1.5]"])

S(dia("Why it is harder than it looks", "One change, three people, three promises", "tension",
      chip=chips("1 story", "0 buzz", "0 after"), cap="One task at 9:00: a burst of edits, a reader on two devices, a person removed mid-window"), [
 "C: Here is the hook, as one picture.",
 "C: Bob edits the launch plan eight times in ninety seconds. Ana, a follower, should get one story and at most one push.",
 "C: She reads it on her laptop: her phone must not buzz, and every badge must drop.",
 "C: And Dan, removed while a story waits to be sent, must never see it.",
 "C: So the inbox is the record, and push is a hint it can take back."])

S(plain("Before the design", "What this question grades", table(["Axis", "Weak signal", "Strong signal"], [
  ["<b>Requirements</b>", "“Send a push to followers”", "Asks who, how fast, and what a user must never see"],
  ["<b>Correctness</b>", "A row and a push per event", "One story per burst; one writer per user; access re-checked at send"],
  ["<b>Trade-offs</b>", "Picks a queue and stops", "Fold on write vs on read; window length vs first-push latency"],
  ["<b>Platforms</b>", "Each device counts its own badge", "Read state as server data, a sequence, silent push"],
  ["<b>Operations</b>", "Queue depth and errors", "Every event ends in one outcome; a canary mention"]], "bt xs sig") +
  grade("Noise is a bug. A burst is one story, and a read on one device is a read on all.")), [
 "N: What this question grades.", P,
 "N: Requirements: who, how fast, and what must never happen.", P,
 "N: Correctness: one story per burst, one writer per user.", P,
 "N: Trade-offs: fold on write or on read; the window against the first push.", P,
 "N: Platforms: read state as server data.", P,
 "N: Operations: every event ends in one counted outcome.", P,
 "C: And the rule I'll keep all round: noise is a bug."])

S(plain("Requirements · the scale line", "Three numbers every estimate starts from", '<div class="tiles" style="--n:3">'
  '<div class="tile blue"><b>26 B writes</b><span>a month: 10 M daily members, 10 k/s on average</span></div>'
  '<div class="tile"><b>90 days</b><span>of inbox history, on ~3 devices each</span></div>'
  '<div class="tile red"><b>5 × · 50 k/s</b><span>Monday 9 a.m. in each region</span></div></div>' +
  line("Size for the Monday peak, and for one burst: 8 edits in 90 s, or one rule touching 10,000 tasks.", "a")), [
 "C: The interviewer gives me the scale, and I write it down first.", P,
 "C: Ten million daily members, twenty-six billion task writes a month: ten thousand a second.", P,
 "C: Ninety days of inbox, on about three devices each.", P,
 "C: And the peak: Monday at nine in each region, five times the average, fifty thousand writes a second.", P,
 "C: So I size for the peak, and for bursts: eight edits in ninety seconds, or one rule touching ten thousand tasks."])

def clar(n, q, a, ask, ans, so):
    S(f'<div class="who">Clarifying question {n} of 4</div><div class="qq">{q}</div><div class="ans">{a}</div>',
      ["C: " + ask, P, "I: " + ans, "C: " + so], cls="qs")

clar(1, "Who hears about a change?", "The assignee, collaborators and followers of the task, and anyone @mentioned. Never the person who did it.",
     "Who should hear about a change on a task?", "The assignee, the collaborators and the followers, and anyone mentioned. Never the person who made the change.",
     "Then recipients come from the work graph, and I keep why each one is there. That reason drives ranking later.")
clar(2, "How fast, on which channel?", "An @mention or an assignment pushes within 3 s. The inbox shows a change within 1 s. The rest can wait, or go in a daily email.",
     "How fast, and on which channel?", "A mention or an assignment should push within three seconds. The inbox should show any change within a second. The rest can wait, or go in a daily email.",
     "So there are classes: urgent, normal and digest. And the inbox is the record; push is a channel.")
clar(3, "What must a user never see?", "The same change twice, their own action, anything after losing access, and a buzz for something already read.",
     "What must a user never see?", "The same change twice. Their own action. Anything about a project after losing access. And a buzz for something they've already read.",
     "Those four nevers are my safety properties.")
clar(4, "Which platforms?", "Web, desktop and iOS and Android apps; one person is usually signed in on all three.",
     "Which platforms, and at once?", "Web, desktop, and the iOS and Android apps. Most people are signed in on all three.",
     "Then read state and the badge can't live on a device. They're server data.")

S(plain("Requirements · functional", "Four things the system must do", cards(
  ("", "FR1 · Notify", "Resolve who hears about each task change (assignee, collaborators, followers, mentions), never the actor."),
  ("grn", "FR2 · Inbox", "List stories, mark read, archive; the unread count, the same on every device."),
  ("amb", "FR3 · Push", "Urgent now; normal later if still unread; the rest in a daily digest."),
  ("", "FR4 · Settings", "Mute a project or a kind of event; quiet hours in the user's time zone."), cols=2)), [
 "C: Four functional requirements.", P,
 "C: One, notify: resolve who hears about each change, never the actor.", P,
 "C: Two, the inbox: list, read, archive, and one unread count on every device.", P,
 "C: Three, push: urgent now, normal later if it's still unread, and the rest in a daily digest.", P,
 "C: Four, settings: mute a project or a kind of event, and quiet hours in the user's own time zone."])

S(plain("Requirements · properties", "What must never happen, and what must eventually happen", cards(
  ("red", pid("S1"), "One burst on one task is one story and at most one push for each person; never their own action."),
  ("red", pid("S2"), "After losing access to a project, nothing new about it appears, and what was waiting is withdrawn."),
  ("grn", pid("L1"), "An @mention reaches the phone within 3 s p99; the inbox within 1 s."),
  ("grn", pid("L2"), "A read on one device shows on every device within 2 s, badge included."), cols=2)), [
 "C: As properties, so every fix can say which one it protects.", P,
 f"V: {ps('S1')}: one burst on one task is one story, and at most one push, for each person. Never their own action.", P,
 f"V: {ps('S2')}: after losing access to a project, nothing new about it appears, and what was waiting is withdrawn.", P,
 f"C: And two liveness properties. {ps('L1')}: a mention reaches the phone within three seconds at the ninety-ninth percentile, the inbox within one.", P,
 f"C: {ps('L2')}: a read on one device shows on every device within two seconds, badge included."])

S(plain("Requirements · scope", "In, and out on purpose", cards(
  ("grn", "In scope", "Recipients, folding, ranking, the inbox and its read state, push decisions, digests, retraction."),
  ("red", "Out, on purpose", "The push and email vendors and their receipts (SD-12). The automation rules engine. Chat. The task editor itself.")) +
  line("Producers never choose recipients: the pipeline does, from the work graph.", "")), [
 P, "C: In scope: recipients, folding, ranking, the inbox, push decisions and retraction.", P,
 "C: Out, on purpose: the vendors and receipts, which is S-D twelve; the rules engine; chat.", P,
 "C: One I'd say aloud: product teams never choose recipients. The pipeline does, from the work graph."])

stage("C4 level 1 · system context", "The system in its context, before any boxes inside it", "c4-context", [
 "C: Before any boxes inside it, the system in its context.", P,
 "C: The member, on web, desktop and phone, over HTTPS and a live socket.", P,
 "C: In the middle, inbox and notifications, one box for now.", P,
 "C: APNs and FCM, the mobile push services, called asynchronously.", P,
 "C: And an email service, for the daily digest."],
 cap="C4 system context: members on three platforms, the push services, email")

key("The core", "The core is three things: <em>recipients from the work graph</em>, minus the actor; <em>one story per person and task</em>, folded by one writer per user; and <em>push as a decision made at send time</em> from urgency, presence and access.", [
 "V: The core is three things. Recipients from the work graph, minus the actor. One story per person and task, folded by one writer per user. And push as a decision made at send time, from urgency, presence and access.", "[pause: 0.8]",
 "N: The candidate settled who, how fast, and what must never happen before drawing a box. That's the scoping signal."])
