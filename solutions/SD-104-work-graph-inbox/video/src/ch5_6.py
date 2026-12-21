from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is right for a smaller product."])

zoom("Alternate path", "One table and a job queue", "alt", strip(("fixb", "How it works", "The API writes notification rows in the same transaction as the task; a job queue sends pushes after a 60 s delay if still unread; the inbox groups rows by task on read and counts with an index."),
                  ("case", "What it gives up", "Folded pushes for bursts, a cheap badge at scale, ordering per user, and a write path that never waits on notifications.")), [
 "C: The alternate path.", P,
 "C: The work graph API does everything, marked alternate,", P,
 "C: with notification rows in the task database.", P,
 "C: It writes those rows in the same transaction as the task, and a job queue sends the push a minute later if it's still unread. The inbox groups rows by task when it's read, and counts with an index.", P,
 "C: What it gives up: folded pushes for bursts, a cheap badge at scale, ordering per user, and a task write that never waits on notifications."],
 cap="The alternate: notification rows in the task database, grouped on read; pushes from a delayed job")

key("Alternate · the crossover", "One table and a delayed job are fine below about <em>1,000 items a second</em> and <em>2,000 badge reads a second</em>. We have <em>15 k</em> and <em>35 k</em>.", [
 "C: Where's the line? One table and a delayed job are fine below about a thousand items a second and two thousand badge reads a second. Chapter two says fifteen thousand and thirty-five thousand.",
 "V: For a product a tenth of this size I'd ship the table and the job, and say out loud the two numbers where I'd switch.", "[pause: 0.8]"])

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap: the final picture, the inside of the pipeline, the stack, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version three, the final design. The mechanisms go on one at a time.", P,
 "C: The change log, re-keyed by recipient: one writer per user.", P,
 "C: The fold state: one open story per user and task.", P,
 "C: The pipeline ranks, and checks access at send.", P,
 "C: The dispatcher checks presence and asks whether the story is still unread.", P,
 "C: And the inbox keeps one count and one sequence per user."], vtag="V3", cap="The final design with its mechanisms")

stage("Recap · inside the activity pipeline", "Where every story is decided", "recap-pipeline", [
 "C: One level down, inside the pipeline.", P,
 "C: The resolver never notifies the actor.", P,
 "C: The ranker sets urgent, normal or digest.", P,
 "C: The folder keeps one story per user and task.", P,
 "C: The guard re-checks access and retracts.", P,
 "C: And the auditor checks conservation."],
 cap="C4 component view of the activity pipeline, with the mechanism each component carries")

stage("Recap · the whole data model", "Every table, once", "erd-physical", [
 "C: And the whole model, once: the story, partitioned by user, grew a column group with each challenge; inbox state holds the count and sequence."],
 cap="The physical model, complete")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Notify inside the task write", "asynchronous, from the change log"],
  ["A row and a push per event; or fold on read", "fold on write per (user, task), one writer per user"],
  ["One window for everything", "urgent pushes at once; the window stops the rest"],
  ["Each device counts its own badge", "count and sequence on the server; silent push"],
  ["Access checked only on arrival", "re-check at send; retract on removal"]], "bt sm")), [
 "N: The mistakes that cost most.", P,
 "N: Notifying inside the task write. Instead, asynchronously from the change log.", P,
 "N: A row and a push per event, or folding on read. Instead, fold on write, with one writer per user.", P,
 "N: One window for everything. Instead, urgent pushes at once.", P,
 "N: Each device counting its own badge. Instead, a count and a sequence on the server.", P,
 "N: And access checked only on arrival. Instead, re-check at send, and retract on removal."])

followups([
  ("Global users", "a cell per region; digests and quiet hours in local time"),
  ("Slack and email as channels", "more consumers of the same lanes, behind the same guard"),
  ("An AI summary of the day", "a digest template that reads through the user's own access"),
  ("How would you split this across teams?", "pipeline + inbox team; producers own event types and their classes"),
  ("Twenty product teams send events", "an event-type registry: class, template, default setting, reviewed in CI")], [
 "C: The follow-ups an interviewer asks next, and where I'd start.", P,
 "C: Global users: a cell per region; digests in local time.", P,
 "C: Slack or email: more consumers of the same lanes, behind the same guard.", P,
 "C: An AI summary: a digest that reads only through the user's access.", P,
 "C: Teams: one owns the pipeline and inbox; product teams own their event types.", P,
 "C: And twenty producers: an event-type registry, reviewed in CI, with a kill switch per type."])

key("The close", ["Fold by person and task, with one writer per user", "Decide the push when it leaves: urgency, presence, access", "The inbox is the record; everything else can be taken back"], [
 P, "V: Fold by person and task, with one writer per user.", P,
 "V: Decide the push when it leaves: urgency, presence and access.", P,
 "V: The inbox is the record, and everything else can be taken back.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="The close")
