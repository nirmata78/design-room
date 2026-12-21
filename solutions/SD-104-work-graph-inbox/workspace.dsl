workspace "SD-104 · Work-graph inbox & activity notifications" "Task activity folded into one inbox story per person and task, ranked, pushed when it matters, read everywhere, and withdrawn when access is lost." {

    # One workspace for every C4 picture of SD-104 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V3, flows, challenge break/fix views and the recap are derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        member = person "Member" "Web, desktop and phone."
        apns   = softwareSystem "APNs / FCM" "Mobile push services." "External"
        mail   = softwareSystem "Email service" "Sends daily digests." "External"

        sys = softwareSystem "Inbox and notifications" "Activity to the right people." {
            api      = container "Work graph API" "Task reads and writes." "Java" "App"
            db       = container "Work graph DB" "Tasks, followers, access." "MySQL" "Database"
            log      = container "Change log" "Task events, by user." "Kafka" "Queue"
            resolver = container "Activity pipeline" "Recipients, fold, rank." "Java" "App" {
                recip   = component "Recipient resolver" "Assignee, followers, @." "Java"
                ranker  = component "Ranker" "Urgent, normal, digest." "Java"
                folder  = component "Story folder" "One story per user, task." "Java"
                guard   = component "Access guard" "Re-check; retract." "Java"
                auditor = component "Conservation auditor" "Every event, one outcome." "Java"
            }
            fold     = container "Fold state" "Open stories, timers." "Redis" "Database"
            inbox    = container "Inbox store" "Stories by user, 90 d." "Cassandra" "Database"
            iapi     = container "Inbox API" "List, read, live feed." "Go" "App"
            push     = container "Push dispatcher" "Lanes, presence, sends." "Go" "App"
            presence = container "Presence" "Who views what, now." "Redis" "Database"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        member -> sys "Edits; reads inbox" "HTTPS"
        sys -> apns "Push, silent push" "HTTP/2"
        sys -> mail "Daily digest" "SMTP"

        # ── L2 containers ──
        member -> sys.api "Edits tasks" "HTTPS"
        member -> sys.iapi "Inbox, live feed" "WebSocket"
        sys.api -> sys.db "Reads, writes" "SQL"
        sys.db -> sys.log "Row changes" "CDC" "L2"
        sys.resolver -> sys.log "Reads events" "Kafka"
        sys.resolver -> sys.db "Followers, access" "SQL"
        sys.resolver -> sys.inbox "Writes stories" "CQL"
        sys.resolver -> sys.fold "Open stories" "Redis"
        sys.resolver -> sys.push "Send candidates" "Kafka"
        sys.iapi -> sys.inbox "Lists, marks read" "CQL"
        sys.iapi -> sys.presence "Heartbeats" "Redis"
        sys.push -> sys.presence "Viewing? Active?" "Redis"
        sys.push -> sys.inbox "Still unread?" "CQL" "L2"
        sys.push -> apns "Push, silent push" "HTTP/2"

        # ── the alternate path (chapter 5): one SQL table, grouped on read, a job queue. Tagged so the master view leaves it out.
        sys.api -> apns "Push from a job" "HTTP/2" "Alternate"

        # ── L3 activity pipeline ──
        sys.resolver.recip -> sys.log "Reads events" "Kafka"
        sys.resolver.recip -> sys.db "Followers, settings" "SQL"
        sys.resolver.recip -> sys.resolver.ranker "Recipients"
        sys.resolver.ranker -> sys.resolver.folder "Ranked items"
        sys.resolver.folder -> sys.fold "Open story" "Redis"
        sys.resolver.folder -> sys.inbox "Upsert story" "CQL"
        sys.resolver.folder -> sys.resolver.guard "Window closed"
        sys.resolver.guard -> sys.db "Access now?" "SQL"
        sys.resolver.guard -> sys.push "Lanes" "Kafka"
        sys.resolver.guard -> sys.inbox "Retract" "CQL"
        sys.resolver.auditor -> sys.push "Outcomes" "Kafka"
    }

    views {
        systemContext sys "c4-context" "Inbox and notifications — system context" {
            include *
            autoLayout lr 260 140
        }

        container sys "containers" "Inbox and notifications — containers" {
            include member apns sys.api sys.db sys.log sys.resolver sys.fold sys.inbox sys.iapi sys.push sys.presence
            exclude "relationship.tag==Alternate"
            autoLayout tb 80 30
        }

        container sys "alt" "Inbox and notifications — one table and a job queue" {
            include member sys.api sys.db apns
            autoLayout lr 200 80
        }

        component sys.resolver "comp-pipeline" "Activity pipeline — components" {
            include sys.log sys.db sys.fold sys.inbox sys.push sys.resolver.recip sys.resolver.ranker sys.resolver.folder sys.resolver.guard sys.resolver.auditor
            exclude "relationship.tag==L2"
            autoLayout lr 160 120
        }
    }
}
