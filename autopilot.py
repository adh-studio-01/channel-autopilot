#!/usr/bin/env python3
"""Posts reels to Instagram and videos to YouTube from a queue, then collects the numbers.

  python autopilot.py check                 test every account, posts nothing
  python autopilot.py add --channel ... --video ... --due ...   queue a video
  python autopilot.py approve POST_ID       approve a queued post
  python autopilot.py publish [--dry-run]   post whatever is due
  python autopilot.py metrics               save views, shares and watch time
  python autopilot.py refresh               check the Instagram keys and renew older ones

Standard library only. Tokens come from environment variables and are never printed.
"""
import argparse, csv, datetime as dt, hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(os.environ.get("AUTOPILOT_ROOT") or pathlib.Path(__file__).resolve().parent)
# Meta apps made since late October 2026 use "Unified login" (graph.facebook.com). Older apps' keys start with IG.
IG_NEW = os.environ.get("IG_BASE", "https://graph.facebook.com")
IG_OLD = os.environ.get("IG_BASE", "https://graph.instagram.com")
GOOGLE = os.environ.get("GOOGLE_BASE", "https://www.googleapis.com")
OAUTH = os.environ.get("OAUTH_BASE", "https://oauth2.googleapis.com")
ANALYTICS = os.environ.get("ANALYTICS_BASE", "https://youtubeanalytics.googleapis.com")
POLL_SECONDS = float(os.environ.get("POLL_SECONDS", "20"))
POLL_TRIES = 45
UTC = dt.timezone.utc


class ApiError(Exception):
    pass


class Unsure(ApiError):
    """The request may have gone through, so it must not be repeated blindly."""


class Dead(ApiError):
    """Instagram threw the upload away without publishing it, so starting over is safe."""


class NeedsCheck(ApiError):
    """A person has to look before anything else happens."""


# ---------- small helpers ----------
def now():
    fixed = os.environ.get("AUTOPILOT_NOW")
    return dt.datetime.fromisoformat(fixed) if fixed else dt.datetime.now(UTC)


def config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def read(path, default=None):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def secret(kind, channel=""):
    name = f"{kind}_{channel.upper()}" if channel else kind
    return name, os.environ.get(name, "").strip()


def scrub(text):
    for key, value in os.environ.items():
        if value and len(value) > 7 and re.match(r"(IG_TOKEN|YT_|ADMIN_TOKEN|GH_TOKEN)", key):
            text = text.replace(value, "***")
    return re.sub(r"(access_token=|Bearer )[^&\s\"']+", r"\1***", text)


def http(method, url, data=None, headers=None, body=None, timeout=120, raw=False):
    headers = dict(headers or {})
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            content = reply.read()
            return (reply.headers, content) if raw else (json.loads(content) if content else {})
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:600]
        kind = Unsure if error.code >= 500 else ApiError
        raise kind(scrub(f"HTTP {error.code}: {detail}")) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        raise Unsure(scrub(f"network problem: {error}")) from None


def git(*args, cwd=None, check=True):
    done = subprocess.run(["git", *args], cwd=cwd or ROOT, capture_output=True, text=True)
    if check and done.returncode:
        raise RuntimeError(scrub(f"git {args[0]} failed: {done.stderr.strip()[-400:]}"))
    return done.stdout.strip()


def persist(message):
    """In GitHub Actions, save progress to the repo straight away so nothing is ever posted twice."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    git("add", "-A", "state", "data")
    if not git("status", "--porcelain", "state", "data"):
        return
    git("commit", "-m", message)
    for attempt in range(4):
        try:
            git("pull", "--rebase", "origin", os.environ.get("GITHUB_REF_NAME", "main"))
            git("push", "origin", "HEAD:" + os.environ.get("GITHUB_REF_NAME", "main"))
            return
        except RuntimeError:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))


def repo_name():
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    found = re.search(r"([\w.-]+/[\w.-]+?)(?:\.git)?/?$", git("remote", "get-url", "origin"))
    if not found:
        raise RuntimeError("can't tell which GitHub repo this is")
    return found.group(1)


def media_url(name):
    base = os.environ.get("MEDIA_BASE") or f"https://raw.githubusercontent.com/{repo_name()}/media"
    return f"{base}/{urllib.parse.quote(name)}"


def whole_video(post):
    """Long films are stored in pieces, because GitHub refuses files over 100 MB. Put them back together exactly."""
    data = b"".join(http("GET", media_url(name), timeout=600, raw=True)[1] for name in post.get("parts") or [post["video"]])
    if post.get("sha256") and hashlib.sha256(data).hexdigest() != post["sha256"]:
        raise ApiError("the stored video doesn't match the original file; nothing was posted")
    return data


# ---------- Instagram ----------
def ig_token(channel):
    """A channel's own key, or the shared IG_TOKEN key that covers several accounts."""
    own = secret("IG_TOKEN", channel)
    return own if own[1] else (own[0], secret("IG_TOKEN")[1])


def ig_is_old(token):
    return token.startswith("IG")


def ig_call(method, path, token, params=None):
    url = f"{IG_OLD if ig_is_old(token) else IG_NEW}/{config()['instagram_api_version']}/{path}"
    auth = {"Authorization": f"Bearer {token}"}
    if method == "GET":
        return http("GET", url + "?" + urllib.parse.urlencode(params or {}), headers=auth)
    return http(method, url, data=params or {}, headers=auth)


def ig_accounts(token):
    """Every Instagram account this key can use, as {username: id}."""
    if ig_is_old(token):
        me = ig_call("GET", "me", token, {"fields": "user_id,username"})
        me = me["data"][0] if isinstance(me.get("data"), list) else me
        return {me["username"].lower(): str(me["user_id"])}
    rows = ig_call("GET", "me/assigned_instagram_accounts", token, {"fields": "id,username", "limit": "50"}).get("data", [])
    return {row["username"].lower(): str(row["id"]) for row in rows if row.get("username")}


def ig_verified(channel):
    """Returns the key and account id, but only if the key really covers this channel's handle."""
    info = config()["channels"][channel]
    expected = info["instagram"].lstrip("@").lower()
    name, token = ig_token(channel)
    if not token:
        raise ApiError(f"secret {name} is missing")
    if not expected:
        raise ApiError("the Instagram handle in config.json is blank; nothing was posted")
    if info.get("instagram_id"):  # for keys that can post but can't list their accounts
        found = {ig_call("GET", info["instagram_id"], token, {"fields": "username"})["username"].lower(): str(info["instagram_id"])}
    else:
        found = ig_accounts(token)
    if expected not in found:
        covers = ", ".join("@" + n for n in sorted(found)) or "no accounts"
        raise ApiError(f"this key covers {covers}, not @{expected}; nothing was posted")
    return token, found[expected]


def ig_carousel(post, token, user):
    """Several photos in one post. Each photo is uploaded first, then joined."""
    words, children = post.get("alt", []), []
    for n, name in enumerate(post["images"]):
        fields = {"image_url": media_url(name), "is_carousel_item": "true"}
        if n < len(words) and words[n]:
            fields["alt_text"] = words[n][:1000]
        children.append(ig_call("POST", f"{user}/media", token, fields)["id"])
    for child in children:
        ig_wait(child, token)
    fields = {"media_type": "CAROUSEL", "children": ",".join(children), "caption": post["caption"]}
    if post.get("instagram_location_id"):
        fields["location_id"] = post["instagram_location_id"]
    return ig_call("POST", f"{user}/media", token, fields)["id"]


def ig_container(post, token, user):
    if post.get("images"):
        return ig_carousel(post, token, user)
    fields = {"media_type": "REELS", "video_url": media_url(post["video"]), "caption": post["caption"],
              "share_to_feed": "true", "is_ai_generated": "true" if post.get("ai_label", True) else "false"}
    if post.get("cover"):
        fields["cover_url"] = media_url(post["cover"])
    elif post.get("cover_ms") is not None:
        fields["thumb_offset"] = str(post["cover_ms"])
    if post.get("instagram_location_id"):
        fields["location_id"] = post["instagram_location_id"]
    return ig_call("POST", f"{user}/media", token, fields)["id"]


