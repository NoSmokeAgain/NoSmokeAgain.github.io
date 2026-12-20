"""脆友 MBTI 測驗：python3 mbti/scripts/build.py
讀 mbti/data/types.json（Threads 網友對 16 型的說法，由 threads-daily/mbti 的原始貼文整理）
產生：
- mbti/index.html        12 題測驗（結果直接在頁面顯示，連到該型頁）
- mbti/<type>/index.html 16 個人格頁（脆友評價，純 HTML，搜尋引擎讀得到）
- mbti/sitemap.xml
types.json 欄位：updated、range、found（抓到篇數）、posts（有效篇數）、
types.<TYPE>：n 有效篇數、nick 脆友封號（10 字內）、one 一句話、traits [{t 標題, x 自己的話改寫 1–2 句}]、
roast 最常被吐槽、love 脆友說的戀愛樣子、q [[原文節錄 24 字內一字不差, 遮蔽帳號, 讚]]。
只寫貼文裡真的有的，不寫帳號、不放連結、不照抄整句（q 例外：短節錄＋遮蔽帳號），不寫涉及特定私人、性、自傷的內容。
"""
import html, json, datetime
from pathlib import Path

e = html.escape
APP = Path(__file__).resolve().parent.parent
D = json.loads((APP / "data/types.json").read_text(encoding="utf-8"))
SITE = "https://happydog.tw"
BASE = f"{SITE}/mbti"
BRAND = "快樂小狗 HappyDog"
TODAY = datetime.date.today().isoformat()

GROUP = {  # 氣質分組：顏色
    "NT": ("分析家", "#7b5cff", "#efeaff"), "NF": ("外交家", "#1f9d6a", "#e3f6ee"),
    "SJ": ("守護者", "#2f7be0", "#e6f0fc"), "SP": ("探險家", "#e09a12", "#fdf3dc"),
}
NAME = {"INTJ": "建築師", "INTP": "邏輯學家", "ENTJ": "指揮官", "ENTP": "辯論家", "INFJ": "提倡者", "INFP": "調停者",
        "ENFJ": "主人公", "ENFP": "競選者", "ISTJ": "物流師", "ISFJ": "守衛者", "ESTJ": "總經理", "ESFJ": "執政官",
        "ISTP": "鑑賞家", "ISFP": "探險家", "ESTP": "企業家", "ESFP": "表演者"}
ORDER = list(NAME)


def grp(t): return "NT" if t[1:3] == "NT" else "NF" if t[1:3] == "NF" else ("SJ" if t[3] == "J" else "SP")


# 12 題，每個面向 3 題，選 a 得前面那個字母
QS = [
    ("EI", "朋友臨時揪今晚吃火鍋", "「好啊幾點？」秒回", "先已讀，想一下藉口"),
    ("SN", "看到「給你 500 萬但要住山上十年」", "先問山上有沒有網路、外送到不到", "腦中已經演完十年的人生"),
    ("TF", "朋友哭著說被分手了", "幫他分析哪裡出了問題", "先陪他一起罵前任"),
    ("JP", "下個月要出國玩", "Excel 行程表排到分鐘", "機票買了，其他到了再說"),
    ("EI", "電梯裡遇到不太熟的同事", "主動聊天氣、聊午餐", "突然很認真在看手機"),
    ("SN", "組 IKEA 家具", "照說明書一步一步來", "說明書是參考用的"),
    ("TF", "被說「你這樣很冷血欸」", "我只是在講事實", "內心小劇場演三天"),
    ("JP", "報告死線在下週五", "今天就先開始做", "週四晚上才是我的主場"),
    ("EI", "放假充電的方式", "出門見朋友，越多人越好", "棉被裡滑脆，誰都別找我"),
    ("SN", "洗澡的時候在想", "等等晚餐要吃什麼", "如果人類沒有手肘會怎樣"),
    ("TF", "留言區有人吵起來", "想留言糾正講錯的那一方", "想叫大家好好講不要吵"),
    ("JP", "去超市買東西", "清單上的買完就走", "逛一逛籃子多了三樣"),
]

