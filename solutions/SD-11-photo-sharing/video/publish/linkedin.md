# LinkedIn kit: Photo Sharing System Design (Instagram): Staff-Level Reference Solution (Uploads, CDN, Storage Cost)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1254/3000; hook 103 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
"The upload goes to the API, which saves it to S3" is the answer that fails the photo-sharing question.

I've published a 61-minute reference solution for an Instagram-style photo service at the Staff bar, run like a real round: one C4 diagram that evolves through six interviewer challenges, on 117 numbered slides.

The idea that unlocks it: bytes and facts travel separately. The phone uploads straight to object storage with a signed, resumable URL; the CDN serves sizes made off a log; our servers only sign, record and decide. Then the storage bill, not the traffic, shapes the rest.

What it goes into:
→ A train, a tunnel and three retries, without a second post
→ New Year's Eve, four hours behind, and what publishing actually needs
→ $12.8 M a month in storage by year five, and the first lever
→ A deleted photo that is still on every CDN edge

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

When a user deletes a photo, how long does your CDN keep serving it?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (273/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-11-photo-sharing/SD-11_Photo_Sharing_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
