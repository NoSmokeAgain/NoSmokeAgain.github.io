#!/usr/bin/env python3
"""快樂小狗 HappyDog site builder.

Drop a folder with an index.html at the repo root (optionally a game.json) and run this.
It fills in game.json, injects share meta, makes thumbnail + share image, and rebuilds
the home feed, sitemap, robots.txt and 404 page.
"""
import os, re, json, html, hashlib, datetime, sys, base64, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from feed_svg import feed_svg, hero_svg

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONF = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
BASE = os.environ.get("SITE_BASE", CONF["base"]).rstrip("/")
BRAND = CONF["brand"]
TZ = datetime.timezone(datetime.timedelta(hours=8))
SKIP = {"assets", "tools", ".github", "redirects", "node_modules", "youkong", "chip-screener", "supabase", "cvs", "threads-debate", "movie-rank", "beauty", "next-stop", "zodiac-rank", "pet-rank", "run-taichung", "fear-index", "chef", "gsat"}
M0, M1 = "<!--site:meta-->", "<!--/site:meta-->"
ICON = '<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">'  # 圖檔由 tools/make_icons.py 產生
SKEL = '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>'

def now(): return datetime.datetime.now(TZ).replace(microsecond=0)

def games_dirs():
    for d in sorted(ROOT.iterdir()):
        if d.is_dir() and d.name not in SKIP and not d.name.startswith(".") and (d / "index.html").exists():
            yield d

def meta_block(slug, g):
    url = f"{BASE}/{slug}/"
    t = html.escape(g["title"]); ds = html.escape(g["desc"])
    return (f'{M0}\n<meta name="description" content="{ds}">\n<link rel="canonical" href="{url}">\n{ICON}\n'
            f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{BRAND}">\n'
            f'<meta property="og:title" content="{t}｜{BRAND}">\n<meta property="og:description" content="{ds}">\n'
            f'<meta property="og:url" content="{url}">\n<meta property="og:image" content="{url}og.png">\n'
            f'<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n{M1}')

def normalize(path, slug, g):
    s = path.read_text(encoding="utf-8")
    if M0 in s:
        s = re.sub(re.escape(M0) + r".*?" + re.escape(M1), lambda m: meta_block(slug, g), s, flags=re.S)
    else:
        s = re.sub(r'<meta\s+(property|name)="(og:[^"]+|twitter:[^"]+|description)"[^>]*>\s*', "", s)
        s = re.sub(r'<link\s+rel="canonical"[^>]*>\s*', "", s)
        s = re.sub(r'<meta name="claude:viewport-fit-sides"[^>]*>\s*', "", s)
        if re.match(r"\s*<!doctype", s, re.I):
            if re.search(r"<meta\s+charset", s, re.I):
                s = re.sub(r"(<meta\s+charset[^>]*>)", lambda m: m.group(1) + "\n" + meta_block(slug, g), s, count=1, flags=re.I)
            else:
                s = re.sub(r"(<head[^>]*>)", lambda m: m.group(1) + '\n<meta charset="utf-8">\n' + meta_block(slug, g), s, count=1, flags=re.I)
        else:  # artifact-style fragment: wrap it in a full document
            i = s.lower().find("</style>"); cut = i + 8 if i >= 0 else 0
            s = ('<!doctype html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
                 '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'
                 + meta_block(slug, g) + "\n" + SKEL + "\n" + s[:cut] + "\n</head>\n<body>\n" + s[cut:] + "\n</body>\n</html>\n")
    path.write_text(s, encoding="utf-8")
    return s

def read_title_desc(s):
    t = re.search(r"<title>([^<]*)</title>", s)
    t = (t.group(1) if t else "新遊戲").split("｜")[0].strip()
    d = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', s)
    return t, (d.group(1) if d else "")