CSS = """
:root{--ink:#141414;--mute:#6b6b6b;--line:#e7e7e7;--bg:#fafafa;--c:#141414;--cbg:#f1f1f1}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 "Noto Sans TC",system-ui,-apple-system,sans-serif}
a{color:inherit}.wrap{max-width:560px;margin:0 auto;padding:20px 18px 48px}
.crumbs{font-size:13px;color:var(--mute);margin:0 0 14px}.crumbs a{text-decoration:none}
h1{font-size:26px;line-height:1.3;margin:6px 0 8px;letter-spacing:.5px}
.lead{color:var(--mute);margin:0 0 18px}
.card{background:#fff;border:1px solid var(--line);border-radius:18px;padding:20px}
.btn{display:block;width:100%;border:0;border-radius:14px;background:var(--ink);color:#fff;font:inherit;font-weight:700;padding:15px;cursor:pointer;text-align:center;text-decoration:none}
.btn.ghost{background:#fff;color:var(--ink);border:1.5px solid var(--ink)}
.bar{height:6px;background:var(--line);border-radius:9px;overflow:hidden;margin:0 0 18px}.bar i{display:block;height:100%;background:var(--ink);width:0;transition:width .25s}
.qn{font-size:13px;color:var(--mute);margin:0 0 4px}.qt{font-size:21px;font-weight:800;line-height:1.4;margin:0 0 18px}
.opt{display:block;width:100%;text-align:left;background:#fff;border:1.5px solid var(--line);border-radius:14px;padding:15px 16px;margin:0 0 10px;font:inherit;font-size:17px;cursor:pointer;color:var(--ink)}
.opt:hover,.opt:focus-visible{border-color:var(--ink);outline:0}.opt:active{transform:scale(.99)}
.back{background:none;border:0;color:var(--mute);font:inherit;font-size:14px;padding:6px 0;cursor:pointer}
.type{font-size:56px;font-weight:900;letter-spacing:3px;line-height:1;margin:4px 0 6px;color:var(--c)}
.badge{display:inline-block;background:var(--cbg);color:var(--c);border-radius:99px;padding:3px 11px;font-size:13px;font-weight:700}
.nick{font-size:20px;font-weight:800;margin:12px 0 4px}
.one{font-size:16px;margin:0 0 4px}
h2{font-size:18px;margin:26px 0 10px}
.tr{background:#fff;border:1px solid var(--line);border-left:4px solid var(--c);border-radius:12px;padding:12px 14px;margin:0 0 10px}
.tr b{display:block;margin:0 0 2px}.tr p{margin:0;color:#333}
.qq{background:var(--cbg);border-radius:12px;padding:12px 14px;margin:0 0 10px}
.qq p{margin:0;font-weight:700}.qq small{color:var(--mute)}
.roast{background:#141414;color:#fff;border-radius:12px;padding:14px}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0;list-style:none;margin:10px 0}
.grid a{display:block;text-align:center;text-decoration:none;border:1px solid var(--line);background:#fff;border-radius:10px;padding:8px 2px;font-weight:800;font-size:14px}
.grid a[aria-current]{background:var(--cbg);border-color:currentColor}.grid a small{display:block;font-weight:400;color:var(--mute);font-size:11px}
.row{display:flex;gap:10px;margin:14px 0}.row>*{flex:1}
.foot{font-size:12px;color:var(--mute);margin-top:30px}
.axis{display:grid;grid-template-columns:28px 1fr 28px;align-items:center;gap:8px;font-weight:800;font-size:14px;margin:6px 0}
.axis span{color:#bbb}.axis .w{color:var(--c)}.axis .t{height:8px;background:var(--line);border-radius:9px;position:relative;overflow:hidden}.axis .t i{position:absolute;top:0;bottom:0;left:0;background:var(--c)}
"""


def head(title, desc, url, extra=""):
    return f"""<!doctype html>
<html lang="zh-Hant">
<head>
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
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;700;800;900&display=swap">
<style>{CSS}</style>
{extra}
</head>"""


def ld(objs): return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objs}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def crumbs(items): return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def grid(cur=None):
    return '<ul class="grid">' + "".join(f'<li><a href="/mbti/{t.lower()}/"{" aria-current=page" if t == cur else ""} style="color:{GROUP[grp(t)][1]}">{t}<small>{e(D["types"][t]["nick"])}</small></a></li>' for t in ORDER) + "</ul>"


