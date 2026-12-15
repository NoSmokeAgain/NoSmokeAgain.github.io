"""
北中高跑點地圖 SEO：
- run-taichung/index.html      標記之間塞入 JSON-LD 與純 HTML 跑點總覽（搜尋引擎不用跑 JS 就讀得到）
- run-taichung/<城市>/index.html  台北、台中、高雄各一頁純 HTML 跑點清單
- run-taichung/sitemap.xml
SPOTS 有改就重跑：python run-taichung/scripts/build_seo.py
"""
import html, json, re, subprocess, datetime
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
MAIN = APP / "index.html"
SITE = "https://happydog.tw"
BASE = f"{SITE}/run-taichung"
BRAND = "快樂小狗 HappyDog"
APPN = "北中高跑點地圖"
TODAY = datetime.date.today().isoformat()
e = html.escape
CITY = {"tp": ("台北", "taipei"), "tc": ("台中", "taichung"), "ks": ("高雄", "kaohsiung")}

JS = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf('const SPOTS=['),b=s.indexOf('SPOTS.push(...SP2);')+19;
const z=s.slice(s.indexOf('const ZONES='),s.indexOf('let city='));
process.stdout.write((0,eval)(s.slice(a,b)+z+';JSON.stringify({zones:ZONES,spots:SPOTS.map(x=>{const o={...x};delete o.route;delete o.terr;delete o.water;return o})})'));
"""
data = json.loads(subprocess.check_output(["node", "-e", JS, str(MAIN)]))
SP = data["spots"]


def maps(q): return "https://www.google.com/maps/search/?api=1&query=" + __import__("urllib.parse").parse.quote(q)


def card(s, h="h3"):
    est = lambda f: "約 " if f else ""
    return (f'<article class="rs"><{h}>{e(s["n"])}</{h}><p class="rm">{e(s["area"])}・{e(s["type"])}'
            f'・{est(s.get("distEst"))}{e(str(s["dist"]))} km・{est(s.get("gainEst"))}爬升 {s["gain"]} m</p>'
            f'<p><b>距離</b>{e(s["distNote"])}{(" " + str(s["dist"]) + " km") if s.get("distEst") else ""}</p>'
            f'<p><b>路面</b>{e(s["surface"])}</p><p><b>時段</b>{e(s["time"])}</p><p><b>補給</b>{e(s["supply"])}</p>'
            f'<p><b>適合</b>{e("、".join(s["workout"]))}</p><p>{e(s["tip"])}</p>'
            f'<a href="{e(maps(s["q"]))}" target="_blank" rel="noopener">Google 地圖導航</a></article>')


def place_ld(s, ck):
    return {"@type": "SportsActivityLocation", "name": s["n"], "description": s["tip"],
            "address": {"@type": "PostalAddress", "addressLocality": CITY[ck][0], "addressCountry": "TW"},
            "hasMap": maps(s["q"])}


CSS = """<style>
.seo{max-width:1100px;margin:28px auto 0;line-height:1.7}
.seo h2{font-size:21px;margin:24px 0 10px}.seo>p{color:var(--mute)}
.rsg{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.rs{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.rs h3,.rs h2{margin:0 0 2px;font-size:18px}.rs p{margin:3px 0;font-size:14px;color:#cfd3d8}.rs p b{color:var(--run);margin-right:8px;font-weight:700}
.rs .rm{color:var(--mute)}.rs a{display:inline-block;margin-top:6px;color:var(--run);font-weight:700}
.clinks{display:flex;gap:8px;flex-wrap:wrap;list-style:none;padding:0}
.clinks a{display:inline-block;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:6px 14px;text-decoration:none}
</style>"""


def clinks(skip=None):
    return '<ul class="clinks">' + "".join(
        f'<li><a href="/run-taichung/{CITY[c][1]}/">{CITY[c][0]}跑點 {sum(1 for s in SP if s["city"] == c)} 個</a></li>'
        for c in CITY if c != skip) + "</ul>"


def ld(objs): return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objs}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def crumbs(items): return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


# ---------- 主頁 ----------
s = MAIN.read_text(encoding="utf-8")
body = [CSS, '<section class="seo">', f'<h2>北中高 {len(SP)} 個跑步地點總覽</h2>',
        '<p>台北、台中、高雄跑者常去的公園、河濱、操場和練坡、越野路線，每個跑點都有距離、爬升、路面、建議時段和廁所補給。</p>', clinks()]
for c in CITY:
    g = [x for x in SP if x["city"] == c]
    body.append(f'<h2>{CITY[c][0]}跑步地點（{len(g)} 個）</h2><div class="rsg">' + "".join(card(x) for x in g) + "</div>")
body.append("</section>")
s_ld = ld([{"@type": "WebPage", "@id": BASE + "/", "url": BASE + "/", "name": "台北、台中、高雄跑步地點推薦｜北中高跑點地圖",
            "inLanguage": "zh-Hant-TW", "dateModified": TODAY, "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
           crumbs([(BRAND, SITE + "/"), (APPN, BASE + "/")]),
           {"@type": "ItemList", "name": "北中高跑步地點", "numberOfItems": len(SP),
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": place_ld(x, x["city"])} for i, x in enumerate(SP)]}])
for tag, content in (("ld", s_ld), ("section", "".join(body))):
    a, b = f"<!--seo:{tag}-->", f"<!--/seo:{tag}-->"
    if a not in s: raise SystemExit(f"index.html 缺少標記 {a}")
    s = re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: a + content + b, s, flags=re.S)
MAIN.write_text(s, encoding="utf-8")

# ---------- 城市頁 ----------
GTM = """<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->"""
root = re.search(r":root\{[^}]*\}", s).group(0)
urls = [(BASE + "/", TODAY)]
for c, (cn, slug) in CITY.items():
    g = [x for x in SP if x["city"] == c]
    url = f"{BASE}/{slug}/"
    types = []
    for x in g:
        if x["type"] not in types: types.append(x["type"])
    title = f"2026 {cn}跑步地點推薦 {len(g)} 個｜距離、爬升、路面、補給一次看"
    desc = f"{cn}跑者常去的 {len(g)} 個跑步地點：{'、'.join(x['n'] for x in g[:5])}等，附距離、爬升、路面、建議時段、廁所補給與導航。"
    page = f"""<!doctype html>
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
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<style>{root}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);font-size:15px;line-height:1.65}}
.wrap{{max-width:1100px;margin:0 auto;padding:22px 16px 48px}}
.crumbs{{font-size:13px;color:var(--mute)}}.crumbs a{{color:inherit}}
h1{{font-size:30px;margin:8px 0 6px}} .lead{{color:var(--mute);margin:0 0 14px}}
.cta{{display:inline-block;background:var(--run);color:#fff;font-weight:900;border-radius:999px;padding:9px 18px;text-decoration:none;margin:4px 0 10px}}
</style>
{CSS}
{ld([{"@type": "WebPage", "url": url, "name": title, "inLanguage": "zh-Hant-TW", "dateModified": TODAY},
     crumbs([(BRAND, SITE + "/"), (APPN, BASE + "/"), (cn, url)]),
     {"@type": "ItemList", "name": f"{cn}跑步地點", "numberOfItems": len(g),
      "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": place_ld(x, c)} for i, x in enumerate(g)]}])}
</head>
<body>
<div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/run-taichung/">{APPN}</a> › {cn}</p>
<h1>{cn}跑步地點推薦</h1>
<p class="lead">{cn} {len(g)} 個跑點：{e("、".join(types))}。每個都附距離、爬升、路面、建議時段和補給。</p>
<a class="cta" href="/run-taichung/#{slug}">開地圖看地形示意 →</a>
<section class="seo" style="margin-top:8px"><div class="rsg">{"".join(card(x, "h2") for x in g)}</div>
<h2>其他城市</h2>{clinks(c)}</section>
<p class="crumbs" style="margin-top:24px">距離和爬升標「約」的是估算值；出發前請確認開放時間與路況。</p>
</div>
</body>
</html>
"""
    (APP / slug).mkdir(exist_ok=True)
    (APP / slug / "index.html").write_text(page, encoding="utf-8")
    urls.append((url, TODAY))
(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{t}</lastmod></url>\n" for u, t in urls) + "</urlset>\n", encoding="utf-8")
print(f"{len(SP)} 個跑點：", {CITY[c][0]: sum(1 for x in SP if x['city'] == c) for c in CITY})
