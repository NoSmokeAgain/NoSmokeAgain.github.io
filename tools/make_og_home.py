#!/usr/bin/env python3
"""首頁分享圖 assets/og-home.png（1200×630，賽博霓虹風）。用法：python tools/make_og_home.py slug1 slug2 slug3"""
import sys, base64, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
slugs = sys.argv[1:4] or ["chef", "uncle-stairs", "zodiac-map"]
img = lambda s: "data:image/jpeg;base64," + base64.b64encode((ROOT / "assets/thumbs" / f"{s}.jpg").read_bytes()).decode()
park = "data:image/svg+xml;base64," + base64.b64encode((ROOT / "assets/park.svg").read_bytes()).decode()
dog = "data:image/svg+xml;base64," + base64.b64encode((ROOT / "assets/mascot.svg").read_bytes()).decode()
cards = "".join(f'<div class="c" style="--r:{r}deg;--y:{y}px"><img src="{img(s)}"></div>' for s, r, y in zip(slugs, (-8, 0, 8), (30, 0, 30)))
HTML = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;width:1200px;height:630px;overflow:hidden;position:relative;font-family:"Noto Sans CJK TC",sans-serif;background:linear-gradient(180deg,#0a0614 0%,#1d0a3a 50%,#3a0d4f 78%,#0a0614 100%);color:#fff}}
.park{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 100%}}
.shade{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(7,4,26,.8),rgba(7,4,26,.2) 60%,transparent)}}
.sun{{position:absolute;left:70px;top:150px;width:430px;height:430px;border-radius:50%;background:linear-gradient(180deg,#ffe14d,#ff7a3d 45%,#ff2bd6 80%);opacity:.8;
 -webkit-mask:linear-gradient(#000 0 52%,transparent 52%),repeating-linear-gradient(#000 0 12px,transparent 12px 18px);filter:drop-shadow(0 0 40px rgba(255,43,214,.6))}}
.grid{{position:absolute;left:-400px;right:-400px;bottom:-260px;height:520px;transform:perspective(300px) rotateX(62deg);background:linear-gradient(90deg,rgba(0,240,255,.5) 1px,transparent 1px) 0 0/56px 56px,linear-gradient(0deg,rgba(255,43,214,.6) 1px,transparent 1px) 0 0/56px 56px}}
.l{{position:absolute;left:70px;top:70px;width:600px}}
.k{{font:600 22px monospace;color:#00f0ff;letter-spacing:.3em}}
h1{{margin:14px 0 0;font-weight:900;font-style:italic;font-size:84px;line-height:1;white-space:nowrap;transform:skewX(-6deg);text-shadow:-4px 0 0 #00f0ff,4px 0 0 #ff2bd6,0 0 30px rgba(255,43,214,.7)}}
.s{{margin-top:20px;font:900 26px sans-serif;letter-spacing:.45em;color:#ffe14d;text-shadow:0 0 14px rgba(255,225,77,.7)}}
.p{{margin-top:26px;font-size:30px;font-weight:700;color:#efe6ff}}
.d{{position:absolute;left:70px;bottom:54px;font:700 26px monospace;letter-spacing:.2em;color:#fff;background:rgba(10,6,20,.75);border:2px solid #ff2bd6;padding:8px 18px;box-shadow:0 0 18px rgba(255,43,214,.6)}}
.cs{{position:absolute;right:50px;top:60px;display:flex;gap:18px}}
.c{{width:150px;height:300px;border-radius:14px;overflow:hidden;border:3px solid #ff2bd6;box-shadow:0 0 24px rgba(255,43,214,.55);transform:translateY(var(--y)) rotate(var(--r))}}
.c:nth-child(2){{border-color:#00f0ff;box-shadow:0 0 24px rgba(0,240,255,.55)}}
.dog{{position:absolute;left:420px;bottom:20px;width:270px}}
.c img{{width:100%;height:100%;object-fit:cover;object-position:top}}
</style></head><body><img class="park" src="{park}"><div class="shade"></div>
<div class="l"><div class="k">// WELCOME TO NIGHT CITY</div><h1>三分鐘遊樂場</h1><div class="s">3 MIN PLAYGROUND</div><div class="p">點開就能玩・免下載・免註冊</div></div>
<div class="cs">{cards}</div><img class="dog" src="{dog}"><div class="d">HAPPYDOG.TW</div></body></html>"""
with sync_playwright() as pw:
    b = pw.chromium.launch(); p = b.new_page(viewport={"width": 1200, "height": 630})
    p.set_content(HTML); p.wait_for_timeout(300); p.screenshot(path=str(ROOT / "assets/og-home.png")); b.close()
print("og-home ok")
