# LinkedIn kit: Notification & Push Platform System Design: Staff Reference (Governance, Priority Lanes, Fallback)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1298/3000; hook 100 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Calling Twilio is 20 lines of code. Stopping 20 teams from buzzing a user at 3 a.m. is the platform.

I've published a 86-minute Staff-level reference solution for a Notification & Push Platform (SD-12), run like a real round: one C4 container diagram evolving through six interviewer challenges across 118 slides.

The core insight: governance is the product, and 2% SMS volume is 97% of the dollar bill. Intake, policy evaluation, priority lanes, and closed-loop provider receipts each have a distinct job.

What it goes into:
→ One atomic Redis Lua check on {user_id} for 72h dedup, consent, local quiet hours, and daily caps
→ Keeping a 400M marketing blast from adding 1 ms to a password reset
→ Halting 320M queued campaign jobs in < 2 s (and what you can vs cannot recall after send)
→ Why falling back to SMS on a push HTTP timeout duplicates sends and burns $500k in 30 minutes

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

Scripted walkthrough with synthetic voices, built from design-room, my open-source system design simulator.

If an SMS aggregator returns 100% HTTP 201 while German users get zero login codes, what alerts you in two minutes?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (289/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-12-notification-platform/SD-12_Notification_Platform_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
