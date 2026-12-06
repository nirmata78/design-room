# 15 · Stream processing and time: batch, stream, Lambda, Kappa, watermarks

Any question that counts events (ad clicks, plays, page views, payments per merchant) asks two things at once: a number **now**
(a dashboard, a budget) and a number that is **right** (a bill, a payout). The vocabulary below is what an interviewer expects
you to use correctly when you say "stream", "exactly-once" or "late data". It complements
[Messaging and streams](06-messaging-and-streams.md), which covers logs, ordering and delivery.

---

## Bounded and unbounded; batch and stream

| | Batch job | Stream job |
|---|---|---|
| Input | **bounded**: it ends (one hour's files) | **unbounded**: it never ends (a topic) |
| Runs | once, then exits | forever, keeping state |
| Knows the input is complete | yes, at the end | never: it must guess (a watermark) |
| Failure | re-run the failed stage from its unchanged inputs | restore a checkpoint and rewind the source |
| Output | one commit | a continuous series of updates |

Modern engines (Apache Flink, Apache Beam on Dataflow, Spark Structured Streaming) run **the same operators in both modes**.
Flink's *batch execution mode* over a bounded input sorts and spills between stages instead of streaming over the network,
has no checkpoints, and its watermark jumps to +∞ at the end of the input, so each window fires exactly once.

## Lambda and Kappa

- **Lambda** (Nathan Marz, 2011): a **batch layer** recomputes everything from the master data set; a **speed layer** covers the
  hours since; queries merge the two views. Correct and fresh, but **two codebases** implement the same rules, and they drift:
  live and final disagree for reasons nobody can name without reading both.
- **Kappa** (Jay Kreps, 2014, *Questioning the Lambda Architecture*): only a **log**, kept long enough to replay, and **one stream
  job**. To reprocess, start version 2 of the job from the oldest offset, write a second table, switch readers. One codebase;
  but history only goes as far back as the log, and every answer is a stream's answer: it depends on what had arrived when the
  watermark passed.
- **One code, run twice** (the usual modern answer for money): the same aggregation code runs **streaming** for a provisional
  number and in **batch mode over a pinned snapshot** of each closed period for the final one. Kappa's single codebase,
  Lambda's two runs. A difference between the two is then always *data* (lateness, a dedup window), never logic.

## Three clocks

| Clock | Says | Trust | Use |
|---|---|---|---|
| **Event time** | when it happened (the device's clock) | low: devices are wrong, or lie | decides the window / the billed hour, once checked |
| **Server (ingestion) time** | when we received it | high: our NTP-synced clock | the plausibility check, and the fallback |
| **Processing time** | when the job saw it | none: changes on every replay | never for counting |

**Clamp the client's clock** against the server's: accept `client_ts` only inside `[server_ts − buffer, server_ts + skew]`
(e.g. 72 h back, the SDK's offline buffer; 5 min ahead), otherwise use `server_ts` and set a `clamped` flag, which is also a
metric per SDK version. The future side is the dangerous one: a timestamp in the future drags the watermark forward and makes
every real event late.

## Watermarks and firings

- A **watermark** W is the job's claim "no event with event time < W is still coming". It is a heuristic, not a fact. The common
  rule: **W = largest event time seen − bound** (bounded out-of-orderness).
- An operator with several inputs takes the **minimum** of their watermarks; one silent input therefore stalls everything, so an
  input idle for N seconds is **marked idle** and left out of the minimum until it sends again.
- A window fires **early** (provisional results on a timer, for a dashboard), **on time** (when W passes its end) and **late**
  (an update for each late event within the *allowed lateness*). Each firing **replaces** the previous result: write by key and
  version, never add.
- Anything later than the allowed lateness is dropped by that path; a system that must count it (a bill) closes later, from a
  snapshot, and turns anything past *its* cutoff into **a new version plus an adjustment**.

## "Exactly-once", precisely

- **Inside the engine**: checkpoints (Chandy–Lamport-style barriers) snapshot operator state **and** source offsets as one cut; a
  restore rewinds both, so **state** counts each record once.
- **Output** is at-least-once unless the sink is transactional or idempotent: replay re-emits. Make writes **replace by key and
  version**.
- **Kafka's idempotent producer and transactions** remove duplicates made by one producer's retries and tie a job's output to
  its offsets. They cannot see a duplicate made **before** the log: a phone retrying over HTTP, landing on another collector, is
  a new producer and a new write.
- So end to end: **at-least-once delivery + dedup on an ID minted where the event happens**, held in checkpointed keyed state
  (never an external store outside the checkpoint, which a restore does not roll back).

## Skew and hot keys

- A key lives on exactly one subtask; adding machines does not help one key. **Combine before the shuffle** (local partial sums
  per key for ~1 s), then merge; on the read side, a hot counter is N shard rows summed on read.
- Key the *log* by something even (an event ID), not by the hot dimension, so the skew is a thread problem, not a partition one.

## Traps

- **"We use Kafka, so it's exactly-once."**
- **Counting by processing or arrival time**: a replay moves every event to the replay's hour.
- **Trusting the client's timestamp blindly**: one clock in 2031 freezes every window.
- **Dedup in Redis beside a checkpointed job**: a restore replays events Redis already marked as seen, and they are lost.
- **Lambda's two codebases for the money rule**, or **Kappa's stream output as the invoice**.
- **Editing a closed period** instead of writing a new version.

**Sources.** Marz, *How to beat the CAP theorem* (2011); Kreps, *Questioning the Lambda Architecture* (O'Reilly Radar, 2014);
Akidau et al., *The Dataflow Model* (VLDB 2015); Akidau, *Streaming 101* and *Streaming 102* (O'Reilly, 2015–16); Akidau,
Chernyak, Lax, *Streaming Systems* (O'Reilly, 2018); Apache Flink documentation, *Timely Stream Processing*, *Checkpointing* and
*Execution Mode (Batch/Streaming)*; Apache Kafka documentation, *Idempotent producer* and *Transactions*.
**Decisive in:** [SD-03 Ad click aggregation](../solutions/SD-03-ad-click-aggregation/SD-03_Ad_Click_Aggregation_Reference_Design.md).
