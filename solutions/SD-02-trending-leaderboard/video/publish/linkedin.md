# LinkedIn kit: Trending Now / Top-K Leaderboard System Design: Staff Reference (Sliding Windows, Count-Min Sketch)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1362/3000; hook 121 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
"Have each Kafka partition emit its Top 10, then merge the lists" is the classic trap in the Top-K leaderboard interview.

I've published a 73-minute Staff-level reference solution for Trending Now / Top-K Leaderboard (SD-02), run like a real round: one C4 container diagram evolving through six interviewer challenges across 124 slides.

If a documentary ranks #11 on all 32 partitions (28,800 views), every local Top-10 drops it — and a 1,000-view show on one partition wins. Top-K does not commute with addition: you must combine locally, shuffle by title, and sum completely before taking a heap.

What it goes into:
→ O(1) sliding expiry with a 60 × 10-s ring buffer and ±60-s clock clamp
→ Expanding from 100k shows to 50M UGC clips (3 TB → 6 GB via windowed Count-Min Sketches + Top-1,000 exact rings)
→ 1,000,000 reads/s collapsed to 50 Redis polls/s, with < 2 s emergency rights takedowns
→ Telling a silently frozen leaderboard apart from a steady Sunday night

Best on a second pass: pause after each interviewer challenge and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

Scripted walkthrough with synthetic voices, built from design-room, my open-source system design simulator.

How does your Top-K pipeline prove that old views are actually expiring at 2 a.m.?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (287/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-02-trending-leaderboard/SD-02_Trending_Leaderboard_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
