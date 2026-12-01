"""SD-12: the pictures that are not C4 views -> ./svg/ (sequences, the physical data model, a notification's lifecycle, figures).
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


# challenge 1 mechanism & push: atomic dedup, preference gate, quiet hours, and instant STOP opt-out
seq("seq-governance",
    [("tm", "Product team", "person"), ("api", "Notification API", "container"), ("gov", "Governance engine", "container"),
     ("rd", "State cache", "db"), ("bus", "Priority queues", "queue")],
    [("m", "tm", "api", "POST /v1/notifications, key: ord-882, user: u-42"),
     ("r", "api", "tm", "202 Accepted: notif n-901"),
     ("m", "api", "gov", "evaluate n-901 (u-42, key: ord-882)"),
     ("m", "gov", "rd", "Lua: SET NX dedup:u-42:ord-882 (72h) + prefs + 24h cap"),
     ("r", "rd", "gov", "OK: first try, opted in, 1 of 3 today", dict(hl=True)),
     ("m", "tm", "api", "retry #2 with same key ord-882"),
     ("m", "api", "gov", "evaluate retry (u-42, key: ord-882)"),
     ("m", "gov", "rd", "Lua: SET NX dedup:u-42:ord-882 → exists"),
     ("n", "gov", "gov", "suppressed as duplicate: zero second send", "green"),
     ("m", "gov", "bus", "awake window: route n-901 to notif.high", dict(kind="async", hl=True))], size=25, row=50, width=1700)

# challenge 3 mechanism: two-stage campaign kill switch (halt expander + pre-send barrier at dispatcher)
seq("seq-killswitch",
    [("pm", "Marketing PM", "person"), ("api", "Notification API", "container"), ("db", "Notification store", "db"),
     ("rd", "State cache", "db"), ("wk", "Channel dispatchers", "container"), ("pv", "Channel providers", "ext")],
    [("m", "pm", "api", "POST /v1/campaigns/c-55:cancel (typo after 80 M sent)"),
     ("m", "api", "db", "UPDATE campaign SET state='halted' WHERE id='c-55'"),
     ("m", "api", "rd", "SADD campaigns:halted c-55 + PUBLISH halt c-55", dict(hl=True)),
     ("r", "api", "pm", "200: state=halted, propagation ≤ 5 s"),
     ("m", "rd", "wk", "pub/sub push: local halt set adds c-55 (< 1 s)", dict(kind="async", hl=True)),
     ("n", "wk", "wk", "320 M queued jobs for c-55 drain off notif.bulk", "amber"),
     ("n", "wk", "wk", "pre-send guard: c-55 in local halt set → drop", "blue"),
     ("m", "wk", "db", "batch mark state=halted in ledger (zero calls to provider)"),
     ("n", "pv", "pv", "zero messages sent for c-55 after t + 1 s", "green")], size=25, row=50, width=1700)

# challenge 4 mechanism: receipt-gated channel fallback guarded by an atomic CAS lease
seq("seq-fallback",
    [("wk", "Channel dispatchers", "container"), ("pv", "Push / Email providers", "ext"),
     ("hk", "Webhook receiver", "container"), ("rd", "State cache", "db"), ("db", "Notification store", "db")],
    [("m", "wk", "pv", "1. APNs HTTP/2 push (n-901, collapse-id: n-901)"),
     ("r", "pv", "wk", "socket timeout at 1.0 s (ambiguous: did it arrive?)"),
     ("m", "wk", "rd", "schedule receipt timer T_wait = 15 s for n-901"),
     ("m", "pv", "hk", "late APNs / device ack arrives at t = 4 s", dict(kind="async")),
     ("m", "hk", "rd", "HSET notif:n-901 status=delivered"),
     ("n", "wk", "wk", "t = 15 s: fallback timer fires for n-901", "amber"),
     ("m", "wk", "rd", "CAS: set channel=email IF status != delivered"),
     ("r", "rd", "wk", "CAS rejected: status is already delivered", dict(hl=True)),
     ("n", "wk", "wk", "fallback aborted: duplicate email / SMS prevented", "green"),
     ("m", "wk", "db", "ledger row n-901 closed as delivered via push")], size=25, row=50, width=1700)

# ── the physical data model ──
e = er.ERD(1600, 720, size=26)
e.entity("up", 30, 28, 490, "user_preference", [
         ("user_id", "bigint", "PK"),
         ("consent_bits", "bitmask", ""),
         ("tz_quiet", "text", ""),
         ("device_tokens", "list", ""),
         ("suppressed", "bool", "")],
         caption="by user_id; write-through on STOP")
e.entity("nl", 570, 28, 500, "notification_ledger", [
         ("user_id", "bigint", "PK"),
         ("day_bucket", "date", "PK"),
         ("notif_id", "timeuuid", "PK"),
         ("idempotency_key", "text", "UK"),
         ("campaign_id", "uuid", "FK")],
         kind="focus", caption="Cassandra 90-day TTL; backs inbox")
e.entity("ct", 1120, 28, 450, "campaign_control", [
         ("campaign_id", "uuid", "PK"),
         ("template_id", "text", "IX"),
         ("priority", "text", ""),
         ("state", "text", ""),
         ("sent_count", "bigint", "")],
         caption="Postgres: template priority & halt")
e.entity("rs", 510, e.below("up", "nl", "ct", gap=34), 640, "redis_state  (sharded on {user_id})", [
         ("dedup:{u}:{key}", "SET NX 72h", ""),
         ("cap:{u}:{day}", "24h counter", ""),
         ("pref:{u}", "consent + tz", ""),
         ("campaigns:halted", "pub/sub set", "")],
         kind="redis", caption="1 Lua call/intent; <1s kill broadcast")
e.rel("up", "nl", "1", "N", src="r:@user_id", dst="l:@user_id", via="elbow")
e.rel("ct", "nl", "1", "N", src="l:@campaign_id", dst="r:@campaign_id", via="elbow")
e.legend()
e.save(OUT / "erd-physical.svg", order=["up", "nl", "ct", "rs"])

# ── the lifecycle of one notification (challenges 1, 2, 3, 4) ──
m = States(1640, 600, box=(320, 136), size=29)
m.state("ac", 40, 60, "Accepted", "202 + intent ID")
m.start("ac")
m.state("gv", 450, 60, "Governed", "dedup, prefs, render")
m.go("ac", "gv", "intake")
m.state("dp", 860, 60, "Dispatched", "in priority lane")
m.go("gv", "dp", "routed")
m.state("ok", 1270, 60, "Delivered", "receipt or inbox", kind="final")
m.go("dp", "ok", "2xx + receipt")
m.state("df", 40, 400, "Deferred", "quiet-hour bucket")
m.go("gv", "df", "quiet hours", bend=48)
m.go("df", "gv", "08:00 wake", bend=48)
m.state("sp", 450, 400, "Suppressed", "dedup, opt-out, cap", kind="warn")
m.go("gv", "sp", "blocked")
m.state("hl", 860, 400, "Halted", "campaign kill switch", kind="warn")
m.go("dp", "hl", "cancel bit")
m.state("fl", 1270, 400, "Failed", "channels exhausted", kind="warn")
m.go("dp", "fl", "retries fail")
m.save(OUT / "state-notif.svg")


# ── figures ──
def hook():
    """Twenty teams, one governance gate, four channels with a 1,000x price spread."""
    p = [T(40, 50, "One user, twenty product teams, four channels: why governance is the product", 28, INK, 800)]
    stages = [("20 teams firing", "1 B / day", "116,000/s at campaign peak: retries, promos and 2FA codes arrive together", BLUE, "#e8f0fe"),
              ("1 governance gate", "5 checks < 1 ms", "72h dedup, channel consent, local quiet hours, ≤ 3 promos/day, priority", AMBER, "#fef7e0"),
              ("4 channels, 100× bill", "$0 → $0.02", "push & in-app ~$0, email $0.10/1k, SMS $0.02 each ($12 M/month at 2 %)", GREEN, "#e6f4ea")]
    for i, (name, n, note, col, fill) in enumerate(stages):
        x = 60 + i * 510
        p += [R(x, 100, 470, 260, fill, col, rx=14), T(x + 24, 152, name, 30, col, 800), T(x + 24, 220, n, 46, INK, 800)]
        words, line, ys = note.split(), "", 278
        for w_ in words:
            if len(line) + len(w_) > 36: p.append(T(x + 24, ys, line, 22, INK, 500)); line, ys = w_, ys + 30
            else: line = (line + " " + w_).strip()
        p.append(T(x + 24, ys, line, 22, INK, 500))
        if i < 2: p.append(f'<path d="M{x+480},230 l22,0" stroke="{GREY}" stroke-width="3" marker-end="url(#ar)"/>')
    p.insert(0, f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto"><path d="M0,1 L10,5 L0,9 z" fill="{GREY}"/></marker></defs>')
    p += [L(60, 420, 1540, 420, BLUE, 4),
          T(60, 462, "the HTTP call to APNs or Twilio is 20 lines of code; the platform decides whether we may make it", 24, BLUE, 800)]
    (OUT / "hook.svg").write_text(svgdoc(1600, 490, "".join(p)))


def cost():
    """Volume share vs dollar share across channels, and the SMS fallback cliff (illustrative prices)."""
    W, H, x0, y0, top = 1600, 560, 150, 460, 100
    sc = (y0 - top) / 28.0
    p = [T(40, 48, "Monthly notification bill ($M/month, illustrative): SMS is 2 % of volume and 97 % of the cost", 27, INK, 800),
         L(x0, y0, W - 60, y0, GREY, 2)]
    for v in (0, 7, 14, 21, 28):
        y = y0 - v * sc
        p += [L(x0 - 8, y, x0, y, GREY, 2), T(x0 - 16, y + 8, f"${v} M", 22, GREY, 600, "end")]
    cats = [
        ("Push (65 %)", 0.05, 0.05, "19.5 B/mo"),
        ("In-app (20 %)", 0.05, 0.05, "6.0 B/mo"),
        ("Email (13 %)", 0.39, 0.39, "3.9 B/mo"),
        ("SMS (2 % base)", 12.0, 12.0, "600 M/mo"),
        ("Total monthly bill", 26.8, 12.4, "with push outage")
    ]
    gw = (W - 60 - x0) / 5
    for i, (label, unguarded, gated, sub) in enumerate(cats):
        gx = x0 + i * gw + 28
        for j, (v, col, fill) in enumerate(((unguarded, AMBER, "#fef7e0"), (gated, GREEN, "#e6f4ea"))):
            bx, bh = gx + j * 114, max(v * sc, 6)
            txt = "$0" if v < 0.1 else f"${v:.1f}M"
            p += [R(bx, y0 - bh, 100, bh, fill, col, rx=6), T(bx + 50, y0 - bh - 12, txt, 22, INK, 800, "middle")]
        p.append(T(gx + 107, y0 + 34, label, 22, INK, 700, "middle"))
        p.append(T(gx + 107, y0 + 62, sub, 20, GREY, 500, "middle"))
    p += [R(x0 + 30, 100, 26, 26, "#fef7e0", AMBER, rx=4), T(x0 + 70, 122, "naive timeout → SMS fallback for all lanes", 23, INK, 700),
          R(x0 + 30, 142, 26, 26, "#e6f4ea", GREEN, rx=4), T(x0 + 70, 164, "SMS fallback only for critical + daily tenant budget", 23, INK, 700)]
    (OUT / "cost.svg").write_text(svgdoc(W, H, "".join(p)))


hook()
cost()
budget_bar(OUT / "budget.svg", [("Intake + gate", 0.30, "service"), ("Critical lane", 0.20, "queue"),
                                ("Provider RTT", 0.90, "edge"), ("Device + receipt", 0.80, "data")],
           total=3.0, unit="s", title="Critical transactional notification budget, worst case (initial target p99 3.0 s)")
print(sorted(p.name for p in OUT.glob("*.svg")))
