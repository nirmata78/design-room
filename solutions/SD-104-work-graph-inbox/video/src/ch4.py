from dsl import *
import stack
P = "[+]"
B = lambda x: f'<span class="bad">{x}</span>'
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])
T = 4   # challenges

# ───────────────────────── 4 · C4 evolution through interviewer challenges ─────────────────────────
chapter(4, "Design, driven by challenges", 3, "V1 is the C4 container view; every challenge changes it", [
 "C: The design. Version one is the simplest thing that works for the happy path. Then the interviewer breaks it four times."])

stage("C4 level 2 · containers", "The simplest design: a pipeline beside the write", "v1", [
 "C: Version one, in the order a change travels.", P,
 "C: The member, on any device.", P,
 "C: The work graph API, the existing service for task reads and writes.", P,
 "C: The work graph database, MySQL, as today.", P,
 "C: The change log: row changes in Kafka, from the fan-out estimate.", P,
 "C: The activity pipeline: recipients, and in V1 one story per event.", P,
 "C: The inbox store: stories by user, ninety days.", P,
 "C: The inbox API: list and read.", P,
 "C: The push dispatcher, which in V1 sends a push for every story,", P,
 "C: through APNs and FCM."],
 vtag="V1", cap="V1: change log → activity pipeline → inbox store and push dispatcher; the task write is untouched")

stage("Flow · FR1 to FR3 on V1", "A comment becomes a story and a push", "flow-v1", [
 "C: The happy path, numbered, once.", P,
 "C: One: Bob edits through the API.", P, "C: Two: the API commits.", P,
 "C: Three: the row change lands on the log.", P, "C: Four: the pipeline reads it.", P,
 "C: Five: it looks up the followers.", P, "C: Six: it writes a story per recipient.", P,
 "C: Seven: it hands a send to the dispatcher.", P, "C: Eight: the push goes out.", P,
 "C: Nine: Ana opens her inbox,", P, "C: ten: which reads her partition. FR1 to FR3, end to end."],
 cap="V1 happy path: commit, change log, recipients, story, push; the inbox read")

S(tech(**ST.tech("inbox")), ST.say("inbox"))

# ───────── Challenge 1 · eight edits, eight buzzes (the crux) ─────────
challenge(1, T, "Eight edits, eight buzzes", "Bob edits the launch plan eight times in ninety seconds. Ana follows it. What does Ana's phone do, and what does her badge say?",
          ["N: Challenge one is the crux. Most answers add a debounce. The grade is for where the fold happens, and who is allowed to write it."], crux=True, race=True)

stage("Challenge 1 of 4 · the trace", "Eight stories, and a count that drifts", "seq-c1-burst", [
 "C: Trace version one.", P,
 "C: From nine to nine oh one twenty, Bob makes eight edits to task forty-one.", P,
 "C: The log is partitioned by task, one item per event.", P,
 "C: Worker A takes all eight,", P,
 f"C: and Ana gets eight stories and eight buzzes. {ps('S1')} broken.", P,
 "C: Meanwhile worker B handles Cy's comment on another task Ana follows.", P,
 "C: Both read Ana's unread count as five, and both write six.", P,
 "C: Her badge says six, her inbox shows seven new. That's chapter two's hundred and fifty races a second."],
 q=True, red=True, cap="Challenge 1 trace: one story per event, and two workers writing one user's count")

stage("Challenge 1 of 4 · the break", "Per event, and per task", "v1-break", [
 "C: Version one, with the problem marked.", P,
 "C: The pipeline writes per event, and its workers are split by task, so several of them write one user's state.", P,
 "C: And the dispatcher sends whatever it's given."],
 q=True, red=True, cap="V1: the pipeline and the dispatcher, where the noise and the race happen")

