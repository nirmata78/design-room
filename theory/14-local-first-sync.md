# 14 · Local-first sync — a replica on every device, kept live and revocable

A work-management app, a notes app, a design tool, a CRM on a phone: the UI reads and writes **a database on the device**, and a
sync engine keeps that database close to the server's. Three promises pull against each other: **instant** (your edit renders in
one frame, with no round trip), **live** (others' edits arrive while you look), and **correct** (one order everyone converges to,
no lost edit, and nothing kept that you may no longer see).

---

## The overlay: what the screen shows

- The device keeps **server rows**, each with the version the server gave it, and a **queue of pending mutations**.
- The screen shows **server rows with the pending mutations applied on top**. A local edit appends to the queue and re-renders in
  the same frame; nothing waits for the network.
- When the server's version of a row arrives, the client **rebases**: rows := server rows, then re-apply every mutation still
  pending. An acknowledged mutation leaves the queue because the server state now contains it.

## Mutations, not rows

| What the client sends | Concurrent edit to another field | An invariant changed meanwhile | Replayed after a reconnect |
|---|---|---|---|
| The whole row | **lost**: the old snapshot overwrites it | applied anyway | applied twice unless versioned |
| A field patch | kept | applied anyway | harmless if versioned |
| **A named mutation** (`setStatus(t, done)`) with a client-numbered ID | kept | **re-checked** by the server's mutator | **skipped**: ID ≤ last applied |

Rules:

1. **The server owns the order.** It runs each mutation against current rows, in one sequence per scope (a workspace, a
   document), exactly once per `(client_id, mutation_id)`. The ID and "last applied" move in the same transaction.
2. **Device clocks never decide.** A phone can be hours off; "newest timestamp wins" picks a winner at random.
3. **A rejection is visible.** The server says no with a reason; the client rolls back and shows it. Never a silent drop.
4. **IDs are minted on the device** (ULID, UUIDv7), so an object created offline can be referred to before the server sees it.
5. **CRDTs are for what can merge** (characters in a text, a counter, a set). They cannot merge an invariant or a permission.

## One ordered feed and a cursor

- Every commit in a scope takes the **next sequence number**; the database's own log (PostgreSQL logical decoding, a MySQL
  binlog) is the source, published into a log partitioned by scope.
- A client keeps a **cursor**, the last sequence it has. Reconnect = `hello(cursor)` → "everything after N", in order. A row's
  version never goes backwards, so a duplicate is harmless.
- The log has a **retention** (days). A cursor older than it, or a client schema too old, gets a **reset** of that subscription:
  reload the rows, keep the pending queue, rebase.

## Partial replicas: what is on the device

- Size it: the largest scope × bytes per object against the device budget (a phone is comfortable at a few hundred MB). Past it,
  **sync by declarative projections** ("board of project p5", "my tasks"): the device holds what its user opens; search runs on
  the server.
- The server keeps per session **which objects it holds, at which version** (fingerprints, ~16 B each), so it sends **only the
  difference**: `put` (enters the view), `patch` (changed fields), `evict` (leaves it).
- Fan-out **by key**: the change carries its after-image; match it to holders in memory. Re-running every subscription's query
  per change is a query per delivery.

## Revocation is a write

- **Access is data**: memberships are rows in the same ordered feed, so an access change is ordered with the data it governs.
- On an access change, recompute **reach** for held objects (through *any* path: a task in two projects survives losing one) and
  send **one eviction per lost scope** with a keep list, on a lane that **overtakes data**. Check reach again at send time.
- Offline devices: the handshake carries a **scope version**; on mismatch, **evictions before any data**, and the client purges
  before it renders. Fully offline, nothing can be learned: an encryption key with a lifetime bounds how long rows stay readable.

## Operating the connection tier

- Split **brokers** (sockets, fingerprints, lanes; rarely deployed) from **stateless loaders** (queries, mutators) behind a cache
  keyed by object and version. Deploy loaders freely; **drain** a broker over minutes with a jittered `reconnect after`.
- See [Real-time and connections](09-real-time-and-connections.md) for reconnect storms and backpressure.
- **Observe copies, not machines**: clients send a hash of each subscription's `(id, version)` pairs; the server compares it with
  its fingerprints. Revocation canaries (a synthetic member removed every minute) and lag measured on devices, commit to apply.

## Traps

- **"Sync the whole database"** with no arithmetic for the largest scope.
- **Revocation as "stop sending updates"**: the rows stay on the device.
- **Last write wins on whole rows**, by device clock.
- **A query per delivery** to find out what changed.
- **One tier that holds sockets and runs queries**, rolled one instance at a time.
- **A CRDT for everything**, including permissions and invariants.

**Sources.** Kleppmann, Wiggins, van Hardenberg, McGranaghan, *Local-first software: you own your data, in spite of the cloud*
(Ink & Switch, 2019); PostgreSQL documentation, *Logical Decoding*; MDN, *Web Locks API* and *BroadcastChannel*.
**Decisive in:** [SD-102 Object sync engine](../solutions/SD-102-object-sync-engine/SD-102_Object_Sync_Engine_Reference_Design.md).
