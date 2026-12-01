workspace "SD-11 · Photo and video sharing" "Upload, store and serve photos worldwide: bytes straight to object storage and out through the CDN, facts through the API." {

    # One workspace for every C4 picture of SD-11 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json; autoLayout sets the fallback rank direction):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V4, flows, challenge break/fix views and the recap are all derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        up     = person "Uploader" "Posts photos from a phone."
        viewer = person "Viewer" "Scrolls, opens photos."
        down   = softwareSystem "Downstream services" "Feed, search, moderation." "External"

        ps = softwareSystem "Photo sharing" "Upload, store, serve photos." {
            api    = container "Photo API" "Signs uploads; owns metadata." "Go" "App" {
                sess  = component "Upload sessions" "Idempotent by client key." "Go"
                sign  = component "URL signer" "Scoped URLs, signed locally." "Go"
                fin   = component "Finalizer" "Checks object; commits." "Go"
                track = component "Size tracker" "Publishes when ready." "Go"
                outb  = component "Outbox relay" "Committed events out." "Go"
            }
            meta   = container "Metadata store" "Photos by owner, sharded." "PostgreSQL" "Database"
            blob   = container "Object store" "Originals and sizes." "GCS" "Bucket"
            queue  = container "Media events" "Two lanes, by photo ID." "Kafka" "Queue"
            proc   = container "Image workers" "Make the sizes." "libvips" "App"
            cdn    = container "CDN" "Edge caches, by size." "CDN"
            origin = container "Image origin" "Checks; resizes on a miss." "Go" "App" {
                verify = component "URL verifier" "Token and expiry." "Go"
                access = component "Access check" "Tombstones, private." "Go"
                resolve = component "Size resolver" "Size, format → object." "Go"
                resize = component "On-demand resizer" "Makes a missing size." "libvips"
                purge  = component "Purger" "Purges by surrogate key." "Go"
            }
            prober = container "Image prober" "Canaries and device beacons." "Go" "App"
            # chapter 5 only: the one-server design, drawn in its own view
            web    = container "Photo server" "Takes bytes; resizes inline." "Go + libvips" "App"
        }

        # ── L1 context ── arrows from the user to what it uses (C4 "uses" direction)
        up -> ps "Uploads photos" "HTTPS"
        viewer -> ps "Views photos" "HTTPS"
        down -> ps "Consumes photo events" "Kafka"

        # ── L2 containers ──
        up -> ps.api "Opens, finalizes" "HTTPS"
        up -> ps.blob "PUTs bytes, signed" "HTTPS"
        ps.api -> ps.meta "Rows + outbox" "SQL"
        ps.api -> ps.queue "Publishes events" "Kafka"
        ps.proc -> ps.queue "Consumes jobs" "Kafka"
        ps.proc -> ps.blob "Reads, writes" "GCS API"
        ps.proc -> ps.api "Sizes ready" "gRPC"
        down -> ps.queue "Consumes" "Kafka"
        viewer -> ps.api "Lists photos" "HTTPS"
        viewer -> ps.cdn "GETs a size" "HTTPS"
        ps.cdn -> ps.blob "Fills a miss" "HTTPS"
        ps.cdn -> ps.origin "Fills a miss" "HTTPS"
        ps.origin -> ps.blob "Reads sizes" "GCS API"
        ps.origin -> ps.meta "Status" "SQL"
        ps.prober -> ps.api "Canary uploads" "HTTPS"
        ps.prober -> ps.cdn "Fetches sizes" "HTTPS"

        # ── the alternate path (chapter 5): below ~50 uploads a second one server takes the bytes and resizes in the request.
        up -> ps.web "POSTs the photo" "HTTPS"
        viewer -> ps.web "Lists photos" "HTTPS"
        ps.web -> ps.blob "Writes all sizes" "GCS API"
        ps.web -> ps.meta "Rows" "SQL"

        # ── L3 photo API ──
        up -> ps.api.sess "Opens a session" "HTTPS"
        up -> ps.api.fin "Finalizes" "HTTPS"
        ps.api.sess -> ps.api.sign "Asks for a URL"
        ps.api.sess -> ps.meta "Session row" "SQL"
        ps.api.fin -> ps.blob "Checks size, hash"
        ps.api.fin -> ps.meta "Photo + outbox" "SQL"
        ps.proc -> ps.api.track "Sizes ready" "gRPC"
        ps.api.track -> ps.meta "Ready + outbox" "SQL"
        ps.api.outb -> ps.meta "Tails outbox" "SQL"
        ps.api.outb -> ps.queue "Publishes" "Kafka"

        # ── L3 image origin ──
        ps.cdn -> ps.origin.verify "Misses" "HTTPS"
        ps.origin.verify -> ps.origin.access "Valid URL"
        ps.origin.access -> ps.meta "Status, cached" "SQL"
        ps.origin.access -> ps.origin.resolve "Allowed"
        ps.origin.resolve -> ps.blob "Reads size"
        ps.origin.resolve -> ps.origin.resize "Size missing"
        ps.origin.resize -> ps.blob "Writes size"
        ps.origin.purge -> ps.queue "Consumes deletes" "Kafka"
        ps.origin.purge -> ps.cdn "Purges by key" "HTTPS"
    }

    views {
        systemContext ps "c4-context" "Photo sharing — system context" {
            include *
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears. V1 … V4 are filters of it (views.json).
        container ps "containers" "Photo sharing — containers" {
            include up viewer down ps.api ps.meta ps.blob ps.queue ps.proc ps.cdn ps.origin ps.prober
            autoLayout tb 80 30
        }

        # Chapter 5: one server takes the upload and resizes in the request (a different system, not a delta of V4).
        container ps "alt" "Photo sharing — the one-server alternate" {
            include up viewer ps.web ps.meta ps.blob ps.cdn
            autoLayout lr 200 80
        }

        component ps.api "comp-api" "Photo API — components" {
            include up ps.blob ps.meta ps.queue ps.proc ps.api.sess ps.api.sign ps.api.fin ps.api.track ps.api.outb
            autoLayout lr 160 120
        }

        component ps.origin "comp-origin" "Image origin — components" {
            include ps.cdn ps.meta ps.blob ps.queue ps.origin.verify ps.origin.access ps.origin.resolve ps.origin.resize ps.origin.purge
            autoLayout lr 160 120
        }
    }
}