S(plain("Challenge 1 of 4 · the options", "Four places a fold could happen", table(["Approach", "Keeps " + pid("S1"), "Fails when"], [
  ["A · a story and a push per event (V1)", "no", "8 buzzes per burst"],
  ["B · fold on read in the inbox API", "in the list only", "runner-up R1: next"],
  ["C · a delayed job per event that checks for newer ones", "mostly", "8 timers per burst, 15 k a second, most cancelled"],
  ["D · fold on write, one writer per user", "yes", "to be earned: after R1"]], "bt xs mx")), [
 "C: Four places the fold could happen.", P,
 "C: A is version one: per event.", P,
 "C: B, keep every event and fold when the inbox is read. The one an interviewer will propose. Runner-up R1.", P,
 "C: C, a delayed job per event that checks for newer ones when it fires. Eight timers per burst, fifteen thousand a second, most of them cancelled. One row is enough for it.", P,
 "C: And D, fold on write with one writer per user. Let me earn it against R1."])

runner_up(1, ST.runner(1, "R1"), dict(
  view=[
 "C: Runner-up R1, drawn on the same board.", P,
 "C: Version one, exactly where we left it.", P,
 "C: The inbox API is coloured: it would group events when the inbox is read,", P,
 "C: and the inbox store would hold one row per event."],
  how=[
 "C: How it works.", P,
 "C: One row per event: eight rows.", P,
 "C: Ana opens her inbox.", P,
 "C: The API reads her last three hundred rows,", P,
 "C: and groups them by task: one story.", P,
 "C: Ana sees one story.", P,
 "C: Simple writes, and a folded inbox. That's the attraction."],
  breaks=[
 "C: Where it breaks.", P,
 "C: The dispatcher still sees one row per event,", P,
 "C: and sends eight pushes. A push can't be folded on read.", P,
 "C: Then the badge: how many unread stories?", P,
 "C: Group every unread row: up to three thousand.", P,
 "C: At thirty-five thousand reads a second, a hundred million rows a second."],
  keeps=[
 "C: So what does the pick keep from R1?", P,
 "C: Simple writes of what happened, and the raw events behind an expanded story.", P,
 "C: What it adds: fold at write time, per user and task, so the push decision and the counter see one story, not eight events."]))

mech_slide(1, T, "Fold on write, one writer per user", pid("S1"),
           "Re-key items by recipient; one partition, one worker per user. The first item opens a story (SET if absent, 90 s); later items update it; at window close, one send candidate. Urgent items push at once.",
           "Eight stories and eight pushes per burst; two workers on one user's story or count.",
           "A second Kafka hop; a Redis key and timer per open story; a normal push up to 90 s later.", [
 "C: Now the mechanism, earned: fold on write, with one writer per user.", P,
 f"C: It protects {ps('S1')}.", P,
 "C: Items are re-keyed by recipient, so one worker owns each user. The first item for a user and a task opens a story for ninety seconds; later ones update it; at window close, one send. A mention pushes at once.", P,
 "C: It rules out eight stories and eight pushes per burst, and two workers writing one user's story or count.", P,
 "C: It costs a second hop, a key and a timer per open story, and normal pushes up to ninety seconds later."], part="Mechanism")

stage("Challenge 1 of 4 · the fix", "Fold state beside the pipeline", "v2", [
 "C: Version two. Everything stays where it was.", P,
 "C: New: the fold state, in Redis. One key per open story, and a sorted set of window deadlines per partition."],
 vtag="V2", cap="V2: fold state added; the change log is re-keyed by recipient")

stage("Mechanism 1 · as a sequence", "One partition, one open story, one send", "seq-fold", [
 "C: As a sequence.", P,
 "C: Every item for Ana now arrives on her partition, in order.", P,
 "C: The folder takes item one: Ana, task forty-one, normal.", P,
 "C: It sets the open key for Ana and the task, if absent, until nine oh one thirty.", P,
 "C: It writes story s-seventy-seven, count one, and moves her unread count from five to six. One writer, so no race.", P,
 "C: Items two to eight find the open story,", P,
 "C: and update it: count eight; the unread count stays six.", P,
 "C: At nine oh one thirty the deadline fires.", P,
 "C: And the dispatcher gets one send candidate."],
 cap="Folding as a sequence: one owner per user, one open story, one send at window close")

