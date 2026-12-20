"""
全台跑點地圖建置（/run/）。改了資料就重跑：
  python run/scripts/build_seo.py          # 頁面、sitemap、舊網址轉址
  python run/scripts/render_img.py         # 新增跑點或縣市才需要：地形縮圖、分享圖
資料：
- run/index.html 的 SPOTS、SP2（台中、台北、高雄）
- run/data/sp3.js（其餘 19 縣市）、run/data/src.json（來源）、run/data/city.json（縣市名稱、網址、介紹）
產出：
- run/index.html 標記內的資料、地圖、JSON-LD、總覽
- run/<縣市>/index.html（22 頁）、run/<主題>/index.html（6 頁）、run/sitemap.xml
- run-taichung/ 舊網址轉址到 /run/
"""
import datetime, html, json, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote

APP = Path(__file__).resolve().parent.parent
ROOT = APP.parent
MAIN = APP / "index.html"
SITE = "https://happydog.tw"
BASE = f"{SITE}/run"
BRAND = "快樂小狗 HappyDog"
APPN = "全台跑點地圖"
YEAR = "2026"
TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date().isoformat()
e = html.escape
D = APP / "data"
CITY = {c[0]: dict(zip(("k", "n", "slug", "reg", "full", "intro"), c)) for c in json.loads((D / "city.json").read_text(encoding="utf-8"))}
SRC = json.loads((D / "src.json").read_text(encoding="utf-8"))
MAP = json.loads((D / "map.json").read_text(encoding="utf-8"))["paths"]
REGS = list(dict.fromkeys(c["reg"] for c in CITY.values()))


def put(s, a, b, content):
    assert a in s and b in s, f"index.html 缺少標記 {a}"
    i = s.index(a) + len(a)
    return s[:i] + content + s[s.index(b, i):]


# ---------- 地圖 ----------
def twmap(cur=None, link=False):
    order = sorted(CITY.values(), key=lambda c: c["n"] in ("台北", "基隆", "新竹市", "嘉義市"))  # 小的疊上面才點得到
    g = []
    for c in order:
        m = MAP[c["full"].replace("臺", "台")]
        small = c["n"] in ("基隆", "新竹市", "嘉義市", "馬祖", "金門", "澎湖")
        hit = f'<circle cx="{m["c"][0]}" cy="{m["c"][1]}" r="{34 if c["reg"] == "離島" else 11}" fill="transparent"/>' if small else ""
        body = f'<title>{c["n"]}</title><path d="{m["d"]}"/>{hit}'
        if link:
            g.append(f'<a href="/run/{c["slug"]}/" data-k="{c["k"]}" aria-label="{c["n"]}跑點"{" class=on" if c["k"] == cur else ""}>{body}</a>')
        else:
            g.append(f'<g data-k="{c["k"]}" role="button" tabindex="0" aria-label="{c["n"]}" aria-pressed="false">{body}</g>')
    return f'<svg viewBox="6 0 436 600" role="group" aria-label="台灣縣市地圖">{"".join(g)}</svg>'


# ---------- 資料塞進主頁 ----------
s = MAIN.read_text(encoding="utf-8")
s = put(s, "/*sp3*/", "/*/sp3*/", "\n" + (D / "sp3.js").read_text(encoding="utf-8").strip() + "\n")
s = put(s, "/*cities*/", "/*/cities*/", json.dumps([[c["k"], c["n"], c["slug"], c["reg"]] for c in CITY.values()], ensure_ascii=False))
s = put(s, "<!--map-->", "<!--/map-->", twmap())
MAIN.write_text(s, encoding="utf-8")

