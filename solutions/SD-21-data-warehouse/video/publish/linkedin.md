# LinkedIn kit: Data Warehouse System Design: Staff-Level Reference Solution (Lakehouse, Write-Audit-Publish)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1129/3000; hook 100 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Every job was green. The revenue dashboard was short by a third. That's the data warehouse question.

I've published a 101-minute reference solution for a batch analytics platform at the Staff bar: the design starts as one C4 container view and evolves through five interviewer challenges, on 159 numbered slides.

The idea that unlocks it: a job succeeding is not a table being right. Every build commits a snapshot to a branch, blocking checks run on exactly that snapshot, and main moves by one compare-and-swap only if they pass. Late beats wrong.

What it goes into:
→ Write-audit-publish, as SQL
→ A source renaming a column at 2 a.m.
→ Re-running last month without starving tonight
→ The two-petabyte query, stopped at plan time

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

What does your platform publish when a job succeeds on bad input?

#SystemDesign #DataEngineering #SoftwareEngineering
```

**First comment** (275/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-21-data-warehouse/SD-21_Data_Warehouse_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
