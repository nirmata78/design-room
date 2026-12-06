# SD-21 · Data warehouse / batch analytics platform — reference-solution video

**New 2026-12-05, in the derivation-first format** (spec 3.0). Six chapters, Staff L6/L7. The design starts as a C4
container view (V1: CDC + Kafka → hourly raw Parquet on object storage → an Airflow data-aware DAG of per-day Spark jobs →
Trino). It evolves to V2 and V3 only because an interviewer breaks it, five times. Thesis: *land everything once, immutable;
build every table as a reproducible function of the layer below; publish only as an atomic, audited snapshot. Late beats
wrong.*

Chapter 1 opens with **"Before you watch"** and ends with a **three-slide columnar primer**: rows vs columns, a Parquet file's
row groups and min/max, partitions and why file size matters. The depth is in
[`theory/16-columnar-storage-and-table-formats.md`](../../../theory/16-columnar-storage-and-table-formats.md).

**Length:** 101:12 · 159 logical slides, 651 frames · about 12,070 spoken words
(candidate 86 %) · 1080p, sidecar captions.
**Files (local, gitignored):** `data-warehouse-reference.mp4`, `.srt` (upload to YouTube), `.vtt`.
**Written design:** [`../SD-21_Data_Warehouse_Reference_Design.md`](../SD-21_Data_Warehouse_Reference_Design.md) (generated).
**Recap sheet:** `../sheet.json` → `ref_solution.py sheet SD-21` (PDF local; previews in `publish/recap-sheet*.png`).
**Social card:** `../social.json` → `publish/social-card.gif`.
**Publish kit:** `publish/`.

## Chapters

| Time | Chapter | Words | Logical slides |
|---|---|---|---|
| 0:00 | 1 Prompt, questions and context (with "Before you watch" and the columnar primer) | 1,795 | 23 |
| 14:44 | 2 Estimates (seven causal chains, the budget bar, the summary) | 1,363 | 10 |
| 25:22 | 3 API and data model | 1,580 | 20 |
| 25:53 | 3.1 Journeys → API | | |
| 32:46 | 3.2 Entities and names | | |
| 35:27 | 3.3 The physical model | | |
| 38:19 | 4 Design, driven by challenges (V1 → V2 → V3) | 6,275 | 92 |
| 42:43 | 4.1 Challenge 1: The 3 a.m. job fails (runner-ups R1, R2) → V2 | | |
| 1:00:06 | 4.2 Challenge 2: A source renames a column | | |
| 1:07:30 | 4.3 Challenge 3: Re-run last month | | |
| 1:14:49 | 4.4 Challenge 4: An analyst scans two petabytes | | |
| 1:23:08 | 4.5 Challenge 5: All green, but the number is short → V3 | | |
| 1:31:27 | 5 When you don't need all this | 236 | 4 |
| 1:33:28 | 6 Recap (with the whole physical model once) | 823 | 10 |

## Challenges

1. **The 3 a.m. job fails** (correctness, the crux). A reader sees 60 % of a day.
   - Options A–E are weighed first.
   - Runner-up **R1**: overwrite the day, then a `_SUCCESS` marker. It does not stop readers who ignore the marker, and it keeps
     no old version.
   - Runner-up **R2**: atomic snapshot commits straight to main. It removes partial reads, but a complete and wrong day still
     publishes.
   - The pick is **write-audit-publish**: an Iceberg catalog plus a quality gate (V2). The build commits to an audit branch,
     blocking checks run on exactly that snapshot, and main fast-forwards by one compare-and-swap.
   - Deltas: ERD `snapshot`, `check_result`, `published_snapshot`; API spec `checks`, status `snapshot_id`.
   - Push: at 06:10 the gate blocks revenue_daily, 40 % short, two hours before the CFO presents.
