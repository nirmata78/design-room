# LinkedIn kit: News Feed System Design: Staff-Level Reference Solution (Hybrid Fan-out, Celebrities, Ranking)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1349/3000; hook 117 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Every news feed answer says "hybrid push and pull". The Staff grade is on the line between them, and nobody draws it.

I've re-cut a 109-minute Staff-level reference solution for News Feed / Home Timeline (SD-08) in the six-chapter C4 format: one C4 diagram evolving through six interviewer challenges across 161 slides.

One 110M-follower post is 15 minutes of an entire fan-out fleet, while pure pull at 90,000 opens/s is 18 million author-index reads/s. Deriving the threshold from both sides—and keeping deletes and blocks on the read path—holds the whole design together.

What it goes into:
→ Three fan-out tiers (10k / 100k with hysteresis) that need zero backfill on crossing
→ Why a delete is one write + cache invalidation, never a 3-million-timeline chase
→ Surviving a lost Redis shard (340k reads/s stampede) and a 300 ms ranker inside a 200 ms SLO
→ Catching a bug that silently drops 30% of mid-tier creators while every dashboard is green

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

Scripted walkthrough with synthetic voices, built from design-room, my open-source system design simulator.

Where would you set the push/pull threshold, and what happens when a creator crosses it overnight?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (265/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-08-news-feed/SD-08_News_Feed_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