def ig_wait(container, token):
    for _ in range(POLL_TRIES):
        reply = ig_call("GET", container, token, {"fields": "status_code,status"})
        if reply.get("status_code") in ("FINISHED", "PUBLISHED"):
            return reply["status_code"]
        if reply.get("status_code") in ("ERROR", "EXPIRED"):
            raise Dead(f"Instagram couldn't process the video: {reply.get('status') or reply['status_code']}")
        time.sleep(POLL_SECONDS)
    raise ApiError("Instagram was still processing the video after 15 minutes")


def ig_find(post, token, user):
    recent = ig_call("GET", f"{user}/media", token, {"fields": "id,caption,permalink", "limit": "10"}).get("data", [])
    return next((m for m in recent if (m.get("caption") or "").strip() == post["caption"].strip()), None)


def ig_publish(post, record, save, dry):
    token, user = ig_verified(post["channel"])
    if record.get("status") == "publishing":  # an earlier run stopped half way: look before acting
        found = ig_find(post, token, user)
        if found:
            return {"status": "posted", "id": found["id"], "url": found.get("permalink")}
        if ig_wait(record["container"], token) == "PUBLISHED":
            raise NeedsCheck("Instagram says this reel was published, but it isn't in the latest posts")
        container = record["container"]
    else:
        try:
            container = ig_container(post, token, user)
        except ApiError as error:
            if not post.get("instagram_location_id") or isinstance(error, Unsure):
                raise
            print(f"{post['id']}: Instagram refused the location, so it goes up without one: {error}")
            container = ig_container({**post, "instagram_location_id": None}, token, user)
        ig_wait(container, token)
    if dry:
        return {"status": "dry-run ok"}
    save({"status": "publishing", "container": container, "started": now().isoformat()})
    media = ig_call("POST", f"{user}/media_publish", token, {"creation_id": container})["id"]
    result = {"status": "posted", "id": media, "url": None}
    try:
        result["url"] = ig_call("GET", media, token, {"fields": "permalink"}).get("permalink")
    except ApiError:
        pass
    return result


STORY_TEXT_ONLY = "teaser"


def story_kind(post, state):
    """What goes on the Instagram story: the reel itself, a teaser picture for a YouTube film, or nothing."""
    if post.get("images") or post.get("story") is False:
        return None
    if state.get("instagram", {}).get("status") == "posted":
        return "reel", state["instagram"]
    if "instagram" not in post["platforms"] and not post.get("short", True) and post.get("story"):
        if state.get("youtube", {}).get("status") == "posted":
            return STORY_TEXT_ONLY, state["youtube"]
    return None


def ig_story(post, state, save):
    """Shares a fresh post on the same channel's story. It can never stop or repeat the post itself."""
    found, entry = story_kind(post, state), state.get("story", {})
    if not found or entry.get("status") in ("posted", "failed", "unsure", "publishing"):
        return
    kind, source = found
    if not source.get("at") or (now() - dt.datetime.fromisoformat(source["at"])).total_seconds() > 2 * 3600:
        return
    sent = False
    try:
        token, user = ig_verified(post["channel"])
        picture = post.get("story") or post.get("cover")
        choices = [{"image_url": media_url(picture)}] if picture else []
        if kind == "reel" and post.get("seconds", 0) <= 60:  # longer videos can't be a story, so they use the picture
            choices.insert(0, {"video_url": media_url(post["video"])})
        container = None
        for n, choice in enumerate(choices):
            try:
                container = ig_call("POST", f"{user}/media", token, {"media_type": "STORIES", **choice})["id"]
                ig_wait(container, token)
                break
            except ApiError:
                container = None
                if n == len(choices) - 1:
                    raise
        if not container:
            return
        save({"status": "publishing"})
        sent = True
        media = ig_call("POST", f"{user}/media_publish", token, {"creation_id": container})["id"]
        save({"status": "posted", "id": media, "at": now().isoformat(), "error": None})
        print(f"{post['id']} (story): posted")
    except (ApiError, KeyError) as error:
        tries = entry.get("tries", 0) + 1
        save({"status": "unsure" if sent else "retry" if tries < 3 else "failed", "tries": tries, "error": str(error)})
        print(f"{post['id']} (story): not shared, the post itself is fine: {error}")


# ---------- YouTube ----------
def yt_access(channel):
    return yt_login(channel)["access_token"]


def yt_login(channel):
    values = {}
    for field, (name, value) in {"client_id": secret("YT_CLIENT_ID"), "client_secret": secret("YT_CLIENT_SECRET"),
                                 "refresh_token": secret("YT_REFRESH", channel)}.items():
        if not value:
            raise ApiError(f"secret {name} is missing")
        values[field] = value
    return http("POST", f"{OAUTH}/token", data={**values, "grant_type": "refresh_token"})


def yt_account(channel):
    auth = {"Authorization": f"Bearer {yt_access(channel)}"}
    items = http("GET", f"{GOOGLE}/youtube/v3/channels?part=snippet&mine=true", headers=auth).get("items", [])
    if not items:
        raise ApiError("this login has no YouTube channel")
    return auth, items[0]["snippet"].get("customUrl", "").lstrip("@"), items[0]["snippet"]["title"], items[0].get("id", "")


def yt_matches(channel, handle, channel_id):
    """The permanent channel ID decides when config.json has one, so the handle can be changed freely."""
    info = config()["channels"][channel]
    if info.get("youtube_id"):
        return channel_id == info["youtube_id"]
    return bool(handle) and handle.lower() == info["youtube"].lstrip("@").lower()


def yt_wait(video_id, auth):
    for _ in range(POLL_TRIES):
        items = http("GET", f"{GOOGLE}/youtube/v3/videos?part=processingDetails&id={video_id}", headers=auth).get("items", [])
        status = items[0].get("processingDetails", {}).get("processingStatus") if items else None
        if status == "succeeded":
            return
        if status in ("failed", "terminated"):
            raise ApiError(f"YouTube's processing ended with {status!r}")
        time.sleep(POLL_SECONDS)
    raise ApiError("YouTube was still processing the video after 15 minutes")


