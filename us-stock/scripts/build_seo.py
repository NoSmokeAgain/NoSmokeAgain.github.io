"""
美股怎麼買最省 SEO：在 us-stock/index.html 標記之間塞入
- <!--seo:ld-->       JSON-LD（WebPage、麵包屑、常見問題）
- <!--seo:section-->  純 HTML 的複委託手續費比較表、海外券商比較、常見問題
費率（index.html 裡的 B、OV）有改就重跑：python us-stock/scripts/build_seo.py
"""
import html, json, re, subprocess, datetime
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
MAIN = APP / "index.html"
URL = "https://happydog.tw/us-stock/"
SITE = "https://happydog.tw"
BRAND = "快樂小狗 HappyDog"
e = html.escape
JS = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf('const FX='),b=s.indexOf('const CH=');
process.stdout.write((0,eval)(s.slice(a,b)+';JSON.stringify({b:B.map(x=>({n:x.n,oneT:x.oneT,oneNewT:x.oneNewT||"",dcaT:x.dcaT})),ov:OV.map(x=>({n:x.n,tag:x.tag,rate:x.rate,note:x.note}))})'));
"""
d = json.loads(subprocess.check_output(["node", "-e", JS, str(MAIN)]))
s = MAIN.read_text(encoding="utf-8")
asof = re.search(r"費率是 (\d{4} 年 \d{1,2} 月)整理", s)
asof = asof.group(1) if asof else ""

rows = "".join(f'<tr><th scope="row">{e(b["n"])}</th><td>{e(b["oneT"])}{("（" + e(b["oneNewT"]) + "）") if b["oneNewT"] else ""}</td><td>{e(b["dcaT"])}</td></tr>' for b in d["b"])
ov = "".join(f'<tr><th scope="row">{e(o["n"])}</th><td>{e(o["rate"])}</td><td>{e(o["tag"])}。{e(o["note"])}</td></tr>' for o in d["ov"])
faq = [
    ("第一次買美股，用複委託還是海外券商？", "每個月幾千到一萬元定期定額，複委託通常最省也最方便，錢從台灣帳戶直接扣，不用匯款。一次投入金額大、又不常進出，海外券商下單幾乎免手續費，但每次電匯約 NT$500，把錢匯回台灣也要出金費。"),
    ("複委託定期定額手續費最低多少？", "部分券商的美股定期定額每筆只要 0.01～0.1 美元，換算約台幣 1～3 元。不同券商差很多，有的是固定金額、有的是按比例收，用上面的試算看你的券商。"),
    ("複委託的優惠費率會一直維持嗎？", "多數是限期優惠，常見到 2026/12/31，之後可能調回 0.5%～1%。下單前以券商 App 顯示為準。"),
    ("買美股還有哪些費用？", "除了買進手續費，賣出也要手續費；美股股利會先扣 30% 稅。海外券商另有匯款費和出金費（Firstrade 每筆 25 美元、嘉信 15 美元、IBKR 每月第一次免費）。"),
]
CSS = """<style>
.seo .tw{overflow-x:auto}
.seo table{border-collapse:collapse;width:100%;min-width:480px;font-size:14px;margin:10px 0 4px}
.seo th,.seo td{border-bottom:1px solid rgba(127,127,127,.25);padding:8px;text-align:left;vertical-align:top}
.seo thead th{font-weight:700}
.seo h3{margin:16px 0 4px}.seo .note{font-size:13px;opacity:.75}
</style>"""
section = (CSS + '<section class="seo">'
           f'<h2>複委託手續費比較（{len(d["b"])} 家券商）</h2>'
           f'<p class="note">網路下單買進費率{("，" + asof + "整理") if asof else ""}。多數是限期優惠，實際以券商 App 為準。</p>'
           '<div class="tw"><table><thead><tr><th scope="col">券商</th><th scope="col">單筆買進</th><th scope="col">定期定額</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
           '<h2>海外券商比較</h2><div class="tw"><table><thead><tr><th scope="col">券商</th><th scope="col">下單費用</th><th scope="col">特色</th></tr></thead><tbody>' + ov + '</tbody></table></div>'
           '<h2>常見問題</h2>' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>")
ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
    {"@type": "WebPage", "@id": URL, "url": URL, "name": "美股怎麼買最省：複委託、定期定額、海外券商手續費比較", "inLanguage": "zh-Hant-TW",
     "dateModified": datetime.date.today().isoformat(), "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + "/"},
                                                    {"@type": "ListItem", "position": 2, "name": "美股怎麼買最省", "item": URL}]},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
]}, ensure_ascii=False).replace("</", "<\\/") + "</script>")
for tag, content in (("ld", ld), ("section", section)):
    a, b = f"<!--seo:{tag}-->", f"<!--/seo:{tag}-->"
    if a not in s: raise SystemExit(f"index.html 缺少標記 {a}")
    s = re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: a + content + b, s, flags=re.S)
MAIN.write_text(s, encoding="utf-8")
print(len(d["b"]), "家複委託、", len(d["ov"]), "家海外券商，", asof)