S(plain("Challenge 1 of 4 · the fix, one level down", "What exactly is written, and when",
  strip(("fixb", "Mechanism", "Key: open:{user}:{task} → story_id, SET NX with a 90 s TTL; the deadline in a sorted set per partition. Story row updated in place: count, actors, summary. The counter moves only when a story opens."),
        ("whyb", "Covers, and does not", "Bursts on one task and races on one user. A rebalance resumes from the committed offset and Redis; losing Redis costs at most one extra push, never a lost story.")) + rejl(*ST.rej(1))), [
 "C: One level down.", P,
 "C: The key is open, user, task, set only if absent, with a ninety-second TTL; the deadline sits in a sorted set. The unread count moves only when a story opens.", P,
 "C: A rebalance resumes from the offset and Redis. Losing Redis costs at most one extra push, never a lost story.", P,
 "C: Rejected: a row and a push per event. Bob's eight edits become eight buzzes for every follower."])

S(tech(**ST.tech("resolver")), ST.say("resolver"))

stage("Challenge 1 of 4 · the data delta", "The story knows its window", "erd-c1", [
 "C: The data delta, marked new.", P,
 "C: An event count and the window's end, on the story."],
 cap="Data delta, challenge 1: story.event_count, story.window_end")

api_build("Challenge 1 of 4 · the API delta", "A story says what it folded", "GET /v1/inbox", [
  ('{"stories": [{"id": "s-77", "task": "t-41",', (), "old"),
  ('   "summary": "Bob commented",', (), "old"),
  ('   "count": 8, "actors": ["bob"],', ("S1", "FR2")),
  ('   "read": false}],', (), "old")], [
 "C: The contract gains a field group, marked new. The story as before,", P,
 "C: plus how many changes it folded and who made them: Bob made eight changes. Expanding the story reads the events behind it."],
 delta=True)

push("At 9:00 a rule reassigns 10,000 tasks to Ana. At 9:00:10 Cy @mentions her. What does she get, and when?")
S(plain("Challenge 1 of 4 · one level deeper", "A rule run is one story, and it never blocks a mention", cards(
  ("grn", "Fold per (user, actor, run)", "Automation items carry a run ID; 10,000 assignments become one story, “Rule Triage assigned you 10,000 tasks”, with the rows behind it."),
  ("grn", "Lanes", "Bulk runs go to the normal lane; mentions to the urgent lane, with its own consumers."),
  ("amb", "Urgent skips the window", "Cy's mention pushes at once (budget 3 s); it opens its own story."), cols=3)), [
 "C: Two things at once.", P,
 "C: Automation folds per user, actor and run: ten thousand assignments, one story.", P,
 "C: That goes to the normal lane. Mentions have their own urgent lane with its own consumers, so nothing queues in front of them.", P,
 "C: And Cy's mention skips the window and pushes at once."])

say_slide(["Re-key by recipient: one writer per user",
           "One open story per user and task, 90 s; urgent pushes at once",
           "Rule runs fold per actor and run, on the normal lane"], [
 P, "V: If asked, I'd say: I re-key items by user, so one writer owns each inbox and nothing races.", P,
 "V: One story per user and task for ninety seconds; only urgent items push before it closes.", P,
 "V: Automation folds per run, on the normal lane, never ahead of a mention.", "[pause: 1.0]",
 "N: That fix creates the next question: one push per burst. But should Ana get even that one?"])

# ───────── Challenge 2 · reading on the laptop, the phone buzzes ─────────
challenge(2, T, "Reading on the laptop, the phone buzzes", "Ana has the task open on her laptop when Bob comments. A minute later her phone buzzes for it, and its badge still says 5 after she has read everything. Fix it.",
          ["N: Challenge two is the multiple-platforms topic. The grade is for treating read state as data, and deciding the push when it's sent."])

