workspace "SD-08 · News feed and home timeline" "Push post IDs to active followers of ordinary accounts, pull celebrities at read time, and keep every correctness rule on the read path." {

    # One workspace for every C4 picture of SD-08 (video and Markdown). Drawn by c4-diagrams (native renderer;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V3, flows, challenge break/fix views and the recap are all derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        author = person "Author" "Publishes posts from an app."
        reader = person "Reader" "Opens and scrolls the feed."
        graph  = softwareSystem "Social graph" "Follows, blocks, counts." "External"
        ranker = softwareSystem "Ranking service" "Scores candidate posts." "External"

        nf = softwareSystem "News feed" "Builds and serves home feeds." {
            post = container "Post service" "Post, index, outbox." "Go" "App"
            postsdb = container "Posts store" "Posts; author index." "Postgres + Cassandra" "Database"
            events = container "Post events" "Two lanes, by author." "Kafka" "Queue"
            fanout = container "Fan-out workers" "Tiered push; active only." "Go" "App" {
                cons   = component "Event consumer" "Two lanes; commits last." "Go"
                tier   = component "Tier router" "Push, mid, pull tiers." "Go"
                pager  = component "Follower pager" "1,000 per page." "Go"
                act    = component "Active filter" "30 d push; 1 d mid." "Go"
                pipe   = component "Timeline writer" "Pipelined ZADD, 500." "Go"
                cwrite = component "Celebrity writer" "Recent-100 list." "Go"
            }
            timelines = container "Timeline cache" "500 IDs; celeb lists." "Redis" "Database"
            pcache    = container "Post cache" "Posts; tombstones." "Memcached" "Database"
            feed      = container "Feed service" "Merge, filter, rank." "Go" "App" {
                merge = component "Candidate merger" "Timeline + celebs." "Go"
                filt  = component "Visibility filter" "Blocks, tombstones." "Go"
                rcli  = component "Ranking client" "80 ms deadline." "Go"
                page  = component "Cursor paginator" "Snapshot; (score, id)." "Go"
                hydr  = component "Post hydrator" "Multi-get 50 posts." "Go"
                reb   = component "Timeline rebuilder" "Singleflight + limit." "Go"
                probe = component "Synthetic prober" "Freshness per tier." "Go"
            }
            # challenge 1, runner-up R2 only: drawn into a free cell of the board view (the whiteboard), never in a version
            acache    = container "Author cache" "Recent IDs per author." "Redis" "Database"
            # chapter 5 only: the one-service pull + 60 s result-cache alternate
            app = container "Feed server" "Writes posts; merges on read." "Go" "App"
        }

        # ── L1 context ── arrows from the user to what it uses (C4 "uses" direction)
        author -> nf "Publishes, deletes posts" "HTTPS"
        reader -> nf "Reads home feed" "HTTPS"
        nf -> graph "Follows, blocks, counts" "gRPC + Events"
        nf -> ranker "Scores 200 candidates" "gRPC, 80 ms"

        # ── L2 containers ──
        author -> nf.post "POST, DELETE" "HTTPS"
        nf.post -> nf.postsdb "Post, index, outbox" "SQL + CQL"
        nf.post -> nf.events "Outbox relay" "Kafka"
        nf.post -> nf.pcache "Invalidates on delete" "Event"
        nf.fanout -> nf.events "Consumes lanes" "Kafka"
        nf.fanout -> graph "Pages followers" "gRPC"
        nf.fanout -> nf.timelines "ZADD IDs; celeb list" "RESP"
        reader -> nf.feed "GET /v1/feed" "HTTPS"
        nf.feed -> nf.timelines "Timeline + celeb lists" "RESP"
        nf.feed -> nf.pcache "Multi-gets 50 posts" "Memcached"
        nf.pcache -> nf.postsdb "Fills cache miss" "SQL"
        nf.feed -> nf.postsdb "Author index (pull)" "CQL"
        nf.feed -> graph "Followees, blocks" "gRPC"
        nf.feed -> ranker "Scores 200, 80 ms" "gRPC"

        # ── runner-up R2 (challenge 1): pull from a recent-ID list per author, cached in memory
        nf.post -> nf.acache "Appends post ID" "RESP"
        nf.feed -> nf.acache "Reads 200 lists" "RESP"

        # ── the alternate path (chapter 5): below ~1,000 opens/s, pull on miss with a 60 s result cache
        author -> nf.app "POSTs a post" "HTTPS"
        reader -> nf.app "GETs the feed" "HTTPS"
        nf.app -> nf.postsdb "Rows + author index" "SQL"
        nf.app -> nf.pcache "60 s feed + post cache" "RESP"

        # ── L3 fan-out workers ──
        nf.fanout.cons -> nf.events "Consumes lanes" "Kafka"
        nf.fanout.cons -> nf.fanout.tier "PostCreated"
        nf.fanout.tier -> nf.fanout.pager "Push or mid tier"
        nf.fanout.tier -> nf.fanout.cwrite "Pull tier (>100k)"
        nf.fanout.pager -> graph "1,000 followers/page" "gRPC"
        nf.fanout.pager -> nf.fanout.act "Follower page"
        nf.fanout.act -> nf.fanout.pipe "Active followers"
        nf.fanout.pipe -> nf.timelines "ZADD, trim 500" "RESP"
        nf.fanout.cwrite -> nf.timelines "ZADD celeb list" "RESP"

        # ── L3 feed service ──
        reader -> nf.feed.merge "GET /v1/feed" "HTTPS"
        nf.feed.merge -> nf.timelines "Reads timeline + celebs" "RESP"
        nf.feed.merge -> nf.feed.reb "On timeline miss"
        nf.feed.reb -> nf.postsdb "Reads author index" "CQL"
        nf.feed.reb -> nf.timelines "Backfills timeline" "RESP"
        nf.feed.merge -> nf.feed.filt "Candidate IDs"
        nf.feed.filt -> graph "Block & mute set" "gRPC"
        nf.feed.filt -> nf.feed.rcli "Top 200 visible IDs"
        nf.feed.rcli -> ranker "Rank, 80 ms deadline" "gRPC"
        nf.feed.rcli -> nf.feed.page "Scored or fallback"
        nf.feed.page -> nf.feed.hydr "50 IDs after cursor"
        nf.feed.hydr -> nf.pcache "Multi-get 50 posts" "Memcached"
        nf.feed.probe -> nf.feed.merge "Synthetic reads"
    }

    views {
        systemContext nf "c4-context" "News feed — system context" {
            include *
            autoLayout lr 260 140
        }

        # The master container view: 11 elements in a 3x5 grid. V1 … V3 are filters of it (views.json).
        container nf "containers" "News feed — containers" {
            include author reader graph ranker nf.post nf.postsdb nf.events nf.fanout nf.timelines nf.pcache nf.feed
            autoLayout tb 80 30
        }

        # The whiteboard for challenge 1's runner-up R2: the master view plus R2's author cache in a free cell (views.json "board").
        container nf "board" "News feed — the whiteboard, with R2's author cache drawn in" {
            include author reader graph ranker nf.post nf.postsdb nf.events nf.fanout nf.timelines nf.pcache nf.feed nf.acache
            autoLayout tb 80 30
        }

        # Chapter 5: one feed server pulls on cache miss and caches each reader's feed for 60 s.
        container nf "alt" "News feed — the pull-plus-cache alternate" {
            include author reader nf.app nf.postsdb nf.pcache
            autoLayout lr 200 80
        }

        component nf.fanout "comp-fanout" "Fan-out workers — components" {
            include nf.events graph nf.timelines nf.fanout.cons nf.fanout.tier nf.fanout.pager nf.fanout.act nf.fanout.pipe nf.fanout.cwrite
            autoLayout lr 160 120
        }

        component nf.feed "comp-feed" "Feed service — components" {
            include reader nf.timelines nf.pcache graph ranker nf.postsdb nf.feed.merge nf.feed.filt nf.feed.rcli nf.feed.page nf.feed.hydr nf.feed.reb nf.feed.probe
            autoLayout lr 160 120
        }
    }
}
