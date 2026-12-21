# LinkedIn kit: Inbox & Activity Notifications System Design: Staff-Level Reference Solution (Fold, Rank, Retract)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1050/3000; hook 71 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Your colleague edits a task eight times. Your phone buzzes eight times.

I've published a 51-minute reference solution for an inbox and activity notifications at the Staff bar, run like a real round: one C4 diagram that evolves through four interviewer challenges, on 112 numbered slides.

The idea that unlocks it: the inbox is the record, written by one writer per user, and push is only a hint the inbox can take back.

What it goes into:
→ Folding a burst into one story per person and task
→ Re-keying by recipient so the badge never races
→ Skipping the push when you are already looking at the task
→ Withdrawing what was waiting when access is revoked

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

How many pushes does your product send for one edit session?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (281/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-104-work-graph-inbox/SD-104_Work_Graph_Inbox_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