JS = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf('const SPOTS=['),b=s.indexOf('/*spots-end*/');
process.stdout.write((0,eval)(s.slice(a,b)+';JSON.stringify(SPOTS.map(x=>{const o={...x};delete o.route;delete o.terr;delete o.water;delete o.gv;return o}))'));
"""
SP = json.loads(subprocess.check_output(["node", "-e", JS, str(MAIN)]))
ids = [x["id"] for x in SP]
assert len(ids) == len(set(ids)), "跑點 id 重複"
for x in SP:
    assert x["city"] in CITY, x["id"]
    assert not x.get("src") or x["src"] in SRC, x["id"]
BY = {c: [x for x in SP if x["city"] == c] for c in CITY}
N = len(SP)


def maps(q): return "https://www.google.com/maps/search/?api=1&query=" + quote(q)
def dist(x): return "自訂" if x["dist"] is None else ("約 " if x.get("distEst") else "") + f'{x["dist"]} km'
def gain(x): return "" if x["gain"] is None else ("約 " if x.get("gainEst") else "") + f'{x["gain"]} m'
def km(x): return float(x["dist"]) if x["dist"] else 0


def note(x):
    t = x["distNote"]
    return f'{t} {x["dist"]} km' if x.get("distEst") and x["dist"] and t.endswith("約") else t


THEMES = {
    "track": ("track", "操場", "全台操場跑步地點", "練間歇、測速度用的標準操場。多數有校隊、比賽借用，去之前先看場館公告。"),
    "lake": ("lake", "環湖", "全台環湖跑步路線", "環湖最大的好處是不用折返，圈數也好算。從一公里多的都市小湖到 29 公里的日月潭都有。"),
    "long": ("long", "長距離", "全台長距離跑步路線", "練 LSD、備戰半馬和全馬用的路線：少紅燈、能連續跑。補給少的地方有註明，水自己帶。"),
    "hill": ("hill", "練坡", "全台練坡跑步地點", "柏油長坡、校園緩坡、登山步道都算。第一次練坡先挑 5 公里以內的，下坡別衝。"),
    "trail": ("trail", "越野", "全台越野跑入門步道", "離市區近、適合第一次跑山的步道。下過雨先別去，石階和土徑都會滑。"),
    "park": ("park", "公園", "全台適合跑步的公園", "公園繞圈最適合新手和恢復日：沒有車、廁所近、累了隨時能停。"),
}


def place_ld(x):
    c = CITY[x["city"]]
    return {"@type": "SportsActivityLocation", "name": x["n"], "description": x["tip"], "url": f'{BASE}/{c["slug"]}/#{x["id"]}',
            "image": f'{BASE}/img/{x["id"]}.webp',
            "address": {"@type": "PostalAddress", "addressRegion": c["full"], "addressLocality": x["area"], "addressCountry": "TW"}, "hasMap": maps(x["q"])}


def ld(objs): return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objs}, ensure_ascii=False).replace("</", "<\\/") + "</script>"
def crumbs(items): return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}
def item_list(name, g): return {"@type": "ItemList", "name": name, "numberOfItems": len(g), "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": place_ld(x)} for i, x in enumerate(g)]}


def card(x):
    src = SRC.get(x.get("src") or "")
    meta = "・".join(filter(None, [x["area"], x["type"]]))
    nums = f'<b>{e(dist(x))}</b>' + (f'<span>爬升 {e(gain(x))}</span>' if gain(x) else "") + f'<span class="rn" data-runners="{x["id"]}"></span>'
    return (f'<article class="rs" id="{x["id"]}"><img src="/run/img/{x["id"]}.webp" alt="{e(x["n"])}跑步路線地形示意圖" width="640" height="360" loading="lazy">'
            f'<h2>{e(x["n"])}</h2><p class="rm">{e(meta)}</p><p class="nums">{nums}</p><p class="tip">{e(x["tip"])}</p><div class="lg" data-log="{x["id"]}"></div>'
            f'<dl><dt>距離</dt><dd>{e(note(x))}</dd><dt>路面</dt><dd>{e(x["surface"])}</dd><dt>時段</dt><dd>{e(x["time"])}</dd>'
            f'<dt>補給</dt><dd>{e(x["supply"])}</dd><dt>適合</dt><dd>{e("、".join(x["workout"]))}</dd></dl>'
            f'<p class="lk"><a href="{e(maps(x["q"]))}" target="_blank" rel="noopener">Google 地圖導航</a>'
            f'<a href="/run/#{CITY[x["city"]]["slug"]}/{x["id"]}">看立體地形</a></p>'
            + (f'<p class="src">資料：<a href="{e(src[1])}" target="_blank" rel="noopener">{e(src[0])}</a></p>' if src else "") + "</article>")


def links(x): return f'<a href="/run/{CITY[x["city"]]["slug"]}/#{x["id"]}">{e(x["n"])}</a>'


def qa(cn, g):
    """依這個縣市的資料組出問答，沒有對應跑點就不出"""
    out = []
    has = lambda k: [x for x in g if k in x["cat"]]
    names = lambda l: "、".join(f'{links(x)}（{e(dist(x))}）' if x["dist"] else links(x) for x in l[:4])
    loops = [x for x in g if x["dist"] and "track" not in x["cat"]]
    if loops: out.append((f"{cn}有哪些跑步路線？", f"有固定距離、可以照著跑的：{names(loops)}。每條路線的距離、爬升和路面都在上面表格。"))
    easy = sorted([x for x in g if "flat" in x["cat"] and "track" not in x["cat"] and km(x) <= 6], key=lambda x: km(x) or 9)
    if easy: out.append((f"{cn}新手跑步去哪裡？", f"先挑平的、短的：{names(easy)}。"))
    if has("long"): out.append((f"{cn}練長距離、LSD 去哪裡？", f"{names(sorted(has('long'), key=lambda x: -km(x)))}。"))
    if has("hill"): out.append((f"{cn}練坡去哪裡？", f"{names(has('hill'))}。"))
    if has("track"): out.append((f"{cn}哪裡有操場可以跑？", f"{names(has('track'))}。開放時段看場館公告。"))
    night = [x for x in g if re.search("夜跑", "".join(x["workout"]) + x["type"] + x["time"])]
    if night: out.append((f"{cn}晚上夜跑去哪裡？", f"{names(night)}。"))
    return "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in out)


GTM = """<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->"""
VARS = re.search(r":root\{[^}]*--bg[^}]*\}", s).group(0)


def shell(slug, title, desc, crumb, graph, body):
    url = f"{BASE}/{slug}/"
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
{GTM}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="website"><meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}/img/og-{slug}.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<style>{VARS}</style>
<link rel="stylesheet" href="/run/pages.css">
{ld([{"@type": "CollectionPage", "@id": url, "url": url, "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": "{{DATE}}", "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}}, crumbs([(BRAND, SITE + "/"), (APPN, BASE + "/"), (crumb, url)])] + graph)}
</head>
<body>
<div class="wrap pg">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/run/">{APPN}</a> › {e(crumb)}</p>
{body}
<p class="foot">更新：{{{{DATE}}}}。標「約」的是估算或各家資料取整；「自訂」是沒有固定里程、自己抓圈數的地方。地形圖是示意，不是 GPS 軌跡。出發前請確認開放時間與路況。</p>
</div>
</body>
</html>
"""