def load_games():
    out = []
    for d in games_dirs():
        slug = d.name; gj = d / "game.json"; idx = d / "index.html"
        raw = idx.read_text(encoding="utf-8")
        g = json.loads(gj.read_text(encoding="utf-8")) if gj.exists() else {}
        t, ds = read_title_desc(raw)
        g.setdefault("title", t); g.setdefault("desc", ds or f"點開就能玩的{t}")
        g.setdefault("cat", "新作"); g.setdefault("date", now().isoformat())
        s = normalize(idx, slug, g)
        h = hashlib.sha1(s.encode()).hexdigest()[:12]
        g["_dirty"] = g.get("hash") != h or not (ROOT / "assets/thumbs" / f"{slug}.jpg").exists() or not (d / "og.png").exists()
        g["hash"] = h; g["slug"] = slug
        gj.write_text(json.dumps({k: v for k, v in g.items() if not k.startswith("_") and k != "slug"}, ensure_ascii=False, indent=1), encoding="utf-8")
        out.append(g)
    out.sort(key=lambda g: g["date"], reverse=True)
    return out

def make_images(games):
    todo = [g for g in games if g["_dirty"]]
    if not todo: return
    from playwright.sync_api import sync_playwright
    from PIL import Image
    (ROOT / "assets/thumbs").mkdir(parents=True, exist_ok=True)
    tmp = ROOT / "assets/.shot.png"
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for g in todo:
            p = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            try:
                p.goto((ROOT / g["slug"] / "index.html").as_uri(), timeout=30000)
            except Exception as e:
                print("warn", g["slug"], e)
            p.wait_for_timeout(2600); p.screenshot(path=str(tmp)); p.close()
            im = Image.open(tmp).convert("RGB")
            im.crop((0, 0, 780, 1200)).resize((390, 600), Image.LANCZOS).save(ROOT / "assets/thumbs" / f"{g['slug']}.jpg", quality=80, optimize=True, progressive=True)
            shot = "data:image/png;base64," + base64.b64encode(tmp.read_bytes()).decode()
            fs = 84 if len(g["title"]) <= 6 else 62
            q = b.new_page(viewport={"width": 1200, "height": 630})
            q.set_content(OG_TPL.replace("{{SHOT}}", shot).replace("{{TITLE}}", html.escape(g["title"])).replace("{{DESC}}", html.escape(g["desc"])).replace("{{FS}}", str(fs)).replace("{{BRAND}}", BRAND))
            q.wait_for_timeout(150); q.screenshot(path=str(ROOT / g["slug"] / "og.png")); q.close()
            print("images", g["slug"])
        b.close()
    tmp.unlink(missing_ok=True)

OG_TPL = """<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;width:1200px;height:630px;overflow:hidden;font-family:"Noto Sans CJK TC","Noto Sans TC",sans-serif;background:#fff;position:relative;color:#111}
.l{position:absolute;left:72px;top:0;bottom:0;width:560px;display:flex;flex-direction:column;justify-content:center;gap:18px}
.br{display:flex;align-items:center;gap:12px;font-weight:900;font-size:26px}.br i{width:46px;height:46px;border-radius:50%;background:#111;color:#fff;font-style:normal;display:grid;place-items:center;font-size:26px}
h1{margin:0;font-weight:900;font-size:{{FS}}px;line-height:1.15}p{margin:0;font-size:30px;color:#666;line-height:1.5}
.cta{align-self:flex-start;border:2px solid #111;font-weight:900;font-size:24px;padding:10px 22px;border-radius:999px}
.ph{position:absolute;right:110px;top:36px;width:300px;height:620px;border-radius:44px;background:#111;padding:12px;box-sizing:border-box;transform:rotate(5deg);box-shadow:0 30px 60px rgba(0,0,0,.25)}
.ph div{width:100%;height:100%;border-radius:34px;overflow:hidden}.ph img{width:100%;display:block}
</style></head><body><div class="l"><div class="br"><i>3</i>{{BRAND}}</div><h1>{{TITLE}}</h1><p>{{DESC}}</p><div class="cta">點開就能玩 →</div></div>
<div class="ph"><div><img src="{{SHOT}}"></div></div></body></html>"""

SHARE_SVG = '<svg viewBox="0 0 24 24"><path d="M21 3L10 14M21 3l-7 18-4-7-7-4z"/></svg>'

