workspace "SD-26 · Feature flags & config delivery" "Flags and configuration delivered to 10,000 service instances and 100 million mobile clients, evaluated in process." {

    # One workspace for every C4 picture of SD-26 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json; autoLayout sets the fallback rank direction):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V5, flows, challenge break/fix views and the recap are all derived in views.json from the one master container
    # view below, so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        eng  = person "Engineers and PMs" "Change flags; flip kills."
        prod = softwareSystem "Product services" "10,000 instances." "External"
        mob  = softwareSystem "Mobile apps" "100 M installs; our SDK." "External"
        push = softwareSystem "Push service" "Silent refresh to apps." "External"
        mon  = softwareSystem "Monitoring" "SLOs per service." "External"

        ff = softwareSystem "Flag delivery" "Flags and config, everywhere." {
            sdk = container "Flag SDK" "Evaluates in process." "Go, Java, TS" "App" {
                api    = component "Flag API" "flag(key, user, default)" "SDK"
                eval   = component "Evaluator" "Rules, then a stable hash." "SDK"
                cache  = component "Ruleset cache" "One version, swapped whole." "SDK"
                stream = component "Delta client" "Stream; poll fallback." "SDK"
                boot   = component "Bootstrapper" "Snapshot, disk, defaults." "SDK"
                lkg    = component "Last-known-good" "Ruleset file on disk." "File"
                stats  = component "Counters" "Per flag, variant, version." "SDK"
            }
            admin = container "Flag service" "Edits, approvals, rollouts." "Go" "App" {
                ui    = component "Console and API" "Every edit a proposal." "Go"
                appr  = component "Approvals" "By the flag's risk." "Go"
                roll  = component "Rollout scheduler" "1, 10, 50, 100 %." "Go"
                guard = component "Rollout guard" "SLOs per variant." "Go"
                audit = component "Audit log" "Who, what, why." "Go"
                pub   = component "Publisher" "Versions, snapshots." "Go"
            }
            fdb   = container "Flag store" "Versions, changes, audit." "PostgreSQL" "Database"
            relay = container "Relay tier" "Streams versioned deltas." "Go, SSE" "App"
            snap  = container "Snapshot store" "Signed rulesets." "Blob store" "Bucket"
            cdn   = container "Edge cache" "Client rulesets." "CDN" "App"
            repo  = container "Config repo" "Flags as YAML." "Git" "Database"
            kv    = container "Watch store" "Keys, revisions, watches." "etcd" "Database"
        }

        # ── L1 context ── arrows point from the user to what it uses (C4 "uses" direction)
        eng -> ff "Changes flags" "HTTPS"
        prod -> ff "Evaluates flags" "SDK, in process"
        mob -> ff "Fetches rulesets" "HTTPS"
        ff -> push "Refresh now" "APNs / FCM"
        ff -> mon "Reads SLOs" "HTTPS"

        # ── L2 containers ──
        prod -> ff.sdk "flag(key, user)" "in process"
        ff.sdk -> ff.admin "Polls rulesets" "HTTPS, 30 s"
        eng -> ff.admin "Edits, kills" "HTTPS"
        ff.admin -> ff.fdb "Versions" "SQL"
        mob -> ff.admin "Evaluate for me" "HTTPS"
        ff.sdk -> ff.relay "Stream; poll fallback" "SSE"
        ff.relay -> ff.fdb "Tails changes" "SQL"
        ff.sdk -> ff.snap "Reads snapshots" "HTTPS"
        ff.admin -> ff.snap "Publishes snapshots" "HTTPS"
        mob -> ff.cdn "Client ruleset" "HTTPS, ETag"
        ff.cdn -> ff.snap "Origin" "HTTPS"
        ff.admin -> push "Refresh now" "APNs / FCM"
        push -> mob "Wakes the app" "silent push"
        ff.admin -> mon "SLOs per variant" "HTTPS"

        # ── L3 Flag SDK ──
        prod -> ff.sdk.api "flag(key, user)" "in process"
        ff.sdk.api -> ff.sdk.eval "Evaluates"
        ff.sdk.api -> ff.sdk.stats "Counts"
        ff.sdk.eval -> ff.sdk.cache "Reads rules"
        ff.sdk.stream -> ff.sdk.cache "Swaps versions"
        ff.sdk.stream -> ff.relay "Deltas" "SSE"
        ff.sdk.cache -> ff.sdk.lkg "Writes each version"
        ff.sdk.boot -> ff.sdk.cache "First version"
        ff.sdk.boot -> ff.sdk.lkg "Reads"
        ff.sdk.boot -> ff.snap "Snapshot" "HTTPS"
        ff.sdk.stats -> mon "Counters" "Prometheus"

        # ── L3 Flag service ──
        eng -> ff.admin.ui "Edits, kills" "HTTPS"
        ff.admin.ui -> ff.admin.appr "Proposals"
        ff.admin.ui -> ff.admin.audit "Records"
        ff.admin.appr -> ff.admin.roll "Approved"
        ff.admin.roll -> ff.admin.pub "Next step"
        ff.admin.roll -> ff.admin.guard "Asks: healthy?"
        ff.admin.guard -> mon "SLOs per variant" "HTTPS"
        ff.admin.guard -> ff.admin.pub "Reverts"
        ff.admin.audit -> ff.fdb "Appends" "SQL"
        ff.admin.pub -> ff.fdb "Versions" "SQL"
        ff.admin.pub -> ff.snap "Snapshots" "HTTPS"

        # ── challenge 1, runner-up R2: a watch per instance on a consensus store (drawn in on the "board" view) ──
        ff.admin -> ff.kv "Writes keys" "gRPC"
        ff.sdk -> ff.kv "Watches a prefix" "gRPC"

        # ── chapter 5: the alternate, a config repo and a bucket ──
        eng -> ff.repo "Pull requests" "Git"
        ff.repo -> ff.snap "CI publishes" "HTTPS"
    }

    views {
        systemContext ff "c4-context" "Flag delivery — system context" {
            include ff eng prod mob push mon
            autoLayout lr 260 140
        }

        # The master container view: every container that ever appears. V1 … V5 are filters of it (views.json).
        container ff "containers" "Flag delivery — containers" {
            include eng prod mob push mon ff.sdk ff.admin ff.fdb ff.relay ff.snap ff.cdn
            autoLayout tb 80 30
        }

        # The whiteboard for challenge 1's runner-ups: the master view plus R2's watch store in a free cell, so no box moves.
        container ff "board" "Flag delivery — the V1 whiteboard with a watch store drawn in" {
            include eng prod mob push mon ff.sdk ff.admin ff.fdb ff.relay ff.snap ff.cdn ff.kv
            autoLayout tb 80 30
        }

        # Chapter 5: a config repo, a bucket and a polling SDK, drawn on its own (a smaller system, not a delta of V5).
        container ff "alt" "Flag delivery — the config-repo alternate" {
            include eng prod ff.sdk ff.repo ff.snap
            autoLayout lr 200 80
        }

        component ff.sdk "comp-sdk" "Flag SDK — its components" {
            include prod ff.relay ff.snap mon ff.sdk.api ff.sdk.eval ff.sdk.cache ff.sdk.stream ff.sdk.boot ff.sdk.lkg ff.sdk.stats
            autoLayout lr 160 120
        }

        component ff.admin "comp-admin" "Flag service — its components" {
            include eng ff.fdb ff.snap mon ff.admin.ui ff.admin.appr ff.admin.roll ff.admin.guard ff.admin.audit ff.admin.pub
            autoLayout lr 160 120
        }
    }
}
