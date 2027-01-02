#!/usr/bin/env python3
"""Turns news/posts/NAME.json into finished 1080x1350 slides.   python3 news/make.py NAME [output folder]

Needs: pip install playwright pillow, and Chrome. See news/README.md for the slide types.
"""
import base64, html, io, json, pathlib, re, shutil, sys
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
THEMES = {
    "aajdekhtehai": dict(handle="@aajdekhtehai", main="#ffc533", ink="#1d1a26", hi="#d7263d", paper="#fff8e9", alt="#0f5c4d", altink="#fff8e9", althi="#ffc533", card="#ffffff", soft="#ffe7ab"),
    "itdependsok": dict(handle="@itdependsok", main="#2746d8", ink="#14183a", hi="#ff5140", paper="#f6f3ea", alt="#14183a", altink="#f6f3ea", althi="#ffd23a", card="#ffffff", soft="#dbe1ff", mainink="#ffffff", mainhi="#ffd23a"),
}


def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


def rich(text):
    """*word* is highlighted, a line break stays a line break."""
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", html.escape(str(text), quote=False)).replace("\n", "<br>")


def art(name, cls):
    return f'<img class="{cls}" src="data:image/webp;base64,{b64(HERE / "art" / (name + ".webp"))}">' if name else ""


def body(s):
    kind = s["type"]
    head = f'<h2 class="fit" data-max="{s.get("size", 92)}" data-h="{s.get("headh", 330)}">{rich(s["title"])}</h2>' if s.get("title") else ""
    note = f'<p class="note">{rich(s["note"])}</p>' if s.get("note") else ""
    if kind == "cover":
        return f'<div class="kick">{rich(s["kicker"])}</div><h1 class="fit" data-max="138" data-h="{s.get("headh", 430)}">{rich(s["title"])}</h1><p class="sub">{rich(s["sub"])}</p>{art(s.get("art"), "hero")}<div class="swipe">{rich(s.get("swipe", "Swipe"))}<svg viewBox="0 0 48 24"><path d="M2 12h40M32 3l10 9-10 9" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
    if kind == "big":
        return f'{head}<div class="num fit{" wrap" if len(s["big"]) > 16 else ""}" data-max="{s.get("numsize", 330)}" data-h="{s.get("numh", 380)}">{rich(s["big"])}</div><p class="lead">{rich(s["text"])}</p>{note}{art(s.get("art"), "side")}'
    if kind == "cards":
        rows = "".join(f'<div class="card"><b>{i}</b><div><h3>{rich(c[0])}</h3>{f"<p>{rich(c[1])}</p>" if len(c) > 1 and c[1] else ""}</div></div>' for i, c in enumerate(s["cards"], 1))
        return f'{head}<div class="cards">{rows}</div>{note}{art(s.get("art"), "side small")}'
    if kind == "bars":
        top = max(v for _, v in s["bars"])
        rows = "".join(f'<div class="bar"><span>{rich(n)}</span><strong>{v:g}{html.escape(s.get("unit", "%"))}</strong><div class="track"><i style="width:{max(3, 100 * v / top):.1f}%"></i></div></div>' for n, v in s["bars"])
        return f'{head}<div class="bars">{rows}</div>{note}{art(s.get("art"), "side small")}'
    if kind == "time":
        rows = "".join(f'<div class="step{" now" if len(c) > 2 and c[2] else ""}"><u></u><div><h3>{rich(c[0])}</h3><p>{rich(c[1])}</p></div></div>' for c in s["steps"])
        return f'{head}<div class="steps">{rows}</div>{note}{art(s.get("art"), "side small")}'
    if kind == "sides":
        cols = "".join(f'<div class="col c{i}"><h3>{rich(a)}</h3><p>{rich(t)}</p></div>' for i, (a, t) in enumerate(s["sides"]))
        return f'{head}<div class="cols{" plus" if s.get("plus") else ""}">{cols}</div>{note}{art(s.get("art"), "side small")}'
    if kind == "end":
        votes = "".join(f'<div class="vote"><b>{i}</b>{rich(v)}</div>' for i, v in enumerate(s["votes"], 1))
        return f'<h1 class="fit" data-max="118" data-h="400">{rich(s["title"])}</h1><div class="votes">{votes}</div><p class="send">{rich(s["send"])}</p>{art(s.get("art"), "hero low")}<p class="src">{rich(s["sources"])}</p>'
    raise SystemExit(f"unknown slide type {kind}")


