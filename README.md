# Channel autopilot

Posts your reels to Instagram and your videos to YouTube on time, then collects views, shares and watch time every 6 hours. It runs on GitHub for free, so your computer can be off.

## Set up once

Do this on a computer. Tokens go only into GitHub's Secrets page. Never paste one into a chat or a file.

### 1. GitHub
1. Make a new **public** repository called `channel-autopilot`. Public matters: Instagram has to be able to download each video, and GitHub's timers are free on public repositories. Your tokens stay hidden, but anyone who finds the repository can see queued videos and your numbers.
2. Connect GitHub to Claude at https://claude.ai/customize/connectors/integration-github and give it this repository. Claude can then upload these files for you.
3. Secrets are added under **Settings > Secrets and variables > Actions > New repository secret**.

### 2. Instagram
Meta apps made since late October 2026 use "Unified login".

1. Check that each account is a Creator or Business account.
2. At https://developers.facebook.com/apps create an app with only the **Manage messaging & content on Instagram** use case.
3. Open **Use cases > Customize > API setup with Unified login** and connect a business portfolio (free).
4. Allow `instagram_basic`, `instagram_content_publish` and `instagram_manage_insights`, plus any Meta marks as required.
5. Under **Generate access tokens**, choose **Add account** and invite the Instagram account as a tester. Accept it on instagram.com under **Settings > Website permissions > Apps and websites > Tester invites**.
6. Generate the token and save it as a secret. Meta shows it only once.

A key that covers several accounts can be saved once as `IG_TOKEN`. Otherwise use one per account: `IG_TOKEN_AAJDEKHTEHAI`, `IG_TOKEN_MAINWAHATHA`, `IG_TOKEN_YOUDLASTADAY`, `IG_TOKEN_ITDEPENDSOK`, `IG_TOKEN_RICHEREVENTUALLY`, `IG_TOKEN_THEPAPERCROOKS`, `IG_TOKEN_THEUNWRITTENTIMELINE`.

These are your own accounts, so you don't need Meta's App Review.

### 3. YouTube
1. At https://console.cloud.google.com create a project and enable **YouTube Data API v3** and **YouTube Analytics API**.
2. Set up the consent screen as **External**, then choose **Publish app**. Left on "Testing", the login stops working every 7 days.
3. Create an OAuth client of type **Web application** with this redirect address: `https://developers.google.com/oauthplayground`
4. Save its ID and secret as `YT_CLIENT_ID` and `YT_CLIENT_SECRET`.
5. Open https://developers.google.com/oauthplayground, click the gear, tick **Use your own OAuth credentials** and enter the ID and secret.
6. Paste these three scopes and authorize, picking one channel:
   `https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly`
   Google warns that the app isn't verified. It's your own app, so choose **Advanced** and continue.
7. Click **Exchange authorization code for tokens** and save the refresh token as a secret. Repeat for each channel: `YT_REFRESH_AAJDEKHTEHAI`, `YT_REFRESH_MAINWAHATHA`, `YT_REFRESH_YOUDLASTADAY`, `YT_REFRESH_ITDEPENDSOK`, `YT_REFRESH_RICHEREVENTUALLY`, `YT_REFRESH_THEPAPERCROOKS`, `YT_REFRESH_THEUNWRITTENTIMELINE`.

### 4. Key check
Every Monday the program checks the Instagram keys and opens an issue if one has stopped working or expires within 20 days. Keys from older Meta apps are renewed automatically if you also save a fine-grained GitHub token with **Secrets: Read and write** as `ADMIN_TOKEN`.

### 5. Test
Open **Actions > Check accounts > Run workflow**. Each connected account should say OK. Nothing is posted. Accounts you skip are ignored.

## Controls

All in `config.json`:

- `"paused": true` stops everything.
- `"mode": "approve"` posts only videos you've approved. `"auto"` posts without asking. Each channel has its own setting.
- `"max_per_day"` caps posts per channel on each platform.
- `"instagram"` and `"youtube"` hold the handle each token must match. A mismatch blocks posting, so a video can't go to the wrong account.

If something breaks, GitHub opens an issue in the repository, and emails you if your notifications are on.

## Good to know

- GitHub's timers often start late, so each run waits for any post due in the next 5 hours. Changing the queue also starts a run. A post over 12 hours late is skipped.
- Files are limited to 100 MB. Bigger videos are compressed, and very long ones are refused.
- If a YouTube upload dies half way, it's marked `needs-check` and not repeated, so you never get a duplicate.
- An Instagram location needs a location Page ID in `instagram_location_id`. Without one, add the location in the app.
- GitHub switches timers off after 60 days with no activity in the repository.

## Commands

    python autopilot.py add --id vit-vellore --channel aajdekhtehai --video VIT.mp4 --cover cover.jpg \
      --due 2026-12-31T06:30:00-08:00 --caption-file caption.txt --title "VIT Vellore in 52 seconds"
    python autopilot.py approve vit-vellore
    python autopilot.py publish --dry-run
    python autopilot.py metrics
    python -m unittest discover tests

## Privacy

See the [privacy policy](PRIVACY.md).