URLS = []


def save(path, url, page):
    """內容沒變就沿用舊日期，sitemap 的 lastmod 才有意義"""
    day = TODAY
    if path.exists():
        old = path.read_text(encoding="utf-8")
        m = re.search(r'"dateModified": "(\d{4}-\d\d-\d\d)"', old)
        if m and page.replace("{{DATE}}", m.group(1)) == old: day = m.group(1)
    path.parent.mkdir(exist_ok=True)
    path.write_text(page.replace("{{DATE}}", day), encoding="utf-8")
    URLS.append((url, day))


def city_nav(cur=None):
    return "".join(f'<p class="nv"><b>{r}</b>' + "".join(
        f'<a href="/run/{c["slug"]}/"{" aria-current=page" if c["k"] == cur else ""}>{c["n"]}</a>' for c in CITY.values() if c["reg"] == r) + "</p>" for r in REGS)


def theme_nav(cur=None):
    return '<p class="nv">' + "".join(f'<a href="/run/{k}/"{" aria-current=page" if k == cur else ""}>{t[1]} {sum(1 for x in SP if t[0] in x["cat"])}</a>' for k, t in THEMES.items()) + "</p>"


# ---------- 主頁 ----------
sys.path.insert(0, str(ROOT / "tools"))
from build_site import meta_block, M0, M1  # noqa: E402
gj = APP / "game.json"
g = json.loads(gj.read_text(encoding="utf-8"))
g.update(title=f"{YEAR} 全台跑點地圖", desc=f"全台 22 縣市 {N} 個跑步地點推薦：公園、環湖、河濱、操場、練坡、越野，距離、爬升、路面、補給一次看。")
s = put(s, M0, M1, meta_block("run", g)[len(M0):-len(M1)])
body = [f'<link rel="stylesheet" href="/run/pages.css"><section class="seo"><h2>全台 {N} 個跑步地點，依類型找</h2>', theme_nav()]
for r in REGS:
    body.append(f"<h2>{r}跑步地點</h2><div class=\"hub\">")
    for c in CITY.values():
        if c["reg"] == r:
            body.append(f'<div><h3><a href="/run/{c["slug"]}/">{c["n"]}跑步地點</a></h3><ul>' + "".join(f"<li>{links(x)}<span>{e(dist(x))}</span></li>" for x in BY[c["k"]]) + "</ul></div>")
    body.append("</div>")
