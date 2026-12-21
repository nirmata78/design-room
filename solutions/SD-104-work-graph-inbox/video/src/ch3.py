from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model, derived (GUIDELINES §3.4, §3.5) ─────────────────────────
chapter(3, "API and data model", 2, "Journeys → contracts → entities → columns", [
 "C: Chapter three. Three journeys, the contracts that fall out of them field by field, then the entities and the columns, a few at a time."])

# ═════════ 3.1 · journeys → API ═════════
subchapter("3.1", "Journeys → API", ["N: Three point one: one journey per core requirement. Watch what is known where."])

stage("3.1 · journey for FR1", "Bob comments; who hears about it?", "j-notify", [
 "C: FR1. Bob comments on task forty-one and mentions Ana.", P,
 "C: His client knows the task and the text.", P,
 "C: It posts the comment to the work graph API.", P,
 "C: The API commits it, exactly as today. Nothing new in the write.", P,
 "C: The database's change log carries the row change, asynchronously.", P,
 "C: The log knows the task, actor and mentions; not who follows.", P,
 "C: So the pipeline asks the work graph: assignee, collaborators, followers.", P,
 "C: Cy is the assignee, Ana a follower, and Bob is the actor.", P,
 "C: Bob is dropped: never your own action.", P,
 "C: And Cy and Ana each get a story in their inbox."],
 cap="Journey FR1: the write is unchanged; the pipeline resolves recipients from the change log")

api_build("3.1 · the event for FR1", "What the change log carries, field by field", "EVT task.commented", [
  ("EVT task.commented  (Kafka, key task_id)", ("FR1",)),
  ('{"event_id": "e-9120",', ("S1",)),
  (' "task_id": "t-41", "actor_id": "bob",', ("FR1", "S1")),
  (' "type": "comment", "mentions": ["ana"],', ("FR1", "FR3")),
  (' "project_id": "p-9", "at": "10:00:05"}', ("S2",))], [
 "C: The contract here is internal: the event the change log carries.", P,
 "C: A task event, on Kafka, keyed by the task.", P,
 f"C: An event ID, so a replay after a crash is recognised. That's {ps('S1')} at the source.", P,
 "C: The task and the actor: the actor so the pipeline can drop them.", P,
 "C: The type and the mentions: a mention makes that person a recipient, and makes it urgent.", P,
 f"C: And the project and the time: the project is what access is checked against, for {ps('S2')}. What's cut, said aloud: the comment text, which the inbox renders at read time with the reader's permissions, and a recipient list. Producers never choose recipients."])

stage("3.1 · journey for FR2", "Ana opens her inbox on a new phone", "j-inbox", [
 "C: FR2. Ana opens her inbox on a new phone.", P,
 "C: The phone knows her session, and nothing else.", P,
 "C: It asks the inbox API for the newest thirty stories.", P,
 "C: The inbox API reads Ana's stories, newest first.", P,
 "C: Thirty stories, and five are unread.", P,
 "C: It returns the stories, the count and a cursor."],
 cap="Journey FR2: one user's stories, newest first, with the count")

api_build("3.1 · API for FR2", "GET the inbox: stories, the count and a position", "GET /v1/inbox", [
  ("GET /v1/inbox?cursor=c-301&limit=30", ("FR2",)),
  ('{"stories": [{"id": "s-77", "task": "t-41",', ("FR2",)),
  ('   "summary": "Bob commented",', ("FR2",)),
  ('   "read": false}],', ("FR2",)),
  (' "unread": 5, "seq": 812,', ("FR2", "L2")),
  (' "cursor": "c-331"}', ("FR2",))], [
 "C: The contract.", P,
 "C: GET the inbox, with a cursor and a limit: the inbox is paged, newest first.", P,
 "C: Each story: an ID and the task,", P,
 "C: a summary,", P,
 "C: and whether it's read.", P,
 f"C: The unread count, and a sequence: the position of this user's inbox state. Every device will compare sequences; that's {ps('L2')}.", P,
 "C: And the next cursor."])

stage("3.1 · journey for FR2 · read", "Ana reads on her laptop", "j-read", [
 "C: Then Ana reads a story on her laptop.", P,
 "C: The laptop marks s-seventy-seven read.", P,
 "C: The inbox API sets the read time and drops the count from five to four.", P,
 "C: The laptop shows four.", P,
 "C: And in version one, the phone still says five until it asks again. Remember that."],
 cap="Journey FR2, read: the laptop is right at once; the phone is not")

