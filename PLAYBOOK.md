# Playbook for each production run

Owner's rule (29 Dec 2026): pick the video ideas yourself and make them without asking. Nothing posts until he approves the finished video. Keep every channel in "approve" mode unless he says otherwise.

1. **Start with `data/learn.md`** (owner, 2 Jan 2027: every channel's chat learns from its posted videos). Read your channel's part, then say to the owner in one line what this video does differently because of it. Never skip this.
   Also read `data/report.md`, `data/metrics.csv` and `config.json`. Compare posts at a similar `hours_live`. One post is a hint, not a pattern.
2. Judge college reels by shares per 100 reached first, then average watch time and skip rate. Say in one line what changes in the next video because of it.
3. Make only what the queue needs for the next 3 days. One full render per video. If usage is tight, serve Aaj Dekhte Hai first.
4. Check facts about real places and people. Leave out anything unconfirmed, or leave the post unapproved and say why.
5. Look at stills from the finished file. Audio can't be heard here, so say so.
6. Queue with `autopilot.py add`, then commit and push `queue/`. In "approve" mode, leave it unapproved for the owner.
7. Report in a few lines: what was made, when it posts, what the numbers said.

## Every video, from 31 Dec 2026 (owner's rules)

Goal: people feel smarter after watching, and send it so their friends think they're smart too.

1. **Frame 1 is a finished picture.** Never a blank page, wipe or logo. The first line is a contradiction or a price someone pays.
2. **Dopamine loop.** A new answer or turn every 3 to 5 seconds, and each answer opens the next question. The last line leads back into the first.
3. **One aura line.** One sentence a viewer can repeat to sound smart ("Looking rich is a car. Being rich is days of cash."). It must be true and checkable.
4. **Prompts live inside the story.** At most three, on screen for under 2 seconds, never spoken over the story, never on a dead end card:
   - Save: right after the useful fact, naming the fact.
   - Follow: on a joke, in the channel's own voice ("Follow. Brad won't.").
   - Send, plus the full film: in the last 3 seconds, while the story is still moving.
5. **Cutouts sell the full film with an open question** ("Did Brad make it?"), not just "full video on YouTube".
6. **Interaction comes from the story.** Ask something people disagree on. No "like if", "tag 3 friends" or vote-bait, because Meta limits engagement bait.
7. **Keywords:** the words people search go in the first caption line, on screen in the first 3 seconds, and spoken once. Same words in the YouTube title.
8. **Hashtags:** five at most on Instagram, all specific to the video. No #reels, #explore or #viral.
9. **No channel goes more than two days without a post.**

## Reading retention (owner, 1 Jan 2027)

`data/learn.md` names every video's shape and its biggest fall, four times a day. Use it like this:

- Open the finished video at the second of the biggest fall, name what is on screen, and don't repeat it.
- Same problem in three videos: change the format, and tell the owner. Once: only watch it.
- Copy what the most shared and "Strong" videos have in common, not their topic alone.
- Change one thing at a time, so the next numbers show if it worked.

- Cliff in the first 3 seconds: bad hook. Fix frame one only; the rest was never seen.
- Falls after the hook: bad value. Something must pay off by second 5.
- Sudden drop in the middle: one bad moment. Cut or shorten that scene.
- Falls at the end: bad ending or ask. End inside the story and loop.
- Good shape: about 70% left early on, then a gentle slope to 45% or more.
- Our sources: YouTube curve (metrics log, `yt curve`); Instagram gives average watch and 3-second skip only. Aim for 40% or more watched and under 35% skipped.
- Never open on black, eyelids or a logo.

## Working from more than one chat

Each channel may have its own chat. The `queue/` folder here decides what posts. The posting calendar sheet is the owner's view of it, and he gives each chat the link.

1. **Before picking a slot:** `git pull`, read `queue/`, and read the sheet's "Calendar" tab. Never use a date and time that channel already has.
2. **Stay in your lane:** only touch posts whose `channel` is yours. Id prefixes: `adh-` Aaj Dekhte Hai, `ido-` It Depends Ok?, `mwt-` Main Waha Tha, `ylad-` You'd Last a Day, `re-` Richer Eventually, `pc-` The Paper Crooks, `ut-` The Unwritten Timeline.
3. **Nothing posts without the owner's yes.** Queue it unapproved, show him the finished video, caption and time, then approve it.
4. **Right after you queue, move, swap or approve a post,** update its row in "Calendar" in the same turn: Date, Time (PT), Channel, Video, Platform, Status, Notes. Reuse the matching "To make" row if there is one; otherwise add a row in date order and copy the formulas down. Never leave two rows for one post.
5. **Status words:** To make, Needs your yes, Scheduled, Posted. Only the daily update sets Posted and fills "Results" and "Daily growth". Leave those alone.
6. **If the sheet and the queue disagree, the queue is right.** Fix the sheet.
7. **Videos and covers** go on the `media` branch. Fetch it fresh right before you push, and never overwrite another chat's push. `add` retries by itself if two chats upload together, and never deletes a file it doesn't recognise. Pull this repo before each `add` so you have that version.

## Insider hooks (owner, 1 Jan 2027: every reel, no exceptions)

For **Aaj Dekhte Hai** and **It Depends Ok?**, every reel must open on something only that college's students know.

1. **Research first.** Find the rule, habit, nickname or superstition in student papers, student blogs, survival guides or threads. Keep the source link in the report to the owner.
2. **The test:** swap in another college's name. If the hook still works, it isn't insider. Rain, mess food, attendance, hostel Wi-Fi and "class shifted" fail unless tied to a named place or habit.
3. **Frame 1 shows it happening** at the real place, with the college name largest on screen. An outsider should laugh at the situation; an insider should tag a friend.
4. **The story grows from the hook,** and the last line or shot comes back to it.
5. **Never invent one.** If it can't be sourced, say so and ask the owner to check with a student.

Good examples: Manipal (never leave your umbrella on the Food Court rack), Kirori Mal (a murder on the lawn is only The Players rehearsing), Michigan (don't step on the M), Ohio State (hold hands on the Long Walk).

## Stories and photo posts
- Every reel goes on that channel's Instagram story by itself right after it posts (the owner approved this for all channels on January 2, 2027). Nothing to do. `"story": false` in a queue file turns it off for one post.
- A YouTube-only film gets a story teaser if you add one: make it with `news/story.py` and pass `--story FILE` to `add --long`. **Every channel's chat must do this for every new film** (owner's request, January 2, 2027). Use the film's own title or hook as the line, and show the owner the teaser with the film.
- Instagram doesn't let tools add link, poll or location stickers to stories.
- Photo posts: `add --images a.jpg b.jpg ... --alt-file words.txt --platforms instagram`. They don't count toward the reels' daily limit. Daily education news for Aaj Dekhte Hai and It Depends Ok? follows `news/README.md`.
- A reel's location needs a Facebook place Page ID in `--instagram-location-id`. Find it at facebook.com/PAGENAME/about_profile_transparency (no login), add it to `places/ids.json` and push; `data/places.json` then says if Instagram accepts it. If Instagram refuses it, the reel posts without one.