stage("Challenge 2 of 4 · the trace", "A buzz for something already read", "seq-c2-buzz", [
 "C: The trace.", P,
 "C: At ten, Ana has task forty-one open on her laptop.", P,
 "C: Bob comments on it.", P,
 "C: The comment appears on her open task.", P,
 "C: Ninety seconds later the window closes, and the dispatcher gets a normal send.", P,
 "C: Her phone gets the push,", P,
 f"C: and buzzes for something she watched arrive, with a badge that's still five. {ps('L2')} broken, and {ps('S1')} in spirit."],
 q=True, red=True, cap="Challenge 2 trace: the push ignores what Ana is looking at; the phone keeps its own count")

stage("Challenge 2 of 4 · the break", "The dispatcher decides blind; the devices count alone", "v2-break", [
 "C: Version two, with the problem marked.", P,
 "C: The dispatcher sends without knowing what Ana is looking at, or whether she's read it.", P,
 "C: And the inbox API answers the device that asked. The others find out when they ask."],
 q=True, red=True, cap="V2: the dispatcher and the inbox API, where the buzz and the stale badge happen")

S(plain("Challenge 2 of 4 · ranking", "The class comes from closeness, the event and settings", table(["Reason (follower.reason)", "Event", "Class"], [
  ["mentioned, or assigned to me", "any", "<b>urgent</b>: push now"],
  ["assignee or collaborator", "comment, due date, status", "<b>normal</b>: at window close, if still unread"],
  ["follower", "comment", "<b>normal</b>"],
  ["follower", "field edits, rule runs", "<b>digest</b>: inbox only, daily email"],
  ["muted project or quiet hours", "anything but urgent", "inbox only; the push waits for the morning"]], "bt xs mx")), [
 "C: First, ranking: closeness, the event, and settings.", P,
 "C: Mentioned or assigned: urgent.", P,
 "C: Assignee or collaborator, on a comment, a date or a status: normal, pushed at window close if still unread.", P,
 "C: A follower's comment: normal too.", P,
 "C: A follower's field edits or rule runs: digest, inbox and the daily email.", P,
 "C: Muted or quiet hours: inbox only until the morning, in the user's time zone."])

mech_slide(2, T, "Decide the push at send time; read state as data", pid("L2"),
           "Clients heartbeat what they view (30 s TTL). At send: viewing the task → skip; active elsewhere → hold; still unread? Reads go through the user's partition: count and seq, pushed on every live feed and as a silent push.",
           "A buzz for what is on screen or already read; a badge that differs by device.",
           "A heartbeat per open client; a silent push per read; presence is advisory.", [
 "C: The mechanism: decide the push when it's sent, and treat read state as data.", P,
 f"C: It protects {ps('L2')}, and keeps the spirit of {ps('S1')}.", P,
 "C: Clients report what they're viewing. At send time the dispatcher skips the push if Ana is viewing the task or has read it, and holds it if she's active elsewhere. A read goes through her partition, and the new count and sequence go to every device.", P,
 "C: It rules out a buzz for something on screen or already read, and a badge that differs by device.", P,
 "C: It costs a heartbeat per client and a silent push per read. Presence is advisory: if it's down, we send."], part="Mechanism")

stage("Challenge 2 of 4 · the fix", "Presence beside the dispatcher", "v3", [
 "C: Version three. Everything stays where it was.", P,
 "C: New: presence, in Redis, written by the inbox API from heartbeats, and read by the dispatcher with one more question, still unread, to the inbox."],
 vtag="V3", cap="V3: presence added; the dispatcher decides at send time")