CSS = """
@font-face{font-family:D;src:url(data:font/woff2;base64,%(d)s);font-weight:200 800}
@font-face{font-family:T;src:url(data:font/woff2;base64,%(t)s);font-weight:100 900}
*{box-sizing:border-box;margin:0}body{width:1080px;height:1350px;overflow:hidden;font-family:T,sans-serif;-webkit-font-smoothing:antialiased}
.s{position:relative;width:1080px;height:1350px;padding:190px 84px 120px;overflow:hidden;background:var(--bg);color:var(--fg)}
.s:before{content:"";position:absolute;inset:0;background-image:radial-gradient(var(--dot) 2.6px,transparent 3px);background-size:36px 36px;opacity:.5}
.s>*{position:relative}.blob{position:absolute!important;border-radius:50%%;background:var(--blob)}
.top{position:absolute!important;left:84px;right:84px;top:70px;display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:30px;letter-spacing:-.01em}
.top span:last-child{display:flex;gap:9px}.top i{width:13px;height:13px;border-radius:9px;background:var(--fg);opacity:.22}.top i.on{opacity:1;width:38px;background:var(--hl)}
h1,h2,h3,.num{font-family:D,sans-serif;font-weight:800;letter-spacing:-.035em;line-height:.98;text-wrap:balance}h1 em,h2 em,.num em,.lead em,.sub em,.note em{font-style:normal;color:var(--hl)}
.kick{display:inline-block;background:var(--fg);color:var(--bg);font-weight:800;font-size:28px;letter-spacing:.05em;padding:15px 26px;border-radius:60px;margin-bottom:38px}
.sub{font-size:42px;font-weight:600;line-height:1.25;margin-top:34px;max-width:560px;letter-spacing:-.02em;text-wrap:pretty}
.hero{position:absolute!important;right:54px;bottom:-34px;height:640px}.hero.low{height:520px;right:50px;bottom:-20px}
.swipe{position:absolute!important;left:84px;bottom:86px;display:flex;align-items:center;gap:20px;background:var(--hl);color:var(--bg);font-weight:800;font-size:38px;padding:24px 40px;border-radius:70px}.swipe svg{width:60px}
.num{color:var(--hl);margin:44px 0 30px;white-space:nowrap;letter-spacing:-.06em;line-height:.9}
.lead{font-size:48px;font-weight:600;line-height:1.28;letter-spacing:-.022em;max-width:912px;text-wrap:pretty}
.note{position:absolute!important;left:84px;bottom:84px;max-width:560px;font-size:35px;line-height:1.36;font-weight:500;opacity:.82;text-wrap:pretty}
.side{position:absolute!important;right:60px;bottom:-26px;height:470px}.side.small{height:400px}.num.wrap{white-space:normal;letter-spacing:-.04em;line-height:1.0}.hero.wide,.side.wide{right:30px;max-width:520px;height:auto}
.cards{display:flex;flex-direction:column;gap:24px;margin-top:54px}.card{display:flex;align-items:center;gap:34px;background:var(--card);color:var(--cink);border-radius:38px;padding:38px 42px;box-shadow:0 10px 0 var(--sh)}
.card b,.vote b{flex:none;width:76px;height:76px;border-radius:50%%;display:grid;place-items:center;background:var(--hl);color:#fff;font:800 42px D}
.card h3{font-size:52px;line-height:1.06}.card p,.step p,.col p{font-size:37px;line-height:1.34;font-weight:500;opacity:.78;margin-top:8px;letter-spacing:-.01em;text-wrap:pretty}
.bars{display:flex;flex-direction:column;gap:38px;margin-top:64px}.bar{display:grid;grid-template-columns:1fr auto;gap:12px 24px;align-items:end}.bar span{font-size:46px;font-weight:700;letter-spacing:-.02em}.bar strong{font:800 66px/.9 D;color:var(--hl);letter-spacing:-.04em}.track{grid-column:1/3;height:44px;border-radius:30px;background:var(--sh);overflow:hidden}.track i{display:block;height:100%%;border-radius:30px;background:var(--hl)}
.steps{margin-top:54px;display:flex;flex-direction:column;gap:42px;position:relative}.steps:before{content:"";position:absolute;left:21px;top:26px;bottom:60px;width:6px;background:var(--sh);border-radius:5px}.step{display:flex;gap:42px;position:relative}.step u{flex:none;width:48px;height:48px;border-radius:50%%;background:var(--bg);border:10px solid var(--fg);margin-top:2px}.step.now u{border-color:var(--hl);background:var(--hl)}.step h3{font-size:58px}.step.now h3{color:var(--hl)}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:34px;margin-top:56px;position:relative}.col{background:var(--card);color:var(--cink);border-radius:36px;padding:44px 38px;min-height:470px;box-shadow:0 10px 0 var(--sh)}.col h3{font-size:58px;color:var(--chl)}.col p{font-size:42px;margin-top:22px}.plus:after{content:"+";position:absolute;left:50%%;top:50%%;width:104px;height:104px;margin:-52px;border-radius:50%%;background:var(--hl);color:#fff;font:800 78px/96px D;text-align:center}
.plus .col+.col{padding-left:66px}.votes{margin-top:44px;display:flex;flex-direction:column;gap:22px;align-items:flex-start}.vote{display:flex;align-items:center;gap:24px;background:var(--card);color:var(--cink);border-radius:80px;padding:18px 44px 18px 20px;font-size:42px;font-weight:700;letter-spacing:-.02em}
.send{font-size:42px;font-weight:700;line-height:1.25;margin-top:44px;max-width:500px;letter-spacing:-.02em;text-wrap:pretty}.src{position:absolute!important;left:84px;bottom:66px;font-size:23px;line-height:1.4;opacity:.72;max-width:520px;font-weight:500}
"""
FIT = """()=>{const bad=[];document.querySelectorAll('.fit').forEach(e=>{let z=+e.dataset.max;const H=+e.dataset.h,W=912;e.style.fontSize=z+'px';while(z>40&&(e.getBoundingClientRect().height>H||e.scrollWidth>W+1)){z-=2;e.style.fontSize=z+'px'}});
const S='.top,.kick,h1,h2,.num,.lead,.sub,.cards,.bars,.steps,.cols,.votes,.send,.note,.swipe,.src'.split(',');
const T=S.flatMap(q=>[...document.querySelectorAll('.s>'+q)].map(e=>({q,b:e.getBoundingClientRect(),e,t:e.textContent.slice(0,30)})));
T.forEach(a=>{if(a.b.right>1081||a.b.left<-1||a.b.bottom>1310||a.b.top<0)bad.push('outside: '+a.t)});
for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++){const a=T[i].b,b=T[j].b;if(a.left<b.right-2&&b.left<a.right-2&&a.top<b.bottom-2&&b.top<a.bottom-2)bad.push('overlap: '+T[i].t+' / '+T[j].t)}
document.querySelectorAll('.hero,.side').forEach(m=>{const hits=()=>{const out=[],k=m.getBoundingClientRect();T.forEach(a=>{let R;if(['.cards','.cols','.votes'].includes(a.q))R=[...a.e.children].map(c=>c.getBoundingClientRect());else{const g=document.createRange();g.selectNodeContents(a.e);R=[...g.getClientRects()]}
 if(R.some(b=>Math.min(b.right,k.right)-Math.max(b.left,k.left)>16&&Math.min(b.bottom,k.bottom)-Math.max(b.top,k.top)>12))out.push('picture over: '+a.t)});return out};let h=m.getBoundingClientRect().height,o=hits();while(o.length&&h>270){h-=15;m.style.height=h+'px';o=hits()}bad.push(...o)});return bad}"""


