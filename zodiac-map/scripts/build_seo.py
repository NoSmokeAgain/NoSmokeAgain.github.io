"""
縣市長星座地圖 SEO：在 zodiac-map/index.html 標記之間塞入
- <!--seo:ld-->      JSON-LD（WebPage、麵包屑、候選人 ItemList、常見問題）
- <!--seo:section-->  純 HTML 的候選人生日、星座、年齡一覽表與常見問題（搜尋引擎不用跑 JS 就讀得到）
資料改了（index.html 裡的 D）就重跑：python zodiac-map/scripts/build_seo.py
"""
import html, json, re, subprocess, datetime, collections
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
MAIN = APP / "index.html"
URL = "https://happydog.tw/zodiac-map/"
SITE = "https://happydog.tw"
BRAND = "快樂小狗 HappyDog"
e = html.escape

JS = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const a=s.indexOf('const W=new Set'),b=s.indexOf('const short=');
process.stdout.write((0,eval)(s.slice(a,b)+';JSON.stringify(ORDER.map(k=>({c:k,ps:D[k].map(p=>({n:p.n,b:p.b,z:p.z,a:p.a,e:p.e,w:p.w}))})))'));
"""
data = json.loads(subprocess.check_output(["node", "-e", JS, str(MAIN)]))
ALL = [p for c in data for p in c["ps"]]
KN = [p for p in ALL if p["a"] is not None]
zc = collections.Counter(p["z"] for p in KN)
top_n = max(zc.values())
tops = [z for z, n in zc.items() if n == top_n]
oldest = max(KN, key=lambda p: p["a"]); youngest = min(KN, key=lambda p: p["a"])
oc = next(c["c"] for c in data if oldest in c["ps"]); yc = next(c["c"] for c in data if youngest in c["ps"])
avg = sum(p["a"] for p in KN) / len(KN)


WIN = [dict(p, c=c["c"]) for c in data for p in c["ps"] if p["w"]]
WK = [p for p in WIN if p["a"] is not None]
wzc = collections.Counter(p["z"] for p in WK)
wtop_n = max(wzc.values()); wtops = [z for z, n in wzc.items() if n == wtop_n]
wavg = sum(p["a"] for p in WK) / len(WK)
wold = max(WK, key=lambda p: p["a"]); wyoung = min(WK, key=lambda p: p["a"])
wzline = "、".join(f"{z}座 {n} 人" for z, n in sorted(wzc.items(), key=lambda x: -x[1]))
NOTE = {"雲林縣": "差 173 票，重新計票後結果不變", "花蓮縣": "差 357 票，已重新計票，以中選會公告為準"}


def fmt_b(b):
    if not b: return "未公開"
    y, m, d = b.split("-"); return f"{int(y)} 年 {int(m)} 月 {int(d)} 日"


wrows = "".join(
    f'<tr><th scope="row">{e(p["c"])}</th><td>{e(p["n"])}</td><td>{fmt_b(p["b"]) if p["b"] else ("1968 年生" if p["n"]=="林國漳" else "未公開")}</td>'
    f'<td>{"未公開" if p["z"] == "?" else e(p["z"]) + "座"}</td><td>{"—" if p["a"] is None else str(p["a"]) + " 歲"}</td><td>{e(NOTE.get(p["c"], ""))}</td></tr>' for p in WIN)
rows = []
for c in data:
    for i, p in enumerate(c["ps"]):
        rows.append("<tr>" + (f'<th scope="row" rowspan="{len(c["ps"])}">{e(c["c"])}</th>' if i == 0 else "")
                    + f'<td>{e(p["n"])}</td><td>{fmt_b(p["b"])}</td><td>{"生日未公開" if p["z"] == "?" else e(p["z"]) + "座"}</td>'
                    + f'<td>{"—" if p["a"] is None else str(p["a"]) + " 歲"}</td><td>{"當選" if p["w"] else ""}</td></tr>')

zline = "、".join(f"{z}座 {n} 人" for z, n in sorted(zc.items(), key=lambda x: -x[1]))
faq = [
    ("2026 縣市長當選人哪個星座最多？", f"22 位當選人中有 {len(WK)} 位查得到公開生日，{'、'.join(z + '座' for z in wtops)}最多，各 {wtop_n} 人。完整分布：{wzline}。"),
    ("2026 縣市長當選人平均幾歲？誰最年長、誰最年輕？", f"以投票日 2026 年 11 月 28 日計，當選人平均約 {wavg:.0f} 歲；最年長是{wold['c']}的{wold['n']}（{wold['a']} 歲），最年輕是{wyoung['c']}的{wyoung['n']}（{wyoung['a']} 歲）。"),
    ("2026 縣市長候選人（含落選）哪個星座最多？", f"有公開生日的 {len(KN)} 位候選人中，{'、'.join(z + '座' for z in tops)}最多，共 {top_n} 人。完整分布：{zline}。"),
    ("2026 縣市長候選人誰最年長、誰最年輕？", f"以 2026 年 11 月 28 日計，最年長是{oc}的{oldest['n']}（{oldest['a']} 歲），最年輕是{yc}的{youngest['n']}（{youngest['a']} 歲），平均約 {avg:.0f} 歲。"),
    ("候選人的生日從哪裡來？", "整理自中選會選舉公報、維基百科與新聞報導。查不到公開生日的候選人標示「生日未公開」，不列入星座與年齡統計。"),
]
CSS = """<style>
.seo{margin-top:22px;background:#132629;border:1px solid #24413f;border-radius:20px;padding:18px;line-height:1.7}
.seo h2{margin:0 0 8px;font-size:20px}.seo h3{font-size:16px;margin:16px 0 4px}.seo p{margin:6px 0;color:#d7ccbb}
.seo .tw{overflow-x:auto}
.seo table{border-collapse:collapse;width:100%;min-width:460px;font-size:14px;margin-top:10px}
.seo th,.seo td{border-bottom:1px solid #24413f;padding:7px 8px;text-align:left;white-space:nowrap}
.seo thead th{color:#ffc94a;font-weight:700}.seo tbody th{color:#6fd1b4;vertical-align:top}
</style>"""
section = (CSS + '<section class="seo">'
           '<h2>2026 縣市長當選人星座一覽</h2>'
           f'<p>2026 九合一選舉 22 縣市長當選人中，{len(WK)} 位查得到公開生日。當選人最多的星座是{"、".join(z + "座" for z in wtops)}（各 {wtop_n} 人），平均年齡約 {wavg:.0f} 歲。</p>'
           '<div class="tw"><table><thead><tr><th scope="col">縣市</th><th scope="col">當選人</th><th scope="col">生日</th><th scope="col">星座</th><th scope="col">年齡</th><th scope="col">備註</th></tr></thead><tbody>'
           + wrows + "</tbody></table></div>"
           '<h2 style="margin-top:20px">2026 縣市長候選人生日、星座、年齡一覽</h2>'
           f'<p>2026 九合一選舉 22 縣市共 {len(ALL)} 位主要候選人，{len(KN)} 位查得到公開生日。星座最多的是{"、".join(z + "座" for z in tops)}（{top_n} 人），平均年齡約 {avg:.0f} 歲。年齡以 2026 年 11 月 28 日計算。</p>'
           '<div class="tw"><table><thead><tr><th scope="col">縣市</th><th scope="col">候選人</th><th scope="col">生日</th><th scope="col">星座</th><th scope="col">年齡</th><th scope="col">結果</th></tr></thead><tbody>'
           + "".join(rows) + "</tbody></table></div>"
           "<h2 style=\"margin-top:20px\">常見問題</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>")

people = []
for c in data:
    for p in c["ps"]:
        d = {"@type": "Person", "name": p["n"], "description": f"2026 {c['c']}長{'當選人' if p['w'] else '候選人'}"}
        if p["b"]: d["birthDate"] = p["b"]
        people.append(d)
ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
    {"@type": "WebPage", "@id": URL, "url": URL, "name": "2026 縣市長當選人星座地圖：22 縣市長生日、星座、年齡一覽", "inLanguage": "zh-Hant-TW",
     "dateModified": datetime.date.today().isoformat(), "isPartOf": {"@type": "WebSite", "name": BRAND, "url": SITE + "/"}},
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + "/"},
                                                    {"@type": "ListItem", "position": 2, "name": "縣市長星座地圖", "item": URL}]},
    {"@type": "ItemList", "name": "2026 縣市長當選人", "numberOfItems": len(WIN),
     "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {"@type": "Person", "name": p["n"], "jobTitle": f"{p['c']}長當選人", **({"birthDate": p["b"]} if p["b"] else {})}} for i, p in enumerate(WIN)]},
    {"@type": "ItemList", "name": "2026 縣市長候選人", "numberOfItems": len(people),
     "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": p} for i, p in enumerate(people)]},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
]}, ensure_ascii=False).replace("</", "<\\/") + "</script>")

s = MAIN.read_text(encoding="utf-8")
for tag, content in (("ld", ld), ("section", section)):
    a, b = f"<!--seo:{tag}-->", f"<!--/seo:{tag}-->"
    if a not in s: raise SystemExit(f"index.html 缺少標記 {a}")
    s = re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: a + content + b, s, flags=re.S)
MAIN.write_text(s, encoding="utf-8")
print(f"當選人最多：{wtops} {wtop_n} 人；平均 {wavg:.1f}")
print(f"{len(ALL)} 位候選人，{len(KN)} 位有生日；最多：{tops} {top_n} 人")
