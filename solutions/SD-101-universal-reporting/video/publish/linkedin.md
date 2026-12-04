# LinkedIn kit: Permission-Aware Dashboards System Design: Staff-Level Reference Solution (Reporting, CDC, Caching)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1187/3000; hook 105 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Two VPs open the same dashboard. One must see 214, the other 200. Cache it by chart ID and you've leaked.

I've published a 69-minute reference solution for permission-aware reporting at the Staff bar, run like a real round: one C4 diagram that evolves through six interviewer challenges, on 124 numbered slides.

The idea that unlocks it: a chart is a query, not a document. One declarative spec, compiled by one engine, with the viewer's scope inside the WHERE clause and inside the cache key, so results are shared per visibility, never per chart.

What it goes into:
→ Monday 9 a.m.: 2,000 viewers become ~20 computations
→ One task in three projects, and a bar that must equal its list
→ An assistant that writes chart specs, never SQL
→ Proving you never leaked a number

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

Where does your reporting stack apply permissions: before or after the GROUP BY?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (287/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-101-universal-reporting/SD-101_Universal_Reporting_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
