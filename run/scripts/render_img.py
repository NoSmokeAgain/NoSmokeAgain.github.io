"""用 run/index.html 自己的畫法輸出地形縮圖 run/img/<id>.webp，以及分享圖 og-<頁>.jpg、og.png、首頁縮圖。
只補缺的；全部重畫加 --all。先跑 build_seo.py。"""
import base64, io, json, re, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parent.parent; ROOT = APP.parent
IMG = APP / "img"; IMG.mkdir(exist_ok=True)
ALL = "--all" in sys.argv
CITY = json.loads((APP / "data/city.json").read_text(encoding="utf-8"))
THEMES = {"track": ("操場", "track"), "lake": ("環湖路線", "lake"), "long": ("長距離路線", "long"), "hill": ("練坡地點", "hill"), "trail": ("越野步道", "trail"), "park": ("跑步公園", "park")}

OG = """<!doctype html><meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;width:1200px;height:630px;background:#0a0b0d;color:#f3f4f6;font-family:"Noto Sans CJK TC","Noto Sans TC",sans-serif;position:relative;overflow:hidden}
.t{position:absolute;right:-30px;bottom:-20px;width:800px;opacity:.95}.m{position:absolute;right:44px;top:34px;width:150px}.m path{fill:#2a2f35;stroke:#0a0b0d;stroke-width:1.6}.m [aria-pressed=true] path{fill:#ff6a2b}
.l{position:absolute;left:64px;top:64px}h1{font-size:%FS%px;line-height:1.15;font-weight:900;margin:0;white-space:pre-line}p{font-size:30px;color:#c3c8ce;margin:22px 0 0;white-space:pre-line;line-height:1.55}.b{position:absolute;left:64px;bottom:52px;font-size:26px;font-weight:700;color:#ff6a2b}</style>
<img class=t src="%IMG%"><div class=m>%MAP%</div><div class=l><h1>%T%</h1><p>%P%</p></div><div class=b>happydog.tw/run</div>"""

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1280, "height": 900})
    p.route(re.compile("^https?://"), lambda r: r.abort())
    p.goto((APP / "index.html").as_uri()); p.wait_for_timeout(400)
    spots = p.evaluate("SPOTS.map(s=>({id:s.id,n:s.n,city:s.city,cat:s.cat}))")
    svg = p.evaluate("document.querySelector('#twmap').innerHTML")
    p.evaluate("""()=>{const c=document.createElement('canvas');c.id='x';c.style.cssText='position:fixed;left:0;top:0;width:640px;height:360px';document.body.append(c)}""")
    def shot(i):
        u = p.evaluate("id=>{const c=document.getElementById('x');c.width=1;drawTerrain(c,SPOTS.find(s=>s.id===id),.6,false);return c.toDataURL('image/png')}", i)
        return Image.open(io.BytesIO(base64.b64decode(u.split(",")[1]))).convert("RGBA")
    for s in spots:
        f = IMG / f"{s['id']}.webp"
        if f.exists() and not ALL: continue
        im = shot(s["id"]); bg = Image.new("RGBA", im.size, "#0f1113"); bg.alpha_composite(im); bg.convert("RGB").save(f, quality=78, method=5)
    q = b.new_page(viewport={"width": 1200, "height": 630})
    def og(out, sid, title, sub, city=None, fs=76):
        if out.exists() and not ALL: return
        buf = io.BytesIO(); shot(sid).save(buf, "PNG")
        m = svg.replace('aria-pressed="true"', 'aria-pressed="false"')
        if city: m = m.replace(f'data-k="{city}" role="button" tabindex="0"', f'data-k="{city}" data-x').replace('data-x', 'data-x')
        if city: m = re.sub(rf'(data-k="{city}"[^>]*aria-pressed=)"false"', r'\1"true"', m)
        else: m = m.replace('aria-pressed="false"', 'aria-pressed="true"')
        q.set_content(OG.replace("%IMG%", "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()).replace("%MAP%", m).replace("%T%", title).replace("%P%", sub).replace("%FS%", str(fs)))
        q.wait_for_timeout(120); q.screenshot(path=str(out), **({"type": "jpeg", "quality": 84} if out.suffix == ".jpg" else {}))
    for k, n, slug, *_ in CITY:
        g = [s for s in spots if s["city"] == k]; hero = next((s for s in g if "track" not in s["cat"]), g[0])
        og(IMG / f"og-{slug}.jpg", hero["id"], f"{n}\n跑步地點 {len(g)} 個", "\n".join(s["n"] for s in g[:3]), k)
    for slug, (t, c) in THEMES.items():
        g = [s for s in spots if c in s["cat"]]
        og(IMG / f"og-{slug}.jpg", g[0]["id"], f"全台{t}\n{len(g)} 個", "22 縣市，距離、爬升一次看")
    if ALL or "--home" in sys.argv:
        og_f = APP / "og.png"; og_f.unlink(missing_ok=True)
        og(og_f, "sunmoon", f"全台跑點地圖\n22 縣市 {len(spots)} 個", "距離、爬升、路面、補給\n打開就能挑地方跑")
        m = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        m.route(re.compile("^https?://"), lambda r: r.abort()); m.goto((APP / "index.html").as_uri())
        m.evaluate("u=>document.querySelectorAll('img[src^=\"/run/\"]').forEach(i=>i.src=u+i.getAttribute('src'))", ROOT.as_uri()); m.wait_for_timeout(1200)
        im = Image.open(io.BytesIO(m.screenshot())).convert("RGB")
        im.crop((0, 0, 780, 1200)).resize((390, 600), Image.LANCZOS).save(ROOT / "assets/thumbs/run.jpg", quality=80, progressive=True)
    b.close()
print(len(list(IMG.glob("*"))), "張")
