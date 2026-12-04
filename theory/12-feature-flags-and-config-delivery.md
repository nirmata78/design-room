# 12 · Feature flags and config delivery — a production-change system

A feature flag looks like an `if` statement and a config file. At scale it is the opposite: one `if` statement evaluated in
every service of the company, millions of times a second, and a change to it reaches production faster than any deploy. The
design is about three requirements that pull against each other: **fast** (no network on a check), **unbreakable** (an outage
of the flag system never stops a service), and **urgent** (a kill switch beats every cache).

---

## What a flag is, to the code that evaluates it

- A flag has a **key**, a **kind** (release, kill switch, typed config) and one **definition per environment**.
- The definition is an **ordered list of rules**: attribute matches, named segments, a percentage. The first rule that
  matches decides; otherwise the **default**, defined as *what the code did before the flag existed*.
- A service holds every flag it uses (a few hundred) as a **ruleset in memory** and evaluates locally. The open
  [OpenFeature](https://openfeature.dev/specification/) specification (CNCF) describes this evaluation API; the shapes below
  are generic, not any vendor's.

{: .say }
> "Two hundred million checks a second cannot cross a network, so the SDK evaluates in process against an immutable ruleset;
> the whole design is about getting that ruleset there fast, and surviving when it can't be."

## Sticky percentages: a hash, not a dice roll

| Approach | Stable for a user | Why not |
|---|---|---|
| `random() < 0.10` per check | no | 10 % of requests, not of users: a refresh flips the variant |
| `hash(user) mod 100` | yes | every flag picks the same unlucky 1 %; the smallest step is 1 % |
| a stored assignment per user | yes | users × flags rows and a lookup per check |
| **`murmur3(salt + key) mod 10,000 < rollout_bp`** | yes, per flag | the key itself changes (logged out, then in): choose it deliberately |

The salt makes flags independent; 10,000 buckets give 0.01 % steps; the bucket ignores the rollout, so raising it only ever
adds users and rolling back removes exactly the last to join. Every SDK language implements the same spec, checked by shared
test vectors.

## Delivery: push a versioned delta, poll only as a fallback

| | Full poll | ETag poll | Watch on a consensus store | **Relays streaming versioned deltas** |
|---|---|---|---|---|
| Worst case for a kill | the period (30 s) | period + jitter + retry (5–8 s at 5 s) | < 1 s | ~2 s |
| Cost when nothing changes | the whole ruleset each time | a `304` each time | none | a keepalive |
| Cost of one change | — | every instance re-downloads at once (a herd) | one event per watcher | ~1 KB per stream |
| What breaks | bandwidth, the kill budget | the kill budget, the herd | thousands of watchers on the store that runs locks; compaction → mass re-lists | a relay restart: resume by version |

The mechanism, in four rules:

1. **One counter per environment** (`env_version`), incremented *inside* the change's transaction by a row lock. A database
   sequence is wrong here: numbers are handed out outside the transaction, so they can commit out of order and leave holes.
2. **Relays** tail the change log and stream each change as a [server-sent event](https://html.spec.whatwg.org/multipage/server-sent-events.html)
   whose `id` is that version. A reconnect sends `Last-Event-ID`; a small gap gets the latest rule per flag in one batch, a
   large one a pre-built **snapshot**.
3. **Apply n only after n − 1**: an SDK that holds 812 and receives 814 applies nothing and reconnects. Flags a service does
   not use are sent as number-only *skip* events, so every stream sees every version.
4. Build a new **immutable ruleset** and swap one pointer: a check never sees half a change.

## Static stability: start from what you have

A service never waits on the flag system to start: at most ~200 ms for the stream, then a **signed snapshot** from a
replicated blob store, then the **last-known-good** file on local disk, then the **compiled defaults** (the old behaviour).
It serves at once and exports how old its ruleset is; a service that must not run stale can refuse to start above a maximum age.

## Phones: a cached object, evaluated on the device

Never evaluate per user at origin (a campaign is tens of thousands of uncachable calls a second). Compile one **client
ruleset per app and schema version** with only device-known attributes and a hashed key, serve it from a CDN with the version
as `ETag`, refresh on foreground and by a silent push on a kill. A rule an old app cannot read becomes its default. State a
propagation SLO **per client class**: seconds for servers, minutes for phones in use.

## A flag change is a deploy

Approval **by risk**, not on everything (a rubber stamp delays kills). Every change ramps 1 → 10 → 50 → 100 %, one region first,
with a bake at each step; a **guard** compares SLOs of users on the new variant against users on the old one *at the same
moment*, and reverts on a breach. Kill switches are reviewed when created and never need an approver to flip; every change
and every break-glass bypass commits its audit row in the same transaction as the version.

## Measure delivery where it lands

Sender health says nothing about a receiver that is silently behind. Export from every SDK: the applied version and its age,
the source it came from, defaults served, evaluations per flag, variant and version. Flip a **heartbeat flag** every minute and
time when each SDK applies it (the propagation SLI); alert on **version skew** per zone. The same counters find dead flags:
release flags are born with an owner and an **expiry date**.

## When you do not need any of this

Below roughly 1,000 instances, a few dozen changes a week, no phones and a one-minute kill: flags as YAML in a repository, CI
publishing a signed ruleset to a bucket, an SDK polling every 30 s with a disk copy. Say the crossover number aloud.

## Traps

- **A network call per check.** Or a sidecar: still a call per check.
- **Rollout by a random number.**
- **"Highly available" instead of "starts without it".** The dependency that hurts is start-up.
- **Applying whatever event arrives.** A version that advances over a hole reports a kill that never happened.
- **Every change straight to 100 %**, or an approval on every change.
- **Watching only the flag service's health.**

**Sources.** The OpenFeature specification (CNCF); the WHATWG HTML Living Standard, *Server-sent events*. **Decisive in:**
[SD-26 Feature flags & config delivery](../solutions/SD-26-feature-flags/SD-26_Feature_Flags_Reference_Design.md).
