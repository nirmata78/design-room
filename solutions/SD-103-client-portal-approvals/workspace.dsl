workspace "SD-103 · Client portal with deliverable approvals" "An agency's work shared with its clients as a projection, never a copy; approvals as receipts for one exact version." {

    # One workspace for every C4 picture of SD-103 (video and Markdown). Drawn by c4-diagrams (c4-diagrams@dev-standards;
    # placement is the "grid" of each view in views.json):
    #   render_c4.py --dsl workspace.dsl --spec views.json --out video/svg
    # V1 … V4, flows, challenge break/fix views and the recap are derived in views.json from the one master container view,
    # so every box keeps its pixel position from V1 to the recap.

    !identifiers hierarchical
    !impliedRelationships false

    model {
        member = person "Agency member" "Runs the client's work."
        guest  = person "Client guest" "No seat; link or SSO."
        email  = softwareSystem "Email service" "Sends notifications." "External"
        sso    = softwareSystem "Client SSO" "The client's identity." "External"

        sys = softwareSystem "Client portal" "Shared work, live; approvals." {
            api     = container "Work graph API" "Agency reads and writes." "Java" "App"
            gw      = container "Portal API" "Guest sessions, routes." "Java" "App" {
                auth   = component "Link sign-in" "Single use, bound." "Java"
                sess   = component "Session guard" "Guest epoch check." "Java"
                routes = component "Portal routes" "Overview, tasks, files." "Java"
                appr   = component "Approval handler" "Compare-and-set." "Java"
                sign   = component "URL signer" "Short-lived links." "Java"
                audit  = component "Leak auditor" "Canaries, contracts." "Java"
            }
            proj    = container "Projector" "Allow-list per portal." "Java" "App"
            broker  = container "Portal broker" "Live feed sockets." "Go" "App"
            db      = container "Work graph DB" "Tasks, portals, ledger." "MySQL" "Database"
            log     = container "Change log" "Row changes, by agency." "Kafka" "Queue"
            files   = container "File store" "Regional buckets." "S3" "Bucket"
            scanner = container "File scanner" "Quarantine, release." "ClamAV" "App"
        }

        # ── L1 context ── arrows in C4 "uses" direction
        member -> sys "Shares, writes" "HTTPS"
        guest -> sys "Views, approves" "HTTPS"
        sys -> sso "Verifies sign-in" "OIDC"
        sys -> email "Notifications" "SMTP"

        # ── L2 containers ──
        member -> sys.api "Edits, shares" "HTTPS"
        guest -> sys.gw "Portal pages" "HTTPS"
        sys.gw -> sys.api "Guest calls" "HTTPS"
        sys.api -> sys.db "Reads, writes" "SQL"
        sys.gw -> sys.files "Proxies bytes" "S3"
        sys.gw -> sys.proj "Projected reads" "gRPC"
        sys.proj -> sys.db "Canonical rows" "SQL"
        sys.gw -> sys.db "Ledger, epochs" "SQL"
        guest -> sys.files "Upload, download" "HTTPS" "Direct"
        sys.scanner -> sys.files "Scan, release" "S3"
        sys.db -> sys.log "Row changes" "CDC"
        sys.proj -> sys.log "Reads changes" "Kafka"
        sys.broker -> sys.proj "Projected deltas" "gRPC"
        guest -> sys.broker "Live feed" "WebSocket"

        # ── the alternate path (chapter 5): a weekly PDF and a signing tool. Tagged so the master view leaves it out.
        sys.api -> email "PDF, signing request" "SMTP" "Alternate"

        # ── L3 portal API ──
        guest -> sys.gw.auth "Sign in" "HTTPS"
        guest -> sys.gw.routes "Reads, decisions" "HTTPS"
        sys.gw.auth -> sys.gw.sess "New session"
        sys.gw.routes -> sys.gw.sess "Check epoch"
        sys.gw.sess -> sys.db "Guest epochs" "SQL"
        sys.gw.routes -> sys.proj "Projected reads" "gRPC"
        sys.gw.routes -> sys.gw.appr "Decisions"
        sys.gw.appr -> sys.db "CAS + ledger" "SQL"
        sys.gw.routes -> sys.gw.sign "File links"
        sys.gw.sign -> sys.files "Pre-sign" "S3"
        sys.gw.audit -> sys.proj "Canary reads" "gRPC"
    }

    views {
        systemContext sys "c4-context" "Client portal — system context" {
            include *
            autoLayout lr 260 140
        }

        container sys "containers" "Client portal — containers" {
            include member guest sys.api sys.gw sys.proj sys.broker sys.db sys.log sys.files sys.scanner
            exclude "relationship.tag==Alternate"
            autoLayout tb 80 30
        }

        container sys "alt" "Client portal — a weekly report and a signature" {
            include member sys.api sys.db email
            autoLayout lr 200 80
        }

        component sys.gw "comp-portal" "Portal API — components" {
            include guest sys.proj sys.db sys.files sys.gw.auth sys.gw.sess sys.gw.routes sys.gw.appr sys.gw.sign sys.gw.audit
            exclude "relationship.tag==Direct"
            autoLayout lr 160 120
        }
    }
}
