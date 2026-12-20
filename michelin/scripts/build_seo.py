"""
米其林寶典 SEO（台中 /michelin/、高雄 /michelin-kh/ 共用）：
- <city>/index.html   在標記之間塞入靜態名單、總覽文字、常見問題、JSON-LD（JS 載入後照常互動）
- <city>/<區>/index.html  每個行政區一頁純 HTML 名單
- <city>/sitemap.xml
名單有改（index.html 裡的 STARS/BIB/SEL/INFO/PRICE）就重跑：
  python michelin/scripts/build_seo.py tc   （台中）
  python michelin/scripts/build_seo.py kh   （高雄）
  python michelin/scripts/build_seo.py tn   （台南）
  python michelin/scripts/build_seo.py hc   （新竹）
  python michelin/scripts/build_seo.py ntp  （新北）
  python michelin/scripts/build_seo.py tp   （台北）
"""
import html, json, re, subprocess, datetime, sys
from pathlib import Path

CITIES = {
    "tc": {"dir": "michelin", "city": "台中", "app": "台中米其林寶典", "other": ("kh", "高雄米其林寶典"),
           "slug": {"中區": "central", "東區": "east", "南區": "south", "西區": "west", "北區": "north",
                    "西屯區": "xitun", "南屯區": "nantun", "北屯區": "beitun", "太平區": "taiping", "大雅區": "daya",
                    "沙鹿區": "shalu", "清水區": "qingshui", "東勢區": "dongshi", "新社區": "xinshe"},
           "bibnote": "台中的必比登推介多半是小吃、麵店、台菜和豬腳、鵝肉這類在地老店。"},
    "kh": {"dir": "michelin-kh", "city": "高雄", "app": "高雄米其林寶典", "other": ("tc", "台中米其林寶典"),
           "slug": {"鹽埕區": "yancheng", "鼓山區": "gushan", "前金區": "qianjin", "新興區": "xinxing", "苓雅區": "lingya",
                    "前鎮區": "qianzhen", "三民區": "sanmin", "左營區": "zuoying", "楠梓區": "nanzi", "鳳山區": "fengshan",
                    "橋頭區": "qiaotou", "岡山區": "gangshan", "湖內區": "hunei", "旗山區": "qishan", "美濃區": "meinong", "甲仙區": "jiaxian"},
           "bibnote": "高雄的必比登推介多半是肉燥飯、鴨肉飯、米糕、海產這類在地小吃，不少是銅板價。"},
    "tn": {"dir": "michelin-tn", "city": "台南", "app": "台南米其林寶典", "other": ("tc", "台中米其林寶典"),
           "slug": {"中西區": "zhongxi", "東區": "east", "北區": "north", "南區": "south", "安平區": "anping", "安南區": "annan",
                    "仁德區": "rende", "新化區": "xinhua", "龍崎區": "longqi", "七股區": "qigu", "將軍區": "jiangjun",
                    "北門區": "beimen", "學甲區": "xuejia", "後壁區": "houbi", "楠西區": "nanxi"},
           "bibnote": "台南的必比登推介多半是牛肉湯、鹹粥、米糕、虱目魚、碗粿這類早餐和小吃，很多一早開賣、賣完就收。"},
    "hc": {"dir": "michelin-hc", "city": "新竹", "app": "新竹米其林寶典", "other": ("tc", "台中米其林寶典"),
           "slug": {"新竹市東區": "hsinchu-east", "新竹市北區": "hsinchu-north", "香山區": "xiangshan", "竹北市": "zhubei", "竹東鎮": "zhudong",
                    "新豐鄉": "xinfeng", "芎林鄉": "qionglin", "關西鎮": "guanxi", "橫山鄉": "hengshan", "北埔鄉": "beipu", "峨眉鄉": "emei"},
           "bibnote": "新竹市的必比登推介多是米粉、牛肉麵、鴨肉麵這類麵食小吃，新竹縣則以客家菜、粄條、菜包為主。"},
    "ntp": {"dir": "michelin-ntp", "city": "新北", "app": "新北米其林寶典", "other": ("tc", "台中米其林寶典"),
           "slug": {"板橋區": "banqiao", "永和區": "yonghe", "中和區": "zhonghe", "三重區": "sanchong", "新莊區": "xinzhuang", "新店區": "xindian",
                    "三峽區": "sanxia", "林口區": "linkou", "汐止區": "xizhi", "淡水區": "tamsui", "八里區": "bali", "萬里區": "wanli",
                    "金山區": "jinshan", "瑞芳區": "ruifang", "貢寮區": "gongliao", "坪林區": "pinglin"},
           "bibnote": "新北的必比登推介從永和豆漿、三重腿庫到新店鵝肉、板橋當歸羊肉，多是在地小吃和台菜。"},
    "tp": {"dir": "michelin-tp", "city": "台北", "app": "台北米其林寶典", "other": ("tc", "台中米其林寶典"),
           "slug": {"中正區": "zhongzheng", "大同區": "datong", "中山區": "zhongshan", "松山區": "songshan", "大安區": "daan",
                    "萬華區": "wanhua", "信義區": "xinyi", "士林區": "shilin", "北投區": "beitou", "南港區": "nangang"},
           "bibnote": "台北的必比登推介從鼎泰豐小籠包、牛肉麵、魯肉飯到蔬食、墨西哥菜都有，是全台最多的城市。"},
}
C = CITIES[sys.argv[1] if len(sys.argv) > 1 else "tc"]
CITY, APPN, DIRN = C["city"], C["app"], C["dir"]
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
APP = ROOT / DIRN
MAIN = APP / "index.html"
SITE = "https://happydog.tw"
BASE = f"{SITE}/{DIRN}"
BRAND = "快樂小狗 HappyDog"
TODAY = datetime.date.today().isoformat()
e = html.escape
SLUG = C["slug"]
OTHER = [(v["dir"], v["app"]) for k, v in CITIES.items() if v is not C]
DORDER = list(SLUG)
CATN = {"star": "星級", "bib": "必比登推介", "sel": "入選", "off": "已退榜"}
SN = ["", "一星", "二星", "三星"]

