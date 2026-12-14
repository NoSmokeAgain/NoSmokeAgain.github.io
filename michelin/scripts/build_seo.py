"""
台中米其林寶典 SEO：
- michelin/index.html   在標記之間塞入靜態名單、總覽文字、常見問題、JSON-LD（JS 載入後照常互動）
- michelin/<區>/index.html  每個行政區一頁純 HTML 名單
- michelin/sitemap.xml
名單有改（index.html 裡的 STARS/BIB/SEL/INFO/PRICE）就重跑：python michelin/scripts/build_seo.py
"""
import html, json, re, subprocess, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
APP = HERE.parent
MAIN = APP / "index.html"
BASE = "https://happydog.tw/michelin"
SITE = "https://happydog.tw"
BRAND = "三分鐘遊樂場"
TODAY = datetime.date.today().isoformat()
e = html.escape

SLUG = {"中區": "central", "東區": "east", "南區": "south", "西區": "west", "北區": "north",
        "西屯區": "xitun", "南屯區": "nantun", "北屯區": "beitun", "太平區": "taiping", "大雅區": "daya",
        "沙鹿區": "shalu", "清水區": "qingshui", "東勢區": "dongshi", "新社區": "xinshe"}
DORDER = list(SLUG)
CATN = {"star": "星級", "bib": "必比登推介", "sel": "入選", "off": "已退榜"}
SN = ["", "一星", "二星", "三星"]

data = json.loads(subprocess.check_output(["node", str(HERE / "extract.js"), str(MAIN)]))
NOW = data["now"]
L = data["list"]
for r in L:
    r["mid"] = sum(r["price"]) / 2


def listed(r): return r["cat"] != "off"


def sort_key(r): return (-r["star"], {"star": 0, "bib": 1, "sel": 2, "off": 3}[r["cat"]], -r["last"], r["mid"])


def fmt(n): return f"{n:,}"


def tags(r):
    if r["cat"] == "off":
        return f'<span class="tag t-off">{r["last"]} 年後未上榜</span>'
    b = (f'<span class="tag t-star">{"★" * r["star"]} 米其林{SN[r["star"]]}</span>' if r["cat"] == "star" else
         '<span class="tag t-bib">必比登推介</span>' if r["cat"] == "bib" else
         ("" if r["green"] else '<span class="tag t-sel">米其林入選</span>'))
    if r["green"]:
        b += '<span class="tag t-green">🍃 綠星</span>'
    return b


def seal(r):
    if r["cat"] == "off": return "失", "off"
    if r["cat"] == "star": return ["", "壹", "貳", "參"][r["star"]] + "星", ""
    if r["cat"] == "bib": return "必", ""
    return ("綠" if r["green"] else "選"), ""


def card(r, show_dist=True):
    sc, cls = seal(r)
    sc_html = f'<span style="font-size:15px;line-height:1">{sc}</span>' if len(sc) > 1 else sc
    meta = "・".join(x for x in [r["cuisine"], (r["district"] or "地址待確認") if show_dist else ""] if x)
    return (f'<div class="r"><span class="stamp {cls}" aria-hidden="true">{sc_html}</span>'
            f'<h3 class="nm" style="padding-right:44px;margin:0">{e(r["name"])}</h3>'
            f'<a class="go" href="{e(r["maps"])}" target="_blank" rel="noopener">導航<small>Google 地圖</small></a>'
            f'<div class="tags">{tags(r)}</div>'
            f'<div class="price"><span>{r["coins"]}</span>每人約 NT${fmt(r["price"][0])}–{fmt(r["price"][1])}</div>'
            f'<div class="meta">{e(meta)}</div><div class="hist">{r["hist"]}</div></div>')


def restaurant_ld(r):
    d = {"@type": "Restaurant", "name": r["name"],
         "address": {"@type": "PostalAddress", "addressLocality": "台中市", "addressRegion": "台中市", "addressCountry": "TW"},
         "priceRange": f'NT${fmt(r["price"][0])}–{fmt(r["price"][1])}', "hasMap": r["maps"]}
    if r["district"]: d["address"]["addressLocality"] = "台中市" + r["district"]
    if r["cuisine"]: d["servesCuisine"] = r["cuisine"]
    aw = ("米其林" + SN[r["star"]]) if r["cat"] == "star" else "米其林必比登推介" if r["cat"] == "bib" else "米其林綠星" if r["green"] else "米其林入選"
    d["award"] = f"{NOW} 台灣米其林指南 {aw}"
    return d


def ld_script(objs):
    return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objs}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