def page(deck, i, t):
    s, n = deck["slides"][i], len(deck["slides"])
    look = s.get("look") or ("main" if s["type"] in ("cover", "end") else "paper")
    bg, fg, hl = {"main": (t["main"], t.get("mainink", t["ink"]), t.get("mainhi", t["hi"])), "paper": (t["paper"], t["ink"], t["hi"]), "alt": (t["alt"], t["altink"], t["althi"])}[look]
    light = look == "paper" or (look == "main" and "mainink" not in t)
    css = f":root{{--bg:{bg};--fg:{fg};--hl:{hl};--card:{t['card']};--cink:{t['ink']};--chl:{t['hi']};--sh:{'rgba(20,20,40,.13)' if light else 'rgba(255,255,255,.18)'};--dot:{'rgba(20,20,40,.13)' if light else 'rgba(255,255,255,.14)'};--blob:{'rgba(255,255,255,.28)' if look == 'main' else 'rgba(255,255,255,.07)' if look == 'alt' else t['soft']}}}"
    after = ".card b,.vote b,.plus:after,.swipe{color:#1d1a26!important}" if hl.lower() in ("#ffc533", "#ffd23a") else ".swipe{color:#fff!important}"
    dots = "".join(f'<i class="{"on" if k == i else ""}"></i>' for k in range(n))
    return f'<meta charset="utf-8"><style>{css}{CSS % dict(d=b64(HERE / "fonts/bricolage-grotesque-latin-wght-normal.woff2"), t=b64(HERE / "fonts/inter-latin-wght-normal.woff2"))}{after}</style><div class="s"><div class="blob" style="width:900px;height:900px;right:-260px;bottom:-330px"></div><div class="top"><span>{t["handle"]}</span><span>{dots}</span></div>{body(s)}</div>'


def main():
    deck = json.loads((HERE / "posts" / f"{sys.argv[1]}.json").read_text(encoding="utf-8"))
    out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else f"/tmp/{sys.argv[1]}"); out.mkdir(parents=True, exist_ok=True)
    chrome = next((p for p in map(shutil.which, ("google-chrome", "chromium", "chromium-browser")) if p), None)
    pics, bad = [], []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        q = b.new_page(viewport=dict(width=1080, height=1350))
        for i in range(len(deck["slides"])):
            q.set_content(page(deck, i, THEMES[deck["channel"]])); q.evaluate("document.fonts.ready"); q.wait_for_timeout(120)
            bad += [f"slide {i + 1}: {x}" for x in q.evaluate(FIT)]
            im = Image.open(io.BytesIO(q.screenshot(type="png"))).convert("RGB"); im.save(out / f"{i + 1:02d}.jpg", quality=95, subsampling=0); pics.append(im)
        b.close()
    w = 4; sheet = Image.new("RGB", (540 * w, 675 * ((len(pics) + w - 1) // w)), "#888")
    for i, im in enumerate(pics):
        sheet.paste(im.resize((540, 675)), (540 * (i % w), 675 * (i // w)))
    sheet.save(out / "preview.jpg", quality=90)
    print(f"{len(pics)} slides in {out}"); print("\n".join("FIX " + x for x in bad) or "Layout check passed")


if __name__ == "__main__":
    main()