data = json.loads(subprocess.check_output(["node", str(HERE / "extract.js"), str(MAIN)]))
NOW = data["now"]
SELY = "、".join(map(str, data["selYears"]))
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


COUNTY = {"竹北市", "竹東鎮", "新豐鄉", "芎林鄉", "關西鎮", "橫山鄉", "北埔鄉", "峨眉鄉"} if C["dir"] == "michelin-hc" else set()


def region(dist):
    return (CITY + "縣") if dist in COUNTY else (CITY + "市")


def short(d):
    """搜尋常用的短地名：淡水區→淡水、北埔鄉→北埔、東區→台中東區、新竹市北區→新竹北區"""
    if d.startswith(CITY + "市"): return CITY + d[len(CITY) + 1:]
    if len(d) <= 2 or d in ("中西區",): return CITY + d
    return d[:-1] if d[-1] in "區鄉鎮市" else d


def restaurant_ld(r):
    d = {"@type": "Restaurant", "name": r["name"],
         "address": {"@type": "PostalAddress", "addressLocality": region(r["district"]), "addressRegion": region(r["district"]), "addressCountry": "TW"},
         "priceRange": f'NT${fmt(r["price"][0])}–{fmt(r["price"][1])}', "hasMap": r["maps"]}
    if r["district"]:
        rg = region(r["district"])
        d["address"]["addressLocality"] = rg + r["district"].removeprefix(rg)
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
        out.append(f'<li><a href="/{DIRN}/{SLUG[d]}/">{d}<small>{n}</small></a></li>')
    return '<ul class="dlinks">' + "".join(out) + "</ul>"


