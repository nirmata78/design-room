# 13 · Short codes and redirects — a read path with a write path attached

A URL shortener, an invite link, a share link, a coupon code: a **short, unique name for something long**, resolved millions of
times for every time it is created. Two halves with opposite needs: the **write** must make a name that never collides and cannot
be guessed in order; the **read** must answer in a memory lookup, from wherever the user is, and still be **recallable** when a
name has to die.

---

## The code space: base 62 and how full it gets

- 62 characters (`a–z`, `A–Z`, `0–9`) per position: 62⁶ ≈ 5.7 × 10¹⁰, 62⁷ ≈ 3.5 × 10¹², 62⁸ ≈ 2.2 × 10¹⁴.
- **A random code collides with probability equal to how full the space is.** 12 billion names in 62⁶ is 21 % full: one create in
  five collides. In 62⁷ it is 0.34 %. Size the length from the names you will ever hold (nothing is freed if links live for ever),
  and keep the fill in the low percent.
- Drop look-alikes (`0/O`, `1/l/I`) only if humans type codes; it costs space (56 characters), so recompute.

## Making codes: four ways

| Approach | Unique without coordination | Walkable in order? | Breaks when |
|---|---|---|---|
| Hash of the URL, cut to *n* characters | no: a cut hash collides like a random code | no | two owners shorten one URL and need separate links |
| **Random *n* characters, the primary key decides** | yes: `INSERT … ON CONFLICT DO NOTHING`, retry | no | the space fills; every create must reach the key's home shard |
| One global counter, base 62 | no: a round trip per create | **yes** | the counter is down, or someone walks it |
| **Counter ranges + a keyed permutation** | yes: one lease per 1,000 IDs | no | the allocator is down longer than a server's runway |

Rules that hold for all of them:

1. **The store has the last word.** Never check, then insert: two requests both read "free". Insert if absent and read the result;
   an alias that is taken is a `409`.
2. **A counter is a counter in any base.** Base 62 of 40,017 and 40,018 are neighbours. Shuffle with a **keyed permutation** (a
   small Feistel network over the ID's bits, cycle-walking any result above 62ⁿ back into range): a bijection, so uniqueness is
   kept, and neighbours become unrelated.
3. **A range lease is a compare-and-set**, on a store that will not reissue it after a failover (a consensus store such as etcd
   or ZooKeeper; not an asynchronously replicated `INCRBY`). A server that dies leaves a gap, never a collision.
4. **A short code is not a secret.** Seven characters are 42 bits; private content needs a long random token or a login.

## A redirect on the wire

```
GET /aZ3kQ9x                       HTTP/1.1 302 Found
Host: sho.rt                       Location: https://example.com/spring-sale
                                   Cache-Control: private, max-age=0
```

- **302** (or 307): "ask me again next time". **301** (or 308): "moved for ever": the browser may cache it with no expiry and never
  ask again ([RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), [RFC 9111](https://www.rfc-editor.org/rfc/rfc9111)).
- So 301 against 302 is a **product decision**: a 301 is free and instant, never counted and never recallable.

| Layer that can answer | Speed | Counted? | Recallable? |
|---|---|---|---|
| Browser (301) | 0 ms | no | never |
| Edge / CDN (302 + a CDN-only lifetime) | ~5 ms from the user | from edge logs | purge by surrogate key, or the lifetime |
| Our servers' memory | ~1 ms at the server | yes | an invalidation event, or the lifetime |
| Shared cache, then the store | 1–5 ms | yes | delete, or the lifetime |

## The hot key

One viral link is one key: one cache shard and one store row. More copies in the shared cache spread the load but keep a network
hop per click and multiply what a takedown must find. The usual answer: **a copy in each redirect server's memory** (seconds to a
minute), **single flight** so concurrent misses for one key share one lookup, **negative entries** for codes that do not exist,
and servers that **warm before readiness** (see [Caching](05-caching.md) for stampedes and hot keys).

## Withdrawal: every copy is a liability

A takedown is correct only when **every** layer stops answering. Write the status (never delete the row), publish an
invalidation that servers can **replay** after a restart, purge the edge, and choose each layer's lifetime so the sum fits the
deadline **even if the invalidation is lost**: 60 s in memory + 60 s at the edge + retries ≈ 2 minutes against 5.

## Counting

The click is recorded **after** the answer: a per-server buffer summed per second, a log keyed by code, per-minute windows into a
columnar store, and counts that say how fresh they are. Lossy by choice until clicks are billed; then event IDs, a durable buffer
and de-duplication (see [Messaging and streams](06-messaging-and-streams.md)).

## Traps

- **Six characters with no arithmetic**, or a hash of the URL as the key.
- **Check, then insert** for aliases.
- **"Add a cache"** as the answer to one viral key.
- **301 by default**, "because it saves servers".
- **A counter update per click** on the link row.
- **A takedown that writes only the row** while caches, the edge and browsers keep answering.
- **Sequential codes** that let anyone list every link.

**Sources.** RFC 9110 *HTTP Semantics* (status codes 301, 302, 307, 308; `Location`); RFC 9111 *HTTP Caching* (`Cache-Control`).
**Decisive in:** [SD-96 URL shortener](../solutions/SD-96-url-shortener/SD-96_URL_Shortener_Reference_Design.md).