api_build("3.1 · API for FR2 · read", "POST a read: the answer is the new state", "POST /v1/inbox/stories/{id}:read", [
  ("POST /v1/inbox/stories/s-77:read", ("FR2",)),
  ('{"client_seq": 812}', ("L2",)),
  ('200 {"unread": 4, "seq": 813}', ("FR2", "L2"))], [
 "C: The contract.", P,
 "C: POST a read on one story. Repeating it is harmless.", P,
 "C: The sequence the client last saw, so the server can tell what it's missing.", P,
 "C: And the answer is the new state: four unread, sequence eight thirteen. The client never computes its own count."])

S(plain("3.1 · every interface", "Five interfaces, each tagged with what needs it", table(["Interface", "Serves", "The deciding field or choice"], [
  ["<code>EVT task.*</code> on the change log", "FR1", "event_id, actor, mentions, project; no recipients"],
  ["<code>GET /v1/inbox</code>", "FR2", "unread and seq, from the server"],
  ["<code>POST …/{id}:read</code> · <code>:archive</code>", "FR2", "returns the new count and seq"],
  ["<code>PUT /v1/devices/{id}</code>", "FR3", "a push token per device and platform"],
  ["<code>PATCH /v1/settings</code>", "FR4", "mutes per project or type; quiet hours, time zone"]], "bt xs mx")), [
 "C: All the interfaces on one slide.", "[+3]",
 "C: The three we derived,", P,
 "C: plus device registration with a push token,", P,
 "C: and settings: mutes and quiet hours."])

# ═════════ 3.2 · entities and names ═════════
subchapter("3.2", "Entities and names", ["N: Three point two: what the journeys talk about, and the one cardinality that matters."])

stage("3.2 · conceptual model", "Users, tasks, stories and devices", "erd-concept", [
 "C: Four things, identity only.", P, "C: A user,", P, "C: and a task.", P,
 "C: Users follow tasks, many to many.", P,
 "C: A story,", P, "C: which belongs to exactly one user,", P,
 "C: and is about exactly one task. The property hides here: for one user and one task, at most one story is open at a time.", P,
 "C: And a device,", P, "C: owned by one user."],
 cap="Conceptual model (Chen): USER follows TASK; USER receives STORYs; a STORY is about one TASK; USER owns DEVICEs")

S(plain("3.2 · naming and boundaries", "An event is not a story", table(["Name", "What it is", "Owner and store"], [
  ["<b>an event</b>", "one change to one task; the same for everyone", "the change log; hours"],
  ["<b>a story</b>", "what one person sees about one task, folded", "the inbox store; 90 days"],
  ["<b>inbox state</b>", "one person's unread count and sequence", "one row per user"]], "bt sm") +
  line("Folding turns events (per task) into stories (per person): the key changes from task to user.", "a")), [
 "C: The names I'd defend.", P,
 "C: An event: one change, the same for everyone, kept hours.", P,
 "C: A story: what one person sees about one task, kept ninety days.", P,
 "C: Inbox state: one person's count and sequence.", P,
 "C: So the key changes from task to person on the way. Challenge one is about exactly that."])

# ═════════ 3.3 · the physical model, column group by column group ═════════
subchapter("3.3", "The physical model", ["N: Three point three: one model, a few columns at a time."])

stage("3.3 · physical · follower and story", "follower, and the story keyed by user", "erd-3a", [
 "C: From FR1.", P,
 "C: Follower already exists in the work graph database: task, user, and the reason, assignee, collaborator or follower. That reason is the ranking signal later.", P,
 "C: Story: the user is the partition key, and a time-ordered story ID sorts the inbox newest first. The table the design hinges on.", P,
 "C: Then the task it's about, and the summary."],
 cap="Physical model, step 1: follower (existing) and story, partitioned by user")

stage("3.3 · physical · read state", "read_at, and one row of inbox state", "erd-3b", [
 "C: From the read journey.", P,
 "C: A read time on the story.", P,
 "C: And inbox state: one row per user with the unread count and the sequence. A badge is one row read, not a count."],
 cap="Physical model, step 2: story.read_at and inbox_state")

stage("3.3 · physical · devices", "A push token per device", "erd-3c", [
 "C: From FR3.", P,
 "C: Device: user, device, platform and the push token."],
 cap="Physical model, step 3: device")

S(dia("3.3 · a story's lifecycle", "What the FRs need a story to be", "state-story-v1",
      cap="A story: unread, then read, then archived"), [
 "C: The lifecycle, from the requirements alone.", P,
 "C: A story starts unread, and counts in the badge.", "[+2]",
 "C: Opening it or marking it read, on any device, makes it read.", "[+2]",
 "C: And archive takes it out of the list.",
 "N: Nothing yet about windows or access. Each comes with the challenge that needs it."])
