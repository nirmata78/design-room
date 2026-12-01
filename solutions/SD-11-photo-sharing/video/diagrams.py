"""SD-11: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, a photo's lifecycle, figures).
Every C4 view (context, containers, V1 -> V4, flows, challenge zooms, recap, alternate) comes from ../workspace.dsl +
../views.json through c4-diagrams; this file never draws a box of the architecture.
Run by ref_solution.py diagrams (which renders the C4 views first, into the same folder); never clears svg/."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[3]                     # the repo
sys.path.insert(0, str(ROOT / ".claude/skills/reference-solution/kit"))
import seqsvg as sq                                                     # noqa: E402
import erdsvg as er                                                     # noqa: E402
from statesvg import States                                             # noqa: E402
from figsvg import budget_bar, svgdoc, T, R, L                          # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "svg"; OUT.mkdir(exist_ok=True)
INK, RED, GREEN, BLUE, GREY, AMBER = "#202124", "#ea4335", "#34a853", "#4285f4", "#5f6368", "#fbbc05"


# ── sequences ──
def seq(name, parts, steps, size=24, row=54, width=1500):
    q = sq.Seq(width, size=size, row=row)
    for p in parts: q.part(*p)
    for st in steps:
        k = st[0]
        if k == "m": q.msg(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "r": q.ret(st[1], st[2], st[3], **(st[4] if len(st) > 4 else {}))
        elif k == "n": q.note(st[1], st[2], st[3], *(st[4:5]))
    q.save(OUT / f"{name}.svg")


# challenge 1 push: the uploader sees a local copy; followers see the post only once its sizes exist
seq("seq-publish",
    [("app", "Uploader's app", "person"), ("api", "Photo API", "container"), ("ev", "Media events", "queue"),
     ("wk", "Image workers", "container"), ("fd", "Feed (downstream)", "ext")],
    [("n", "app", "app", "shows the local copy at once", "green"),
     ("m", "app", "api", "finalize → 201, photo 7311, state: processing"),
     ("m", "api", "ev", "photo.uploaded, from the outbox", dict(kind="async")),
     ("m", "ev", "wk", "fast-lane job: photo 7311", dict(kind="async")),
     ("n", "wk", "wk", "one decode, four WebP sizes: 0.8 s", "blue"),
     ("m", "wk", "api", "sizes ready: 1080, 640, 320, 150"),
     ("m", "api", "ev", "photo.published, from the outbox", dict(kind="async", hl=True)),
     ("m", "ev", "fd", "consumes photo.published", dict(kind="async")),
     ("n", "fd", "fd", "followers see the post, every size in place", "green")], size=25, row=50, width=1700)

# challenge 2 mechanism: an idempotent, resumable upload session
seq("seq-resume",
    [("ph", "Phone", "person"), ("api", "Photo API", "container"), ("db", "Metadata store", "db"), ("gcs", "Object store", "db")],
    [("m", "ph", "api", "POST /v1/uploads, Idempotency-Key: c9a1…"),
     ("r", "api", "ph", "201: session s-77, a signed resumable URL"),
     ("m", "ph", "gcs", "PUT bytes: the tunnel cuts it at 9.6 of 12 MB"),
     ("m", "ph", "api", "the same POST, the same key"),
     ("r", "api", "ph", "200: the same session, the same URL", dict(hl=True)),
     ("m", "ph", "gcs", "PUT, Content-Range: */12 MB (status?)"),
     ("r", "gcs", "ph", "308: 0 – 9.6 MB already stored"),
     ("m", "ph", "gcs", "PUT bytes 9.6 – 12 MB"),
     ("m", "ph", "api", "finalize s-77"),
     ("m", "api", "db", "object checked; session + photo, one transaction"),
     ("r", "api", "ph", "201: photo 7311 (a retry → 200, the same ID)", dict(hl=True))], size=25, row=50, width=1700)

# challenge 5 mechanism: delete = tombstone + purge by key + an origin that refuses
seq("seq-delete",
    [("own", "Owner", "person"), ("api", "Photo API", "container"), ("db", "Metadata store", "db"), ("ev", "Media events", "queue"),
     ("og", "Image origin", "container"), ("cdn", "CDN", "ext")],
    [("m", "own", "api", "DELETE /v1/photos/7311"),
     ("m", "api", "db", "state = deleted + outbox row, one transaction"),
     ("r", "api", "own", "202: unserved within 10 minutes"),
     ("m", "db", "ev", "relay publishes photo.deleted", dict(kind="async")),
     ("m", "ev", "og", "purger consumes it", dict(kind="async")),
     ("m", "og", "cdn", "purge Surrogate-Key: photo-7311 (every size)"),
     ("r", "cdn", "og", "purged on every POP"),
     ("n", "cdn", "cdn", "a viewer's next GET is a miss", "amber"),
     ("m", "cdn", "og", "miss: GET p/7311/…/1080.webp"),
     ("n", "og", "og", "access check: a tombstone", "blue"),
     ("r", "og", "cdn", "410 Gone, cacheable for an hour", dict(hl=True))], size=25, row=50, width=1700)

# ── the physical data model ──
e = er.ERD(1600, 790, size=24)
e.entity("ss", 30, 30, 500, "upload_session", [("session_id", "uuid", "PK"), ("owner_id", "bigint", "UQ"), ("client_key", "uuid", "UQ"),
         ("object_key", "text", ""), ("bytes, sha256", "bigint, bytea", ""), ("state", "pending | done", ""), ("photo_id", "bigint", "FK")],
         caption="unique (owner_id, client_key): a retry finds its session")
e.entity("ph", 590, 30, 480, "photo", [("photo_id", "bigint", "PK"), ("owner_id", "bigint", "IX"), ("state", "processing | ready …", ""),
         ("sizes_ready", "bitmask", ""), ("url_token", "bytea(16)", ""), ("visibility", "public | private", ""), ("created_at", "ts", "")],
         kind="focus", caption="on the owner's shard; the ID carries the shard")
e.entity("ox", 1130, 30, 440, "outbox", [("id", "bigint", "PK"), ("photo_id", "bigint", "FK"), ("type", "uploaded | …", ""),
         ("payload", "jsonb", ""), ("created_at", "ts", "")], caption="same transaction as the row it announces")
e.entity("ob", 590, e.below("ss", "ph", "ox", gap=40), 620, "objects  (the bucket)", [("incoming/{session_id}", "deleted after 7 days", ""),
         ("o/{photo_id}", "original; cold at 30 days", ""), ("p/{id}/{token}/{size}.webp", "immutable", ""),
         ("p/{id}/{token}/{size}.avif", "bulk lane", "")], kind="ext", caption="keys derived from the row: a redo overwrites")
e.rel("ss", "ph", "N", "1", src="r:@photo_id", dst="l:@photo_id", via="elbow")
e.rel("ox", "ph", "N", "1", src="l:@photo_id", dst="r:@photo_id", via="elbow")
e.legend()
e.save(OUT / "erd-physical.svg", order=["ss", "ph", "ox", "ob"])

# ── the lifecycle of one photo (challenges 1, 3, 5) ──
m = States(1640, 600, box=(330, 140), size=30)
m.state("up", 40, 60, "Uploading", "session pending")
m.start("up")
m.state("pr", 450, 60, "Processing", "original stored")
m.go("up", "pr", "finalize")
m.state("rd", 860, 60, "Ready", "published", kind="final")
m.go("pr", "rd", "fast lane done")
m.state("dl", 1270, 60, "Deleted", "tombstone; purged")
m.go("rd", "dl", "delete, takedown")
m.state("gone", 1270, 400, "Purged", "bytes gone, 30 days", kind="final")
m.go("dl", "gone", "after 30 days")
m.state("fl", 450, 400, "Failed", "user told", kind="warn")
m.go("pr", "fl", "3 attempts")
m.state("ex", 40, 400, "Expired", "never finalized", kind="warn")
m.go("up", "ex", "7 days")
m.save(OUT / "state-photo.svg")


# ── figures ──
def hook():
    """One photo, three journeys: in once, kept forever, out a thousand times."""
    p = [T(40, 50, "One photo, over its life: the bytes dwarf the facts, and none of them needs our servers", 28, INK, 800)]
    stages = [("In, once", "3 MB", "a 12-megapixel photo from a phone, uploaded one time", BLUE, "#e8f0fe"),
              ("Kept, forever", "3.5 MB", "the original and four sizes, never expired unless the user deletes", AMBER, "#fef7e0"),
              ("Out, 1,000 times", "≈ 100 MB", "1,000 views × ~100 KB, mostly small sizes, through the CDN", GREEN, "#e6f4ea")]
    for i, (name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 260, fill, col, rx=14), T(x + 24, 152, name, 30, col, 800), T(x + 24, 220, n, 48, INK, 800)]
        words, line, ys = note.split(), "", 278
        for w_ in words:
            if len(line) + len(w_) > 36: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 30
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
        if i < 2: p.append(f'<path d="M{x+480},230 l22,0" stroke="{GREY}" stroke-width="3" marker-end="url(#ar)"/>')
    p.insert(0, f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,1 L10,5 L0,9 z" fill="{GREY}"/></marker></defs>')
    p += [L(60, 420, 1540, 420, BLUE, 4),
          T(60, 462, "the facts: who, which photo, where its bytes are, whether it is ready: about 1 KB", 24, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1600, 490, "".join(p)))


def cost():
    """The storage bill at the end of each year: one storage class against classes by age (illustrative prices)."""
    one = [2.56, 5.12, 7.68, 10.24, 12.8]           # 128 PB a year × $20/TB-month
    tier = [0.93, 1.72, 2.51, 3.30, 4.09]           # last 30 days of originals at $20, older at $4, sizes at $20
    W, H, x0, y0, top = 1600, 560, 140, 470, 90
    sc = (y0 - top) / 14.0
    p = [T(40, 48, "Storage bill per month at the end of each year, illustrative: $20/TB hot, $4/TB cold", 28, INK, 800),
         L(x0, y0, W - 60, y0, GREY, 2)]
    for v in (0, 4, 8, 12):
        y = y0 - v * sc
        p += [L(x0 - 8, y, x0, y, GREY, 2), T(x0 - 16, y + 8, f"${v} M", 22, GREY, 600, "end")]
    gw = (W - 60 - x0) / 5
    for i in range(5):
        gx = x0 + i * gw + 40
        for j, (v, col, fill) in enumerate(((one[i], AMBER, "#fef7e0"), (tier[i], GREEN, "#e6f4ea"))):
            bx, bh = gx + j * 120, v * sc
            p += [R(bx, y0 - bh, 104, bh, fill, col, rx=6), T(bx + 52, y0 - bh - 12, f"{v:.1f}", 24, INK, 800, "middle")]
        p.append(T(gx + 112, y0 + 36, f"year {i + 1}", 24, INK, 700, "middle"))
    p += [R(x0 + 30, 100, 26, 26, "#fef7e0", AMBER, rx=4), T(x0 + 70, 122, "one class, everything hot", 24, INK, 700),
          R(x0 + 30, 142, 26, 26, "#e6f4ea", GREEN, rx=4), T(x0 + 70, 164, "originals cold after 30 days", 24, INK, 700)]
    (OUT / "cost.svg").write_text(svgdoc(W, H, "".join(p)))


hook()
cost()
budget_bar(OUT / "budget.svg", [("finalize + outbox", 0.7, "service"), ("queue wait", 0.5, "queue"), ("read + resize", 1.1, "service"),
                                ("write, mark ready", 0.7, "data"), ("CDN fill", 0.3, "edge")],
           total=5, unit="s", title="From finalize to a follower's screen, worst case (initial target p99 5 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
