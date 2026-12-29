# Playbook for each production run

Owner's rule (29 Dec 2026): pick the video ideas yourself and make them without asking. Nothing posts until he approves the finished video. Keep every channel in "approve" mode unless he says otherwise.

1. Read `data/report.md`, `data/metrics.csv` and `config.json`. Compare posts at a similar `hours_live`. One post is a hint, not a pattern.
2. Judge college reels by shares per 100 reached first, then average watch time and skip rate. Say in one line what changes in the next video because of it.
3. Make only what the queue needs for the next 3 days. One full render per video. If usage is tight, serve Aaj Dekhte Hai first.
4. Check facts about real places and people. Leave out anything unconfirmed, or leave the post unapproved and say why.
5. Look at stills from the finished file. Audio can't be heard here, so say so.
6. Queue with `autopilot.py add`, then commit and push `queue/`. In "approve" mode, leave it unapproved for the owner.
7. Report in a few lines: what was made, when it posts, what the numbers said.