def yt_publish(post, record, save, dry):
    if record.get("status") == "publishing":
        raise NeedsCheck("an earlier upload stopped half way; check YouTube Studio before trying again")
    expected = config()["channels"][post["channel"]]["youtube"].lstrip("@").lower()
    auth, handle, title, channel_id = yt_account(post["channel"])
    if not yt_matches(post["channel"], handle, channel_id):
        raise ApiError(f"this login belongs to @{handle} ({title}), but config.json says @{expected or '(blank)'}; nothing was posted")
    video = whole_video(post)
    if dry:
        return {"status": "dry-run ok"}
    details = {"snippet": {"title": post["title"], "description": post.get("youtube_description") or post["caption"],
                           "tags": post.get("tags", []), "categoryId": str(post.get("youtube_category", "24"))},
               "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                          "containsSyntheticMedia": bool(post.get("ai_label", True))}}
    save({"status": "publishing", "started": now().isoformat()})
    try:
        headers, _ = http("POST", f"{GOOGLE}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                          body=json.dumps(details).encode(), raw=True,
                          headers={**auth, "Content-Type": "application/json; charset=UTF-8",
                                   "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(video))})
        session = headers["Location"]
    except ApiError as error:  # no bytes sent yet, so this is safe to try again
        raise ApiError(str(error)) from None
    video_id = http("PUT", session, body=video, headers={**auth, "Content-Type": "video/mp4"}, timeout=1800)["id"]
    result = {"status": "posted", "id": video_id, "url": f"https://youtu.be/{video_id}"}
    short = post.get("short", True)
    if post.get("cover") and (not short or post.get("youtube_cover")):  # Shorts only when the post asks for it
        try:
            if short:  # YouTube takes a Short's cover only after it has finished processing the video
                save({**result, "at": now().isoformat()})  # it is live already, so a stopped run must not look unfinished
                yt_wait(video_id, auth)
            _, image = http("GET", media_url(post["cover"]), raw=True)
            http("POST", f"{GOOGLE}/upload/youtube/v3/thumbnails/set?videoId={video_id}", body=image,
                 headers={**auth, "Content-Type": "image/jpeg"})
        except (ApiError, KeyError) as error:
            result["note"] = f"posted, but the thumbnail failed: {error}"
    return result


PLATFORMS = {"instagram": ig_publish, "youtube": yt_publish}


# ---------- queue ----------
def posts():
    return [read(p) for p in sorted((ROOT / "queue").glob("*.json"))]


def problems(post, cfg):
    bad = []
    if post.get("channel") not in cfg["channels"]:
        return [f"unknown channel {post.get('channel')!r}"]
    if not re.fullmatch(r"[a-z0-9-]{3,80}", post.get("id", "")):
        bad.append("id must be lowercase letters, numbers and dashes")
    try:
        if dt.datetime.fromisoformat(post["due"]).tzinfo is None:
            bad.append("due needs a time zone")
    except (KeyError, ValueError):
        bad.append("due must look like 2026-12-30T20:30:00-08:00")
    if post.get("images"):
        if not 2 <= len(post["images"]) <= 10:
            bad.append("a photo post needs 2 to 10 pictures")
        if post.get("platforms") != ["instagram"]:
            bad.append("photo posts only go to instagram")
    elif not post.get("video"):
        bad.append("video is missing")
    if not post.get("platforms") or set(post["platforms"]) - set(PLATFORMS):
        bad.append("platforms must be instagram and/or youtube")
    if len(post.get("caption", "")) > 2200:
        bad.append("caption is over Instagram's 2,200 characters")
    if len(re.findall(r"#\w+", post.get("caption", ""))) > 30:
        bad.append("caption has over 30 hashtags")
    if "youtube" in post.get("platforms", []) and not 0 < len(post.get("title", "")) <= 100:
        bad.append("YouTube title must be 1 to 100 characters")
    return bad


def files_of(post):
    return {name for name in (post.get("video"), post.get("cover"), post.get("story"), *post.get("parts", []), *post.get("images", [])) if name}


def posted_today(channel, platform, zone, kind="video"):
    today, count = now().astimezone(zone).date(), 0
    for path in (ROOT / "state").glob("*.json"):
        state = read(path)
        entry = state.get(platform, {})
        if state.get("channel") == channel and state.get("kind", "video") == kind and entry.get("status") == "posted" and entry.get("at"):
            count += dt.datetime.fromisoformat(entry["at"]).astimezone(zone).date() == today
    return count


def cmd_publish(args):
    cfg, failed = config(), []
    if cfg["paused"]:
        print("Paused in config.json. Nothing posted.")
        return 0
    zone = ZoneInfo(cfg["timezone"])
    for post in sorted(posts(), key=lambda p: p.get("due", "")):
        if args.only and post.get("id") != args.only:
            continue
        bad = problems(post, cfg)
        if bad:
            failed.append(f"{post.get('id')}: {'; '.join(bad)}")
            continue
        due, channel = dt.datetime.fromisoformat(post["due"]), cfg["channels"][post["channel"]]
        if not args.dry_run and due > now():
            continue
        path = ROOT / "state" / f"{post['id']}.json"
        state = read(path, {"channel": post["channel"], "due": post["due"]})
        if post.get("images"):
            state["kind"] = "photos"  # counted apart from the reels' daily limit
        for platform in post["platforms"]:
            entry = state.get(platform, {})
            if entry.get("status") in ("posted", "missed", "needs-check", "failed"):
                continue
            if channel["mode"] != "auto" and not post.get("approved") and not args.dry_run:
                print(f"{post['id']}: due, waiting for approval")
                continue

            def save(value, platform=platform):
                state[platform] = {**state.get(platform, {}), **value}
                write(path, state)
                persist(f"{post['id']}: {platform} {value['status']}")

            if not args.dry_run and entry.get("status") != "publishing":
                if (now() - due).total_seconds() > cfg["max_late_hours"] * 3600:
                    save({"status": "missed"})
                    failed.append(f"{post['id']}: over {cfg['max_late_hours']} hours late, so it was not posted to {platform}")
                    continue
                if posted_today(post["channel"], platform, zone, state.get("kind", "video")) >= channel["max_per_day"]:
                    print(f"{post['id']}: daily limit reached on {platform}")
                    continue
            try:
                result = PLATFORMS[platform](post, entry, save, args.dry_run)
            except (ApiError, KeyError) as error:
                failed.append(f"{post['id']} ({platform}): {error}")
                if args.dry_run:
                    continue
                current = state.get(platform, {}).get("status")
                tries = state.get(platform, {}).get("tries", 0) + 1
                if isinstance(error, NeedsCheck):
                    status = "needs-check"
                elif isinstance(error, Dead):
                    status = "retry" if tries < 3 else "failed"
                elif current == "publishing" and platform == "youtube":
                    status = "needs-check" if isinstance(error, Unsure) else "retry" if tries < 3 else "failed"
                elif current == "publishing":  # the next run looks on Instagram before doing anything
                    status = "publishing" if tries < 6 else "needs-check"
                else:
                    status = "retry" if tries < 3 else "failed"
                save({"status": status, "tries": tries, "error": str(error)})
                continue
            if args.dry_run:
                print(f"{post['id']} ({platform}): ready, nothing was posted")
            else:
                save({**result, "at": now().isoformat(), "error": None})
                print(f"{post['id']} ({platform}): posted {result.get('url') or result['id']}")
        if cfg.get("stories") and not args.dry_run:
            def save_story(value):
                state["story"] = {**state.get("story", {}), **value}
                write(path, state)
                persist(f"{post['id']}: story {value['status']}")
            ig_story(post, state, save_story)
    for line in failed:
        print("PROBLEM", line)
    if failed:
        (ROOT / "problems.txt").write_text("\n".join("- " + f for f in failed) + "\n", encoding="utf-8")
    return 1 if failed else 0


def next_due(cfg, minutes):
    """The next unposted time within reach. GitHub's timers often start late, so a run waits for posts that are close."""
    times = []
    for post in posts():
        if problems(post, cfg):
            continue
        state, due = read(ROOT / "state" / f"{post['id']}.json", {}), dt.datetime.fromisoformat(post["due"])
        if any(not state.get(p) for p in post["platforms"]) and 0 < (due - now()).total_seconds() <= minutes * 60:
            times.append(due)
    return min(times, default=None)


def cmd_watch(args):
    if os.environ.get("GITHUB_ACTIONS") == "true":  # a run that waited in line must see what the last one posted
        git("pull", "--rebase", "origin", os.environ.get("GITHUB_REF_NAME", "main"))
    result = cmd_publish(args)
    stop = now() + dt.timedelta(minutes=args.look_ahead)
    while True:
        due = next_due(config(), (stop - now()).total_seconds() / 60)
        if not due:
            return result
        print(f"Waiting for the {due.astimezone(ZoneInfo(config()['timezone'])):%H:%M} post", flush=True)
        actions, changed = os.environ.get("GITHUB_ACTIONS") == "true", False
        while now() < due and not changed:
            time.sleep(min(60, max(1, (due - now()).total_seconds())))
            if actions:  # pick up approvals, pauses and new posts made while waiting
                before = git("rev-parse", "HEAD")
                git("pull", "--rebase", "origin", os.environ.get("GITHUB_REF_NAME", "main"))
                changed = git("rev-parse", "HEAD") != before
        result = max(result, cmd_publish(args))


def cmd_approve(args):
    path = ROOT / "queue" / f"{args.id}.json"
    post = read(path)
    if not post:
        sys.exit(f"no queued post called {args.id}")
    write(path, {**post, "approved": True})
    print(f"{args.id}: approved for {post['due']}")
    return 0


def cmd_add(args):
    """Queue a video. Videos live on a separate 'media' branch that keeps no history, so the repo stays small."""
    cfg = config()
    if bool(args.video) == bool(args.images):
        sys.exit("Not queued: give either --video or --images")
    pictures = [pathlib.Path(p).resolve() for p in args.images or []]
    video = pathlib.Path(args.video).resolve() if args.video else None
    post = {"id": args.id, "channel": args.channel, "due": args.due, "platforms": args.platforms.split(","),
            **({"images": [f"{args.id}-{n:02d}.jpg" for n in range(1, len(pictures) + 1)]} if pictures else {"video": f"{args.id}.mp4"}), "title": args.title, "caption": pathlib.Path(args.caption_file).read_text(encoding="utf-8").strip(),
            "short": not args.long, "ai_label": True, "approved": args.approved}
    if args.youtube_description_file:
        post["youtube_description"] = pathlib.Path(args.youtube_description_file).read_text(encoding="utf-8").strip()
    if args.tags:
        post["tags"] = [t.strip() for t in args.tags.split(",") if t.strip()]
    if args.youtube_category:
        post["youtube_category"] = args.youtube_category
    if args.instagram_location_id:
        post["instagram_location_id"] = args.instagram_location_id
    if args.cover:
        post["cover"] = f"{args.id}.jpg"
    if args.story:
        post["story"] = f"{args.id}-story.jpg"
    if args.alt_file:
        post["alt"] = [line.strip() for line in pathlib.Path(args.alt_file).read_text(encoding="utf-8").splitlines() if line.strip()]
    bad = problems(post, cfg)
    for path in [video] if video else pictures:
        if not path.exists():
            bad.append(f"{path} doesn't exist")
    if video and video.exists():
        try:
            post["seconds"] = round(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], stderr=subprocess.DEVNULL)), 1)
        except (OSError, ValueError, subprocess.CalledProcessError):
            pass
    if (ROOT / "state" / f"{args.id}.json").exists():
        bad.append("this id was already used")
    if bad:
        sys.exit("Not queued: " + "; ".join(bad))
    with tempfile.TemporaryDirectory() as folder:
        folder = pathlib.Path(folder)
        source = video
        limit = int(os.environ.get("PART_BYTES", 90_000_000))
        pieces = []
        if not video:
            pass
        elif post["platforms"] == ["youtube"] and video.stat().st_size > limit:  # full quality, stored in pieces
            data = video.read_bytes()
            pieces = [data[i:i + limit] for i in range(0, len(data), limit)]
            post["parts"] = [f"{args.id}.mp4.part{n:02d}" for n in range(len(pieces))]
            post["sha256"] = hashlib.sha256(data).hexdigest()
        elif video.stat().st_size > 95_000_000:  # GitHub refuses files over 100 MB
            seconds = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)]))
            rate = int(88_000_000 * 8 / seconds / 1000) - 160
            if rate < 1500:
                sys.exit(f"Not queued: at {seconds/60:.0f} minutes this video would look bad under GitHub's 100 MB limit")
            source = folder / "small.mp4"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-c:v", "libx264", "-b:v", f"{rate}k", "-maxrate", f"{int(rate*1.3)}k",
                            "-bufsize", f"{rate*2}k", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                            "-movflags", "+faststart", str(source)], check=True)
        for attempt in range(6):  # another chat may upload at the same moment: start again from its version
            tree = folder / f"media{attempt}"
            url = git("remote", "get-url", "origin")
            tree.mkdir()
            git("init", "-q", "-b", "media", cwd=tree)
            git("remote", "add", "origin", url, cwd=tree)
            lease = "--force-with-lease=media:"
            if git("ls-remote", "origin", "refs/heads/media", cwd=tree):
                git("fetch", "-q", "--depth", "1", "origin", "media", cwd=tree)
                lease += git("rev-parse", "FETCH_HEAD", cwd=tree)
                git("checkout", "-q", "FETCH_HEAD", "--", ".", cwd=tree)
            # Only remove files of posts we know are finished. An unknown file may be another chat's upload
            # whose queue entry has not reached this copy yet, so it stays.
            waiting, finished = set(), set()
            for old in posts():
                files = files_of(old)
                state = read(ROOT / "state" / f"{old['id']}.json", {})
                done = all(state.get(p, {}).get("status") == "posted" for p in old["platforms"])
                if done and cfg.get("stories") and state.get("story", {}).get("status", "waiting") in ("waiting", "retry", "publishing"):
                    last = max((state[p].get("at") or "" for p in old["platforms"]), default="")
                    done = not last or (now() - dt.datetime.fromisoformat(last)).total_seconds() > 3 * 3600  # its story may still be going up
                (finished if done else waiting).update(files)
            for item in tree.iterdir():
                if item.name != ".git" and item.name in finished - waiting:
                    item.unlink()
            for name, path in zip(post.get("images", []), pictures):
                shutil.copy(path, tree / name)
            if args.story:
                shutil.copy(args.story, tree / post["story"])
            if pictures:
                pass
            elif pieces:
                for name, piece in zip(post["parts"], pieces):
                    (tree / name).write_bytes(piece)
            else:
                shutil.copy(source, tree / post["video"])
            if args.cover:
                shutil.copy(args.cover, tree / post["cover"])
            git("add", "-A", cwd=tree)
            git("-c", "user.name=autopilot", "-c", "user.email=autopilot@users.noreply.github.com", "commit", "-q", "-m", "media", cwd=tree)
            try:
                git("push", "-q", lease, "origin", "media", cwd=tree)
                break
            except RuntimeError as error:
                if attempt == 5 or not any(w in str(error) for w in ("stale info", "rejected", "cannot lock ref")):
                    raise
                print("Another chat uploaded at the same moment. Trying again.")
                time.sleep(5 * (attempt + 1))
    write(ROOT / "queue" / f"{args.id}.json", post)
    print(f"{args.id}: queued for {args.due}. Commit and push the queue folder to finish.")
    return 0


