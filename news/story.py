#!/usr/bin/env python3
"""Story teaser for a YouTube film.   python3 news/story.py COVER.jpg CHANNEL "Hook line" OUT.jpg"""
import base64, html, io, pathlib, shutil, sys
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
LOOK = {"richereventually": ("Richer Eventually", "#0e3b2e", "#f3ead2", "#f0b93a"), "thepapercrooks": ("The Paper Crooks", "#b5261e", "#fff3dc", "#ffd23a"),
        "youdlastaday": ("You'd Last a Day", "#2a1a12", "#f6e7c8", "#ff9f2e"), "theunwrittentimeline": ("The Unwritten Timeline", "#14213d", "#f4ecd8", "#fca311"),
        "mainwahatha": ("Main Waha Tha", "#3a1020", "#fdeed2", "#ffb02e"), "aajdekhtehai": ("Aaj Dekhte Hai", "#ffc533", "#1d1a26", "#d7263d"), "itdependsok": ("It Depends Ok?", "#2746d8", "#ffffff", "#ffd23a")}
cover, channel, hook, out = sys.argv[1:5]
name, bg, fg, hl = LOOK[channel]
data = lambda p: base64.b64encode(pathlib.Path(p).read_bytes()).decode()
page = f"""<meta charset=utf-8><style>@font-face{{font-family:D;src:url(data:font/woff2;base64,{data(HERE/'fonts/bricolage-grotesque-latin-wght-normal.woff2')});font-weight:200 800}}@font-face{{font-family:T;src:url(data:font/woff2;base64,{data(HERE/'fonts/inter-latin-wght-normal.woff2')});font-weight:100 900}}
*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1920px;background:{bg};color:{fg};font-family:T;overflow:hidden}}.w{{height:1920px;padding:290px 70px 330px;display:flex;flex-direction:column;justify-content:center;align-items:flex-start}}
.k{{background:{hl};color:{'#fff' if hl == '#d7263d' else '#1b1720'};font-weight:800;font-size:34px;letter-spacing:.05em;padding:18px 32px;border-radius:60px}}h1{{font:800 124px/.98 D;letter-spacing:-.04em;margin:44px 0 60px;text-wrap:balance}}
img{{width:940px;height:529px;object-fit:cover;border-radius:38px;box-shadow:0 30px 70px rgba(0,0,0,.35)}}p{{font-size:46px;font-weight:600;line-height:1.3;margin-top:60px;letter-spacing:-.02em}}b{{color:{hl if hl != '#d7263d' else '#d7263d'}}}</style>
<div class=w><div class=k>NEW FILM</div><h1>{html.escape(hook, quote=False)}</h1><img src="data:image/jpeg;base64,{data(cover)}"><p>Out now on YouTube.<br>Search <b>{html.escape(name, quote=False)}</b></p></div>"""
chrome = next((p for p in map(shutil.which, ("google-chrome", "chromium", "chromium-browser")) if p), None)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
    q = b.new_page(viewport=dict(width=1080, height=1920)); q.set_content(page); q.evaluate("document.fonts.ready"); q.wait_for_timeout(200)
    q.evaluate("()=>{const h=document.querySelector('h1');let z=124;while(h.getBoundingClientRect().height>400&&z>60){z-=3;h.style.fontSize=z+'px'}}")
    Image.open(io.BytesIO(q.screenshot(type="png"))).convert("RGB").save(out, quality=94); b.close()
