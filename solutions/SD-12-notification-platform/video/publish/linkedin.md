# LinkedIn kit: Notification & Push Platform System Design: Staff Reference (Governance, Priority Lanes, Fallback)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1306/3000; hook 100 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Calling Twilio is 20 lines of code. Stopping 20 teams from buzzing a user at 3 a.m. is the platform.

I've published a 92-minute Staff-level reference solution for a Notification & Push Platform (SD-12), run like a real round: one C4 container diagram evolving through six interviewer challenges across 171 slides.

The core insight: governance is the product, and 2% of the volume (SMS) is 97% of the bill. Intake, the policy decision, priority lanes and provider receipts each have a distinct job.

What it goes into:
→ One atomic step per user for duplicates, consent, quiet hours and daily caps, and why two obvious rivals lose
→ Keeping a 400M marketing blast out of the way of a password reset
→ Stopping a campaign within 5 seconds, and being honest about what cannot be recalled
→ Why SMS fallback on a push timeout duplicates sends and can cost $270k in a 30-minute outage

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

If your SMS vendor answers “queued” to every call while one country gets no login codes, what alerts you in two minutes?

If an SMS aggregator returns 100% HTTP 201 while German users get zero login codes, what alerts you in two minutes?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (289/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-12-notification-platform/SD-12_Notification_Platform_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