cur = sorted([r for r in L if listed(r)], key=sort_key)
cnt = {k: sum(1 for r in L if r["cat"] == k) for k in CATN}
green = [r for r in cur if r["green"]]
dists = [d for d in DORDER if any(r["district"] == d and listed(r) for r in L)]
three = [r["name"] for r in cur if r["star"] == 3]
cheap = sorted([r for r in cur if r["cat"] == "bib"], key=lambda r: r["mid"])[:5]
SEO_CSS = """<style>
.seo{margin-top:40px;font-size:15px}
.seo h2{font-family:var(--serif);font-weight:900;font-size:21px;margin:28px 0 10px;color:var(--lacquer)}
.seo h3{font-size:16px;margin:16px 0 4px}
.seo p{margin:6px 0}
.dlinks{display:flex;flex-wrap:wrap;gap:8px;padding:0;margin:10px 0;list-style:none}
.dlinks a{display:inline-block;border:1px solid var(--line);background:var(--slip);color:var(--ink);border-radius:4px;padding:6px 11px;text-decoration:none;font-size:14px}
.dlinks a small{color:var(--mute);margin-left:3px}
.crumbs{font-size:13px;color:#f3e1b0;margin:0 0 6px}.crumbs a{color:inherit}
.seo a,.hint a{color:var(--cinnabar)}
.back{display:inline-block;margin:18px 0 0;font-weight:900;color:var(--cinnabar)}
</style>"""


def dlinks(active=None):
    out = []
    for d in dists:
        n = sum(1 for r in L if r["district"] == d and listed(r))
        if d == active: continue
        out.append(f'<li><a href="/michelin/{SLUG[d]}/">{d}<small>{n}</small></a></li>')
    return '<ul class="dlinks">' + "".join(out) + "</ul>"