# ---------- locations ----------
def cmd_places(_args):
    """Checks the Facebook Page IDs in places/ids.json against Instagram, without posting, and saves the answers."""
    ids, known = read(ROOT / "places" / "ids.json", {}), read(ROOT / "data" / "places.json", {})
    picture = next(media_url(p["images"][0]) for p in posts() if p.get("images"))
    token, user = ig_verified(next(iter(config()["channels"])))
    for name, place in ids.items():
        if known.get(name, {}).get("id") == place and known[name]["works"]:
            continue
        try:
            ig_call("POST", f"{user}/media", token, {"image_url": picture, "location_id": place})
            known[name] = {"id": place, "works": True}
        except ApiError as error:
            known[name] = {"id": place, "works": False, "error": str(error)[:200]}
        print(name, known[name])
    write(ROOT / "data" / "places.json", known)
    return 0


# ---------- accounts, tokens and numbers ----------
def cmd_check(_args):
    failed = 0
    for channel, info in config()["channels"].items():
        name, token = ig_token(channel)
        if not token:
            print(f"--    {channel:17} instagram  not connected ({name} is empty)")
        elif not info["instagram"]:
            print(f"--    {channel:17} instagram  skipped (no handle in config.json)")
        else:
            try:
                _, user = ig_verified(channel)
                print(f"OK    {channel:17} instagram  connected to @{info['instagram']}")
                latest = ig_call("GET", f"{user}/media", token, {"fields": "id,media_product_type,timestamp,caption", "limit": "8"}).get("data", [])
                for reel in [m for m in latest if m.get("media_product_type") == "REELS"]:
                    seen = {k: v for k, v in ig_numbers(channel, reel["id"]).items() if v is not None}
                    first = ((reel.get("caption") or "").strip().splitlines() or [""])[0][:60]
                    print(f"OK    {channel:17} instagram  reel {reel.get('timestamp', '')[:16]} {first!r}: {seen}")
            except (ApiError, KeyError) as error:
                failed += 1
                print(f"FIX   {channel:17} instagram  {error}")
        name, token = secret("YT_REFRESH", channel)
        if not token:
            print(f"--    {channel:17} youtube    not connected ({name} is empty)")
            continue
        try:
            _, handle, _, channel_id = yt_account(channel)
            right = yt_matches(channel, handle, channel_id)
            failed += not right
            print(f"{'OK   ' if right else 'FIX  '} {channel:17} youtube    connected to @{handle} ({channel_id})" + ("" if right else f", but config.json says @{info['youtube'] or '(blank)'}"))
        except (ApiError, KeyError) as error:
            failed += 1
            print(f"FIX   {channel:17} youtube    {error}")
    return 1 if failed else 0


