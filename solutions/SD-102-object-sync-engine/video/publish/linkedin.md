# LinkedIn kit: Local-First Sync Engine System Design: Staff-Level Reference Solution (Offline, Live, Revocable)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1293/3000; hook 126 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
An admin removes someone from a private project. Your sync engine stops sending updates. The project is still on their laptop.

I've published a 97-minute reference solution for a local-first object sync engine at the Staff bar, run like a real round: one C4 diagram that evolves through three interviewer challenges, on 150 numbered slides.

The idea that unlocks it: sync rows, not screens. Every device holds a query-shaped replica; the server owns the order, the client owns the latency, and losing access is a write that must reach the device.

What it goes into:
→ One eviction per lost scope instead of 9.9 M tombstones
→ One Kafka topic keyed by workspace, and why not by task or project
→ 10,000 automated edits on 5,000 open screens with zero re-run queries
→ Five days offline, fifty edits, rebased and none lost silently
→ Deploying the tier that holds 2 M sockets

Best on a second pass: pause after each question and answer it first.

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

When someone loses access in your app, what actually deletes the data on their device?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (285/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-102-object-sync-engine/SD-102_Object_Sync_Engine_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