# ---------- 主頁 ----------
def main_page():
    s = MAIN.read_text(encoding="utf-8")
    static = []
    for d in DORDER + [""]:
        g = sorted([r for r in cur if r["district"] == d], key=sort_key)
        if not g: continue
        static.append(f'<h2 class="d">{d or "地址待確認"}<small>{len(g)} 家</small></h2><div class="list">' + "".join(card(r) for r in g) + "</div>")
    faq = [
        (f"{NOW} 台中有幾家米其林餐廳？",
         f"{NOW} 台灣米其林指南台中共有星級餐廳 {cnt['star']} 家、必比登推介 {cnt['bib']} 家、入選 {cnt['sel']} 家"
         + (f"，另有綠星 {len(green)} 家（{'、'.join(r['name'] for r in green)}）" if green else "") + "。"),
        ("台中米其林三星是哪一家？", f"{'、'.join(three)}，位在南屯區，是台中目前唯一的米其林三星餐廳。" if three else "目前台中沒有三星餐廳。"),
        ("必比登推介是什麼？", "必比登推介是米其林指南給「價格親民、值得專程去吃」的餐廳，不是星級。台中的必比登推介多半是小吃、麵店、台菜和豬腳、鵝肉這類在地老店。"),
        ("台中最便宜的必比登推介有哪些？", "依每人預估消費，較平價的有：" + "、".join(f"{r['name']}（約 NT${fmt(r['price'][0])}–{fmt(r['price'][1])}）" for r in cheap) + "。"),
        ("名單多久更新一次？", "米其林指南每年公布一次新名單，本頁在新名單公布後更新，並保留 2020 年起的歷年紀錄，可以看哪些店連年上榜、哪些已經退榜。"),
    ]
    section = (SEO_CSS + '<section class="seo">'
               f'<h2>{NOW} 台中米其林名單總覽</h2>'
               f'<p>{NOW} 台中米其林共 {cnt["star"] + cnt["bib"] + cnt["sel"]} 家上榜：星級 {cnt["star"]} 家、必比登推介 {cnt["bib"]} 家、入選 {cnt["sel"]} 家。'
               f'上面可以依行政區和每人預算篩選，每家都附 2020 年以來的上榜紀錄和 Google 地圖導航。</p>'
               '<h2>依行政區看台中米其林</h2>' + dlinks() +
               '<p>高雄也有：<a href="/michelin-kh/">高雄米其林寶典</a>。</p>'
               '<h2>常見問題</h2>' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>")
    items = [{"@type": "ListItem", "position": i + 1, "item": restaurant_ld(r)} for i, r in enumerate(cur)]
    ld = ld_script([
        {"@type": "WebPage", "@id": BASE + "/", "url": BASE + "/", "name": f"台中米其林、必比登推介餐廳 {NOW} 完整名單",
         "inLanguage": "zh-Hant-TW", "dateModified": TODAY, "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
        crumbs_ld([(BRAND, SITE + "/"), ("台中米其林寶典", BASE + "/")]),
        {"@type": "ItemList", "name": f"{NOW} 台中米其林餐廳名單", "numberOfItems": len(cur), "itemListElement": items},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ])

    def put(s, tag, content):
        a, b = f"<!--seo:{tag}-->", f"<!--/seo:{tag}-->"
        if a not in s: raise SystemExit(f"index.html 缺少標記 {a}")
        return re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: a + content + b, s, flags=re.S)
    s = put(s, "ld", ld)
    s = put(s, "static", "".join(static))
    s = put(s, "section", section)
    MAIN.write_text(s, encoding="utf-8")


# ---------- 行政區頁 ----------
def page_css():
    s = MAIN.read_text(encoding="utf-8")
    m = re.findall(r"<style>(.*?)</style>", s, flags=re.S)
    return max(m, key=len)


GTM = """<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->"""


def district_page(d, css):
    g = sorted([r for r in L if r["district"] == d], key=sort_key)
    on = [r for r in g if listed(r)]
    off = [r for r in g if not listed(r)]
    c = {k: sum(1 for r in on if r["cat"] == k) for k in ("star", "bib", "sel")}
    parts = [f"{CATN[k]} {c[k]} 家" for k in ("star", "bib", "sel") if c[k]]
    url = f"{BASE}/{SLUG[d]}/"
    title = f"台中{d}米其林、必比登推介餐廳 {NOW} 名單（{len(on)} 家）"
    desc = (f"{NOW} 台中{d}米其林餐廳 {len(on)} 家：{'、'.join(parts)}。"
            f"{'、'.join(r['name'] for r in on[:4])}等，附每人價位、歷年上榜紀錄與 Google 地圖導航。")
    body = [f'<h2 class="d">{NOW} 上榜<small>{len(on)} 家</small></h2><div class="list">' + "".join(card(r, False) for r in on) + "</div>"]
    if off:
        body.append(f'<h2 class="d">曾經上榜<small>{len(off)} 家</small></h2><div class="list">' + "".join(card(r, False) for r in off) + "</div>")
    ld = ld_script([
        {"@type": "WebPage", "url": url, "name": title, "inLanguage": "zh-Hant-TW", "dateModified": TODAY},
        crumbs_ld([(BRAND, SITE + "/"), ("台中米其林寶典", BASE + "/"), (d, url)]),
        {"@type": "ItemList", "name": f"{NOW} 台中{d}米其林餐廳", "numberOfItems": len(on),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": restaurant_ld(r)} for i, r in enumerate(on)]},
    ])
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
<meta property="og:type" content="website">
<meta property="og:site_name" content="{BRAND}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<style>:root{{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Yuji+Boku&family=Noto+Serif+TC:wght@700;900&family=Noto+Sans+TC:wght@400;500;700;900&display=swap">
<style>{css}</style>
{SEO_CSS}
{ld}
</head>
<body>
<div class="cover"><div class="in">
  <div class="seal">{d[:2]}<br>秘傳</div>
  <div><p class="crumbs"><a href="/">{BRAND}</a> › <a href="/michelin/">台中米其林寶典</a> › {d}</p>
  <h1>{d}米其林</h1><p>{NOW} 台中{d}：{'、'.join(parts)}。</p></div>
</div></div>
<div class="wrap">
<p class="hint">價格為每人預估消費，僅供參考。想依預算、菜系篩選全台中，用<a href="/michelin/">台中米其林寶典</a>。</p>
{''.join(body)}
<section class="seo">
<h2>台中其他行政區</h2>
{dlinks(d)}
<a class="back" href="/michelin/">← 回台中米其林寶典（全部 {len(cur)} 家，可篩選）</a>
</section>
<div class="foot"><p>每人消費是依菜系、餐期與公開菜單價位推估的區間，不是官方資料，實際以店家為準。名單整理自各年度媒體報導的官方名單，「入選」紀錄收錄 2022、2025、2026 三年。出發前請先確認營業狀態。</p></div>
</div>
</body>
</html>
"""


main_page()
css = page_css()
urls = [(BASE + "/", TODAY)]
for d in dists:
    p = APP / SLUG[d] / "index.html"
    p.parent.mkdir(exist_ok=True)
    p.write_text(district_page(d, css), encoding="utf-8")
    urls.append((f"{BASE}/{SLUG[d]}/", TODAY))
(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{t}</lastmod></url>\n" for u, t in urls) + "</urlset>\n", encoding="utf-8")
print(f"主頁 + {len(dists)} 個行政區頁：", "、".join(dists))
