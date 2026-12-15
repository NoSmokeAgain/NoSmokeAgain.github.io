"""
今日 ETF Top 10 SEO（fetch_etf.py 跑完後執行）：
- etf-top10/index.html     標記之間塞入當天 Top 10 靜態名單、全部 ETF 殖利率表、JSON-LD
- etf-top10/<代號>/index.html  每檔 ETF 一頁：殖利率、歷年配息、受益人數、今日排名
- etf-top10/sitemap.xml
排名用網頁本身的 analyze()/score()/topList()（node 執行），兩邊算法永遠一致。
"""
import html, json, re, subprocess, os
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
MAIN = APP / "index.html"
SITE = "https://happydog.tw"
BASE = f"{SITE}/etf-top10"
BRAND = "快樂小狗 HappyDog"
e = html.escape
FN = {"m": "月配", "q": "季配", "h": "半年配", "y": "年配"}

JS = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf("const FN="),b=s.indexOf("const heart=");
globalThis.D0=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const out=(0,eval)(`${s.slice(a,b)};D=D0;ALL=D.etfs.map(analyze);score(ALL);BY=Object.fromEntries(ALL.map(s=>[s.c,s]));
const top=topList().map(x=>x.c);
const rank=[...ALL].filter(x=>x.ok).sort((p,q)=>q.score-p.score).map(x=>x.c);
JSON.stringify({top,rank,all:ALL.map(x=>({c:x.c,n:x.n,f:x.f,p:x.p,d:x.d,v:x.v,y:x.y,ay:x.ay,st:ST[x.st][0],raw:x.raw,hs:x.hs,hd:x.hd,last:x.last,hg:x.hg,ok:x.ok,reason:reason(x)}))})`);
process.stdout.write(out);
"""
data = json.loads((APP / "data.json").read_text(encoding="utf-8"))
R = json.loads(subprocess.check_output(["node", "-e", JS, str(MAIN), str(APP / "data.json")]))
BY = {x["c"]: x for x in R["all"]}
ASOF = data["asof"]
AS = ASOF.replace("-", "/")
HY = data["histYears"]
pos = {c: i + 1 for i, c in enumerate(R["rank"])}


def pct(x): return "—" if x is None else f"{x:.2f}%"


def wan(n):
    if n is None: return "—"
    return f"{n / 1e4:.1f} 萬" if n >= 1e4 else f"{n:,}"


CSS = """<style>
.seo{margin-top:36px;line-height:1.7}.seo h2{font-size:20px}
.seo .tw{overflow-x:auto}.seo table{border-collapse:collapse;width:100%;min-width:520px;font-size:14px}
.seo th,.seo td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;white-space:nowrap}
.seo thead th{color:var(--mut);font-weight:700}.seo a{color:var(--ink)}
.st10{list-style:none;padding:0;margin:0;display:grid;gap:10px}
.st10 li{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.st10 b{font-size:17px}.st10 .y{color:var(--red);font-weight:900;margin-left:8px}.st10 p{margin:4px 0 0;color:var(--mut);font-size:14px}
</style>"""


def top_html():
    li = []
    for i, c in enumerate(R["top"]):
        x = BY[c]
        li.append(f'<li><b>{i + 1}. <a href="/etf-top10/{c}/">{c} {e(x["n"])}</a></b><span class="y">年殖利率 {pct(x["y"])}</span>'
                  f'<p>{FN.get(x["f"], "")}・收盤 {x["p"]:.2f}・{e(x["reason"])}</p></li>')
    return f'<p class="msg">{AS} 收盤 Top 10（開啟 JavaScript 可篩選配息頻率、按讚與查詢）</p><ol class="st10">' + "".join(li) + "</ol>"


def table():
    rows = sorted(R["all"], key=lambda x: -(x["y"] or 0))
    tr = "".join(f'<tr><td><a href="/etf-top10/{x["c"]}/">{x["c"]}</a></td><td>{e(x["n"])}</td><td>{FN.get(x["f"], "")}</td>'
                 f'<td>{x["p"]:.2f}</td><td>{x["d"]:.3f}</td><td>{pct(x["y"])}</td><td>{pct(x["ay"])}</td><td>{wan(x["last"])}</td></tr>' for x in rows)
    return (CSS + f'<section class="seo"><h2>台股 ETF 殖利率排行（{len(rows)} 檔・{AS} 收盤）</h2>'
            f'<p class="sub2">年殖利率＝近 12 個月現金配息 ÷ 收盤價，每個交易日收盤後自動更新。點代號看單檔分析。</p>'
            '<div class="tw"><table><thead><tr><th>代號</th><th>名稱</th><th>配息</th><th>收盤</th><th>近 12 月配息</th><th>年殖利率</th>'
            f'<th>{HY[0]}–{HY[-1]} 平均殖利率</th><th>受益人數</th></tr></thead><tbody>{tr}</tbody></table></div></section>')


def ld_main():
    return ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": BASE + "/", "url": BASE + "/", "name": f"今日 ETF Top 10（{AS}）", "inLanguage": "zh-Hant-TW",
         "dateModified": data["updated"], "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + "/"},
                                                        {"@type": "ListItem", "position": 2, "name": "今日 ETF Top 10", "item": BASE + "/"}]},
        {"@type": "ItemList", "name": f"{AS} 台股 ETF Top 10", "numberOfItems": len(R["top"]),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": f"{c} {BY[c]['n']}", "url": f"{BASE}/{c}/"} for i, c in enumerate(R["top"])]},
    ]}, ensure_ascii=False).replace("</", "<\\/") + "</script>")


s = MAIN.read_text(encoding="utf-8")
s = re.sub(r"20\d\d–20\d\d( 每年配息| 平均)", lambda m: f"{HY[0]}–{HY[-1]}{m.group(1)}", s)
for tag, content in (("ld", ld_main()), ("static", top_html()), ("section", table())):
    a, b = f"<!--seo:{tag}-->", f"<!--/seo:{tag}-->"
    if a not in s: raise SystemExit(f"index.html 缺少標記 {a}")
    s = re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: a + content + b, s, flags=re.S)
MAIN.write_text(s, encoding="utf-8")

# ---------- 單檔頁 ----------
root = re.search(r":root\{[^}]*\}", s).group(0)
GTM = re.search(r"<!--site:analytics-->.*?<!--/site:analytics-->", s, re.S).group(0)
for x in R["all"]:
    c, n = x["c"], x["n"]
    url = f"{BASE}/{c}/"
    title = f"{c} {n} 殖利率、配息、受益人數｜{AS} 收盤"
    desc = (f"{c} {n}（{FN.get(x['f'], '')}）{AS} 收盤 {x['p']:.2f}，近 12 個月配息 {x['d']:.3f} 元，年殖利率 {pct(x['y'])}"
            + (f"，{HY[0]}–{HY[-1]} 平均殖利率 {pct(x['ay'])}" if x["ay"] is not None else "") + f"，受益人 {wan(x['last'])}。每個交易日更新。")
    hist = "".join(f"<tr><td>{y}</td><td>{'—' if v is None else f'{v:.3f} 元'}</td></tr>" for y, v in zip(HY, x["raw"]))
    hold = "".join(f"<tr><td>{d.replace('-', '/')}</td><td>{wan(v)}</td></tr>" for d, v in zip(x["hd"], x["hs"]))
    rk = (f"今日綜合排名第 {pos[c]} 名（共 {len(R['rank'])} 檔）" + ("，入選今日 Top 10。" if c in R["top"] else "。")) if c in pos else "成交量或配息不足，不列入排名。"
    hg = "" if x["hg"] is None else f"近 1 個月受益人數 {'+' if x['hg'] >= 0 else ''}{x['hg']:.1f}%。"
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
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Noto Sans TC",system-ui,sans-serif}}
.wrap{{max-width:760px;margin:0 auto;padding:22px 16px 48px}}.crumbs{{font-size:13px;color:var(--mut)}}.crumbs a{{color:inherit}}
h1{{font-size:28px;margin:6px 0}}.kpi{{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:16px 0}}
.kpi div{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:10px 12px}}.kpi small{{color:var(--mut);display:block;font-size:12px}}.kpi b{{font-size:22px}}
table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left}}th{{color:var(--mut)}}
h2{{font-size:19px;margin:26px 0 8px}}.cta{{display:inline-block;background:var(--red);color:#fff;font-weight:900;border-radius:999px;padding:9px 18px;text-decoration:none;margin-top:18px}}
.note{{color:var(--dim);font-size:12.5px;margin-top:26px}}
</style>
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "url": url, "name": title, "inLanguage": "zh-Hant-TW", "dateModified": data["updated"]},
        {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + "/"},
                                                        {"@type": "ListItem", "position": 2, "name": "今日 ETF Top 10", "item": BASE + "/"},
                                                        {"@type": "ListItem", "position": 3, "name": f"{c} {n}", "item": url}]}]}, ensure_ascii=False).replace("</", "<\\/")}</script>
</head>
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/etf-top10/">今日 ETF Top 10</a> › {c}</p>
<h1>{c} {e(n)}</h1>
<p>{FN.get(x['f'], '')}・{AS} 收盤・{e(rk)}</p>
<div class="kpi"><div><small>收盤價</small><b>{x['p']:.2f}</b></div><div><small>近 12 月配息</small><b>{x['d']:.3f}</b></div>
<div><small>年殖利率</small><b>{pct(x['y'])}</b></div><div><small>{HY[0]}–{HY[-1]} 平均殖利率</small><b>{pct(x['ay'])}</b></div>
<div><small>配息穩定度</small><b style="font-size:17px">{e(x['st'])}</b></div><div><small>日均成交值</small><b>{x['v']:.1f}<small style="display:inline"> 億</small></b></div></div>
<p>{e(x['reason'])}{e(hg)}</p>
<h2>歷年配息</h2><table><thead><tr><th>年度</th><th>每股配息</th></tr></thead><tbody>{hist}</tbody></table>
<h2>受益人數（集保）</h2><table><thead><tr><th>日期</th><th>受益人數</th></tr></thead><tbody>{hold}</tbody></table>
<a class="cta" href="/etf-top10/">看今日 ETF Top 10 →</a>
<p class="note">年殖利率＝近 12 個月現金配息 ÷ 收盤價。收盤價、成交值與除息資料來自臺灣證券交易所，受益人數來自集保結算所。資料可能延遲或有誤，請以投信公告為準。本頁僅供分析參考，不構成投資建議。</p>
</div></body></html>
"""
    (APP / c).mkdir(exist_ok=True)
    (APP / c / "index.html").write_text(page, encoding="utf-8")
lm = ASOF
(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + f"  <url><loc>{BASE}/</loc><lastmod>{lm}</lastmod></url>\n"
    + "".join(f"  <url><loc>{BASE}/{x['c']}/</loc><lastmod>{lm}</lastmod></url>\n" for x in R["all"]) + "</urlset>\n", encoding="utf-8")
print("Top10：", R["top"], "；單檔頁", len(R["all"]))
