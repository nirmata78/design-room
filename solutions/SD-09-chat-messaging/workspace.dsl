workspace "SD-09 · Chat / messaging (1:1 and groups)" "Start from the mailbox, not the socket: append durably with a per-conversation sequence number before ACK, and let every device catch up by cursor." {

    # One workspace for every C4 picture of SD-09 (video and Markdown). Drawn by c4-diagrams:
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 ... V4, flows, challenge break/fix views, runner-ups and the recap are all derived in views.json
    # from the master container view (and board-r2 for R2), so no box moves from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        sender = person "Sender device" "Sends text; gets ACK."
        recip  = person "Recipient devices" "Up to 5; MSG + SYNC."
        push   = softwareSystem "Push platform" "APNs / FCM wake-up." "External"

        chat = softwareSystem "Chat & messaging" "1:1 and group chat with cursors and receipts." {
            gw    = container "Chat gateway" "500 k WS/host; TLS." "Go + epoll" "App"
            msg   = container "Message service" "Raft seq + dedup." "Go + Raft" "App" {
                router = component "Shard router" "Routes by conv_id." "Go"
                dedup  = component "Dedup table" "client_msg_id map." "Raft state"
                raft   = component "Conv sequencer" "Assigns last_seq + 1." "Multi-Raft"
                writer = component "Store writer" "LOCAL_QUORUM append." "Go"
                outbox = component "Event outbox" "Publishes to Kafka." "Go"
            }
            store = container "Message store" "(conv_id, seq) + cursors." "ScyllaDB" "Database"
            log   = container "Event log" "Ordered by conv_id." "Kafka" "Queue"
            dlv   = container "Delivery workers" "Online GW + offline push." "Go" "App" {
                consumer = component "Log consumer" "Reads conv partitions." "Kafka"
                members  = component "Member cache" "Group roster <= 1,000." "Go + Cache"
                locator  = component "Session locator" "Batched HGETALL." "Go"
                pusher   = component "Gateway pusher" "Coalesced gRPC MSG." "Go"
                offline  = component "Push dispatcher" "Wakes offline devices." "Go"
            }
            reg   = container "Session registry" "device -> gw_id, 60 s." "Redis Cluster" "Database"
            rcpt  = container "Receipt & sync" "Cursors, counts, SYNC." "Go" "App"
            probe = container "Probe devices" "Synthetic E2E chats." "Go" "App"

            # challenge 1 only: runner-up R2, a Redis INCR sequencer per conversation
            rseq  = container "Redis sequencer" "INCR seq:{conv_id}." "Redis" "Database"

            # chapter 5 only: the single-database PostgreSQL alternate path
            mono = container "Chat service" "WS, seq, sync, receipts." "Go" "App"
            pg   = container "Chat database" "conv_seq + messages." "PostgreSQL" "Database"
        }

        # ── L1 context ──
        sender -> chat "Sends messages; receives ACK" "WebSocket"
        recip  -> chat "Receives MSG; SYNC + receipts" "WebSocket"
        chat   -> push "Wakes offline devices" "HTTPS"

        # ── L2 containers ──
        sender -> chat.gw "SEND / ACK" "WebSocket"
        recip  -> chat.gw "MSG / SYNC" "WebSocket"
        chat.gw -> chat.msg "SEND / ACK" "gRPC"
        chat.gw -> chat.reg "TTL" "Redis"
        chat.msg -> chat.store "Append (conv, seq)" "CQL"
        # V1 only (hidden once Kafka + Delivery enter in V2):
        chat.msg -> chat.reg "Lookup online" "Redis"
        chat.msg -> push "Offline wake" "HTTPS"
        # challenge 1, runner-up R2 only:
        chat.msg -> chat.rseq "INCR seq" "Redis"
        # V2+ (Kafka + Delivery workers):
        chat.msg -> chat.log "Publish event" "Kafka"
        chat.dlv -> chat.log "Consume conv" "Kafka"
        chat.dlv -> chat.reg "Batch lookup" "Redis"
        chat.dlv -> chat.gw "Batched MSG" "gRPC"
        chat.dlv -> push "Offline push" "HTTPS"
        # V3+ (Receipt & sync service):
        chat.gw -> chat.rcpt "SYNC" "gRPC"
        chat.rcpt -> chat.store "Cursors" "CQL"
        # V4 (Probe devices):
        chat.probe -> chat.gw "Probe chats" "WebSocket"

        # ── the alternate path (chapter 5): below ~20-50 k msg/s and ~500 k sockets ──
        sender -> chat.mono "SEND / ACK" "WebSocket"
        recip  -> chat.mono "MSG / SYNC" "WebSocket"
        chat.mono -> chat.pg "Tx seq + messages" "SQL"

        # ── L3 message service (comp-msg) ──
        chat.gw -> chat.msg.router "SEND frame" "gRPC"
        chat.msg.router -> chat.msg.dedup "Check client_msg_id"
        chat.msg.dedup -> chat.msg.raft "New message"
        chat.msg.raft -> chat.msg.writer "Committed seq"
        chat.msg.writer -> chat.store "LOCAL_QUORUM" "CQL"
        chat.msg.writer -> chat.msg.outbox "Durable row"
        chat.msg.outbox -> chat.log "Append event" "Kafka"

        # ── L3 delivery workers (comp-dlv) ──
        chat.dlv.consumer -> chat.log "Poll batch" "Kafka"
        chat.dlv.consumer -> chat.dlv.members "Get roster"
        chat.dlv.members -> chat.dlv.locator "Member IDs"
        chat.dlv.locator -> chat.reg "Batch HGETALL" "Redis"
        chat.dlv.locator -> chat.dlv.pusher "Online devices"
        chat.dlv.pusher -> chat.gw "Coalesced MSG" "gRPC"
        chat.dlv.locator -> chat.dlv.offline "Offline devices"
        chat.dlv.offline -> push "Wake alert" "HTTPS"
    }

    views {
        systemContext chat "c4-context" "Chat & messaging — system context" {
            include *
            autoLayout lr 260 140
        }

        # Master container view: 11 elements (3 externals + 8 containers). V1 ... V4 are filters in views.json.
        container chat "containers" "Chat & messaging — containers" {
            include sender recip push chat.gw chat.msg chat.store chat.log chat.dlv chat.reg chat.rcpt chat.probe
            autoLayout tb 80 30
        }

        # Board view for challenge 1 runner-up R2 (same grid + rseq in free cell)
        container chat "board-r2" "Chat & messaging — runner-up board" {
            include sender recip push chat.gw chat.msg chat.store chat.log chat.dlv chat.reg chat.rcpt chat.probe chat.rseq
            autoLayout tb 80 30
        }

        container chat "alt" "Chat & messaging — alternate single-DB path" {
            include sender recip chat.mono chat.pg
            autoLayout lr 240 120
        }

        component chat.msg "comp-msg" "Message service — components" {
            include *
            autoLayout lr 140 80
        }

        component chat.dlv "comp-dlv" "Delivery workers — components" {
            include *
            autoLayout lr 140 80
        }
    }
}