def cmd_inventory(_args):
    """List everything already posted on every connected account."""
    for channel, info in config()["channels"].items():
        try:
            _, user = ig_verified(channel)
            token = ig_token(channel)[1]
            page = ig_call("GET", f"{user}/media", token, {"fields": "id,media_product_type,timestamp,caption,permalink", "limit": "50"})
            for item in page.get("data", []):
                first = ((item.get("caption") or "").strip().splitlines() or [""])[0][:90]
                print(f"POST  {channel:17} instagram  {item.get('timestamp', '')[:16]} {item.get('media_product_type')} {first!r} {item.get('permalink', '')}")
        except (ApiError, KeyError, TypeError) as error:
            print(f"FIX   {channel:17} instagram  {error}")
        try:
            auth = {"Authorization": f"Bearer {yt_access(channel)}"}
            uploads = http("GET", f"{GOOGLE}/youtube/v3/channels?part=contentDetails&mine=true", headers=auth)["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
            try:
                rows = http("GET", f"{GOOGLE}/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId={uploads}", headers=auth).get("items", [])
            except ApiError:  # a channel without uploads has no playlist yet
                rows = []
            ids = ",".join(r["contentDetails"]["videoId"] for r in rows)
            items = http("GET", f"{GOOGLE}/youtube/v3/videos?part=snippet,status,statistics,contentDetails&id={ids}", headers=auth).get("items", []) if ids else []
            for v in items:
                print(f"POST  {channel:17} youtube    {v['snippet']['publishedAt'][:16]} {v['status']['privacyStatus']} {v['status'].get('publishAt', '')} {v['contentDetails'].get('duration')} views={v.get('statistics', {}).get('viewCount')} {v['snippet']['title']!r} https://youtu.be/{v['id']}")
            if not items:
                print(f"POST  {channel:17} youtube    nothing uploaded")
        except (ApiError, KeyError, IndexError) as error:
            print(f"FIX   {channel:17} youtube    {error}")
    return 0


def cmd_refresh(_args):
    failed = 0
    keys = {}
    for channel in ["", *config()["channels"]]:
        name, token = secret("IG_TOKEN", channel)
        if token:
            keys[name] = token
    for name, token in keys.items():
        try:
            if ig_is_old(token):
                reply = http("GET", f"{IG_OLD}/refresh_access_token?" + urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": token}))
                fresh, days = reply["access_token"], int(reply.get("expires_in", 0)) // 86400
                print(f"::add-mask::{fresh}")
                done = subprocess.run(["gh", "secret", "set", name, "--repo", repo_name()], input=fresh, text=True, capture_output=True,
                                      env={**os.environ, "GH_TOKEN": os.environ.get("ADMIN_TOKEN", "")})
                if done.returncode:
                    raise ApiError("renewed, but GitHub wouldn't save it. Check the ADMIN_TOKEN secret")
                print(f"{name}: renewed for {days} days")
                continue
            try:
                data = ig_call("GET", "debug_token", token, {"input_token": token})["data"]
            except ApiError:  # business keys can't look themselves up there
                ig_call("GET", "me", token, {"fields": "id"})
                info = {}
                try:
                    app = ig_call("GET", "app", token, {"fields": "id"})["id"]
                    info = http("GET", f"{IG_NEW}/oauth/access_token_info?" + urllib.parse.urlencode({"client_id": app, "access_token": token}))
                except (ApiError, KeyError) as error:
                    print(f"{name}: works, but Meta didn't share the end date ({str(error)[:160]})")
                    continue
                left = int(info.get("expires_in") or 0)
                if left <= 0:
                    print(f"{name}: works, no end date given (fields: {', '.join(sorted(info))}; expires_in={info.get('expires_in')})")
                    continue
                data = {"is_valid": True, "expires_at": now().timestamp() + left}
            if not data.get("is_valid"):
                raise ApiError("this key no longer works. Make a new one in the Meta app and save it over the old secret")
            ends = [t for t in (data.get("expires_at"), data.get("data_access_expires_at")) if t]
            if not ends:
                print(f"{name}: doesn't expire")
                continue
            days = int((min(ends) - now().timestamp()) // 86400)
            if days < 20:
                raise ApiError(f"this key expires in {days} days. Make a new one in the Meta app and save it over the old secret")
            print(f"{name}: good for {days} more days")
        except (ApiError, KeyError) as error:
            failed += 1
            print(f"PROBLEM {name}: {error}")
    for channel in config()["channels"]:
        name, token = secret("YT_REFRESH", channel)
        if not token:
            continue
        try:  # Google only sends this number for logins that run out, such as an app left on "Testing"
            left = yt_login(channel).get("refresh_token_expires_in")
            if left:
                raise ApiError(f"this YouTube login stops working in {int(left) // 86400} days. Publish the Google app, then make a new login")
            print(f"{name}: works, no end date")
        except (ApiError, KeyError) as error:
            failed += 1
            print(f"PROBLEM {name}: {error}")
    return 1 if failed else 0


FIELDS = ["checked", "post", "channel", "platform", "hours_live", "views", "reach", "likes", "comments", "shares", "saves", "avg_watch_s", "skip_rate"]
IG_METRICS = ["views", "reach", "likes", "comments", "shares", "saved", "ig_reels_avg_watch_time", "reels_skip_rate"]


def ig_numbers(channel, media):
    _, token = ig_token(channel)
    out = {}
    try:
        rows = ig_call("GET", f"{media}/insights", token, {"metric": ",".join(IG_METRICS)})["data"]
    except ApiError:  # one unsupported metric rejects the lot, so ask one at a time
        rows = []
        for metric in IG_METRICS:
            try:
                rows += ig_call("GET", f"{media}/insights", token, {"metric": metric})["data"]
            except ApiError:
                pass
        if not rows:
            raise
    for row in rows:
        out[row["name"]] = row["values"][0]["value"] if row.get("values") else row.get("total_value", {}).get("value")
    watch = out.pop("ig_reels_avg_watch_time", None)
    return {"views": out.get("views"), "reach": out.get("reach"), "likes": out.get("likes"), "comments": out.get("comments"), "shares": out.get("shares"),
            "saves": out.get("saved"), "skip_rate": out.get("reels_skip_rate"), "avg_watch_s": round(watch / 1000, 1) if watch is not None else None}


def yt_numbers(channel, video):
    auth = {"Authorization": f"Bearer {yt_access(channel)}"}
    items = http("GET", f"{GOOGLE}/youtube/v3/videos?part=statistics&id={video}", headers=auth).get("items", [])
    if not items:
        raise ApiError("video not found")
    stats = {k: int(v) for k, v in items[0]["statistics"].items()}
    out = {"views": stats.get("viewCount"), "likes": stats.get("likeCount"), "comments": stats.get("commentCount")}
    try:  # YouTube Analytics lags by a day or two
        query = {"ids": "channel==MINE", "startDate": "2020-01-01", "endDate": now().date().isoformat(), "metrics": "averageViewDuration,shares", "filters": f"video=={video}"}
        rows = http("GET", f"{ANALYTICS}/v2/reports?" + urllib.parse.urlencode(query), headers=auth).get("rows")
        if rows:
            out["avg_watch_s"], out["shares"] = rows[0][:2]
    except ApiError:
        pass
    return out


POST_FIELDS = ["checked", "channel", "platform", "type", "posted", "title", "views", "views_24h", "reach", "likes", "comments", "shares", "saves", "avg_watch_s", "skip_rate", "url", "id"]


def ig_posts(channel):
    _, user = ig_verified(channel)
    token = ig_token(channel)[1]
    for item in ig_call("GET", f"{user}/media", token, {"fields": "id,media_product_type,timestamp,caption,permalink", "limit": "50"}).get("data", []):
        if item.get("media_product_type") != "REELS":
            continue
        title = ((item.get("caption") or "").strip().splitlines() or ["(no caption)"])[0].strip()
        yield {"id": item["id"], "type": "Short", "posted": item["timestamp"], "title": title, "url": item.get("permalink", ""), **ig_numbers(channel, item["id"])}


def yt_posts(channel):
    auth = {"Authorization": f"Bearer {yt_access(channel)}"}
    uploads = http("GET", f"{GOOGLE}/youtube/v3/channels?part=contentDetails&mine=true", headers=auth)["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    try:
        rows = http("GET", f"{GOOGLE}/youtube/v3/playlistItems?part=contentDetails&maxResults=50&playlistId={uploads}", headers=auth).get("items", [])
    except ApiError:  # a channel without uploads has no playlist yet
        return
    ids = ",".join(r["contentDetails"]["videoId"] for r in rows)
    if not ids:
        return
    watch = {}
    try:  # YouTube Analytics lags by a day or two
        query = {"ids": "channel==MINE", "startDate": "2020-01-01", "endDate": now().date().isoformat(), "dimensions": "video", "metrics": "views,averageViewDuration,shares", "sort": "-views", "maxResults": "200"}
        for row in http("GET", f"{ANALYTICS}/v2/reports?" + urllib.parse.urlencode(query), headers=auth).get("rows") or []:
            watch[row[0]] = {"avg_watch_s": row[2], "shares": row[3]}
    except ApiError:
        pass
    for v in http("GET", f"{GOOGLE}/youtube/v3/videos?part=snippet,status,statistics,contentDetails&id={ids}", headers=auth).get("items", []):
        if v["status"].get("privacyStatus") != "public":
            continue
        h, m, sec = (int(x or 0) for x in re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", v["contentDetails"].get("duration", "PT0S")).groups())
        stats = {k: int(n) for k, n in v.get("statistics", {}).items()}
        yield {"id": v["id"], "type": "Long video" if h * 3600 + m * 60 + sec > 180 else "Short", "posted": v["snippet"]["publishedAt"], "title": v["snippet"]["title"].strip(), "url": f"https://youtu.be/{v['id']}", "seconds": h * 3600 + m * 60 + sec,
               "views": stats.get("viewCount"), "likes": stats.get("likeCount"), "comments": stats.get("commentCount"), **watch.get(v["id"], {})}


CHANNEL_NAMES = {"aajdekhtehai": "Aaj Dekhte Hai", "mainwahatha": "Main Waha Tha", "youdlastaday": "You'd Last a Day", "itdependsok": "It Depends Ok?", "richereventually": "Richer Eventually", "thepapercrooks": "The Paper Crooks", "theunwrittentimeline": "The Unwritten Timeline"}


def sheet_rows(rows, checked):
    """The same numbers laid out for the Results and Daily growth tabs of the posting calendar."""
    zone = ZoneInfo(config().get("timezone", "America/Los_Angeles"))
    number = lambda v: None if v in (None, "") else (float(v) if "." in str(v) else int(v))
    local = lambda text: when(text).astimezone(zone).strftime("%Y-%m-%dT%H:%M:00")
    left, right, totals = [], [], {name: 0 for name in CHANNEL_NAMES.values()}
    for r in rows:  # columns A:F and I:Q; G and H are formulas that stay in the sheet
        name = CHANNEL_NAMES.get(r["channel"], r["channel"])
        views, skip = number(r.get("views")), number(r.get("skip_rate"))
        totals[name] = totals.get(name, 0) + (views or 0)
        title = re.sub(r"\s*#\w+", "", r["title"]).strip() or r["title"]
        left.append([title, name, {"instagram": "Instagram", "youtube": "YouTube"}[r["platform"]], {"dateTime": local(r["posted"])}, views, number(r.get("views_24h"))])
        right.append([number(r.get("shares")), number(r.get("avg_watch_s")), None if skip is None else round(skip / 100, 3), number(r.get("likes")), number(r.get("comments")), number(r.get("saves")), number(r.get("reach")), r["type"], r["url"]])
    here = checked.astimezone(zone)
    return {"updated": here.strftime("%Y-%m-%d %H:%M"), "date": here.date().isoformat(), "last_row": len(left) + 1, "totals": totals, "A2_to_F": left, "I2_to_Q": right}


def when(text):
    return dt.datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", text.replace("Z", "+00:00")))


def cmd_posts(_args):
    """Numbers for every public post on every connected account, whoever uploaded it."""
    checked, failed, rows = now(), 0, []
    log = ROOT / "data" / "history.csv"
    history = []
    if log.exists():
        with log.open(encoding="utf-8") as handle:
            history = [r for r in csv.DictReader(handle) if checked - when(r["checked"]) < dt.timedelta(days=30)]
    for channel in config()["channels"]:
        for platform, fetch, name in (("instagram", ig_posts, ig_token(channel)[1]), ("youtube", yt_posts, secret("YT_REFRESH", channel)[1])):
            if not name:
                continue
            try:
                found = list(fetch(channel))
            except (ApiError, KeyError, IndexError) as error:
                failed += 1
                print(f"PROBLEM {channel} ({platform}): {error}")
                continue
            for post in found:
                old = [r for r in history if r["id"] == post["id"] and checked - when(r["checked"]) >= dt.timedelta(hours=20) and r["views"]]
                if checked - when(post["posted"]) < dt.timedelta(hours=24):
                    post["views_24h"] = post.get("views")
                elif old and post.get("views") is not None:
                    last = max(old, key=lambda r: when(r["checked"]))
                    days = (checked - when(last["checked"])).total_seconds() / 86400
                    post["views_24h"] = max(0, round((post["views"] - int(last["views"])) / days))
                rows.append({"checked": checked.isoformat(timespec="minutes"), "channel": channel, "platform": platform, **post})
    if failed:  # keep the last good numbers of an account that could not be read
        table = ROOT / "data" / "posts.csv"
        have = {(r["channel"], r["platform"]) for r in rows}
        if table.exists():
            with table.open(encoding="utf-8") as handle:
                rows += [r for r in csv.DictReader(handle) if (r["channel"], r["platform"]) not in have]
    rows.sort(key=lambda r: when(r["posted"]), reverse=True)
    (ROOT / "data").mkdir(exist_ok=True)
    with (ROOT / "data" / "posts.csv").open("w", newline="", encoding="utf-8") as handle:
        out = csv.DictWriter(handle, POST_FIELDS, extrasaction="ignore")
        out.writeheader()
        out.writerows(rows)
    with log.open("w", newline="", encoding="utf-8") as handle:
        out = csv.DictWriter(handle, ["checked", "id", "views", "shares"], extrasaction="ignore")
        out.writeheader()
        out.writerows(history + [r for r in rows if r["checked"] == checked.isoformat(timespec="minutes")])
    sheet = sheet_rows(rows, checked)
    text = json.dumps(sheet, ensure_ascii=False).replace('"A2_to_F": [[', '\n"A2_to_F": [\n[').replace('"I2_to_Q": [[', '\n"I2_to_Q": [\n[').replace("], [", "],\n[")
    (ROOT / "data" / "sheet.json").write_text(text + "\n", encoding="utf-8")
    persist("Update every post's numbers")
    print(f"Saved numbers for {len(rows)} posts on all channels.")
    return 1 if failed else 0


GROWTH_FIELDS = ["date", "channel", "platform", "followers", "posts"]


def cmd_growth(args):
    """Followers and subscribers per account, once a day. With --deep it also prints where the views come from. Only reads."""
    today, rows, failed = now().astimezone(ZoneInfo(config().get("timezone", "America/Los_Angeles"))).date().isoformat(), [], 0

    def show(label, call):
        if not args.deep:
            return
        try:
            print("DEEP", label, json.dumps(call(), ensure_ascii=False)[:6000])
        except (ApiError, KeyError, IndexError) as error:
            print("DEEP", label, "not available:", str(error)[:160])

    for channel in config()["channels"]:
        if ig_token(channel)[1]:
            try:
                token, user = ig_verified(channel)
                me = ig_call("GET", user, token, {"fields": "username,name,biography,website,followers_count,media_count"})
                rows.append({"date": today, "channel": channel, "platform": "instagram", "followers": me.get("followers_count"), "posts": me.get("media_count")})
                show(f"{channel} ig profile", lambda: {k: me.get(k) for k in ("name", "biography", "website", "followers_count", "media_count")})
                since = int((now() - dt.timedelta(days=7)).timestamp())
                span = {"period": "day", "metric_type": "total_value", "since": since, "until": int(now().timestamp())}
                for metric, extra in (("reach", {"breakdown": "follow_type"}), ("views", {}), ("accounts_engaged", {}), ("profile_views", {}), ("profile_links_taps", {}), ("follows_and_unfollows", {"breakdown": "follow_type"}), ("reposts", {}), ("shares", {})):
                    show(f"{channel} ig {metric}", lambda: ig_call("GET", f"{user}/insights", token, {"metric": metric, **span, **extra})["data"][0].get("total_value"))
                if args.deep:
                    for item in ig_call("GET", f"{user}/media", token, {"fields": "id,caption,comments_count", "limit": "12"}).get("data", []):
                        for metric in ("follows", "profile_visits", "reposts", "total_interactions"):
                            show(f"{channel} ig reel {(item.get('caption') or '')[:30]!r} {metric}", lambda: ig_call("GET", f"{item['id']}/insights", token, {"metric": metric})["data"][0]["values"][0]["value"])
            except (ApiError, KeyError) as error:
                failed += 1
                print(f"PROBLEM {channel} (instagram): {error}")
        if secret("YT_REFRESH", channel)[1]:
            try:
                auth = {"Authorization": f"Bearer {yt_access(channel)}"}
                info = http("GET", f"{GOOGLE}/youtube/v3/channels?part=statistics,status,brandingSettings&mine=true", headers=auth)["items"][0]
                rows.append({"date": today, "channel": channel, "platform": "youtube", "followers": info["statistics"].get("subscriberCount"), "posts": info["statistics"].get("videoCount")})
                show(f"{channel} yt channel", lambda: {"statistics": info["statistics"], "status": info["status"], "about": info["brandingSettings"].get("channel", {})})
                base = {"ids": "channel==MINE", "startDate": "2026-12-01", "endDate": today}
                ask = lambda **q: http("GET", f"{ANALYTICS}/v2/reports?" + urllib.parse.urlencode({**base, **q}), headers=auth).get("rows")
                show(f"{channel} yt totals", lambda: ask(metrics="views,engagedViews,averageViewDuration,averageViewPercentage,subscribersGained,shares"))
                show(f"{channel} yt sources", lambda: ask(metrics="views,averageViewPercentage", dimensions="insightTrafficSourceType", sort="-views"))
                show(f"{channel} yt countries", lambda: ask(metrics="views", dimensions="country", sort="-views", maxResults="6"))
                show(f"{channel} yt videos", lambda: ask(metrics="views,engagedViews,averageViewDuration,averageViewPercentage,subscribersGained,shares", dimensions="video", sort="-views", maxResults="20"))
                show(f"{channel} yt shown", lambda: ask(metrics="videoThumbnailImpressions,videoThumbnailImpressionsClickRate", dimensions="video", sort="-videoThumbnailImpressions", maxResults="20"))
                if args.deep:
                    found = list(yt_posts(channel))
                    ids = ",".join(v["id"] for v in found)
                    for v in found:
                        if (v.get("views") or 0) >= 4:
                            show(f"{channel} yt curve {v['id']} {v['title'][:30]!r}", lambda: [round(r[1], 2) for r in ask(metrics="audienceWatchRatio", dimensions="elapsedVideoTimeRatio", filters=f"video=={v['id']}")][::4])
                            show(f"{channel} yt video sources {v['id']}", lambda: ask(metrics="views,averageViewDuration", dimensions="insightTrafficSourceType", filters=f"video=={v['id']}", sort="-views"))
                    show(f"{channel} yt video status", lambda: [[v["snippet"]["title"][:40], v["status"], v["contentDetails"].get("duration"), v["snippet"].get("defaultAudioLanguage"), v["snippet"].get("categoryId")] for v in http("GET", f"{GOOGLE}/youtube/v3/videos?part=snippet,status,contentDetails&id={ids}", headers=auth)["items"]])
            except (ApiError, KeyError, IndexError) as error:
                failed += 1
                print(f"PROBLEM {channel} (youtube): {error}")
    log, old = ROOT / "data" / "growth.csv", []
    if log.exists():
        with log.open(encoding="utf-8") as handle:
            old = [r for r in csv.DictReader(handle) if r["date"] != today]
    with log.open("w", newline="", encoding="utf-8") as handle:
        out = csv.DictWriter(handle, GROWTH_FIELDS)
        out.writeheader()
        out.writerows(old + rows)
    persist("Update followers and subscribers")
    print(f"Saved followers for {len(rows)} accounts.")
    return 1 if failed else 0


def cmd_metrics(_args):
    table, failed, checked = ROOT / "data" / "metrics.csv", 0, now()
    rows = []
    for path in sorted((ROOT / "state").glob("*.json")):
        state = read(path)
        for platform, fetch in (("instagram", ig_numbers), ("youtube", yt_numbers)):
            entry = state.get(platform, {})
            if entry.get("status") != "posted":
                continue
            hours = (checked - dt.datetime.fromisoformat(entry["at"])).total_seconds() / 3600
            if hours > 24 * 30:
                continue
            try:
                numbers = fetch(state["channel"], entry["id"])
            except (ApiError, KeyError) as error:
                failed += 1
                print(f"PROBLEM {path.stem} ({platform}): {error}")
                continue
            rows.append({"checked": checked.isoformat(timespec="minutes"), "post": path.stem, "channel": state["channel"], "platform": platform, "hours_live": round(hours, 1), **numbers})
    new = not table.exists()
    table.parent.mkdir(exist_ok=True)
    with table.open("a", newline="", encoding="utf-8") as handle:
        out = csv.DictWriter(handle, FIELDS)
        if new:
            out.writeheader()
        out.writerows(rows)
    report(table)
    persist("Update numbers")
    print(f"Saved numbers for {len(rows)} posts.")
    return 1 if failed else 0


FIX = {"Bad video": "Nearly everyone leaves at once. Change the idea and frame one, don't just trim it.",
       "Bad hook": "They leave in the first seconds. Fix frame one and the first line; the rest was hardly seen.",
       "Bad value": "The hook works but the story doesn't pay off. Give a real answer or turn by second 5, then one every 3 to 5 seconds.",
       "Bad moment": "One scene loses people. Cut, shorten or move scenes like the one at that second.",
       "Bad ending": "They leave at the ending or the ask. End inside the story and loop back to the first line.",
       "Slow leak": "No single bad spot. Cut it shorter and make every scene open the next question.",
       "Strong": "Copy this hook type, pace and length in the next videos.",
       "Good hook": "The opening works. Use this hook type again and check the middle on YouTube's curve."}


def verdict(curve, seconds):
    """Names the shape of a retention curve (share still watching, start to end) and the second with the steepest fall."""
    n = len(curve)
    at = lambda share: curve[min(n - 1, max(0, int(share * n)))]
    step, hook = max(1, round(n * .08)), min(.3, max(.05, (3 if seconds <= 180 else 30) / max(seconds, 1)))
    early, end = at(hook), at(.95)
    first, last = int(max(hook, .12) * n), int(.82 * n) - step
    falls = [(curve[i] - curve[i + step], i) for i in range(first, max(first + 1, last))]
    fall, where = max(falls)
    second = round((where + step / 2) / n * seconds)
    if early < .2:
        return "Bad video", round(hook * seconds)
    if early < .5:
        return "Bad hook", round(hook * seconds)
    if at(.82) - at(.98) >= .25:
        return "Bad ending", round(.82 * seconds)
    if end < .2 and early >= .5:
        return "Bad value", second
    if fall >= .15:
        return "Bad moment", second
    return ("Strong", None) if end >= .45 else ("Slow leak", second)


def cmd_learn(_args):
    """Turns every video's retention into a name and a fix, per channel, in data/learn.md. Only reads."""
    failed, today = 0, now().date().isoformat()
    length = {}
    with (ROOT / "data" / "posts.csv").open(encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    lines = ["# What to learn before the next video", "", f"Updated {today}. Read your channel's part before you write a script. Made by `autopilot.py learn`; don't edit by hand.", "",
             "Curves come from YouTube (a day or two late, and only from 50 views). Instagram gives the share who skip in 3 seconds and the average watch. One video is a hint; the same problem in three is a pattern.", ""]
    for channel, name in CHANNEL_NAMES.items():
        if channel not in config()["channels"]:
            continue
        mine, seen = [r for r in table if r["channel"] == channel], []
        if secret("YT_REFRESH", channel)[1]:
            try:
                auth = {"Authorization": f"Bearer {yt_access(channel)}"}
                for video in yt_posts(channel):
                    length[video["id"]] = video["seconds"]
                    if (video.get("views") or 0) < 50:
                        continue
                    query = {"ids": "channel==MINE", "startDate": "2026-12-01", "endDate": today, "metrics": "audienceWatchRatio", "dimensions": "elapsedVideoTimeRatio", "filters": f"video=={video['id']}"}
                    curve = [r[1] for r in http("GET", f"{ANALYTICS}/v2/reports?" + urllib.parse.urlencode(query), headers=auth).get("rows") or []]
                    if len(curve) < 20:
                        continue
                    label, second = verdict(curve, video["seconds"])
                    seen.append((video["views"], video["title"], "YouTube", label, second, f"{round(100 * sum(curve) / len(curve))}% of {video['seconds']} s"))
            except (ApiError, KeyError, IndexError) as error:
                failed += 1
                print(f"PROBLEM {channel} (learn): {error}")
        twin = {}
        for path in (ROOT / "state").glob("*.json"):
            state = read(path)
            if state.get("channel") == channel and state.get("youtube", {}).get("id") in length:
                twin[state.get("instagram", {}).get("id")] = length[state["youtube"]["id"]]
        for row in mine:
            if row["platform"] != "instagram" or not row["skip_rate"] or int(row["reach"] or 0) < 50:
                continue
            skip, watch, seconds = float(row["skip_rate"]), float(row["avg_watch_s"] or 0), twin.get(row["id"])
            share = watch / seconds if seconds else None
            label = "Bad hook" if skip >= 50 else "Strong" if skip < 40 and (share or 0) >= .5 else "Good hook" if skip < 40 else "Bad value" if share is not None and share < .35 else "Slow leak"
            seen.append((int(row["views"] or 0), row["title"], "Instagram", label, None, f"{watch:.0f} s" + (f" of {seconds} s" if seconds else "") + f", {skip:.0f}% skip"))
        lines += [f"## {name}", ""]
        if not seen:
            lines += ["Not enough views yet. Follow the rules in PLAYBOOK.md.", ""]
            continue
        sent = [(100 * float(r["shares"]) / int(r["reach"]), r["title"]) for r in mine if r["platform"] == "instagram" and r["shares"] and int(r["reach"] or 0) >= 100]
        if sent:
            rate, title = max(sent)
            lines += [f"**Most shared:** {title[:80]} ({rate:.1f} shares per 100 people reached)", ""]
        count = {}
        for item in seen:
            count[item[3]] = count.get(item[3], 0) + 1
        weak = sorted((k for k in count if k not in ("Strong", "Good hook")), key=lambda k: -count[k])
        if weak:
            lines += [f"**Fix first:** {weak[0]} ({count[weak[0]]} of {len(seen)}). {FIX[weak[0]]}", ""]
        lines += ["| Video | Where | Views | Shape | Biggest fall | Watched |", "|---|---|---|---|---|---|"]
        lines += [f"| {title[:60].replace('|', '/')} | {where} | {views} | {label} | {'' if second is None else f'{second} s'} | {watched} |" for views, title, where, label, second, watched in sorted(seen, reverse=True, key=lambda x: x[0])]
        lines.append("")
    lines += ["## What each shape means", ""] + [f"- **{k}:** {v}" for k, v in FIX.items()] + [""]
    (ROOT / "data" / "learn.md").write_text("\n".join(lines), encoding="utf-8")
    persist("Update what to learn from the numbers")
    return 1 if failed else 0


def report(table):
    latest = {}
    with table.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            latest[row["post"], row["platform"]] = row
    lines = ["# How posts are doing", "", "Latest numbers per post. Shares per 100 is shares per 100 people reached (per 100 views on YouTube).", ""]
    for channel in config()["channels"]:
        mine = [r for r in latest.values() if r["channel"] == channel]
        if not mine:
            continue
        for row in mine:
            base = float(row["reach"] or row["views"] or 0)
            row["rate"] = 100 * float(row["shares"]) / base if base and row["shares"] else None
        mine.sort(key=lambda r: (r["rate"] is not None, r["rate"] or 0), reverse=True)
        lines += [f"## {channel}", "", "| Post | Where | Hours live | Views | Shares per 100 | Avg watch | Skipped |", "|---|---|---|---|---|---|---|"]
        lines += [f"| {r['post']} | {r['platform']} | {float(r['hours_live']):.0f} | {r['views']} | {'' if r['rate'] is None else round(r['rate'], 1)} | {r['avg_watch_s'] and r['avg_watch_s'] + ' s'} | {r['skip_rate']} |" for r in mine]
        lines.append("")
    (ROOT / "data" / "report.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check").set_defaults(run=cmd_check)
    sub.add_parser("inventory").set_defaults(run=cmd_inventory)
    sub.add_parser("posts").set_defaults(run=cmd_posts)
    sub.add_parser("metrics").set_defaults(run=cmd_metrics)
    sub.add_parser("learn").set_defaults(run=cmd_learn)
    p = sub.add_parser("growth")
    p.add_argument("--deep", action="store_true", help="also print where the views come from")
    p.set_defaults(run=cmd_growth)
    sub.add_parser("places").set_defaults(run=cmd_places)
    sub.add_parser("refresh").set_defaults(run=cmd_refresh)
    p = sub.add_parser("publish")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--only", help="just this post id")
    p.add_argument("--look-ahead", type=int, default=0, help="also wait for posts due within this many minutes")
    p.set_defaults(run=lambda a: cmd_watch(a) if a.look_ahead and not a.dry_run else cmd_publish(a))
    p = sub.add_parser("approve")
    p.add_argument("id")
    p.set_defaults(run=cmd_approve)
    p = sub.add_parser("add")
    for name in ("id", "channel", "due", "caption-file"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--video")
    p.add_argument("--images", nargs="+", help="a photo post: 2 to 10 JPEGs in order, Instagram only")
    p.add_argument("--alt-file", help="one line per picture, read out to blind users")
    p.add_argument("--story", help="a 1080x1920 JPEG teaser for a YouTube film, made with news/story.py")
    p.add_argument("--title", default="")
    p.add_argument("--cover")
    p.add_argument("--youtube-description-file", help="if it differs from the Instagram caption")
    p.add_argument("--tags", help="YouTube tags, separated by commas")
    p.add_argument("--youtube-category", help="24 entertainment, 27 education")
    p.add_argument("--instagram-location-id")
    p.add_argument("--platforms", default="instagram,youtube")
    p.add_argument("--long", action="store_true", help="a normal YouTube video, not a Short")
    p.add_argument("--approved", action="store_true")
    p.set_defaults(run=cmd_add)
    args = parser.parse_args()
    sys.exit(args.run(args))


if __name__ == "__main__":
    main()
