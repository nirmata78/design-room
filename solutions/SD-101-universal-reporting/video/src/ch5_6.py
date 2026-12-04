from dsl import *
import stack
P = "[+]"
ST = stack.load(pathlib.Path(__file__).resolve().parents[2])

# ───────────────────────── 5 · when you don't need all this ─────────────────────────
chapter(5, "When you don't need all this", 4, "The simpler design, and the number where it stops being enough", [
 "C: Before the recap: a much smaller design is correct for a smaller product, and I should say where the line is."])

zoom("Alternate path", "One read replica, the same compiler", "alt", strip(("fixb", "How it works", "The query service compiles the same spec and scope predicate to SQL on a read replica of the transactional database, with indexes on (org, project) and per-project result caching."),
                  ("case", "What it gives up", "Org-wide scans on a row store; no history beyond what the OLTP keeps; replica lag as freshness; reporting load next to task editing.")), [
 "C: The alternate path: no change log, no ingester, no analytics store, no live hub.", P,
 "C: The query service reads a replica of the transactional database, marked alternate. Same viewer, same permission service.", P,
 "C: It keeps the part that matters most: the same spec, and the same compiler putting the scope predicate in the WHERE clause, now as plain SQL on a replica, with indexes on organisation and project, and per-project caching.", P,
 "C: What it gives up, precisely: org-wide charts become row-store scans; there's no history beyond what the transactional database keeps; freshness is the replica's lag; and reporting load sits next to task editing."], cap="The alternate: the query service on a read replica of the work graph")

key("Alternate · the crossover", "A replica scans a few hundred thousand rows with joins in under a second. Our largest org has <em>40 M tasks</em> and the peak is <em>4,000 charts/s</em>. Below about <em>200 k tasks per org and 100 charts/s</em>, I'd ship the replica version.", [
 "C: Where is the line? A row-store replica scans and joins a few hundred thousand rows in under a second. From chapter two, our largest organisation has forty million tasks, and the peak is four thousand charts a second. We are two orders of magnitude past it.",
 "V: Below about two hundred thousand tasks in the largest organisation, and a hundred charts a second, I'd ship the replica version with the same compiler, and I'd say out loud the number where I'd switch. Keeping the spec and the compiler is what makes the switch cheap.", "[pause: 0.8]"])

# ───────────────────────── 6 · recap ─────────────────────────
chapter(6, "Recap", 5, "The final design, the trade-offs, and what comes next", [
 "C: The recap. The final picture with the mechanisms on it, the inside of the two containers the challenges opened, the stack against its rivals, and the mistakes that cost most."])

stage("Recap · the final container view", "Where each mechanism ended up", "recap", [
 "C: Version four, the final design: the same picture as version one, with three boxes more. The mechanisms go on one at a time.", P,
 "C: The query service compiles the viewer's scope into every query.", P,
 "C: The result cache shares answers by scope, never by chart.", P,
 "C: The analytics store counts distinct tasks, and keeps history as intervals.", P,
 "C: The live hub carries epochs, never numbers.", P,
 "C: And the assistant writes a spec, never SQL."], vtag="V4", cap="The final design with its mechanisms")

stage("Recap · inside the query service", "Where every number is decided", "recap-query", [
 "C: One level down, inside the query service, the one engine.", P,
 "C: The validator checks every spec against the viewer's catalog, the assistant's included.", P,
 "C: The compiler puts the scope in the WHERE clause.", P,
 "C: The scope resolver keeps a version per viewer.", P,
 "C: The cost guard caps each organisation.", P,
 "C: The keyer keys results by scope fingerprint.", P,
 "C: The executor computes each key once.", P,
 "C: And the leak verifier runs canaries with known answers."],
 cap="C4 component view of the query service, with the mechanism each component carries")

stage("Recap · inside the ingester", "Where the scan-shaped copy is made", "recap-ingest", [
 "C: And inside the ingester, which makes the copy.", P,
 "C: The flattener stores a task once, its homes beside it.", P,
 "C: The versioner lets the binlog position win, so replays rewrite the same rows.", P,
 "C: The interval writer keeps history as intervals.", P,
 "C: The store writer batches per organisation.", P,
 "C: And the epoch publisher tells the world what is committed."],
 cap="C4 component view of the ingester, with the mechanism each component carries")