stage("Mechanism 2 · as a sequence", "Skip the push; clear the badge everywhere", "seq-presence", [
 "C: As a sequence.", P,
 "C: Ana's laptop sends a heartbeat every fifteen seconds: viewing task forty-one.", P,
 "C: The inbox API sets view for Ana, with a thirty-second TTL.", P,
 "C: At window close the dispatcher asks: is Ana viewing task forty-one?", P,
 "C: Yes. Skip the push, and mark the story seen.", P,
 "C: At ten oh two she reads another story on the laptop.", P,
 "C: Through her partition: unread five to four, sequence eight thirteen.", P,
 "C: Every open client gets the new state on its live feed,", P,
 "C: and the phone gets a silent push: badge four, and remove that story's notification from the lock screen."],
 cap="Presence and read sync as a sequence: the decision at send time; one state, every device")

S(plain("Challenge 2 of 4 · the fix, one level down", "What the dispatcher checks, in order",
  strip(("fixb", "Mechanism", "At send: class → settings and quiet hours → viewing this task? skip, mark seen → active elsewhere? hold normal 2 min → read_at set? skip → send with a minimal preview. Silent pushes carry badge = unread at seq."),
        ("whyb", "Covers, and does not", "Buzzes for what is seen or read; badges that disagree. Not a phone that is offline: it reconciles by sequence when it returns (next).")) + rejl(*ST.rej(2))), [
 "C: One level down, the dispatcher's checks in order.", P,
 "C: Class, settings, viewing, active elsewhere, already read; only then send. Every silent push carries the count at a sequence.", P,
 "C: It covers buzzes for what is seen or read, and badges that disagree. Not a phone that's offline. That's the push.", P,
 "C: Rejected: each device keeping its own unread count. The phone says five after Ana read everything on the laptop."])

stage("Challenge 2 of 4 · the data delta", "Class, push state, and what the badge shows", "erd-c2", [
 "C: The data delta, marked new.", P,
 "C: On the story, its class and its push state: held, sent, or skipped because it was seen or read.", P,
 "C: And on each device, the sequence its badge last showed."],
 cap="Data delta, challenge 2: story.class, story.push_state, device.badge_seq")

api_build("Challenge 2 of 4 · the live feed", "One frame per change of a user's inbox state", "WS /v1/inbox/feed", [
  ('{"op": "inbox", "seq": 813,', ("L2",)),
  (' "unread": 4,', ("FR2", "L2")),
  (' "read": ["s-88"], "upserted": []}', ("FR2", "L2"))], [
 "C: The live contract, new.", P,
 "C: A frame for the inbox, at a sequence.", P,
 "C: The unread count at that sequence,", P,
 "C: and what changed: stories read, stories added or updated. A client that sees a gap in the sequence asks for the changes since its last one."])

push("Ana's phone is offline for an hour on a plane. She reads 20 stories on her laptop. Then the phone lands.")
S(plain("Challenge 2 of 4 · one level deeper", "Reconcile by sequence, not by replay", cards(
  ("grn", "Ask from the last seq", "The app sends its last seq (792); the server returns the inbox state at 813 and the stories changed since: one round trip."),
  ("grn", "Collapse silent pushes", "Silent pushes use one collapse key per user, so the services keep only the newest badge, not 20."),
  ("amb", "Stale is ignored", "A device applies a badge only if its seq is newer than device.badge_seq."), cols=3)), [
 "C: The phone comes back.", P,
 "C: It sends its last sequence and gets the state and the changes since. One round trip.", P,
 "C: Silent pushes share one collapse key, so only the newest badge is kept.", P,
 "C: And a device ignores a badge older than the one it shows."])

say_slide(["Ranked from closeness, event and settings",
           "Push decided at send: viewing, active, still unread",
           "Read state is server data: count, sequence, silent push"], [
 P, "V: If asked, I'd say: the class comes from closeness, the event and settings; only mentions and assignments are urgent.", P,
 "V: The push is decided when it's sent: skipped if seen or read, held if active elsewhere.", P,
 "V: Read state is server data: one count and one sequence, pushed to every device and reconciled by sequence.", "[pause: 1.0]",
 "N: That fix creates the next question. Holding pushes until send time is safer for noise. Is it safe for access?"])