def body_of(t):
    x = D["types"][t]
    out = [f'<p class="nick">{e(x["nick"])}</p><p class="one">{e(x["one"])}</p>',
           f'<h2>脆友眼中的 {t}</h2>' + "".join(f'<div class="tr"><b>{e(a["t"])}</b><p>{e(a["x"])}</p></div>' for a in x["traits"])]
    if x.get("love"): out.append(f'<h2>{t} 談戀愛</h2><div class="tr"><p>{e(x["love"])}</p></div>')
    if x.get("roast"): out.append(f'<h2>最常被吐槽</h2><div class="roast">{e(x["roast"])}</div>')
    if x.get("q"): out.append('<h2>脆友原話</h2>' + "".join(f'<div class="qq"><p>「{e(q)}」</p><small>{e(u)}・♥ {l:,}</small></div>' for q, u, l in x["q"]))
    return "".join(out)


FOOT = f'<p class="foot">評價整理自 Threads 網友公開貼文（{e(D["range"])}，有效貼文 {D["posts"]:,} 篇），用自己的話改寫，原話節錄已遮蔽帳號。MBTI 是娛樂用的人格分類，不是心理診斷，看看笑笑就好。</p>'


def type_page(t):
    x = D["types"][t]; g = GROUP[grp(t)]; url = f"{BASE}/{t.lower()}/"
    title = f"{t} 是什麼樣的人？脆友評價：{x['nick']}｜{t} 特質、戀愛、被吐槽"
    desc = f"{t}（{NAME[t]}）在 Threads 上被怎麼說？{x['one']} 整理 {x['n']:,} 篇脆友貼文：特質、戀愛樣子、最常被吐槽的地方，附 12 題快速 MBTI 測驗。"
    graph = [{"@type": "WebPage", "url": url, "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": D["updated"]},
             crumbs([(BRAND, SITE + "/"), ("脆友 MBTI 測驗", BASE + "/"), (t, url)])]
    return head(title, desc, url, f'<style>:root{{--c:{g[1]};--cbg:{g[2]}}}</style>' + ld(graph)) + f"""
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/mbti/">脆友 MBTI 測驗</a> › {t}</p>
<span class="badge">{g[0]}・{NAME[t]}</span>
<h1 class="type" style="font-size:52px">{t}</h1>
{body_of(t)}
<div class="row"><a class="btn" href="/mbti/">測測看你是不是 {t}</a></div>
<h2>16 型脆友怎麼說</h2>{grid(t)}
{FOOT}
</div></body></html>
"""