body.append("</section>")
s = put(s, "<!--seo:section-->", "<!--/seo:section-->", "".join(body))
title = re.search("<title>(.*?)</title>", s).group(1)
s = put(s, "<!--seo:ld-->", "<!--/seo:ld-->", ld([
    {"@type": "CollectionPage", "@id": BASE + "/", "url": BASE + "/", "name": title, "description": g["desc"], "inLanguage": "zh-Hant-TW", "dateModified": "{{DATE}}", "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
    crumbs([(BRAND, SITE + "/"), (APPN, BASE + "/")]),
    {"@type": "ItemList", "name": "全台 22 縣市跑步地點", "numberOfItems": len(CITY), "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": c["n"] + "跑步地點", "url": f'{BASE}/{c["slug"]}/'} for i, c in enumerate(CITY.values())]}]))
save(MAIN, BASE + "/", s)
g["updated"] = URLS[0][1]
gj.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")

# ---------- 縣市頁 ----------
for k, c in CITY.items():
    cn, sp = c["n"], BY[k]
    title = f"{cn}跑步路線推薦 {YEAR}｜{'、'.join(x['n'].split('（')[0] for x in sp[:2])}等 {len(sp)} 個跑步地點"
    desc = f"{cn}跑步路線、跑步地點去哪裡？{len(sp)} 個跑點：{'、'.join(x['n'] for x in sp[:5])}，整理距離、爬升、路面、適合時段和補給，附導航。"
    sib = {"hcc": "hch", "hch": "hcc", "cyc": "cyh", "cyh": "cyc", "tp": "ntp", "ntp": "tp"}.get(k)
    sibl = f' 隔壁的<a href="/run/{CITY[sib]["slug"]}/">{CITY[sib]["n"]}跑點</a>也可以一起看。' if sib else ""
    rows = "".join(f'<tr><td>{links(x).replace(f"/run/{c["slug"]}/", "")}</td><td>{e(x["type"])}</td><td>{e(dist(x))}</td><td>{e(gain(x)) or "—"}</td></tr>' for x in sp)
    body = f"""<div class="top"><div><h1>{cn}跑步路線・跑步地點推薦</h1>
<p class="lead">{e(c["intro"])}{sibl}</p>
<a class="cta" href="/run/#{c["slug"]}">開{cn}跑點地圖</a></div><div class="mini">{twmap(k, True)}</div></div>
<div class="tb"><table><thead><tr><th>跑點</th><th>類型</th><th>距離</th><th>爬升</th></tr></thead><tbody>{rows}</tbody></table></div>
<div class="rsg">{"".join(card(x) for x in sp)}</div>
<section class="qa"><h2>{cn}跑步常見問題</h2>{qa(cn, sp)}</section>
<p><a class="mine" href="/run/my/">我的跑點紀錄</a></p>
<section><h2>其他縣市</h2>{city_nav(k)}<h2>依類型找</h2>{theme_nav()}</section>
<script src="/run/log.js" defer></script>"""
    save(APP / c["slug"] / "index.html", f'{BASE}/{c["slug"]}/', shell(c["slug"], title, desc, cn, [item_list(f"{cn}跑步地點", sp)], body))

