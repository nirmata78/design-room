# LinkedIn kit: Chat & Messaging System Design: Staff Reference Solution (100M WebSockets, Raft, Groups)

Post from a computer, after the YouTube video is public. The link is still pending: rerun with --youtube-url.

**Post** (1458/3000; hook 110 characters, before the "see more" fold): `pbcopy < linkedin-post.txt`

```text
Every chat design starts with a WebSocket. Then a 1,000-member group fires 100 million read receipts a second.

I've published a 92-minute Staff-level reference solution for 1:1 and group chat (1 B users, 100 M concurrent sockets, 1 M msg/s), built as one C4 container view that evolves through five interviewer challenges on 141 numbered slides.

The idea that unlocks it: start from the mailbox, not the socket. Append every message durably to its shared conversation log with a server-assigned sequence number before returning ACK, and let every device catch up by cursor. Online push, offline sync, and 5-device convergence become one code path.

What it derives step by step:
→ Multi-Raft per-conversation sequencing + dedup-before-numbering (deep-diving Snowflake & Redis INCR first)
→ Shared conversation log + Kafka fan-out + retroactive Edit/Delete
→ Cumulative cursor receipts + on-demand aggregation above 50 members
→ Surviving a 500 k-socket gateway crash with 60 s jitter & TLS 1.3 resumption
→ Synthetic end-to-end probe devices that catch silent Kafka lag

▶ [YouTube link: rerun publish_kit.py with --youtube-url]

Best on a second pass: pause after each question and answer it first.

It's a scripted walkthrough with synthetic voices, built with Claude Code from design-room, my open-source system design interview simulator.

Where would you push harder if you were the interviewer?

#SystemDesign #SoftwareEngineering #DistributedSystems
```

**First comment** (275/1250):

```text
Written reference design, stage by stage: https://github.com/nirmata78/design-room/blob/main/solutions/SD-09-chat-messaging/SD-09_Chat_Messaging_Reference_Design.md

Run this round yourself, with an AI interviewer that won't help you: https://github.com/nirmata78/design-room
```

**Media.** The full video is too long to upload natively (about 15 minutes at most, from a computer), so it goes by link, and its preview shows the thumbnail.
