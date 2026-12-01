from dsl import *
P = "[+]"

# ───────────────────────── 3 · API contracts and the data model ─────────────────────────
chapter(3, "API and data model", 2, "What crosses the wire, and what is stored", [
 "C: The API next, then the data. Every endpoint is tagged with the requirement it serves."])

S(plain("API · upload (FR1)", "Three calls, and the bytes skip our servers",
  chips("serves FR1", "a retry returns the same answer") +
  code('POST /v1/uploads          Idempotency-Key: c9a1…\n{"content_type": "image/jpeg", "bytes": 3145728}\n201 {"upload_id": "s-77", "url": "https://store…?sig=…"}\n\nPUT <url>   Content-Range: bytes 0-3145727/3145728\n200   (or 308 with the range stored: resume from there)\n\nPOST /v1/uploads/s-77:finalize   {"caption": "…"}\n201 {"photo_id": 7311…, "state": "processing"}', "http", hl=(1, 5, 8))), [
 "C: Upload is three calls, and it serves FR1.",
 "C: First, open a session. The idempotency key is an ID the app makes when the user taps share, so a retry of this call returns the same session, with a two hundred instead of a two-oh-one. The answer carries a signed URL.",
 "C: Second, the phone PUTs the bytes to that URL: the object store, not us. If the link drops, a three-oh-eight says how many bytes are stored, and the phone sends the rest.",
 "C: Third, finalize, with the caption. It answers two-oh-one with the photo ID and the state processing. Finalized twice, the same photo. If the object is missing or the wrong size, four-oh-nine."])

S(plain("API · reads, delete and events", "Three more endpoints and one event stream, each tagged", table(["Endpoint or event", "Serves", "What it says"], [
  ["<code>GET /v1/users/{id}/photos?cursor=</code>", "FR3", "IDs, URL templates with the token, a blur preview, the state"],
  ["<code>GET img…/p/{photo_id}/{token}/{size}.webp</code>", "FR2", "through the CDN; immutable for a year; <code>Surrogate-Key: photo-{id}</code>"],
  ["<code>DELETE /v1/photos/{id}</code>", "FR4", "202: unserved within 10 minutes"],
  ["<code>media.events</code>, keyed by photo ID", "all", "<code>photo.uploaded</code> · <code>photo.published</code> · <code>photo.deleted</code>"]], "bt xs mx")), [
 "C: The rest.", P,
 "C: The profile grid, for FR3: a page of photo IDs, each with a URL template that includes a random token, a tiny blurred preview the app can paint at once, and the photo's state.", P,
 "C: The image itself, for FR2: through the CDN, never through the API. The URL never changes meaning, so it is cached as immutable for a year, and every size carries a surrogate key naming its photo, so one call can purge all of them.", P,
 "C: Delete, for FR4: two-oh-two, and unserved within ten minutes. Not instantly, and I say so in the contract.", P,
 "C: And one event stream, keyed by photo ID: uploaded, published, deleted. Published is what the feed consumes."])

S(dia("Data · physical model", "Where each entity lives, and its key", "erd-physical", cap="The physical model: three tables on the owner's shard, and the bucket layout"), [
 "C: The physical model, one table at a time.", P,
 "C: The upload session, on the owner's shard. Its unique key is the owner plus the client's key: that is what makes a retry find its own session instead of opening a second one.", P,
 "C: The photo, the table the design hinges on. Its ID is a timestamp, the shard and a sequence, so any service routes by the ID alone. It holds a state, a bitmask of the sizes that exist, the URL token and the visibility.", P,
 "C: The outbox, on the same shard, written in the same transaction as the row it announces. A relay publishes it.", P,
 "C: And the bucket's layout, because it's part of the data model. Uploads land under an incoming prefix and expire after seven days; originals and sizes live under the photo ID. Every key is derived from the row, so a redo overwrites, never duplicates."])

S(dia("Data · the life of one photo", "Uploading, processing, ready, deleted, purged", "state-photo",
      cap="The lifecycle of one photo"), [
 "C: And the lifecycle of one photo, because several challenges live on it.", P,
 "C: It starts uploading: a session is open.", "[+2]",
 "C: Finalize makes it processing. The original is stored and acknowledged, but nobody else sees it yet.", "[+2]",
 "C: When the fast lane has made its sizes, it's ready, and published.", "[+2]",
 "C: A delete, or a moderation takedown, makes it deleted: a tombstone, and a purge from the edge.", "[+2]",
 "C: Thirty days later the bytes are gone: purged.", "[+2]",
 "C: Two side exits. Processing can fail, after three attempts, and the user is told.", "[+2]",
 "C: And a session never finalized expires after seven days, its bytes deleted by a rule. Nothing ever goes back to uploading."])
