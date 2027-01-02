# Daily education news photo posts

One a day each for Aaj Dekhte Hai (Hinglish) and It Depends Ok? (English). Instagram only, 6 to 9 slides, no audio.

0. **Look first.** If `posts/` already has files dated today (Los Angeles), make nothing and tell the owner today's pair is already done.
1. **Find the story.** Search the last few days of education news. Aaj Dekhte Hai: India (colleges, NTA, CBSE, UGC, ministry, admissions, results, placements, fees, campus life). It Depends Ok?: American colleges (loans, admissions, campuses, rankings, research, campus life). Pick the one people would send to a friend: surprising, useful or arguable. Don't repeat a story from `posts/`.
2. **Check it.** Open at least two good sources, one of them official or the original report. Write only what they say. Call a proposal a proposal and a prediction a prediction. If sources disagree or only low-quality sites carry it, pick another story. On political or policy stories, state the facts evenly and give both sides; never take one.
3. **Never** use real people's photos or drawings, logos, photos from the web, or stories about suicide, self-harm, sexual violence, or a named private person or minor.
4. **Write** `posts/CHANNEL-news-DATE.json` (`adh-` or `ido-`). Copy the newest file as the model. Slide types: `cover`, `big`, `cards`, `bars`, `time`, `sides`, `end`. Put `*stars*` around the words to highlight. Slide 1 is a hook the rest pays off; one idea per slide; the last slide asks for a 1 or 2 in the comments, says who to send it to, and lists sources. Mix slide types and `"look": "alt"` so days don't look the same. `checked` records the sources.
5. **Characters** in `art/`: `adh1`, `adh2`, `ido1`, `ido2`, each with shock, point, think, cheer, worry, read, exam, grad, phone, money.
6. **Make** the slides: `python3 news/make.py NAME`. Fix everything it lists, then look at `preview.jpg` and at the cover at full size.
7. **Queue locked** (no `--approved`) with `autopilot.py add --images ... --alt-file ... --platforms instagram`, then commit and push. It posts only after the owner says yes.

Times: It Depends Ok? 4:00 PM PT the same day. Aaj Dekhte Hai 12:30 AM PT that night, which is 2:00 PM in India.
Captions: first line says the news with its keywords, then the 1 or 2 question and a send prompt, then sources, then at most five specific hashtags.

Story teaser for a YouTube film: `python3 news/story.py COVER.jpg CHANNEL "Hook line" OUT.jpg`, then pass `--story OUT.jpg` to `autopilot.py add --long`.
