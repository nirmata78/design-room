# 16 · Columnar storage and table formats: Parquet, partitions, snapshots, write-audit-publish

A warehouse question looks like plumbing (copy the databases, run SQL) and is graded on three things the plumbing hides: what a
query actually reads, what a reader sees while a job is writing, and what is published when a job succeeds on bad input. This
chapter is the vocabulary for all three. It complements [Stream processing and time](15-stream-processing-time.md), which covers
watermarks and late data, and [Partitioning and storage](03-partitioning-and-storage.md).

---

## Rows and columns

| | Row store (PostgreSQL, MySQL) | Column store (Parquet, ORC, ClickHouse, BigQuery) |
|---|---|---|
| Lays out | each row's values together | each column's values together |
| Fast at | fetch or update one row by key | scan a few columns of many rows |
| A `SUM(revenue)` over 200 columns reads | every column of every row | one column |
| Compresses | ~1.5–2 × | **~5–10 ×**: like values sit side by side (dictionary, run-length, delta, then zstd) |
| Updates | in place | never in place: write new files |

Analytics reads a few columns of billions of rows, so it wants columns. The price is that a column file is **immutable**: an
update is a rewrite, and that drives everything below.

## Inside a Parquet file

- A file is split into **row groups** (typically 128 MB–1 GB); inside each, every column is one **column chunk** of pages.
- The footer holds, per row group and column, **min, max and null count**. A reader looking for `country = 'DE'` skips every row
  group whose min/max range excludes `'DE'` without reading it: **predicate pushdown**. Sorting by a filter column first makes the
  ranges narrow, so more groups are skipped.
- **File size matters.** A query engine opens, reads the footer of, and schedules every file. A million 7 MB files cost far more
  than 14,000 files of 512 MB holding the same data: listing, footers and task overhead dominate. Streaming ingest produces small
  files by nature, so a **compaction** job rewrites them into large ones.

## Partitions and pruning

Files are laid out under a **partition key**, almost always the event day (`dt=2026-12-04/`). A query with `WHERE dt BETWEEN …`
reads only those directories: **partition pruning**. Without the filter it reads all of them, which is how one query scans two
petabytes. Two rules:

- Partition by **event time**, not load time, so a day can be rebuilt as a unit and late data lands in its true day.
- Keep partitions coarse (a day, maybe an hour): a key with high cardinality (user ID) produces millions of tiny files.

## Why files alone are not a table

With plain files in directories, "the table" is *whatever files exist right now*. Three failures follow:

1. **Partial reads.** A job rewriting a day deletes old files and writes new ones; a reader in between sees half a day.
2. **Listing.** Finding the files means listing object-storage prefixes: slow, and on some stores historically not consistent.
3. **No history.** A bad rewrite destroys the previous day: there is nothing to roll back to.

A `_SUCCESS` marker file written last (the Hadoop convention) tells *a job* that the writer finished. It does not stop a reader
who doesn't check it, and it does not keep the old version.

## Table formats: Iceberg, Delta Lake, Hudi

A **table format** adds a metadata layer over the same Parquet files:

- Each commit writes new data files plus a new **metadata tree**: a manifest list → manifests → the data files, with per-file
  partition values and column statistics.
- The **catalog** holds one pointer per table, to the current metadata file. A commit is a **compare-and-swap** of that pointer
  (expected old → new). Two writers race; one wins, the other retries on the new base.
- A reader resolves the pointer **once** and reads exactly that **snapshot**: never a mix. Planning uses manifests, never listing.
- Old snapshots remain until **expired**: **time travel** (`VERSION AS OF`) and rollback come free, at the cost of storage until
  expiry.
- **Branches and tags** (Iceberg) name snapshots other than `main`'s current one.

Iceberg, Delta Lake and Hudi differ in details (Hudi leans to record-level upserts; Delta's log is a sequence of JSON commits; Iceberg's
catalog swap is engine-neutral), but all three give atomic commits, snapshot isolation for readers and time travel.

## Write-audit-publish

The pattern that turns "the job succeeded" into "the table is right":

1. **Write** the new day to a branch (`audit_<run>`), never to `main`.
2. **Audit** that exact snapshot: volume against a baseline, nulls, uniqueness, reconciliation against another table.
3. **Publish** by fast-forwarding `main` to the branch snapshot: one pointer swap. If a blocking check fails, `main` keeps
   yesterday and the table is marked late with a reason.

Tests run *after* publish (`dbt test` on the live table) find the same problems after readers have seen them. The rule an
interviewer listens for: **late beats wrong**, and the audit costs a fixed slot on the critical path that the estimate must budget.

## Reproducible builds and backfills

- A build is a **pure function of its inputs**: read inputs at **pinned snapshot IDs**, write one partition, touch nothing else.
  Re-running it gives the same output; that makes retries and backfills safe.
- A **backfill** re-runs a range of days below a changed table, in its own low-priority pool (tonight's deadline preempts it),
  writes to one branch, and publishes the whole range at once, so readers never see a month that is half old and half new.

## Completeness

A day is complete when every source has landed everything up to midnight. Change-data-capture readers know their position in
the source's log, so each raw commit can record a per-source **watermark**; a day may publish only when the minimum watermark
passes its end. Without it, a stalled partition produces a green, short day.

## Traps

- **Overwriting the files readers read**, or a `_SUCCESS` marker as the only protection.
- **Publishing when the job succeeds**: jobs succeed on bad input.
- **Partitioning by load time**: a replay moves every row to today.
- **Thousands of tiny files** from streaming ingest with no compaction.
- **No partition filter required** on a petabyte table.
- **"Immutable" taken to mean forever**: erasure rewrites the affected files and expires old snapshots.

**Sources.** Apache Parquet documentation, *File format* and *Metadata*; Apache Iceberg specification (table spec v2),
*Branching and tagging* and *Spark writes: write-audit-publish*; Armbrust et al., *Delta Lake: High-Performance ACID Table
Storage over Cloud Object Stores* (VLDB 2020); Abadi, Madden, Hachem, *Column-Stores vs. Row-Stores* (SIGMOD 2008); Kleppmann,
*Designing Data-Intensive Applications*, ch. 3 (column-oriented storage) and ch. 10 (batch processing).
**Decisive in:** [SD-21 Data warehouse / batch analytics platform](../solutions/SD-21-data-warehouse/SD-21_Data_Warehouse_Reference_Design.md).
