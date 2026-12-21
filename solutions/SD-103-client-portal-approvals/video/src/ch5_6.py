from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct for a smaller agency, and I should say where the line is."])

zoom("Alternate path", "A weekly report and a signing tool", "alt", strip(("fixb", "How it works", "The agency exports the shared tasks as a weekly PDF and emails it; deliverables go to a signing tool, which records who signed which file. No portal, no guests, no live feed."),
                  ("case", "What it gives up", "Live progress, comments in context, one source of truth, approvals linked to tasks. Every report is a copy, so the copy problem of R1 returns once a week.")), [
 "C: The alternate path: no portal at all.", P,
 "C: The agency exports the shared tasks as a weekly PDF and emails it, marked alternate; deliverables go to an e-signature tool, which records who signed which file.", P,
 "C: It keeps what matters most: nothing internal leaves unless someone exports it, and a signature is bound to a file.", P,
 "C: What it gives up, precisely: live progress, comments in context, one source of truth, and approvals linked to the tasks they're about. And every report is a copy, so runner-up R1's problem comes back once a week."], cap="The alternate: a weekly PDF and an e-signature tool")

key("Alternate · the crossover", "A weekly report and a signing tool are fine below about <em>20 clients per agency</em> and a weekly rhythm. Our largest agency has <em>3,000 clients</em>, and <em>5,000 version races a day</em> say the rhythm is not weekly.", [
 "C: Where is the line? A weekly report and a signing tool are fine below about twenty clients per agency and a weekly rhythm. Our largest agency has three thousand clients, and chapter two's five thousand version races a day say the rhythm isn't weekly.",
 "V: For a small agency, I'd ship the report and the signature, and I'd say out loud the two numbers where I'd switch. Recording decisions against a file's hash from day one is what makes the switch cheap.", "[pause: 0.8]"])

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the portal API, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version four, the final design: the same picture as version one, with four boxes more. The mechanisms go on one at a time.", P,
 "C: The portal API is a separate principal's door.", P,
 "C: The projector applies deny by default, and projects before it hashes.", P,
 "C: The broker checks the epoch on every frame.", P,
 "C: The file store is reached only by signed URLs, behind a quarantine.", P,
 "C: And the database holds an append-only ledger."], vtag="V4", cap="The final design with its mechanisms")

stage("Recap · inside the portal API", "Where every client request is decided", "recap-portal", [
 "C: One level down, inside the portal API.", P,
 "C: Link sign-in: single use, bound to the address.", P,
 "C: The session guard compares guest epochs.", P,
 "C: The portal routes are the one choke point to the projector.", P,
 "C: The approval handler compares and sets.", P,
 "C: The URL signer signs five-minute URLs.", P,
 "C: And the leak auditor runs canaries on every channel."],
 cap="C4 component view of the portal API, with the mechanism each component carries")

stage("Recap · the whole data model", "Every table, once, and the challenge that added it", "erd-physical", [
 "C: And the whole data model, once. The portal, its share policy and its guests from chapter three, with comments carrying their visibility, and deliverables, immutable versions and decisions; a policy version from challenge one; the current-version pointer and an idempotency key from challenge two; epochs and removal times from challenge three; and files with a state from challenge four. Decision is the table the design hinges on: insert-only, and the evidence."],
 cap="The physical model, complete")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["Guests in the internal project, tabs hidden", "a guest principal; a projector, deny by default"],
  ["A portal copy database", "project on read from the one canonical object"],
  ["Approval as a flag, or “approve latest”", "compare-and-set on the version hash; insert-only ledger"],
  ["Removal by token expiry", "a guest epoch, pushed and checked on every request"],
  ["Files through the API, downloadable before scanning", "pre-signed URLs; quarantine, then release"],
  ["Error rates as the leak signal", "canary tokens on every channel; contract tests"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: Guests added to the internal project with tabs hidden. Instead, a guest principal and a projector, deny by default.", P,
 "N: A portal copy database. Instead, project on read from the one canonical object.", P,
 "N: Approval as a flag, or approve latest. Instead, compare-and-set on the version hash, into an insert-only ledger.", P,
 "N: Removal by token expiry. Instead, a guest epoch, pushed and checked on every request.", P,
 "N: Files through the API, downloadable before they're scanned. Instead, pre-signed URLs, quarantine, then release.", P,
 "N: And error rates as the leak signal. Instead, canary tokens on every channel, and contract tests."])

followups([
  ("The AI assistant drafts the client update", "it reads the client's projection; a human approves the draft"),
  ("A client is also an agency on the product", "two principals; a guest session never inherits member access"),
  ("An agency moves region", "portal, ledger, files and broker move with the shard"),
  ("A court asks for the approval history", "export each deliverable's hash-chained decisions"),
  ("How would you split this across teams?", "core model team; portal team (projector, API, broker); canaries as a shared gate")], [
 "C: The follow-up questions an interviewer asks next, and where I'd start.", P,
 "C: The AI assistant drafts the weekly client update: it reads through the client's projection, never the agency's view, and a human approves the draft before it's sent. The assistant is just another channel.", P,
 "C: A client who is also an agency on the product: two principals for one person, and the guest session never inherits the member's access.", P,
 "C: An agency moving region: the portal, the ledger, the files and the broker move with the shard, and the receipts keep their hashes.", P,
 "C: A court asking for the approval history: export each deliverable's decision chain with hashes; the ledger verifies itself.", P,
 "C: And the teams. The core work graph team owns the canonical model. A portal team owns the projector, the portal API and the broker. And the canary registry is a shared release gate, so no team can add a client channel that nobody tests."])

key("The close", ["Share the work, never the workshop", "The client sees a projection, never a copy", "An approval is a receipt for one exact version"], [
 P, "V: Share the work, never the workshop.", P,
 "V: The client sees a projection, never a copy: one allow-list, at one choke point, on every channel.", P,
 "V: And an approval is a receipt for one exact version, never a flag on a task.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="The close")