# ---------- 主題頁 ----------
for slug, (cat, short, name, intro) in THEMES.items():
    sp = [x for c in CITY for x in BY[c] if cat in x["cat"]]
    title = f"{YEAR} {name} {len(sp)} 個｜22 縣市距離、爬升一次看"
    desc = f"{name}整理：{'、'.join(x['n'] for x in sp[:5])}等 {len(sp)} 個，依縣市列出距離、爬升和跑者筆記。"
    body = f'<h1>{name}</h1><p class="lead">{e(intro)}</p>{theme_nav(slug)}'
    for r in REGS:
        l = [x for x in sp if CITY[x["city"]]["reg"] == r]
        if l:
            body += f'<h2>{r}{short}</h2><div class="tb"><table class="th"><thead><tr><th>跑點</th><th>縣市</th><th>距離</th><th>爬升</th><th>筆記</th></tr></thead><tbody>' + "".join(
                f'<tr><td>{links(x)}</td><td>{CITY[x["city"]]["n"]}</td><td>{e(dist(x))}</td><td>{e(gain(x)) or "—"}</td><td>{e(x["tip"])}</td></tr>' for x in l) + "</tbody></table></div>"
    body += f"<h2>依縣市找</h2>{city_nav()}"
    save(APP / slug / "index.html", f"{BASE}/{slug}/", shell(slug, title, desc, short, [{"@type": "ItemList", "name": name, "numberOfItems": len(sp), "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": x["n"], "url": f'{BASE}/{CITY[x["city"]]["slug"]}/#{x["id"]}'} for i, x in enumerate(sp)]}], body))

(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{t}</lastmod></url>\n" for u, t in URLS) + "</urlset>\n", encoding="utf-8")


# ---------- 我的紀錄（個人頁，不給搜尋引擎收錄，不進 sitemap） ----------
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
my = (D / "my.html").read_text(encoding="utf-8").replace("{{N}}", str(N)).replace("{{MAP}}", twmap(None, True)) \
    .replace("{{SPOTS}}", js({x["id"]: [x["n"], x["city"], x["cat"], x["dist"]] for x in SP})).replace("{{CITIES}}", js({k: [c["n"], c["slug"]] for k, c in CITY.items()}))
pg = shell("my", "我的跑點紀錄｜全台跑點地圖", f"記下跑過和想跑的跑點，{N} 個跑點、22 縣市，跑過的縣市會在地圖上亮起來。", "我的紀錄", [], my)
pg = pg.replace(f"{BASE}/img/og-my.jpg", f"{BASE}/og.png").replace("<head>\n", "<head>\n<script>if(location.hash.indexOf('#b=')===0){window.__b=location.hash.slice(3);history.replaceState(null,'',location.pathname)}</script>\n", 1)
pg = pg.replace('<link rel="canonical"', '<meta name="robots" content="noindex,follow">\n<link rel="canonical"', 1)
pg = re.sub(r'<p class="foot">.*?</p>', "", pg, flags=re.S).replace("{{DATE}}", TODAY)
(APP / "my").mkdir(exist_ok=True)
(APP / "my/index.html").write_text(pg, encoding="utf-8")


# ---------- 舊網址轉址 ----------
def redirect(path, to):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f'<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>全台跑點地圖</title><link rel="canonical" href="{to}"><meta http-equiv="refresh" content="0;url={to}">'
        f'<meta property="og:title" content="{YEAR} 全台跑點地圖"><meta property="og:url" content="{to}"><meta property="og:image" content="{BASE}/og.png"><meta name="twitter:card" content="summary_large_image">'
        f'<script>location.replace("{to}"+location.hash)</script></head><body><a href="{to}">全台跑點地圖搬到這裡</a></body></html>\n', encoding="utf-8")


redirect(ROOT / "run-taichung/index.html", BASE + "/")
for o in ("taipei", "taichung", "kaohsiung"): redirect(ROOT / f"run-taichung/{o}/index.html", f"{BASE}/{o}/")
redirect(ROOT / "redirects/2026runspots/index.html", BASE + "/")  # 給舊 repo 2026runspots 用
print(N, "個跑點,", len(URLS), "頁:", {CITY[c]["n"]: len(BY[c]) for c in CITY})