# ---------- 主頁 ----------
def main_page():
    s = MAIN.read_text(encoding="utf-8")
    static = []
    for d in DORDER + [""]:
        g = sorted([r for r in cur if r["district"] == d], key=sort_key)
        if not g: continue
        static.append(f'<h2 class="d">{d or "地址待確認"}<small>{len(g)} 家</small></h2><div class="list">' + "".join(card(r) for r in g) + "</div>")
    ms = max([r["star"] for r in cur] or [0])
    tops = [r for r in cur if r["star"] == ms and ms]
    if ms == 3:
        top_q = (f"{CITY}米其林三星是哪一家？", "、".join(f"{r['name']}（{r['district']}）" for r in tops) + (f"，是{CITY}目前唯一的米其林三星餐廳。" if len(tops) == 1 else f"，是{CITY}目前的米其林三星餐廳。"))
    elif ms:
        top_q = (f"{CITY}有米其林三星或二星嗎？", f"{NOW} {CITY}星級最高是{SN[ms]}，共 {len(tops)} 家：" + "、".join(f"{r['name']}（{r['district']}）" for r in tops) + "。")
    else:
        top_q = (f"{CITY}有米其林星級餐廳嗎？", f"{NOW} {CITY}沒有星級餐廳。")
    faq = [
        (f"{NOW} {CITY}有幾家米其林餐廳？",
         f"{NOW} 台灣米其林指南{CITY}共有星級餐廳 {cnt['star']} 家、必比登推介 {cnt['bib']} 家、入選 {cnt['sel']} 家"
         + (f"，另有綠星 {len(green)} 家（{'、'.join(r['name'] for r in green)}）" if green else "") + "。"),
        top_q,
        ("必比登推介是什麼？", "必比登推介是米其林指南給「價格親民、值得專程去吃」的餐廳，不是星級。" + C["bibnote"]),
        (f"{CITY}最便宜的必比登推介有哪些？", "依每人預估消費，較平價的有：" + "、".join(f"{r['name']}（約 NT${fmt(r['price'][0])}–{fmt(r['price'][1])}）" for r in cheap) + "。"),
        ("名單多久更新一次？", f"米其林指南每年公布一次新名單，本頁在新名單公布後更新，並保留 {data['years'][0]} 年起的歷年紀錄，可以看哪些店連年上榜、哪些已經退榜。"),
    ]
    section = (SEO_CSS + '<section class="seo">'
               f'<h2>{NOW} {CITY}米其林名單總覽</h2>'
               f'<p>{NOW} {CITY}米其林共 {cnt["star"] + cnt["bib"] + cnt["sel"]} 家上榜：星級 {cnt["star"]} 家、必比登推介 {cnt["bib"]} 家、入選 {cnt["sel"]} 家。'
               f'上面可以依行政區和每人預算篩選，每家都附 {data["years"][0]} 年以來的上榜紀錄和 Google 地圖導航。</p>'
               f'<h2>依行政區看{CITY}米其林</h2>' + dlinks() +
               '<p>另外也有：' + '、'.join(f'<a href="/{d}/">{n}</a>' for d, n in OTHER) + '。</p>'
               '<h2>常見問題</h2>' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>")
    items = [{"@type": "ListItem", "position": i + 1, "item": restaurant_ld(r)} for i, r in enumerate(cur)]
    ld = ld_script([
        {"@type": "WebPage", "@id": BASE + "/", "url": BASE + "/", "name": f"{CITY}米其林、必比登推介餐廳 {NOW} 完整名單",
         "inLanguage": "zh-Hant-TW", "dateModified": TODAY, "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
        crumbs_ld([(BRAND, SITE + "/"), (APPN, BASE + "/")]),
        {"@type": "ItemList", "name": f"{NOW} {CITY}米其林餐廳名單", "numberOfItems": len(cur), "itemListElement": items},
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
    S = short(d)
    names = [r["name"] for r in on]
    ln = [n for n in names if len(n) >= 2] or names
    lead = "、".join(ln[:2]) if len("".join(ln[:2])) <= 10 else ln[0]
    full = d if d.startswith(CITY) else CITY + d
    title = f"{S}米其林餐廳、必比登推薦 {NOW}｜{lead}{'等 ' + str(len(on)) + ' 家' if len(on) > 1 else ''}"
    desc = (f"{S}米其林餐廳有哪些？{NOW} {full}共 {len(on)} 家上榜（{'、'.join(parts)}）："
            f"{'、'.join(names[:4])}{'等' if len(on) > 4 else ''}。依米其林等級排序，附每人價位、歷年上榜紀錄與 Google 地圖導航。")

    def lv(r): return ("米其林" + SN[r["star"]]) if r["cat"] == "star" else CATN[r["cat"]]

    def pr(r): return f"每人約 NT${fmt(r['price'][0])}–{fmt(r['price'][1])}"
    top = [r for r in on if sort_key(r)[:2] == sort_key(on[0])[:2]]
    stars = [r for r in on if r["cat"] == "star"]
    bibs = [r for r in on if r["cat"] == "bib"]
    cheap = min(on, key=lambda r: r["mid"])
    faq = [
        (f"{S}有米其林星級餐廳嗎？",
         (f"有，{NOW} {S}的星級餐廳是" + "、".join(f"{r['name']}（{lv(r)}）" for r in stars) + "。") if stars else
         f"{NOW} {S}沒有星級餐廳，上榜的是{'、'.join(parts)}。"),
        (f"{S}米其林餐廳哪家等級最高？",
         "依米其林等級，" + "、".join(r["name"] for r in top) + f"是{S}目前等級最高的（{lv(top[0])}）。"
         + ("米其林沒有公開分數，同等級之間不分高下。" if len(top) > 1 else "")),
    ]
    if bibs:
        faq.append((f"{S}必比登推介有哪些？", "、".join(f"{r['name']}（{r['cuisine'] or '餐廳'}，{pr(r)}）" for r in bibs) + "。"))
    if len(on) > 1:
        faq.append((f"{S}最平價的米其林餐廳是哪家？", f"依每人預估消費，{cheap['name']}最平價，{pr(cheap)}（{lv(cheap)}）。"))
    body = [f'<h2 class="d">{NOW} 上榜<small>{len(on)} 家</small></h2><div class="list">' + "".join(card(r, False) for r in on) + "</div>"]
    if off:
        body.append(f'<h2 class="d">曾經上榜<small>{len(off)} 家</small></h2><div class="list">' + "".join(card(r, False) for r in off) + "</div>")
    ld = ld_script([
        {"@type": "WebPage", "url": url, "name": title, "inLanguage": "zh-Hant-TW", "dateModified": TODAY},
        crumbs_ld([(BRAND, SITE + "/"), (APPN, BASE + "/"), (d, url)]),
        {"@type": "ItemList", "name": f"{NOW} {CITY}{d}米其林餐廳", "numberOfItems": len(on),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": restaurant_ld(r)} for i, r in enumerate(on)]},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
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
  <div><p class="crumbs"><a href="/">{BRAND}</a> › <a href="/{DIRN}/">{APPN}</a> › {d}</p>
  <h1>{S}米其林餐廳・必比登</h1><p>{NOW} {CITY}{d}：{'、'.join(parts)}。</p></div>
</div></div>
<div class="wrap">
<p class="hint">價格為每人預估消費，僅供參考。想依預算、菜系篩選全{CITY}，用<a href="/{DIRN}/">{APPN}</a>。</p>
{''.join(body)}
<section class="seo">
<h2>{S}米其林常見問題</h2>
{"".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)}
<h2>{CITY}其他行政區</h2>
{dlinks(d)}
<a class="back" href="/{DIRN}/">← 回{APPN}（全部 {len(cur)} 家，可篩選）</a>
</section>
<div class="foot"><p>每人消費是依菜系、餐期與公開菜單價位推估的區間，不是官方資料，實際以店家為準。名單整理自各年度媒體報導的官方名單，「入選」紀錄收錄 {SELY} 年。出發前請先確認營業狀態。</p></div>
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