# ───────── Challenge 3 · removed, then buzzed ─────────
challenge(3, T, "Removed, then buzzed", "At 10:00 Bob changes the budget on a task in project p-9. At 10:00:40 Dan is removed from p-9. At 10:01:30 Dan's lock screen says “Bob changed the budget”. How?",
          ["N: Challenge three is security. A held notification is data waiting to leave; it must be checked when it leaves."])

stage("Challenge 3 of 4 · the trace", "Checked when it arrived, sent after removal", "seq-c3-revoke", [
 "C: The trace.", P,
 "C: At ten, Bob changes the budget on task seventy-seven, in project p-nine.", P,
 "C: Dan follows it, so story s-five opens, held until ten oh one thirty.", P,
 "C: At ten oh forty, an admin removes Dan from p-nine.", P,
 "C: In version two, nothing looks at held stories.", P,
 "C: At ten oh one thirty the window closes,", P,
 "C: and Dan's lock screen shows: Bob changed the budget.", P,
 f"C: And s-five is still in his inbox. {ps('S2')} broken. One point three five million stories are held at any moment."],
 q=True, red=True, cap="Challenge 3 trace: access checked when the event arrived, not when the push left")

stage("C4 level 3 · the activity pipeline", "Inside the pipeline, as V3 has it", "comp-pipeline-c3", [
 "C: Before the fix, one level down: the pipeline's components.", P,
 "C: The recipient resolver reads the log,", P,
 "C: and looks up followers and settings in the work graph.", P,
 "C: The ranker sets the class.", P,
 "C: The story folder keeps open stories in Redis and writes the inbox.", P,
 "C: And the access guard receives each closed story and puts it on a lane."],
 cap="C4 component view: the activity pipeline from the log to the lanes")

zoom("Challenge 3 of 4 · the break", "The guard only forwards", "guard-break", strip(("case", "Naive answer", "“Access was checked when the event arrived: Dan followed the task then.”"),
                  ("case", "Break", "The window is 90 s and the digest a day: access can change in between, and the inbox keeps what was written.")), [
 "C: The same picture, with the folder, the guard and the dispatcher in play.", P, "C: The access guard is marked.", P,
 "C: The naive answer: access was checked when the event arrived, and Dan followed the task then.", P,
 "C: But the window is ninety seconds, and a digest is a day. Access can change in between, and the inbox keeps what was written."], q=True, red=True,
 cap="C4 component zoom: the access guard forwards closed stories without checking again")

mech_slide(3, T, "Re-check at send; retract on revocation", pid("S2"),
           "Every send asks the work graph: can this user see this project now? (fail closed). A membership change is an item on the user's own partition: retract that project's stories, drop open ones, cancel held sends, silent-push removals.",
           "A lock-screen preview or an inbox story after removal.",
           "One access read per send (cached seconds); a retraction scan per removal.", [
 "C: The mechanism: check again at send, and retract on revocation.", P,
 f"C: It protects {ps('S2')}.", P,
 "C: Every send asks whether the user can see the project now, and fails closed. And a removal is an item on the user's own partition, so the guard retracts what's in the inbox, held, or delivered.", P,
 "C: It rules out a lock-screen preview, or an inbox story, after removal.", P,
 "C: It costs one access read per send, cached for seconds, and one retraction scan of the user's partition per removal."], part="Mechanism")