stage("Recap · the whole data model", "Every table, once, and the challenge that added it", "erd-physical", [
 "C: And the whole data model, once. Task, its homes, project visibility and field values from chapter three; intervals for history; the viewer's scope version from challenge one; the cached result from challenge two; and the project's epoch from challenge four. Task is the table the design hinges on: every chart is a distinct count over it."],
 cap="The physical model, complete")

S(plain("Recap · the trade-offs", "The stack, against its rivals", table(["Container", "Choice", "Rejected", "The deciding reason"], ST.summary(), "bt xs mx")), ST.summary_say() + [
 "N: Naming a product is not the signal. Naming the property that rules out its rival is."])

S(plain("Recap · the mistakes", "What costs most in this round", table(["Mistake", "Instead"], [
  ["GROUP BY on the transactional database", "change capture into a columnar copy"],
  ["Permissions checked after the chart is computed", "the scope compiled into the WHERE clause"],
  ["A cache or CDN keyed by chart ID", "org + spec + scope fingerprint + epoch"],
  ["Summing project counts into a portfolio", "distinct tasks; the list is the same predicate"],
  ["A snapshot of every task every day", "intervals closed by each change"],
  ["Real-time everything, or polling", "epochs pushed; org-wide bounded and labelled"]], "bt sm")), [
 "N: The mistakes that cost most in this round.", P,
 "N: GROUP BY on the transactional database. Instead, change capture into a columnar copy.", P,
 "N: Permissions checked after the chart is computed. Instead, the scope compiled into the WHERE clause.", P,
 "N: A cache or a CDN keyed by chart ID. Instead, organisation, spec, scope fingerprint and epoch.", P,
 "N: Summing project counts into a portfolio. Instead, distinct tasks, and the list as the same predicate.", P,
 "N: A snapshot of every task every day. Instead, intervals closed by each change.", P,
 "N: And real-time everything, or polling. Instead, epochs pushed, and org-wide charts bounded and labelled."])

followups([
  ("EU and Japanese customers must keep data in region", "a cell per region: OLTP shards, change log, store and cache co-located; route by the org's home"),
  ("Another team adds “goals” as a chartable entity", "a catalog entry: schema, fields, scope rule; the compiler and SDK unchanged"),
  ("Mobile, on a train with no signal", "cached specs and results by ETag; read-only offline, labelled with as_of"),
  ("A 40 M-task CSV export", "the export pool, chunked by task ID, the same compiler and scope"),
  ("How would you split this across two teams?", "platform (spec, compiler, scope, store) and experience (UX, assistant); the spec is the contract")], [
 "C: The follow-up questions an interviewer asks next, and where I'd start.", P,
 "C: Data residency: a cell per region, everything co-located, requests routed by the organisation's home.", P,
 "C: A new entity from another team: a catalog entry with its schema, fields and scope rule. The compiler and the SDK don't change. That's what makes it a platform.", P,
 "C: Mobile with no signal: cached specs and results by ETag, read-only, labelled with their as-of time.", P,
 "C: A forty-million-task export: the export pool, chunked by task ID, the same compiler and scope.", P,
 "C: And two teams, perhaps in two time zones: platform owns the spec, the compiler, the scope and the store; experience owns dashboards and the assistant. The spec and the catalog are their contract, and the leak canaries a shared release gate."])

key("The close", ["A chart is a query, not a document", "Compile one spec, inside the viewer's scope", "Cache per visibility, never per chart"], [
 P, "V: A chart is a query, not a document.", P,
 "V: Compile one declarative spec inside the viewer's permissions, against a copy of the work graph built for scanning.", P,
 "V: And cache the answer per visibility, never per chart.", "[pause: 1.0]",
 "C: Thanks for watching. The written design, generated from this same script, is linked below."], heading="The close")
