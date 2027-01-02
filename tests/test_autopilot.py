"""Runs the whole system against a pretend Instagram and YouTube.  python -m unittest discover tests"""
import csv, json, os, pathlib, shutil, subprocess, sys, tempfile, threading, unittest, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = pathlib.Path(__file__).resolve().parent.parent


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def send(self, value, code=200, headers=None):
        body = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(code)
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        w, u = self.server.world, urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); p = u.path
        if p.startswith("/media/"): return self.send(b"video-bytes")
        if p.endswith("/me"): return self.send({"data": [{"user_id": "9", "username": w["ig"]}]})
        if p.endswith("/assigned_instagram_accounts"): return self.send({"data": [{"id": "7", "username": "another"}, {"id": "9", "username": w["ig"]}]})
        if p.endswith("/debug_token"): return self.send({"data": {"is_valid": True, "expires_at": w["expires"]}})
        if p.endswith("/9"): return self.send({"id": "9", "username": w["ig"]})
        if p.endswith("/9/media"): return self.send({"data": w["reels"]})
        if p.endswith("/insights"):
            if "," in q["metric"] and w["picky"]: return self.send({"error": "bad metric"}, 400)
            v = {"views": 1000, "reach": 800, "shares": 96, "saved": 5, "likes": 50, "comments": 3, "ig_reels_avg_watch_time": 21500}
            if any(m not in v for m in q["metric"].split(",")) : return self.send({"error": "unsupported"}, 400)
            return self.send({"data": [{"name": m, "values": [{"value": v[m]}]} for m in q["metric"].split(",")]})
        if "/C" in p: return self.send({"status_code": "ERROR" if w.get("bad_video_story") and "STORIES" in str(w["containers"][-1]) and "video_url" in w["containers"][-1] else w["container"]})
        if "/M" in p: return self.send({"permalink": "https://ig/M1"})
        if p.endswith("/channels"): return self.send({"items": [{"id": "UCtest", "snippet": {"customUrl": "@" + w["yt"], "title": "T"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU"}}}]})
        if p.endswith("/playlistItems"): return self.send({"items": [{"contentDetails": {"videoId": i}} for i in ("Y1", "Y2")]})
        if p.endswith("/videos") and "snippet" in q["part"]: return self.send({"items": [{"id": i, "snippet": {"title": "Film, one", "publishedAt": "2026-12-28T14:30:00Z"}, "status": {"privacyStatus": s}, "contentDetails": {"duration": "PT8M3S"}, "statistics": {"viewCount": str(w["ytviews"]), "likeCount": "9"}} for i, s in (("Y1", "public"), ("Y2", "private"))]})
        if p.endswith("/videos") and q["part"] == "processingDetails":
            w["asked"] = w.get("asked", 0) + 1
            return self.send({"items": [{"processingDetails": {"processingStatus": w.get("processing") or ("succeeded" if w["asked"] > 2 else "processing")}}]})
        if p.endswith("/videos"): return self.send({"items": [{"statistics": {"viewCount": "200", "likeCount": "9", "commentCount": "1"}}]})
        if p.endswith("/reports") and q.get("metrics") == "audienceWatchRatio": return self.send({"rows": [[i / 100, v] for i, v in enumerate(w["curve"])]})
        if p.endswith("/reports"): return self.send({"rows": [["Y1", 100, 31, 4]] if q.get("dimensions") else [[31, 4]]})
        self.send({}, 404)

    def do_POST(self):
        w = self.server.world; body = self.rfile.read(int(self.headers.get("Content-Length", 0))); p = urllib.parse.urlparse(self.path).path
        if p == "/token": return self.send({"access_token": "short"})
        if p.endswith("/9/media") and w.get("bad_place") and b"location_id" in body: return self.send({"error": "INVALID_LOCATION_ID"}, 400)
        if p.endswith("/9/media"): w["containers"].append(dict(urllib.parse.parse_qsl(body.decode()))); return self.send({"id": f"C{len(w['containers'])}"})
        if p.endswith("/media_publish"):
            w["published"] += 1; w["reels"].insert(0, {"id": "M1", "caption": w["containers"][-1].get("caption", ""), "permalink": "https://ig/M1"})
            return self.send({"error": "boom"}, 500) if w["crash"] else self.send({"id": "M1"})
        if p.endswith("/youtube/v3/videos"): w["details"] = json.loads(body); return self.send({}, headers={"Location": f"http://127.0.0.1:{self.server.server_port}/session"})
        if p.endswith("/thumbnails/set"): w["thumbs"] = w.get("thumbs", 0) + 1; w["asked_before_thumb"] = w.get("asked", 0)
        self.send({})

    def do_PUT(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0))); w = self.server.world; w["uploads"] += 1
        self.send({"error": "boom"}, 500) if w["crash"] else self.send({"id": "V1"})


class Autopilot(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp()); shutil.copy(HERE / "config.json", self.dir)
        cfg = json.loads((self.dir / "config.json").read_text()); cfg["channels"]["aajdekhtehai"].update(youtube="AajDekhteHai"); cfg["channels"]["aajdekhtehai"].pop("youtube_id", None); cfg["stories"] = False; self.config(cfg)
        for name in ("queue", "state", "data"): (self.dir / name).mkdir()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        self.world = self.server.world = dict(ig="aajdekhtehai", yt="aajdekhtehai", reels=[], containers=[], published=0, uploads=0, crash=False, picky=False, expires=0, container="FINISHED")
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{self.server.server_port}"
        self.env = {**{k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"}, "AUTOPILOT_ROOT": str(self.dir), "IG_BASE": base, "GOOGLE_BASE": base, "OAUTH_BASE": base, "ANALYTICS_BASE": base,
                    "MEDIA_BASE": base + "/media", "POLL_SECONDS": "0", "AUTOPILOT_NOW": "2026-12-30T20:40:00-08:00", "no_proxy": "*",
                    "IG_TOKEN_AAJDEKHTEHAI": "SECRET-ig-token", "YT_CLIENT_ID": "SECRET-client", "YT_CLIENT_SECRET": "SECRET-secret", "YT_REFRESH_AAJDEKHTEHAI": "SECRET-refresh"}

    def tearDown(self): self.server.shutdown(); self.server.server_close(); shutil.rmtree(self.dir)
    def config(self, cfg): self.cfg = cfg; (self.dir / "config.json").write_text(json.dumps(cfg))

    def queue(self, **over):
        post = {"id": "vit", "channel": "aajdekhtehai", "due": "2026-12-30T20:30:00-08:00", "platforms": ["instagram"], "video": "vit.mp4", "title": "VIT", "caption": "Slot gaya 🥵 #VIT", "cover_ms": 1200, "approved": True, **over}
        (self.dir / "queue" / f"{post['id']}.json").write_text(json.dumps(post))

    def short(self, **over):
        self.queue(platforms=["youtube"], short=True, cover="vit.jpg", **over); self.run_it("publish")
        return json.loads((self.dir / "state" / "vit.json").read_text())["youtube"]

    def test_short_cover_waits_for_processing(self):
        entry = self.short(youtube_cover=True)
        self.assertEqual((entry["status"], self.world.get("thumbs"), self.world["asked_before_thumb"]), ("posted", 1, 3)); self.assertNotIn("note", entry)

    def test_short_cover_only_when_asked(self):
        self.assertEqual(self.short()["status"], "posted"); self.assertIsNone(self.world.get("thumbs"))

    def test_short_stays_posted_when_cover_fails(self):
        self.world["processing"] = "failed"; entry = self.short(youtube_cover=True)
        self.assertEqual(entry["status"], "posted"); self.assertIn("thumbnail failed", entry["note"]); self.assertEqual(self.world["uploads"], 1)

    def run_it(self, *args):
        done = subprocess.run([sys.executable, str(HERE / "autopilot.py"), *args], env=self.env, capture_output=True, text=True, cwd=self.dir)
        self.assertNotIn("Traceback", done.stderr); self.assertNotIn("SECRET-", done.stdout + done.stderr); return done

    def state(self, platform="instagram"): return json.loads((self.dir / "state" / "vit.json").read_text())[platform]

    def test_channel_id_decides(self):
        info = self.cfg["channels"]["aajdekhtehai"]
        info["youtube_id"] = "UCsomeoneelse"; self.config(self.cfg); self.queue(platforms=["youtube"]); self.assertIn("nothing was posted", self.run_it("publish").stdout); self.assertEqual(self.world["uploads"], 0)
        info.update(youtube_id="UCtest", youtube="old-handle"); self.config(self.cfg); self.queue(id="vit2", platforms=["youtube"]); self.run_it("publish", "--only", "vit2"); self.assertEqual(self.world["uploads"], 1)

    def stories(self): self.cfg["stories"] = True; self.config(self.cfg)
    def story(self): return json.loads((self.dir / "state" / "vit.json").read_text()).get("story")

    def test_reel_goes_on_the_story_once(self):
        self.stories(); self.queue(platforms=["instagram", "youtube"], cover="vit.jpg", seconds=33)
        for _ in range(3): self.assertEqual(self.run_it("publish").returncode, 0)
        self.assertEqual((self.world["published"], self.story()["status"]), (2, "posted"))
        sent = self.world["containers"][1]; self.assertEqual(sent["media_type"], "STORIES"); self.assertTrue(sent["video_url"].endswith("vit.mp4"))

    def test_long_or_rejected_reel_uses_the_picture(self):
        self.stories(); self.queue(cover="vit.jpg", seconds=75); self.run_it("publish")
        self.assertTrue(self.world["containers"][-1]["image_url"].endswith("vit.jpg")); self.assertEqual(self.story()["status"], "posted")
        self.world["bad_video_story"] = True; self.queue(id="vit2", caption="Other", cover="vit2.jpg"); self.run_it("publish")
        self.assertTrue(self.world["containers"][-1]["image_url"].endswith("vit2.jpg"))

    def test_film_teaser_only_with_a_picture(self):
        self.stories(); self.queue(platforms=["youtube"], short=False, cover="vit.jpg", story="vit-story.jpg"); self.run_it("publish")
        self.assertEqual(self.story()["status"], "posted"); self.assertTrue(self.world["containers"][0]["image_url"].endswith("vit-story.jpg"))
        self.queue(id="vit2", platforms=["youtube"], short=False, cover="vit.jpg"); self.run_it("publish"); self.assertEqual(self.world["published"], 1)

    def test_old_posts_get_no_story(self):
        self.queue(); self.run_it("publish"); self.stories(); self.env["AUTOPILOT_NOW"] = "2026-12-31T00:10:00-08:00"; self.run_it("publish"); self.assertIsNone(self.story())

    def test_refused_location_never_blocks_a_post(self):
        self.world["bad_place"] = True; self.queue(instagram_location_id="1"); self.assertIn("refused the location", self.run_it("publish").stdout); self.assertEqual(self.world["published"], 1)

    def test_photo_post(self):
        self.stories(); self.queue(video=None, images=["vit-01.jpg", "vit-02.jpg"], alt=["first", "second"]); self.run_it("publish"); self.run_it("publish")
        one, two, both = self.world["containers"]
        self.assertEqual((one["alt_text"], two["is_carousel_item"], both["media_type"], both["children"]), ("first", "true", "CAROUSEL", "C1,C2")); self.assertEqual((self.world["published"], self.story()), (1, None))

    def test_photo_posts_have_their_own_daily_limit(self):
        self.cfg["channels"]["aajdekhtehai"]["max_per_day"] = 1; self.config(self.cfg)
        self.queue(video=None, images=["a.jpg", "b.jpg"]); self.queue(id="vit2", caption="Reel"); self.run_it("publish"); self.assertEqual(self.world["published"], 2)

    def test_posts_once(self):
        self.queue(platforms=["instagram", "youtube"])
        for _ in range(3): self.assertEqual(self.run_it("publish").returncode, 0)
        self.assertEqual((self.world["published"], self.world["uploads"]), (1, 1))
        sent = self.world["containers"][0]
        self.assertEqual((sent["caption"], sent["is_ai_generated"], sent["thumb_offset"]), ("Slot gaya 🥵 #VIT", "true", "1200"))
        self.assertTrue(self.world["details"]["status"]["containsSyntheticMedia"])

    def test_waits_for_time_and_approval(self):
        self.queue(due="2026-12-31T06:30:00-08:00"); self.run_it("publish")
        self.queue(approved=False); self.assertIn("waiting for approval", self.run_it("publish").stdout)
        self.assertEqual(self.world["published"], 0)
        self.run_it("approve", "vit"); self.run_it("publish"); self.assertEqual(self.world["published"], 1)

    def test_waits_for_a_post_that_is_close(self):
        import datetime as dt
        self.env.pop("AUTOPILOT_NOW"); soon = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=4)).isoformat()
        self.queue(due=soon); self.assertEqual(self.run_it("publish").returncode, 0); self.assertEqual(self.world["published"], 0)
        self.assertIn("Waiting for", self.run_it("publish", "--look-ahead", "5").stdout); self.assertEqual(self.world["published"], 1)

    def test_auto_mode_and_pause(self):
        self.queue(approved=False); self.cfg["channels"]["aajdekhtehai"]["mode"] = "auto"; self.cfg["paused"] = True; self.config(self.cfg)
        self.run_it("publish"); self.assertEqual(self.world["published"], 0)
        self.cfg["paused"] = False; self.config(self.cfg); self.run_it("publish"); self.assertEqual(self.world["published"], 1)

    def test_crash_never_double_posts(self):
        self.queue(platforms=["instagram", "youtube"]); self.world["crash"] = True; self.assertEqual(self.run_it("publish").returncode, 1)
        self.world["crash"] = False
        for _ in range(3): self.run_it("publish")
        self.assertEqual((self.world["published"], self.world["uploads"]), (1, 1))
        self.assertEqual((self.state()["status"], self.state("youtube")["status"]), ("posted", "needs-check"))

    def test_wrong_account(self):
        self.queue(); self.world["ig"] = "someoneelse"; self.assertIn("nothing was posted", self.run_it("publish").stdout); self.assertEqual(self.world["containers"], [])

    def test_one_key_for_all_and_older_keys(self):
        self.env["IG_TOKEN"] = self.env.pop("IG_TOKEN_AAJDEKHTEHAI"); self.queue(); self.assertEqual(self.run_it("publish").returncode, 0); self.assertEqual(self.world["published"], 1)
        self.env["IG_TOKEN_AAJDEKHTEHAI"] = "IGSECRET-old"; self.assertIn("OK    aajdekhtehai      instagram", self.run_it("check").stdout)

    def test_key_that_cannot_list_accounts(self):
        self.cfg["channels"]["aajdekhtehai"]["instagram_id"] = "9"; self.config(self.cfg); self.queue(); self.run_it("publish"); self.assertEqual(self.world["published"], 1)

    def test_key_expiry_warning(self):
        self.assertIn("doesn't expire", self.run_it("refresh").stdout)
        self.world["expires"] = 1798700000 + 86400 * 5; done = self.run_it("refresh"); self.assertEqual(done.returncode, 1); self.assertIn("expires in", done.stdout)

    def test_bad_video_gives_up(self):
        self.queue(); self.world["container"] = "ERROR"
        for _ in range(5): self.run_it("publish")
        self.assertEqual((len(self.world["containers"]), self.state()["status"], self.world["published"]), (3, "failed", 0))

    def test_daily_limit_and_late(self):
        for n in range(5): self.queue(id=f"post-{n}", caption=f"c{n}")
        self.run_it("publish"); self.assertEqual(self.world["published"], 3)
        self.queue(id="vit", due="2026-12-29T20:30:00-08:00"); self.run_it("publish"); self.assertEqual(self.state()["status"], "missed")

    def test_dry_run_posts_nothing(self):
        self.queue(platforms=["instagram", "youtube"], due="2027-01-05T06:30:00-08:00"); done = self.run_it("publish", "--dry-run")
        self.assertEqual((done.returncode, self.world["published"], self.world["uploads"]), (0, 0, 0)); self.assertFalse((self.dir / "state" / "vit.json").exists())

    def test_every_post_on_the_account(self):
        self.world["ytviews"] = 200; self.world["reels"] = [{"id": "R1", "media_product_type": "REELS", "timestamp": "2026-12-28T04:38:00+0000", "caption": "BITS 😭\n#x", "permalink": "https://ig/R1"}, {"id": "P1", "media_product_type": "FEED", "timestamp": "2026-12-28T04:38:00+0000"}]
        rows = lambda: {r["id"]: r for r in csv.DictReader((self.dir / "data" / "posts.csv").read_text().splitlines()) if r["channel"] == "aajdekhtehai"}
        self.assertEqual(self.run_it("posts").returncode, 0); got = rows(); self.assertEqual(sorted(got), ["R1", "Y1"])
        self.assertEqual((got["R1"]["title"], got["R1"]["shares"], got["R1"]["views_24h"], got["Y1"]["type"], got["Y1"]["avg_watch_s"], got["Y1"]["shares"]), ("BITS 😭", "96", "", "Long video", "31", "4"))
        sheet = json.loads((self.dir / "data" / "sheet.json").read_text()); self.assertEqual((len(sheet["A2_to_F"][0]), len(sheet["I2_to_Q"][0]), sheet["last_row"], sheet["date"]), (6, 9, len(sheet["A2_to_F"]) + 1, "2026-12-30"))
        self.world["ytviews"] = 500; self.env["AUTOPILOT_NOW"] = "2026-12-31T20:40:00-08:00"; self.run_it("posts"); self.assertEqual((rows()["Y1"]["views"], rows()["Y1"]["views_24h"]), ("500", "300"))

    def test_learn(self):
        sys.path.insert(0, str(HERE)); import autopilot
        line = lambda *p: [a + (b - a) * i / n for (a, b, n) in p for i in range(n)]
        shapes = {"Bad hook": line((1, .28, 8), (.28, .15, 92)), "Bad value": line((1, .88, 35), (.88, .25, 25), (.25, .04, 40)), "Bad ending": line((1, .6, 83), (.6, .02, 17)),
                  "Bad moment": line((1, .7, 48), (.7, .48, 7), (.48, .32, 45)), "Bad video": line((1, .1, 7), (.1, .05, 93)), "Strong": line((1, .72, 12), (.72, .47, 88))}
        for name, curve in shapes.items(): self.assertEqual(autopilot.verdict(curve, 15)[0], name)
        self.assertEqual(autopilot.verdict(shapes["Bad moment"], 15)[1], 8)
        self.world["ytviews"] = 200; self.world["curve"] = shapes["Strong"]; self.run_it("posts"); self.assertEqual(self.run_it("learn").returncode, 0)
        text = (self.dir / "data" / "learn.md").read_text(); self.assertIn("| Film, one | YouTube | 200 | Strong |", text); self.assertIn("## Main Waha Tha", text)

    def test_numbers(self):
        self.queue(platforms=["instagram", "youtube"]); self.run_it("publish"); self.world["picky"] = True; self.env["AUTOPILOT_NOW"] = "2026-12-31T20:40:00-08:00"
        self.assertEqual(self.run_it("metrics").returncode, 0)
        rows = list(csv.DictReader((self.dir / "data" / "metrics.csv").read_text().splitlines())); self.assertEqual((rows[0]["shares"], rows[0]["avg_watch_s"], rows[1]["avg_watch_s"]), ("96", "21.5", "31"))
        self.assertIn("| 12.0 |", (self.dir / "data" / "report.md").read_text())

    def test_add_keeps_media_small(self):
        remote = self.dir.parent / (self.dir.name + "-remote.git"); subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        self.addCleanup(shutil.rmtree, remote)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.dir, check=True); subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=self.dir, check=True)
        (self.dir / "c.txt").write_text("hi #a"); (self.dir / "v.mp4").write_bytes(b"x")
        for n in ("one-reel", "two-reel", "three-reel"):
            done = self.run_it("add", "--id", n, "--channel", "aajdekhtehai", "--video", "v.mp4", "--due", "2027-01-05T06:30:00-08:00", "--caption-file", "c.txt", "--title", "T")
            self.assertEqual(done.returncode, 0, done.stderr)
            if n == "one-reel": (self.dir / "state" / "one-reel.json").write_text(json.dumps({p: {"status": "posted"} for p in ("instagram", "youtube")}))
        out = lambda *a: subprocess.check_output(["git", *a], cwd=remote, text=True).split()
        self.assertEqual(out("ls-tree", "--name-only", "media"), ["three-reel.mp4", "two-reel.mp4"]); self.assertEqual(out("rev-list", "--count", "media"), ["1"])

    def test_long_film_in_pieces(self):
        import hashlib
        whole = hashlib.sha256(b"video-bytes" * 2).hexdigest()
        self.queue(platforms=["youtube"], short=False, parts=["a.part00", "a.part01"], sha256="wrong"); self.assertIn("doesn't match", self.run_it("publish").stdout); self.assertEqual(self.world["uploads"], 0)
        self.queue(id="film", platforms=["youtube"], short=False, parts=["a.part00", "a.part01"], sha256=whole); self.run_it("publish", "--only", "film"); self.assertEqual(self.world["uploads"], 1)
        remote = self.dir.parent / (self.dir.name + "-remote.git"); subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True); self.addCleanup(shutil.rmtree, remote)
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.dir, check=True); subprocess.run(["git", "remote", "add", "origin", str(remote)], cwd=self.dir, check=True)
        (self.dir / "c.txt").write_text("hi #a"); (self.dir / "v.mp4").write_bytes(b"0123456789"); self.env["PART_BYTES"] = "4"
        done = self.run_it("add", "--id", "long-film", "--channel", "aajdekhtehai", "--video", "v.mp4", "--due", "2027-01-05T06:30:00-08:00", "--caption-file", "c.txt", "--title", "T", "--platforms", "youtube", "--long"); self.assertEqual(done.returncode, 0, done.stderr)
        parts = json.loads((self.dir / "queue" / "long-film.json").read_text())["parts"]
        self.assertEqual(b"".join(subprocess.check_output(["git", "show", f"media:{n}"], cwd=remote) for n in parts), b"0123456789")

    def test_github_saves_progress_before_posting(self):
        remote = self.dir.parent / (self.dir.name + "-remote.git"); subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True); self.addCleanup(shutil.rmtree, remote)
        self.queue(); g = lambda *a: subprocess.run(["git", *a], cwd=self.dir, check=True, capture_output=True)
        g("init", "-q", "-b", "main"); g("config", "user.name", "a"); g("config", "user.email", "a@b"); g("remote", "add", "origin", str(remote)); g("add", "-A"); g("commit", "-qm", "x"); g("push", "-q", "origin", "main")
        self.env.update(GITHUB_ACTIONS="true", GITHUB_REF_NAME="main"); self.assertEqual(self.run_it("publish").returncode, 0)
        log = subprocess.check_output(["git", "log", "--format=%s", "main"], cwd=remote, text=True).splitlines()
        self.assertEqual(log[:2], ["vit: instagram posted", "vit: instagram publishing"])

    def test_a_run_with_an_old_copy_does_not_post_again(self):
        remote = self.dir.parent / (self.dir.name + "-remote.git"); subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True); self.addCleanup(shutil.rmtree, remote)
        self.queue(); g = lambda *a: subprocess.run(["git", *a], cwd=self.dir, check=True, capture_output=True)
        g("init", "-q", "-b", "main"); g("config", "user.name", "a"); g("config", "user.email", "a@b"); g("remote", "add", "origin", str(remote)); g("add", "-A"); g("commit", "-qm", "x"); g("push", "-q", "origin", "main")
        self.env.update(GITHUB_ACTIONS="true", GITHUB_REF_NAME="main"); self.assertEqual(self.run_it("publish").returncode, 0)
        g("reset", "-q", "--hard", "HEAD~2")  # the copy a waiting run was given
        done = self.run_it("publish", "--look-ahead", "1"); self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(subprocess.check_output(["git", "log", "--format=%s", "main"], cwd=remote, text=True).count("instagram posted"), 1)


if __name__ == "__main__": unittest.main()