2. **A source renames a column** (schema evolution). Answered in the ingest component view.
   - Versioned contracts in a registry; the contract check quarantines incompatible records and pages the source's owner within
     a minute.
   - Deltas: ERD `contract`; API `schema_version`.
   - Push: a compatible type change from dollars to cents, caught by declared units, distribution checks against a 28-day baseline, and an owning team.
3. **Re-run last month** (backfill against the deadline). Answered in the orchestrator component view.
   - The lineage subgraph, inputs pinned to snapshot IDs, a preemptible low-priority pool, one branch for all days, one
     fast-forward.
   - Deltas: ERD `dataset_input`, run `input_snapshots`, `priority`.
   - Push: the backfill is still running at 23:50, and tier 1 preempts it.
4. **An analyst scans two petabytes** (cost and isolation). Answered in the query-engine component view.
   - The scan guard requires a partition filter and rejects plans over 5 TB or over the team's budget. Resource groups give
     each team its own pool; a cost meter charges each team.
   - Deltas: API team tag.
   - Push: the monthly bill, line by line, and how to halve it.
5. **All green, but the number is short** (observability).
   - Per-source watermarks gate completeness. An SLA monitor projects each tier-1 finish from p90 durations and pages at 05:00,
     not 08:01 (V3).
   - Deltas: ERD watermark and `p90_minutes`; API `owner`.
   - SLIs and symptom pairs.
   - Push: the watermarks pass, yet 2 % of orders are missing from raw; answered with a daily count-and-hash reconciliation against the source and a backfill.

Alternate path (chapter 5): one columnar database (ClickHouse, or one managed warehouse) with dbt. The crossover is about
0.75 TB a day; we land 50, about 65 × past it.

## Rebuild

```bash
python3 .claude/skills/reference-solution/scripts/ref_solution.py author SD-21   # authoring gates, ~4 s, no TTS
python3 .claude/skills/reference-solution/scripts/ref_solution.py up SD-21       # queue the render; --wait to follow it
```

## QA done (2026-12-05, authoring)

- `ref_solution.py author SD-21`: outline, diagrams, deck, Markdown, sheet, social-check and meta-check.
- Layout gate: 160 slides, **0 failures**, no redraw warning. 17 density warnings, kept because the tables are the content:
  - technology cards of ~115–130 words;
  - the grading, estimate-summary, bill, SLI and symptom-pair tables;
  - the 8-row stack table;
  - the follow-ups.
- Reveal report: every slide reveals all its units.
- Recap sheet: both sides fit. Smallest printed diagram labels: 5.18 pt (container view), 5.24 pt (orchestrator), 5.27 pt (ERD).
- Rendered and checked as PNGs: the master container view, the recap view, the C4 zooms, and both sides of the recap sheet.

## Canon check

- **Write-audit-publish and branches:** Apache Iceberg documentation, *Branching and tagging* and *Spark writes*.
- **CDC from replication logs:** Debezium documentation.
- **Data-aware scheduling:** Airflow documentation, *Data-aware scheduling* (datasets).
- **Resource groups and plan-time limits:** Trino documentation.
- **Columnar files and pruning:** Apache Parquet documentation.
- **Lakehouse table formats:** Armbrust et al., *Delta Lake* (VLDB 2020).

Numbers are back-of-the-envelope figures for the exercise, not any company's.

## QA done (2026-12-05, render)

- Render: `up SD-21`, x264, H.264 + AAC 1920×1080, 101:12, 14 chapter marks, 159 slides / 651 frames; `.srt` and `.vtt`
  beside the MP4, no subtitle stream; the worker reported no QA warnings.
- Thumbnail and frames from the MP4 looked at (5:00, 46:30 runner-up R1's sequence, 1:16 the query-engine component view as
  it reveals, 1:34:30); the social card's write and crux phases looked at.
- `check_audio.py`, six 60 s excerpts: Whisper confidence −0.15 to −0.30 (Kokoro baseline about −0.17); one substitution
  worth noting ("mart" heard as "mark", once); the rest are alignment noise against the Markdown.

