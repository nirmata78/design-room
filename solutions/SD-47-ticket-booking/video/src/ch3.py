from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "The wire contracts, the five tables, and the four-state seat lifecycle", [
 "C: Chapter three: the API contracts and the data model. Every endpoint carries the functional requirement it serves, and every state-changing call carries an idempotency key or a fencing token."])

S(plain("API · hold and checkout (FR3, FR4)", "An atomic multi-seat claim with a fencing token, then an async 202 order",
  chips("serves FR3 & FR4", "Idempotency-Key + fencing_token") +
  code('POST /v1/events/7731/holds   Idempotency-Key: c9a1…\n{"seat_ids": [101, 102]}\n201 {"hold_id": "h-77", "token": 901, "ttl_s": 300}\n409 {"error": "taken", "v": 815, "bitmap": "…"}\n\nPOST /v1/orders              Idempotency-Key: d4e2…\n{"hold_id": "h-77", "token": 901, "pay_tok": "t_…"}\n202 {"order_id": "o-55", "state": "AUTHORIZING"}', "http", hl=(1, 3, 4, 6, 8))), [
 "C: The two critical write calls first, serving FR3 and FR4.",
 "C: To hold seats, the client POSTs the list of seat IDs with an Idempotency-Key minted when the fan clicks reserve. On success, it returns 201 Created with the hold ID, a monotonically increasing fencing token, and the five-minute expiry timestamp.",
 "C: If any seat in the list was just taken, the whole claim rolls back and returns 409 Conflict carrying the latest map version and six-kilobyte availability bitmap inline, so the browser repaints immediately without another request.",
 "C: To pay, the client POSTs the hold ID, the fencing token and the payment token to orders. The service verifies the fencing token, freezes the seats for ten minutes, and returns 202 Accepted immediately while authorization runs in the background."])

S(plain("API · waiting room, seat map, webhooks and release", "Every remaining endpoint tagged by requirement", table(["Endpoint or event", "Serves", "Contract and wire semantics"], [
  ["<code>POST /v1/events/{id}/queue</code>", "FR1", "200 <code>{queue_token, mode: 'lobby'|'fifo', pos, server_time}</code>; one Redis step"],
  ["<code>GET /v1/events/{id}/queue/state</code>", "FR1", "200 <code>{admitted_up_to, rate_per_min, sold_out, layout_v}</code>; CDN cached 1 s"],
  ["<code>POST /v1/events/{id}/admit</code>", "FR1", "exchanges <code>queue_token</code> when <code>pos &le; admitted_up_to</code> for 10-min JWT"],
  ["<code>GET /v1/events/{id}/layout/v{n}</code>", "FR2", "immutable venue geometry + seat coordinates; CDN cached for 1 year"],
  ["<code>GET /v1/events/{id}/availability?v=812</code>", "FR2", "200 with 6.25 KB bitmap + <code>X-Map-Version: 815</code>, or <code>304 Not Modified</code>"],
  ["<code>POST /v1/psp/webhooks</code>", "FR4", "HMAC-signed provider callback; deduplicated by <code>psp_event_id</code>"],
  ["<code>POST /v1/events/{id}/inventory</code>", "FR5", "promoter inserts seats as <code>AVAILABLE</code>, bumps <code>layout_v</code>, clears <code>sold_out</code>"]], "bt xs mx")), [
 "C: The rest of the surface area.", P,
 "C: Joining the queue for FR1 writes one entry in Redis and returns a signed queue token.", P,
 "C: Polling the queue state returns the admission pointer, current rate, sold-out flag and layout version — identical bytes for every fan, cached for one second at the CDN.", P,
 "C: When the pointer reaches the fan's position, admit exchanges the queue token for a ten-minute signed JWT checked locally at the gateway.", P,
 "C: For FR2, the static venue layout is cached for a year under a versioned path,", P,
 "C: while availability takes the client's current version and returns either a 304 or the six-kilobyte bitmap.", P,
 "C: For FR4, the payment webhook endpoint verifies the provider's HMAC signature and deduplicates by event ID.", P,
 "C: And for FR5, the promoter inventory endpoint adds seats, bumps the layout version, and clears the sold-out flag."])

S(dia("Data · physical model", "Five tables partitioned by event, with two independent guards against oversell", "erd-physical",
      cap="The physical schema in PostgreSQL 16: event_seat is the source of truth; ticket carries an independent UNIQUE constraint"), [
 "C: Now the physical data model in PostgreSQL, built table by table.", P,
 "C: First, event_seat, the table the whole design hinges on. Its primary key is event_id and a dense seat_id from zero to forty-nine thousand nine hundred and ninety-nine, so seat eight-twelve is bit eight-twelve in the bitmap. Each row stores its state, current hold_id, a monotonic fencing_token, and expires_at.", P,
 "C: Second, hold, keyed by hold_id with a unique constraint on user_id and client_key so a retried click returns the existing hold instead of claiming twice.", P,
 "C: Third, outbox, written in the exact same local transaction as every seat state change and tailed in commit order to Kafka.", P,
 "C: Fourth, orders, with a unique constraint on hold_id so one hold can never spawn two orders, and a unique psp_key sent to the payment provider.", P,
 "C: And fifth, ticket, which carries UNIQUE on event_id and seat_id. Even if an application bug bypassed the state machine, the database refuses to insert a second ticket for the same seat."])

S(dia("Data · the seat lifecycle", "Four seat states and an explicit unknown state for silent payments", "state-seat",
      cap="Seat and payment lifecycle: expiry only touches Held; Payment pending freezes the seat while the provider is called"), [
 "C: Here is the state machine of a single seat across claim, expiry and checkout.", P,
 "C: A seat starts Available, with its bit set to one in the availability bitmap.", "[+2]",
 "C: A sorted NOWAIT conditional update moves it to Held with a five-minute TTL and a new fencing token.", "[+2]",
 "C: When the fan clicks pay, a fenced freeze moves the seat from Held to Payment pending and extends its deadline by ten minutes before any network call leaves our box.", "[+2]",
 "C: On provider authorization, the seat transitions to Sold and the ticket row is issued.", "[+2]",
 "C: If the provider times out after ten seconds, the order enters Unknown while the seat stays frozen in Payment pending.", "[+1]",
 "C: Whichever arrives first — the webhook or the reconciler's status poll — completes the transition to Sold.", "[+2]",
 "C: Finally, the release paths: lazy expiry or the five-second sweeper returns an expired Held seat to Available,", "[+1]",
 "C: and a definite decline or post-deadline void releases an Unknown seat back to Available. Notice that the sweeper never touches Payment pending."])
