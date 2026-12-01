# LinkedIn kit: Ticket Booking System Design (Seat Reservation Under Contention): Staff-Level Reference Solution

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1364/3000; hook 119 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
50,000 stadium seats and 1,000,000 fans at 10:00:00 means 98% leave empty-handed. You are designing a rejection system.

I've re-cut a 81-minute Staff-level reference solution for Ticket / Seat Booking Under Contention (SD-47) in the six-chapter C4 format: one C4 diagram evolving through six interviewer challenges across 117 slides.

Every candidate draws a hold TTL. The round is decided on what happens at 4:50 when payment takes 15 seconds, the hold expires at 5:00, a second buyer claims the seat at 5:01, and the bank answers 'approved' at 5:05.

What it goes into:
→ Sorted FOR UPDATE NOWAIT + lazy expiry inside the WHERE clause (so a dead cron job never freezes seats)
→ Fenced freeze to PAYMENT_PENDING before calling the PSP, and treating timeouts as UNKNOWN
→ Pre-T0 ZADD NX lobby lottery + Little's-law AIMD admission dial + 1 s CDN-collapsed queue state
→ Turning 50,000 seat rows into a 6.25 KB versioned bitmap with HTTP 304

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

Scripted walkthrough with synthetic voices, built from design-room, my open-source system design simulator.

When your admission controller throttles rate R to zero during a PSP brownout, every CPU dashboard turns green—what pages you?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (275/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-47-ticket-booking/SD-47_Ticket_Booking_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
