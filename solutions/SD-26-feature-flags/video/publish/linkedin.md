# LinkedIn kit: Feature Flag System Design: Staff-Level Reference (Kill Switches, Rollouts, Config Delivery)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1216/3000; hook 120 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
The most dangerous system you own may be an if statement. A feature flag system can take everything down in two seconds.

I've published a 101-minute reference solution for feature flags and config delivery at the Staff bar, run like a real round: one C4 diagram that evolves through five interviewer challenges, with every number derived, on 157 numbered slides.

The idea that unlocks it: this is a production-change system. Evaluate in process, never let delivery stop a service from starting, and roll every change out like a deploy, with a kill switch faster than all of it.

What it goes into:
→ A user sees the new checkout, refreshes, sees the old one
→ The flag system is down and you deploy: does anything start?
→ 100 million phones and a marketing push at 10:00
→ 300 instances forty minutes behind, and every dashboard green

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

How long does your kill switch take, worst case?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (273/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-26-feature-flags/SD-26_Feature_Flags_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
