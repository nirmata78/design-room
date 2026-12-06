workspace "SD-12 · Notification and push platform" "Govern, prioritize and deliver notifications across push, email, SMS and in-app for twenty product teams." {

    # One workspace for every C4 picture of SD-12 (video and Markdown). Drawn by c4-diagrams (native renderer;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V4, flows, challenge break/fix views and the recap are all derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        team = person "Product teams" "20 services & campaign tools."
        user = person "User" "Inbox, prefs, app acks."
        prov = softwareSystem "Channel providers" "APNs, FCM, SES, Twilio." "External"

        np = softwareSystem "Notification platform" "Governs and delivers alerts." {
            api = container "Notification API" "Intents, inbox, halts." "Go" "App"
            gov = container "Policy gate" "Dedup, prefs, caps." "Go" "App" {
                dedup = component "Idempotency gate" "72h key check & lock." "Go"
                pref  = component "Consent & prefs" "Channel opt-in, legal." "Go"
                quiet = component "Quiet-hour clock" "Local time deferral." "Go"
                cap   = component "Frequency capper" "Rolling per-user caps." "Go"
                tmpl  = component "Template renderer" "Locale & schema fill." "Go"
                route = component "Lane & kill router" "Priority lane & halt." "Go"
            }
            store = container "Ledger store" "Ledger and templates." "Cassandra" "Database"
            cache = container "State cache" "Prefs, dedup, halts." "Redis" "Database"
            bus   = container "Delivery queues" "Jobs awaiting send." "Kafka" "Queue"
            disp  = container "Dispatchers" "Adapters and fallback." "Go" "App" {
                guard = component "Pre-send guard" "Kill flag & dedup lease." "Go"
                pace  = component "Provider pacer" "Token bucket & breaker." "Go"
                adapt = component "Channel adapters" "Push, email, SMS, inbox." "Go"
                fall  = component "Fallback engine" "Receipt timer & step-up." "Go"
                hyg   = component "Token & bounce hygiene" "Revokes tokens, suppresses." "Go"
                ledg  = component "Ledger writer" "Records attempts & state." "Go"
            }
            hook   = container "Webhook ingest" "Receipts, bounces, STOP." "Go" "App"
            prober = container "Canary prober" "Canaries, carrier SLI." "Go" "App"
            # runner-up R1 only (the board view): governance as a transaction in sharded PostgreSQL
            pdb    = container "Policy database" "Keys, caps, prefs." "PostgreSQL" "Database"
            # chapter 5 only: the single-service design on one Postgres primary
            mono   = container "Notif worker" "Inline prefs, PG queue." "Go" "App"
            pg     = container "Primary database" "Queue, keys, rows." "PostgreSQL" "Database"
        }

        # ── L1 context ── arrows from caller to what it uses (C4 "uses" direction)
        team -> np "Submits intents, halts" "HTTPS"
        user -> np "Inbox, prefs, acks" "HTTPS"
        np -> prov "Dispatches messages" "HTTPS"

        # ── L2 containers ──
        team -> np.api "Submits, halts" "HTTPS"
        user -> np.api "Inbox, prefs, acks" "HTTPS"
        np.api -> np.store "Intents, inbox" "CQL"
        np.gov -> np.store "Reads" "SQL"
        np.api -> np.cache "Halts" "Redis"
        np.api -> np.bus "Enqueues" "Kafka"
        np.api -> np.gov "Evaluates" "gRPC"
        np.gov -> np.cache "Dedup, caps" "Redis"
        np.gov -> np.bus "Routes lane" "Kafka"
        np.disp -> np.bus "Consumes" "Kafka"
        np.disp -> np.cache "Halts, leases" "Redis"
        np.disp -> np.store "Attempts" "CQL"
        np.disp -> prov "Dispatches" "HTTPS"
        prov -> np.hook "Webhooks" "HTTPS"
        np.hook -> np.disp "Receipts" "Kafka"
        np.hook -> np.cache "Opt-outs" "Redis"
        np.prober -> np.api "Canaries" "HTTPS"
        np.prober -> np.store "Audits" "CQL"

        # ── runner-up R1 (the board view only)
        np.api -> np.pdb "Claims keys" "SQL"

        # ── the alternate path (chapter 5): below ~1,000 notifications/s one Go service + one PostgreSQL primary is enough.
        team -> np.mono "POSTs intents" "HTTPS"
        user -> np.mono "Inbox, prefs" "HTTPS"
        np.mono -> np.pg "PG queue + rows" "SQL"
        np.mono -> prov "Sends alerts" "HTTPS"

        # ── L3 governance engine ──
        np.api -> np.gov.dedup "Evaluates intent" "gRPC"
        np.gov.dedup -> np.cache "SET NX 72h" "Redis"
        np.gov.dedup -> np.gov.pref "Unique intent"
        np.gov.pref -> np.cache "Consent & opt-out" "Redis"
        np.gov.pref -> np.gov.quiet "Allowed channel"
        np.gov.quiet -> np.gov.cap "Awake or critical"
        np.gov.cap -> np.cache "24h user counter" "Redis"
        np.gov.cap -> np.gov.tmpl "Under cap"
        np.gov.tmpl -> np.store "Cached template" "SQL"
        np.gov.tmpl -> np.gov.route "Rendered payload"
        np.gov.route -> np.bus "Priority or delay" "Kafka"

        # ── L3 channel dispatchers ──
        np.disp.guard -> np.bus "Consumes lanes" "Kafka"
        np.disp.guard -> np.cache "Kill flag & lease" "Redis"
        np.disp.guard -> np.disp.pace "Cleared to send"
        np.disp.pace -> np.disp.adapt "Within quota"
        np.disp.adapt -> prov "HTTP/2, API" "HTTPS"
        np.disp.adapt -> np.disp.ledg "Attempt result"
        np.disp.adapt -> np.disp.fall "Timeout or 4xx"
        np.disp.fall -> np.cache "CAS fallback lock" "Redis"
        np.disp.fall -> np.bus "Re-queues fallback" "Kafka"
        np.hook -> np.disp.hyg "Bounces, receipts" "Kafka"
        np.disp.hyg -> np.cache "Suppresses address" "Redis"
        np.disp.hyg -> np.store "Revokes token" "CQL"
        np.disp.ledg -> np.store "Writes ledger row" "CQL"
    }

    views {
        systemContext np "c4-context" "Notification platform — system context" {
            include *
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears (11 elements). V1 … V4 are filters of it (views.json).
        container np "containers" "Notification platform — containers" {
            include team user prov np.api np.gov np.store np.cache np.bus np.disp np.hook np.prober
            autoLayout tb 80 30
        }

        # Runner-up R1: the master layout with the policy database drawn into the cell the policy gate later takes.
        container np "board" "Notification platform — runner-up board" {
            include team user prov np.api np.pdb np.store np.cache np.bus np.disp np.hook np.prober
            autoLayout tb 80 30
        }

        # Chapter 5: one service backed by PostgreSQL SKIP LOCKED (a different system, not a delta of V4).
        container np "alt" "Notification platform — the one-service alternate" {
            include team user prov np.mono np.pg
            autoLayout lr 200 80
        }

        component np.gov "comp-gov" "Governance engine — components" {
            include np.api np.cache np.store np.bus np.gov.dedup np.gov.pref np.gov.quiet np.gov.cap np.gov.tmpl np.gov.route
            autoLayout lr 160 120
        }

        component np.disp "comp-disp" "Channel dispatchers — components" {
            include np.bus np.hook np.cache np.store prov np.disp.guard np.disp.pace np.disp.adapt np.disp.fall np.disp.hyg np.disp.ledg
            autoLayout lr 160 120
        }
    }
}