stage("Mechanism 3 · as a sequence", "Removal travels on Dan's own partition", "seq-retract", [
 "C: As a sequence.", P,
 "C: At ten oh forty the membership row changes: Dan leaves p-nine.", P,
 "C: Keyed by Dan, it's ordered with Dan's stories.", P,
 "C: The guard retracts his stories for project p-nine.", P,
 "C: It drops his open stories for p-nine, and cancels held sends.", P,
 "C: Anything already delivered gets a silent push that removes it.", P,
 "C: And every send, before it goes, re-checks access and fails closed.", P,
 "C: Dan sees nothing more of p-nine."],
 cap="Retraction as a sequence: ordered per user, at send time and on removal")

zoom("Challenge 3 of 4 · the fix", "The guard checks, and retracts", "guard-fix", strip(("fixb", "Mechanism", "send(s): if !can_see(user, s.project) → drop, outcome retracted. on member_removed(u, p): UPDATE story SET retracted_at WHERE user = u AND project = p; DEL open:u:*(p)."),
                  ("whyb", "Covers, and does not", "Held and future sends, the inbox, delivered notifications (best effort: a phone offline keeps it until it syncs). Not a screenshot already taken.")) + rejl(*ST.rej(3)), [
 "C: The fix, on the zoom.", P, "C: The access guard.", P,
 "C: One level down: drop a send the user can't see, recording retracted; on removal, mark that project's stories retracted and delete the open keys.", P,
 "C: It covers held and future sends, the inbox, and delivered notifications, best effort: a phone that's offline keeps it until it syncs. Not a screenshot someone already took.", P,
 "C: Rejected: checking access only when the event arrives. A story held ninety seconds, one point three five million at peak, is pushed to someone removed in between."],
 cap="C4 component zoom: the access guard re-checks at send and retracts on removal")

S(dia("Challenge 3 of 4 · a story's lifecycle, now", "Open, and retracted", "state-story",
      cap="A story: open while folding, then unread and read; retracted from open or unread when access is lost"), [
 "C: The lifecycle gains two states.", P,
 "C: Open, while it folds, at most ninety seconds.", "[+2]",
 "C: Unread when the window ends,", "[+2]",
 "C: read on any device,", "[+2]",
 "C: and retracted, from open,", P,
 "C: or from unread, when access is lost. Retracted stories are filtered on read and expire with the TTL."])

stage("Challenge 3 of 4 · the data delta", "The story knows its project", "erd-c3", [
 "C: The data delta, marked new.", P,
 "C: The project on the story, so a removal can find what to retract, and when it was retracted."],
 cap="Data delta, challenge 3: story.project_id, story.retracted_at")

push("The push is already on the lock screen, and the phone is offline. And what did it show?")
S(plain("Challenge 3 of 4 · one level deeper", "Show less, and take back what you can", cards(
  ("grn", "Minimal preview", "The lock screen shows actor and task name only; the text loads in the app, through the reader's current access."),
  ("grn", "Remove on next contact", "The removal silent push is queued with the badge; the app also drops retracted IDs when it syncs by seq."),
  ("amb", "Honest limit", "What was on screen before the removal stays seen. Say so; do not promise more."), cols=3)), [
 "C: Two answers and a limit.", P,
 "C: Show less: the lock screen has the actor and task name; the text loads in the app.", P,
 "C: Take back what you can: on its next sync the app drops retracted stories.", P,
 "C: And the honest limit: what was already seen stays seen."])

say_slide(["Access is re-checked at send, and fails closed",
           "A removal is an item on the user's partition: retract",
           "Minimal lock-screen previews; the text loads in the app"], [
 P, "V: If asked, I'd say: every send re-checks access, and fails closed.", P,
 "V: A removal is an item on the user's partition, so it retracts what's open, held or delivered, in order.", P,
 "V: And the lock screen shows only who and which task.", "[pause: 1.0]",
 "N: That fix creates the last question. Every decision here makes something not happen. How would you know the right things still happen?"])

# ───────── Challenge 4 · how would you know? ─────────
challenge(4, T, "All green, and mentions are late", "Users say mentions arrive late, and the inbox is noisy. Every dashboard is green. How would you have known first?",
          ["N: Challenge four is observability. Most of this system's outcomes are deliberate silences."])