def main_page():
    title = "脆友 MBTI 測驗｜12 題測出你的人格，評價全部來自 Threads 網友"
    desc = f"12 題 1 分鐘的 MBTI 快速測驗，結果不是教科書，是 Threads 網友對 16 型人格的真實吐槽和評價（整理 {D['posts']:,} 篇貼文）。INFP、ENFP、INTJ 被脆友怎麼說？"
    data = {"qs": QS, "types": {t: {"nick": x["nick"], "one": x["one"], "g": grp(t), "name": NAME[t],
                                    "traits": x["traits"][:3], "roast": x.get("roast", "")} for t, x in D["types"].items()},
            "groups": GROUP}
    faq = [("這個 MBTI 測驗準嗎？", "這是 12 題的娛樂版快速測驗，每個面向 3 題，取多數決。想要正式結果請找有授權的完整版 MBTI 測評。"),
           ("結果的評價是哪來的？", f"整理自 Threads 網友公開討論 16 型人格的貼文（{D['range']}，有效 {D['posts']:,} 篇），挑最多人提到、最多人按讚的說法，用自己的話改寫。")]
    graph = [{"@type": "WebPage", "url": BASE + "/", "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": D["updated"]},
             crumbs([(BRAND, SITE + "/"), ("脆友 MBTI 測驗", BASE + "/")]),
             {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return head(title, desc, BASE + "/", ld(graph)) + f"""
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › 脆友 MBTI 測驗</p>
<section id="start">
<h1>脆友 MBTI 測驗</h1>
<p class="lead">12 題、1 分鐘。測完不給你教科書，給你 Threads 網友的真心話（和吐槽）。</p>
<div class="card"><p style="margin:0 0 14px">整理了 <b>{D['posts']:,}</b> 篇脆友聊 MBTI 的貼文，16 型各自被說成什麼樣子，測完就知道。</p>
<button class="btn" id="go">開始測驗</button></div>
</section>
<section id="quiz" hidden>
<div class="bar"><i id="prog"></i></div>
<p class="qn" id="qn"></p><p class="qt" id="qt"></p>
<button class="opt" id="oa"></button><button class="opt" id="ob"></button>
<button class="back" id="prev">← 上一題</button>
</section>
<section id="res" hidden></section>
<section class="seo" id="seo">
<h2>16 型人格，脆友怎麼說</h2>{grid()}
<h2>常見問題</h2>{"".join(f"<h3 style='font-size:16px;margin:14px 0 2px'>{e(q)}</h3><p style='margin:0'>{e(a)}</p>" for q, a in faq)}
</section>
{FOOT}
</div>
<script>
const D={js};
const $=id=>document.getElementById(id);let i=0,ans=[];
function show(){{const q=D.qs[i];$('prog').style.width=(i/D.qs.length*100)+'%';$('qn').textContent=`第 ${{i+1}} / ${{D.qs.length}} 題`;$('qt').textContent=q[1];$('oa').textContent=q[2];$('ob').textContent=q[3];$('prev').hidden=i===0}}
function pick(a){{ans[i]=a;i++;if(i<D.qs.length)show();else result()}}
function esc(s){{return s.replace(/[&<>"]/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}})[c])}}
function result(){{
  const sc={{}};D.qs.forEach((q,k)=>{{const ax=q[0];sc[ax]=(sc[ax]||0)+(ans[k]?1:0)}});
  const t=['EI','SN','TF','JP'].map(ax=>sc[ax]>=2?ax[0]:ax[1]).join('');const x=D.types[t],g=D.groups[x.g];
  document.documentElement.style.setProperty('--c',g[1]);document.documentElement.style.setProperty('--cbg',g[2]);
  const axes=['EI','SN','TF','JP'].map(ax=>{{const L=sc[ax]>=2;return `<div class="axis"><span${{L?' class=w':''}}>${{ax[0]}}</span><span class="t"><i style="width:${{Math.round(sc[ax]/3*100)}}%"></i></span><span${{L?'':' class=w'}}>${{ax[1]}}</span></div>`}}).join('');
  $('res').innerHTML=`<p class="qn">你的結果</p><span class="badge">${{g[0]}}・${{x.name}}</span><div class="type">${{t}}</div>
  <p class="nick">${{esc(x.nick)}}</p><p class="one">${{esc(x.one)}}</p>${{axes}}
  <h2>脆友眼中的 ${{t}}</h2>${{x.traits.map(a=>`<div class="tr"><b>${{esc(a.t)}}</b><p>${{esc(a.x)}}</p></div>`).join('')}}
  ${{x.roast?`<h2>最常被吐槽</h2><div class="roast">${{esc(x.roast)}}</div>`:''}}
  <div class="row"><a class="btn" href="/mbti/${{t.toLowerCase()}}/">看完整脆友評價</a></div>
  <div class="row"><button class="btn ghost" id="share">分享結果</button><button class="btn ghost" id="again">再測一次</button></div>`;
  $('quiz').hidden=true;$('res').hidden=false;$('seo').hidden=false;scrollTo(0,0);
  $('again').onclick=()=>{{i=0;ans=[];$('res').hidden=true;$('seo').hidden=true;$('quiz').hidden=false;show();scrollTo(0,0)}};
  $('share').onclick=async()=>{{const txt=`我是 ${{t}}「${{x.nick}}」，脆友說：${{x.one}}`;const url=location.origin+'/mbti/'+t.toLowerCase()+'/';
    try{{if(navigator.share){{await navigator.share({{title:'脆友 MBTI 測驗',text:txt,url}});return}}await navigator.clipboard.writeText(txt+' '+url);$('share').textContent='已複製連結'}}catch(err){{}}}};
  try{{gtag('event','mbti_result',{{type:t}})}}catch(err){{}}
}}
$('go').onclick=()=>{{$('start').hidden=true;$('seo').hidden=true;$('quiz').hidden=false;show()}};
$('oa').onclick=()=>pick(1);$('ob').onclick=()=>pick(0);$('prev').onclick=()=>{{if(i>0){{i--;show()}}}};
</script>
</body></html>
"""


(APP / "index.html").write_text(main_page(), encoding="utf-8")
urls = [BASE + "/"]
for t in ORDER:
    p = APP / t.lower() / "index.html"; p.parent.mkdir(exist_ok=True)
    p.write_text(type_page(t), encoding="utf-8"); urls.append(f"{BASE}/{t.lower()}/")
(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{D['updated']}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
print("mbti: 主頁 + 16 型")