SECS = [  # 首頁三大區：key, 標題, 英文小字, 一句話, 卡片按鈕字
    ("game", "小遊戲", "GAMES", "點開就能玩，每個三分鐘，玩完會想傳給朋友。", "開始玩 ▶"),
    ("invest", "台股工具", "STOCK TOOLS", "每天收盤後自動更新：籌碼、ETF、點位，免費看。", "打開 ▶"),
    ("life", "生活指南", "CITY GUIDE", "米其林、跑點、週年慶，還有每週 Threads 話題榜。", "去看看 ▶"),
]

def sec_of(g):
    """game.json 可寫 "sec" 指定區塊；沒寫就用分類判斷：台股→台股工具、實用→生活指南、其他→小遊戲"""
    return g.get("sec") or {"台股": "invest", "實用": "life"}.get(g["cat"], "game")

def card(i, g, hot, go="開始玩 ▶"):
    e = lambda x: html.escape(x, quote=True)
    sl, t, ds, c, d = g["slug"], e(g["title"]), e(g["desc"]), e(g["cat"]), g["date"]
    p = g.get("path", sl)  # game.json 可寫 "path"＝實際網址（例如遊戲放在別的 repo），縮圖仍用資料夾名
    return (f'<article class="card{" hot" if hot else ""}" data-cat="{c}" data-q="{t} {ds} {c}">'
            f'<div class="th"><img src="./assets/thumbs/{sl}.jpg" alt="{t} 畫面" width="390" height="600"{"" if i < 4 else " loading=\"lazy\""}>'
            f'<span class="no">#{i + 1:02d}</span></div>'
            f'<div class="bd"><span class="cat">// {c}</span><h3><a href="./{p}/">{t}</a></h3><p>{ds}</p>'
            f'<div class="ft"><span class="go">{go}</span><time datetime="{d}">{d[:10].replace("-", ".")}</time>'
            f'<button class="sh" type="button" data-s="{p}" aria-label="分享 {t}">{SHARE_SVG}</button></div></div></article>')

def sections(shown):
    out, counts = [], {}
    for key, name, en, lead, go in SECS:
        items = [g for g in shown if sec_of(g) == key]
        counts[key] = len(items)
        if not items: continue
        sub = ""
        if key == "game":
            cats = ["全部"] + list(dict.fromkeys(g["cat"] for g in items))
            sub = '<div class="subtabs" role="tablist" aria-label="遊戲分類">' + "".join(
                f'<button class="tab" role="tab" type="button" aria-selected="{str(c == "全部").lower()}" data-c="{html.escape(c)}">{html.escape(c)}</button>' for c in cats) + "</div>"
        cards = "\n".join(card(i, g, key == "game" and i == 0, go) for i, g in enumerate(items))
        out.append(f'<section class="zone" id="{key}" data-sec="{key}" aria-labelledby="h-{key}">'
                   f'<div class="zh"><div><div class="sec">{en}</div><h2 id="h-{key}">{name}<small>{len(items)}</small></h2><p>{lead}</p></div>{sub}</div>'
                   f'<div class="cards">\n{cards}\n</div></section>')
    return "\n".join(out), counts