S(trace("Challenge 4 of 4 · the trace", "A week of green", [
  ("Mon", "a rule change makes due-date edits ‘urgent’ for followers"),
  ("Mon →", "lag, error rate, queue depth: green; pushes per user per day: 4 → 19"),
  ("Wed", "the urgent lane is crowded; mentions take 40 s"),
  ("Fri", B("users mute the app; support tickets arrive"))],
  hedge=("What the dashboards saw", "Nothing. Every push was a 200 OK."),
  why_table="a week across the fleet: nothing is exchanged that shows the fault, so a timeline, not a sequence"), [
 "C: The trace.", P, "C: On Monday a ranking change makes due-date edits urgent for followers.", P,
 "C: Lag, errors and queue depth stay green. Pushes per user per day go from four to nineteen.", P,
 "C: By Wednesday the urgent lane is crowded, and mentions take forty seconds.", P,
 "C: By Friday, users mute the app.", P,
 "C: What did the dashboards see? Nothing. Every push was a two hundred OK."])

zoom("Challenge 4 of 4 · the fix", "A conservation auditor", "audit-fix", rejl(*ST.rej(4)), [
 P, "C: The fix is a component in the pipeline: the conservation auditor. Every stage records an outcome.", P,
 "C: Rejected: queue depth and error rates as the health signal. A late or swallowed mention is a two hundred OK."],
 cap="C4 component zoom: the conservation auditor")

S(plain("Challenge 4 of 4 · the fix, one level down", "Four checks with known answers", cards(
  ("grn", "Conservation", "Every event ends in one outcome: story, folded, suppressed (actor, muted, read, viewing), retracted, sent. Per minute: in = Σ outcomes."),
  ("grn", "Canary mention", "A synthetic user mentions another every minute per region; time to the test device's lock screen, p99 ≤ 3 s."),
  ("grn", "Noise guardrail", "Pushes per user per day and fold ratio, by class and event type; a jump pages the owner of the change."),
  ("", "Badge drift", "Sampled users: recount unread from the partition and compare with inbox_state."), cols=2)), [
 "C: One level down, four checks with known answers.", P,
 "C: Conservation: every event ends in exactly one outcome, and each minute the inputs equal the outcomes.", P,
 "C: A canary mention every minute per region, timed to a test device's lock screen.", P,
 "C: A noise guardrail: pushes per user per day by event type. Monday's jump would have paged.", P,
 "C: And badge drift: for sampled users, recount unread from the partition and compare it with the stored count."])

S(plain("Challenge 4 of 4 · reading the signals", "Symptoms in pairs", table(["Symptom", "Paired with", "Means"], [
  ["Canary mention late", "urgent lane depth up", "the urgent lane is crowded: who reclassified what?"],
  ["Pushes per user up", "one event type", "a ranking or producer change: roll it back"],
  ["Conservation gap", "one partition", "a stuck or skipping worker: page"],
  ["Badge drift", "after a rebalance", "a counter written twice: replay from the offset"]], "bt sm")), [
 "C: Read the symptoms in pairs.", P,
 "C: A late canary with the urgent lane backed up: something was reclassified as urgent. Find it.", P,
 "C: Pushes per user up for one event type: a ranking or producer change. Roll it back.", P,
 "C: A conservation gap on one partition: a worker stuck or skipping. Page.", P,
 "C: And badge drift after a rebalance: a counter written twice. Replay from the offset."])

say_slide(["Every event ends in one counted outcome",
           "A canary mention, timed to a lock screen, every minute",
           "Pushes per user per day is the noise guardrail"], [
 P, "V: If asked, I'd say: every event ends in one counted outcome, checked each minute.", P,
 "V: A canary mention is timed to a real lock screen against three seconds.", P,
 "V: And pushes per user per day is the noise guardrail, because noise is what users feel.", "[pause: 1.0]"])
