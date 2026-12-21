# LinkedIn kit: Card Authorization System Design: Staff Reference (Holds, Idempotency, Stand-in, Fraud Budget)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1324/3000; hook 80 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
“Check the balance and say yes” is wrong three times over in card authorisation.

I've published a 95-minute Staff-level reference solution for card authorisation and issuer processing (SD-77), run like a real round: one C4 container diagram evolving through six interviewer challenges across 172 slides.

The idea that unlocks it: an approval is a promise made inside someone else's deadline. It places a hold, not a debit, and the real money moves days later in a file, often for a different amount.

What it goes into:
→ Two swipes two milliseconds apart, a retry and an early reversal: one conditional write per network reference, and why a lock and a per-account log both lose
→ The tip: holds, clearing, and matching by reference before amount
→ A fraud model at 1.8 seconds: a cut-off and a fail table that risk and finance sign
→ Twenty minutes of stand-in: record what the network decided, even when it overdraws

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

Who should own the fail policy for fraud when the model is late: engineering, risk or finance?

#SystemDesign #Fintech #Payments
```

**First comment** (283/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-77-card-authorisation/SD-77_Card_Authorisation_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