def write_home(games):
    have = {g["slug"] for g in games}
    for n in sorted(SKIP):  # 自己有建置流程的資料夾（如籌碼選股），放 game.json 也會上首頁，但不改它的頁面
        gj = ROOT / n / "game.json"
        if n not in have and gj.exists():
            g = json.loads(gj.read_text(encoding="utf-8")); g["slug"] = n; games.append(g)
    games.sort(key=lambda g: g["date"], reverse=True)
    shown = [g for g in games if not g.get("hidden")]  # game.json 寫 "hidden": true＝下架，不上首頁與 sitemap
    data = [{**{k: g[k] for k in ("title", "desc", "cat", "date")}, "slug": g.get("path", g["slug"])} for g in shown]
    zones, counts = sections(shown)
    secnav = "".join(f'<a class="jump" href="#{k}">{n}<i>{counts[k]}</i></a>' for k, n, *_ in SECS if counts.get(k))
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": f"{BASE}/#website", "url": f"{BASE}/", "name": BRAND, "alternateName": CONF.get("alt_names", []) + [CONF["domain"]], "inLanguage": "zh-Hant"},
        {"@type": "ItemList", "name": f"{BRAND} 內容列表", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{BASE}/{g.get('path', g['slug'])}/", "name": g["title"]} for i, g in enumerate(shown)]}]}
    t = (ROOT / "tools/home.tpl.html").read_text(encoding="utf-8")
    t = (t.replace("{{BASE}}", BASE).replace("{{ICONS}}", ICON).replace("{{BRAND}}", BRAND).replace("{{COUNT}}", str(len(shown)))
          .replace("{{N_GAME}}", str(counts.get("game", 0))).replace("{{N_INVEST}}", str(counts.get("invest", 0))).replace("{{N_LIFE}}", str(counts.get("life", 0)))
          .replace("{{SECNAV}}", secnav).replace("{{ZONES}}", zones).replace("{{FEED_SVG}}", feed_svg()).replace("{{HERO_SVG}}", hero_svg()).replace("{{DONATE}}", html.escape(CONF.get("donate", ""), quote=True))
          .replace("{{JSONLD}}", json.dumps(ld, ensure_ascii=False).replace("</", "<\\/"))
          .replace("{{GAMES}}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
    (ROOT / "index.html").write_text(t, encoding="utf-8")
    (ROOT / "site.webmanifest").write_text(json.dumps({"name": BRAND, "short_name": CONF.get("short_name", BRAND), "start_url": "/", "display": "standalone",
        "background_color": "#0a0614", "theme_color": "#0a0614", "icons": [
            {"src": "/assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/assets/icon-512.png", "sizes": "512x512", "type": "image/png"},
            {"src": "/assets/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]}, ensure_ascii=False, indent=1), encoding="utf-8")
    today = now().date().isoformat()
    urls = [(f"{BASE}/", today)] + [(f"{BASE}/{g.get('path', g['slug'])}/", g.get("updated", g["date"])[:10]) for g in shown]  # game.json 可寫 "updated"＝內容更新日，只影響 sitemap，不影響首頁排序
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\nSitemap: {BASE}/youkong/sitemap.xml\nSitemap: {BASE}/chip-screener/sitemap.xml\nSitemap: {BASE}/michelin/sitemap.xml\nSitemap: {BASE}/michelin-kh/sitemap.xml\nSitemap: {BASE}/michelin-tn/sitemap.xml\nSitemap: {BASE}/michelin-hc/sitemap.xml\nSitemap: {BASE}/michelin-ntp/sitemap.xml\nSitemap: {BASE}/michelin-tp/sitemap.xml\nSitemap: {BASE}/run/sitemap.xml\nSitemap: {BASE}/etf-top10/sitemap.xml\nSitemap: {BASE}/cvs/sitemap.xml\nSitemap: {BASE}/threads-debate/sitemap.xml\nSitemap: {BASE}/movie-rank/sitemap.xml\nSitemap: {BASE}/beauty/sitemap.xml\nSitemap: {BASE}/next-stop/sitemap.xml\nSitemap: {BASE}/zodiac-rank/sitemap.xml\nSitemap: {BASE}/pet-rank/sitemap.xml\nSitemap: {BASE}/fear-index/sitemap.xml\nSitemap: {BASE}/mbti/sitemap.xml\nSitemap: {BASE}/gsat/sitemap.xml\n", encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    if CONF.get("domain"): (ROOT / "CNAME").write_text(CONF["domain"] + "\n", encoding="utf-8")

def home_only():
    """只重做首頁／sitemap，不動各遊戲頁、不重拍縮圖：python tools/build_site.py --home"""
    out = []
    for d in games_dirs():
        gj = d / "game.json"
        if gj.exists():
            g = json.loads(gj.read_text(encoding="utf-8")); g["slug"] = d.name; out.append(g)
    out.sort(key=lambda g: g["date"], reverse=True)
    return out

if __name__ == "__main__":
    if "--home" in sys.argv:
        games = home_only()
    else:
        games = load_games()
        make_images(games)
    write_home(games)
    print(f"{len(games)} games, base={BASE}")

# 全站 GA／GTM 代碼
import subprocess as _sp, sys as _sys
if __name__ == "__main__":
    _sp.run([_sys.executable, str(pathlib.Path(__file__).with_name("add_analytics.py"))] + (["index.html"] if "--home" in _sys.argv else []), cwd=ROOT)
