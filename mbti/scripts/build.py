"""脆友 MBTI 測驗：python3 mbti/scripts/build.py
讀 mbti/data/types.json（Threads 網友對 16 型的說法，由 threads-daily/mbti 的原始貼文整理）
產生：
- mbti/index.html        20 題測驗（結果直接在頁面顯示，連到該型頁）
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


# 20 題，每個面向 5 題，選 a 得前面那個字母
QS = [
    ("EI", "朋友在群組問：「今晚誰要出來？」", "「我！」三秒內秒回", "假裝手機沒電，明天再回「剛看到」"),
    ("SN", "朋友說：「我有一個大膽的想法。」", "「預算多少？哪天？誰出錢？」", "已經在腦中幫他做好募資簡報"),
    ("TF", "朋友失戀，哭著打給你", "幫他整理一份「下一段感情改進清單」", "先陪他把前任罵到體無完膚"),
    ("JP", "下個月要出國玩", "試算表排到「14:05 上廁所」", "機票有買就好，其他交給緣分"),
    ("EI", "電梯門打開，裡面是不熟的同事", "「欸～吃飽沒！」", "默默等下一班"),
    ("SN", "組 IKEA 家具", "螺絲按大小排好，說明書照順序", "說明書？那是什麼，能吃嗎"),
    ("TF", "被說「你好冷血喔」", "我只是在陳述事實", "今晚的枕頭會比較濕"),
    ("JP", "報告下週五要交", "今天先把大綱寫好", "週四晚上 11 點才是我的黃金時段"),
    ("EI", "週末的行程表", "塞滿三攤，第四攤看心情", "唯一行程：跟床培養感情"),
    ("SN", "洗澡的時候，腦袋在想", "等等要吃滷肉飯還是雞肉飯", "魚會不會口渴"),
    ("TF", "脆上看到有人吵架", "想留言：「你的論點有三個漏洞」", "好怕他們吵完心情不好"),
    ("JP", "去全聯買衛生紙", "買完衛生紙就走", "出來多了一袋零食跟一盆植物"),
    ("EI", "放了三天連假，第四天你的狀態", "好無聊，快找人出去", "電量終於充到 100%"),
    ("SN", "朋友問路，你會說", "「直走 200 公尺，看到 7-11 右轉」", "「就那個……感覺很像會有貓的巷子」"),
    ("TF", "同事交了一份很爛的報告", "直接說：「這份要重做」", "先誇三個優點，再小聲說可以改一下"),
    ("JP", "旅行到一半，原本要去的店沒開", "立刻打開 Google 地圖找備案", "太好了，那就隨便走走"),
    ("EI", "到了一個都是陌生人的派對", "半小時後已經有三個新 IG 好友", "躲到廚房跟主人的貓聊天"),
    ("SN", "看電影的時候，你比較在意", "劇情有沒有 bug、這樣合不合理", "結局到底在暗示什麼，要上脆找解析"),
    ("TF", "朋友問：「我穿這樣好看嗎？」", "「不太適合你，換那件黑的」", "「好看啊！」（內心：其實還好）"),
    ("JP", "你的手機桌面", "App 分資料夾，紅點一個都不能留", "999+ 則未讀，跟它和平共處"),
]

CSS = """
:root{--ink:#141414;--mute:#6b665c;--line:#141414;--bg:#F3EFE6;--c:#141414;--cbg:#f1f1f1;--sh:5px 5px 0 #141414}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Noto Sans TC",system-ui,-apple-system,sans-serif}
a{color:inherit}.wrap{max-width:560px;margin:0 auto;padding:20px 18px 48px}
.crumbs{font-size:13px;color:var(--mute);margin:0 0 14px}.crumbs a{text-decoration:none}
h1,h2,.nick,.qt,.btn{font-family:"Chiron GoRound TC","Noto Sans TC",sans-serif}h1{font-size:34px;font-weight:900;line-height:1.25;margin:10px 0 10px}
.lead{color:var(--mute);margin:0 0 18px}
.card{background:#fff;border:2px solid var(--ink);border-radius:18px;padding:22px;box-shadow:var(--sh)}
.btn{display:block;box-shadow:4px 4px 0 rgba(20,20,20,.25);width:100%;border:0;border-radius:14px;background:var(--ink);color:#fff;font:inherit;font-weight:700;padding:15px;cursor:pointer;text-align:center;text-decoration:none}
.btn.ghost{background:#fff;color:var(--ink);border:1.5px solid var(--ink)}
.bar{height:8px;background:#E2DBCD;border-radius:9px;overflow:hidden;margin:0 0 18px}.bar i{display:block;height:100%;background:var(--ink);width:0;transition:width .25s}
.qn{font-size:13px;color:var(--mute);margin:0 0 4px}.qt{font-size:21px;font-weight:800;line-height:1.4;margin:0 0 18px}
.opt{display:block;width:100%;text-align:left;background:#fff;border:2px solid var(--ink);box-shadow:4px 4px 0 var(--ink);border-radius:14px;padding:15px 16px;margin:0 0 10px;font:inherit;font-size:17px;cursor:pointer;color:var(--ink)}
.opt:hover,.opt:focus-visible{transform:translate(-2px,-2px);box-shadow:6px 6px 0 var(--ink);outline:0}.opt:active{transform:translate(2px,2px);box-shadow:1px 1px 0 var(--ink)}
.back{background:none;border:0;color:var(--mute);font:inherit;font-size:14px;padding:6px 0;cursor:pointer}
.type{font-size:56px;font-weight:900;letter-spacing:3px;line-height:1;margin:4px 0 6px;color:var(--c)}
.badge{display:inline-block;background:var(--cbg);color:var(--c);border-radius:99px;padding:3px 11px;font-size:13px;font-weight:700}
.nick{font-size:20px;font-weight:800;margin:12px 0 4px}
.one{font-size:16px;margin:0 0 4px}
h2{font-size:18px;margin:26px 0 10px}
.tr{background:#fff;border:2px solid var(--ink);border-radius:16px;padding:14px 16px;margin:0 0 14px;box-shadow:var(--sh)}
.tr b{display:block;margin:0 0 2px}.tr p{margin:0;color:#333}
.qq{background:var(--cbg);border:2px dashed var(--ink);border-radius:16px;padding:12px 16px;margin:0 0 12px}
.qq p{margin:0;font-weight:700}.qq small{color:var(--mute)}
.roast{background:#141414;color:#fff;border-radius:16px;padding:16px;font-family:"Chiron GoRound TC",sans-serif;font-weight:700;box-shadow:5px 5px 0 #FF5A2E}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:0;list-style:none;margin:10px 0}
.grid a{display:block;text-align:center;text-decoration:none;border:2px solid var(--ink);background:#fff;border-radius:14px;padding:6px 2px 8px;font-weight:900;font-size:14px;box-shadow:3px 3px 0 var(--ink);font-family:"Unbounded",sans-serif}.grid img{display:block;width:100%;max-width:72px;aspect-ratio:1;margin:0 auto 2px;object-fit:contain}
.grid a[aria-current]{background:var(--cbg);border-color:currentColor}.grid a small{display:block;font-weight:700;color:var(--ink);font-size:11px;font-family:"Noto Sans TC",sans-serif}
.row{display:flex;gap:10px;margin:14px 0}.row>*{flex:1}
.hero{display:flex;align-items:flex-end;justify-content:space-between;gap:10px}.hero img{width:150px;height:150px;object-fit:contain;flex:none}.celeb{background:#fff;border:2px solid var(--ink);border-radius:18px;padding:16px 18px;box-shadow:var(--sh);margin:18px 0 6px}.celeb .k{font-size:13px;color:var(--mute);margin:0}.celeb .n{font-family:"Chiron GoRound TC",sans-serif;font-weight:900;font-size:22px;margin:0}.celeb .l{font-family:"Chiron GoRound TC",sans-serif;font-weight:700;color:var(--c);margin:0 0 8px}.celeb .r{margin:0 0 8px}.celeb .s{font-size:13px;color:var(--mute);display:flex;flex-wrap:wrap;gap:4px 14px}.celeb .s a{color:var(--mute)}.stick{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 4px}.stick span{border:2px solid var(--ink);border-radius:99px;padding:3px 12px;font-size:13px;font-weight:700;box-shadow:2px 2px 0 var(--ink);background:#fff}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}.faq h3{font-size:16px;margin:16px 0 4px}.faq p{margin:0}.chips{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 4px}.chip{display:inline-flex;gap:6px;align-items:center;padding:7px 12px;border:2px solid #141414;border-radius:999px;background:#fff;color:#141414;text-decoration:none;font-size:14px;box-shadow:3px 3px 0 #141414}.chip b{font-family:Unbounded,sans-serif;font-size:12px}.chip em{font-style:normal;font-size:11px;padding:1px 6px;border-radius:99px;background:#E2DBCD}.chip em.ok{background:#13A06A;color:#fff}.tlist{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}.tbox{display:flex;flex-direction:column;align-items:center;text-decoration:none;font-family:Unbounded,sans-serif;font-weight:900;background:#fff;border:2px solid #141414;border-radius:16px;padding:10px 14px}.tbox small{font-family:inherit;font-weight:700;font-size:11px;color:#141414}.foot{font-size:12px;color:var(--mute);margin-top:30px}
.axis{display:grid;grid-template-columns:28px 1fr 28px;align-items:center;gap:8px;font-weight:800;font-size:14px;margin:6px 0}
.axis span{color:#bbb}.axis .w{color:var(--c)}.axis .t{height:8px;background:#E2DBCD;border-radius:9px;position:relative;overflow:hidden}.axis .t i{position:absolute;top:0;bottom:0;left:0;background:var(--c)}
"""


def head(title, desc, url, extra="", og=None):
    og = og or f"{BASE}/og.png"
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
<meta property="og:url" content="{url}"><meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700;900&family=Chiron+GoRound+TC:wght@700;900&family=Unbounded:wght@800;900&display=swap">
<style>{CSS}</style>
{extra}
</head>"""


def ld(objs): return '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": objs}, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def crumbs(items): return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def grid(cur=None):
    return '<ul class="grid">' + "".join(f'<li><a href="/mbti/{t.lower()}/"{" aria-current=page" if t == cur else ""} style="color:{GROUP[grp(t)][1]}"><img src="/mbti/img/{t}.webp" alt="{e(D['types'][t]['celeb']['name'])}（{t}）公仔" loading="lazy" width="72" height="72">{t}<small>{e(D["types"][t]["nick"])}</small></a></li>' for t in ORDER) + "</ul>"


def body_of(t):
    x = D["types"][t]
    c = x["celeb"]
    src = f'<a href="{e(c["url"])}" target="_blank" rel="noopener">來源：{e(c["src"])}</a>'
    if c["ext"]: src += f'<a href="{e(c["extUrl"])}" target="_blank" rel="noopener">延伸：{e(c["ext"])}</a>'
    out = [f'<p class="nick">{e(x["nick"])}</p><p class="one">{e(x["one"])}</p>',
           f'<div class="celeb"><p class="k">同型名人</p><p class="n">{e(c["name"])}</p><p class="l">{e(c["line"])}</p><p class="r">{e(c["rec"])}</p><div class="s"><span>{e(c["when"])}</span>{src}</div></div>',
           f'<h2>脆友眼中的 {t}</h2>' + "".join(f'<div class="tr"><b>{e(a["t"])}</b><p>{e(a["x"])}</p></div>' for a in x["traits"])]
    if x.get("love"): out.append(f'<h2>{t} 談戀愛</h2><div class="tr"><p>{e(x["love"])}</p></div>')
    if x.get("roast"): out.append(f'<h2>最常被吐槽</h2><div class="roast">{e(x["roast"])}</div>')
    if x.get("q"): out.append('<h2>脆友原話</h2>' + "".join(f'<div class="qq"><p>「{e(q)}」</p><small>{e(u)}・♥ {l:,}</small></div>' for q, u, l in x["q"]))
    return "".join(out)


FOOT = f'<p class="foot">評價整理自 Threads 網友公開貼文（{e(D["range"])}，有效貼文 {D["posts"]:,} 篇），用自己的話改寫，原話節錄已遮蔽帳號。MBTI 是娛樂用的人格分類，不是心理診斷，看看笑笑就好。</p>'


def type_page(t):
    x = D["types"][t]; g = GROUP[grp(t)]; url = f"{BASE}/{t.lower()}/"
    title = f"{t} 是什麼人格？特質、戀愛、同型名人｜脆友說 {t} 是「{x['nick']}」"
    desc = f"{t}（{NAME[t]}）在 Threads 上被怎麼說？{x['one']} 同型名人：{x['celeb']['name']}。整理脆友貼文：特質、戀愛樣子、最常被吐槽的地方，附 20 題 MBTI 測驗。"
    c = x["celeb"]; og = f"{BASE}/og/{t.lower()}.jpg"
    faq = [(f"{t} 是什麼樣的人？", f"{x['one']} 脆友最常提到的特質：" + "、".join(a["t"] for a in x["traits"]) + "。"),
           (f"{t} 談戀愛是什麼樣子？", x["love"]),
           (f"有哪些名人是 {t}？", f"{c['name']}。{c['rec']}（來源：{c['src']}）"),
           (f"{t} 最常被吐槽什麼？", x["roast"])]
    graph = [{"@type": "WebPage", "url": url, "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": D["updated"], "primaryImageOfPage": {"@type": "ImageObject", "url": og, "width": 1200, "height": 630}},
             crumbs([(BRAND, SITE + "/"), ("被脆友看穿的 MBTI 測驗", BASE + "/"), (t, url)]),
             {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    faq_html = f'<section class="faq"><h2>{t} 常見問題</h2>' + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq) + "</section>"
    return head(title, desc, url, f'<style>:root{{--c:{g[1]};--cbg:{g[2]}}}</style>' + ld(graph), og) + f"""
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/mbti/">被脆友看穿的 MBTI 測驗</a> › {t}</p>
<div class="hero"><div><span class="badge">{g[0]}・{NAME[t]}</span>
<h1 class="type" style="font-size:64px;font-family:Unbounded,sans-serif">{t}<span class="sr"> 人格特質、戀愛與同型名人</span></h1></div><img src="/mbti/img/{t}.webp" alt="{e(x['celeb']['name'])}（{t}）公仔" width="150" height="150"></div>
{body_of(t)}
<div class="row"><a class="btn" href="/mbti/">我也要被脆友評價 →</a></div>
{faq_html}
{('<h2>更多 ' + t + ' 名人</h2><div class="chips">' + "".join(celeb_chip(o) for o in CELEBS if t in ctypes(o) and not o.get("main")) + '</div><p style="font-size:13px"><a href="/mbti/celebs/">看全部名人 MBTI →</a></p>') if any(t in ctypes(o) and not o.get("main") for o in CELEBS) else ''}
<h2>16 型脆友怎麼說</h2>{grid(t)}
{FOOT}
</div></body></html>
"""


# ---- 名人 MBTI（data/celebs.json＋各型的同型名人）----
SLUG16 = {"INTJ": "eileen-gu", "INTP": "tang-chi-yang", "ENTJ": "jang-won-young", "ENTP": "lou-jun-shuo", "INFJ": "iu", "INFP": "greg-hsu",
          "ENFJ": "lulu", "ENFP": "faker", "ISTJ": "cha-tae-hyun", "ISFJ": "chen-chieh-hsien", "ESTJ": "jessica-jung", "ESFJ": "j-hope",
          "ISTP": "lee-da-hye", "ISFP": "tzuyu", "ESTP": "jimin", "ESFP": "rain"}
CELEBS = []
for t, x in D["types"].items():
    c = x["celeb"]
    CELEBS.append({"slug": SLUG16[t], "name": c["name"], "en": "", "who": c["line"], "type": t, "status": "self", "alt": [],
                   "note": c["rec"], "src": c["src"], "url": c["url"], "when": c["when"], "main": True})
CELEBS += json.loads((APP / "data/celebs.json").read_text(encoding="utf-8"))
def ctypes(c): return [c["type"]] if c["type"] else c["alt"]
def cname(c): return c["name"] + (f"（{c['en']}）" if c["en"] and c["en"] != c["name"] else "")
def answer(c):
    if c["status"] == "self": return f"{c['type']}（本人公開）"
    a = c["alt"]; return (a[0] if len(a) == 1 else " 還是 ".join(a[:2]) if len(a) == 2 else "、".join(a)) + "？（本人沒證實）"

def celeb_chip(c):
    tag = '<em class="ok">本人說</em>' if c["status"] == "self" else '<em>網傳</em>'
    return f'<a class="chip" href="/mbti/celebs/{c["slug"]}/">{e(c["name"])} <b>{"/".join(ctypes(c))}</b>{tag}</a>'

def celeb_page(c):
    url = f"{BASE}/celebs/{c['slug']}/"; ts = ctypes(c); t0 = ts[0]; g = GROUP[grp(t0)]
    en = f" {c['en']}" if c["en"] and c["en"] != c["name"] else ""
    if c["status"] == "self":
        title = f"{c['name']}{en} MBTI 是 {t0}？本人公開的人格類型與出處｜{t0}「{D['types'][t0]['nick']}」"
        lead = f"{c['name']}的 MBTI 是 {t0}（{NAME[t0]}），這是本人公開說過的。"
    else:
        alt = " 還是 ".join(ts[:2]) if len(ts) >= 2 else ts[0]
        title = f"{c['name']}{en} MBTI 是什麼？{alt}？本人到底有沒有說過"
        lead = f"{c['name']}本人沒有公開證實過自己的 MBTI。網路上最常見的說法是 {'、'.join(ts)}。"
    desc = f"{lead}{c['note'][:60]}… 附出處，和脆友眼中的 {t0}。"
    peers = [o for o in CELEBS if o is not c and t0 in ctypes(o)][:8]
    faq = [(f"{c['name']}的 MBTI 是什麼？", lead + c["note"]),
           (f"{t0} 是什麼樣的人？", f"{t0} 是「{NAME[t0]}」，脆友叫他們「{D['types'][t0]['nick']}」。{D['types'][t0]['one']}"),
           ("MBTI 會變嗎？", "會。很多藝人重測後結果不一樣，MBTI 也只是娛樂用的人格分類，不是心理診斷。")]
    if peers: faq.append((f"還有哪些名人是 {t0}？", "、".join(o["name"] + ("" if o["status"] == "self" else "（網傳）") for o in peers) + "。"))
    graph = [{"@type": "WebPage", "url": url, "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": D["updated"],
              "about": {"@type": "Person", "name": c["name"] + (f" / {c['en']}" if c["en"] else ""), "description": c["who"]}},
             crumbs([(BRAND, SITE + "/"), ("被脆友看穿的 MBTI 測驗", BASE + "/"), ("名人 MBTI", BASE + "/celebs/"), (c["name"], url)]),
             {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    status = ('<span class="badge" style="background:#13A06A;color:#fff">本人公開</span>' if c["status"] == "self"
              else '<span class="badge" style="background:#141414;color:#fff">本人沒證實・網路推測</span>')
    types_html = "".join(f'<a class="tbox" href="/mbti/{t.lower()}/" style="color:{GROUP[grp(t)][1]}"><span style="font-size:22px">{t}</span><small>{e(D["types"][t]["nick"])}</small></a>' for t in ts)
    x = D["types"][t0]
    return head(title, desc, url, f'<style>:root{{--c:{g[1]};--cbg:{g[2]}}}</style>' + ld(graph), f"{BASE}/og/{t0.lower()}.jpg") + f"""
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/mbti/">被脆友看穿的 MBTI 測驗</a> › <a href="/mbti/celebs/">名人 MBTI</a> › {e(c['name'])}</p>
<h1 style="font-size:30px;line-height:1.3">{e(c['name'])}{e(en)} 的 MBTI 是什麼？</h1>
<p class="lead" style="margin:4px 0 12px">{e(c['who'])}</p>
<div class="card" style="background:var(--cbg)"><p style="margin:0 0 8px">{status}</p><p class="nick" style="margin:0">{e(answer(c))}</p>
<div class="tlist">{types_html}</div>
<p style="margin:10px 0 0">{e(c['note'])}</p>
<div class="s" style="margin-top:10px;font-size:13px">{('<span>' + e(c['when']) + '</span> ') if c.get('when') else ''}<a href="{e(c['url'])}" target="_blank" rel="noopener">出處：{e(c['src'])}</a></div></div>
<h2>脆友眼中的 {t0}</h2><p class="one">{e(x['one'])}</p>
{"".join(f'<div class="tr"><b>{e(a["t"])}</b><p>{e(a["x"])}</p></div>' for a in x["traits"][:3])}
<div class="row"><a class="btn" href="/mbti/{t0.lower()}/">看 {t0} 完整脆友評價</a><a class="btn ghost" href="/mbti/">測你跟誰同一型 →</a></div>
{('<h2>其他 ' + t0 + ' 名人</h2><div class="chips">' + "".join(celeb_chip(o) for o in peers) + '</div>') if peers else ''}
<section class="faq"><h2>常見問題</h2>{"".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in faq)}</section>
<p class="foot">「本人公開」是名人自己在節目、訪談或社群說過的結果；「網傳」是網路或人格網站的推測，本人沒證實。MBTI 會隨重測改變，只是娛樂用的人格分類。</p>
</div></body></html>
"""

def celebs_index():
    url = BASE + "/celebs/"
    title = "名人 MBTI 大全｜馬斯克、黃仁勳、周杰倫、Jennie、IU 是什麼人格？哪些是本人說的"
    desc = f"整理 {len(CELEBS)} 位名人的 MBTI，分清楚「本人公開」和「網路推測」：馬斯克 INTJ 還是 INTP？周杰倫 INTJ 是真的嗎？Jennie、IU、許光漢、子瑜都附出處。"
    byt = {t: [c for c in CELEBS if t in ctypes(c)] for t in ORDER}
    selfn = sum(c["status"] == "self" for c in CELEBS)
    graph = [{"@type": "CollectionPage", "url": url, "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": D["updated"]},
             crumbs([(BRAND, SITE + "/"), ("被脆友看穿的 MBTI 測驗", BASE + "/"), ("名人 MBTI", url)]),
             {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": c["name"], "url": f"{BASE}/celebs/{c['slug']}/"} for i, c in enumerate(CELEBS)]}]
    rows = "".join(f'<h2 id="{t.lower()}"><a href="/mbti/{t.lower()}/" style="color:{GROUP[grp(t)][1]}">{t}</a> <small style="font-size:14px;color:#6b665c">{NAME[t]}・脆友說「{e(D["types"][t]["nick"])}」</small></h2><div class="chips">' + "".join(celeb_chip(c) for c in byt[t]) + "</div>" for t in ORDER if byt[t])
    return head(title, desc, url, ld(graph)) + f"""
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › <a href="/mbti/">被脆友看穿的 MBTI 測驗</a> › 名人 MBTI</p>
<h1 style="font-size:30px;line-height:1.3">名人 MBTI 大全</h1>
<p class="lead">網路上很多「某某名人是 INTJ」其實是推測。這裡把 {len(CELEBS)} 位名人分成兩種：<b style="color:#13A06A">本人說</b>（{selfn} 位，自己在節目、訪談或社群講過）和<b>網傳</b>（本人沒證實）。點名字看出處。</p>
<div class="row"><a class="btn" href="/mbti/">測你跟哪位名人同一型 →</a></div>
{rows}
<p class="foot">名單會持續增加。MBTI 會隨重測改變，只是娛樂用的人格分類，不是心理診斷。</p>
</div></body></html>
"""


def main_page():
    title = "被脆友看穿的 MBTI 測驗｜20 題測出你跟哪位名人同一型"
    desc = f"20 題 2 分鐘的 MBTI 測驗，結果是 Threads 網友對 16 型的吐槽和真心話（整理 {D['posts']:,} 篇貼文），還有公開說過自己 MBTI 的同型名人。"
    data = {"qs": QS, "types": {t: {"nick": x["nick"], "one": x["one"], "g": grp(t), "name": NAME[t],
                                    "traits": x["traits"][:3], "roast": x.get("roast", ""), "celeb": x["celeb"]["name"], "line": x["celeb"]["line"]} for t, x in D["types"].items()},
            "groups": GROUP}
    faq = [("這個 MBTI 測驗準嗎？", "這是 20 題的娛樂版快速測驗，每個面向 5 題，取多數決。想要正式結果請找有授權的完整版 MBTI 測評。"),
           ("16 型人格各有哪些名人？", "、".join(f"{t} {D['types'][t]['celeb']['name']}" for t in ORDER) + "。每位都是本人公開說過自己的 MBTI，出處放在各型的頁面。"),
           ("結果的評價是哪來的？", f"整理自 Threads 網友公開討論 16 型人格的貼文（{D['range']}，有效 {D['posts']:,} 篇），挑最多人提到、最多人按讚的說法，用自己的話改寫。")]
    graph = [{"@type": "WebPage", "url": BASE + "/", "name": title, "description": desc, "inLanguage": "zh-Hant-TW", "dateModified": D["updated"]},
             crumbs([(BRAND, SITE + "/"), ("被脆友看穿的 MBTI 測驗", BASE + "/")]),
             {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}]
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return head(title, desc, BASE + "/", ld(graph)) + f"""
<body><div class="wrap">
<p class="crumbs"><a href="/">{BRAND}</a> › 被脆友看穿的 MBTI 測驗</p>
<section id="start">
<div class="stick"><span>🧵 {D['posts']:,} 篇脆友貼文</span><span style="background:#141414;color:#fff">非官方・很主觀</span><span style="background:#FF5A2E;color:#fff">準不準看緣分</span></div>
<h1>被脆友看穿的 MBTI 測驗</h1>
<p class="lead">20 題、2 分鐘。我們翻了 {D['posts']:,} 篇 Threads 貼文，把網友對 16 型的吐槽整理好了，還幫你找出同型的名人。測完就輪到你被說。</p>
<div class="card"><p style="margin:0 0 6px;font-family:'Chiron GoRound TC',sans-serif;font-weight:900;font-size:22px">20 題，2 分鐘。</p><p style="margin:0 0 16px;color:#4a463f">測完不給你教科書，給你 Threads 網友的真心話。心臟不夠大顆的請先深呼吸。</p>
<button class="btn" id="go">開始被脆友評價 →</button></div>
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
<h2>名人 MBTI</h2><div class="chips">{"".join(celeb_chip(c) for c in CELEBS if c["slug"] in ("elon-musk","jensen-huang","jay-chou","jennie","taylor-swift","iu","greg-hsu","tzuyu","jolin-tsai","lisa"))}</div><p style="font-size:13px"><a href="/mbti/celebs/">名人 MBTI 大全：誰是本人說的、誰是網傳 →</a></p>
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
  const L=["脆友正在留言區吵架…","正在翻 {D['posts']} 篇貼文…","有人說你是 INFP，有人不同意…","好了好了，別吵了"];
  $('quiz').hidden=true;$('res').hidden=false;let k=0;
  $('res').innerHTML='<div class="card" style="text-align:center;padding:48px 20px"><div style="font-size:44px">🧵</div><p id="ld" class="nick" style="margin:12px 0 0"></p></div>';
  const tick=()=>{{const el=$('ld');if(el)el.textContent=L[k];k++;if(k<L.length)setTimeout(tick,650);else setTimeout(show2,650)}};tick();
}}
function show2(){{
  const sc={{}};D.qs.forEach((q,k)=>{{const ax=q[0];sc[ax]=(sc[ax]||0)+(ans[k]?1:0)}});
  const t=['EI','SN','TF','JP'].map(ax=>sc[ax]>=3?ax[0]:ax[1]).join('');const x=D.types[t],g=D.groups[x.g];
  document.documentElement.style.setProperty('--c',g[1]);document.documentElement.style.setProperty('--cbg',g[2]);
  const axes=['EI','SN','TF','JP'].map(ax=>{{const L=sc[ax]>=3;return `<div class="axis"><span${{L?' class=w':''}}>${{ax[0]}}</span><span class="t"><i style="width:${{Math.round(sc[ax]/5*100)}}%"></i></span><span${{L?'':' class=w'}}>${{ax[1]}}</span></div>`}}).join('');
  $('res').innerHTML=`<div class="card" style="background:${{g[2]}};text-align:center"><img src="/mbti/img/${{t}}.webp" alt="${{esc(x.celeb)}}（${{t}}）公仔" width="160" height="160" style="display:block;margin:0 auto"><p class="qn" style="margin:6px 0 0">脆友吵完了，你是</p><div class="type">${{t}}</div><span class="badge">${{g[0]}}・${{x.name}}</span><p style="margin:10px 0 0;font-size:14px">跟你同型的名人：<b>${{esc(x.celeb)}}</b>（${{esc(x.line)}}）</p></div>
  <p class="nick">${{esc(x.nick)}}</p><p class="one">${{esc(x.one)}}</p>${{axes}}
  <h2>脆友眼中的 ${{t}}</h2>${{x.traits.map(a=>`<div class="tr"><b>${{esc(a.t)}}</b><p>${{esc(a.x)}}</p></div>`).join('')}}
  ${{x.roast?`<h2>最常被吐槽</h2><div class="roast">${{esc(x.roast)}}</div>`:''}}
  <div class="row"><a class="btn" href="/mbti/${{t.toLowerCase()}}/">看完整脆友評價</a></div>
  <div class="row"><button class="btn ghost" id="share">分享結果</button><button class="btn ghost" id="again">不服，再測一次</button></div>`;
  $('seo').hidden=false;scrollTo(0,0);
  $('again').onclick=()=>{{i=0;ans=[];$('res').hidden=true;$('seo').hidden=true;$('quiz').hidden=false;show();scrollTo(0,0)}};
  $('share').onclick=async()=>{{const txt=`我是 ${{t}}「${{x.nick}}」，跟${{x.celeb}}同一型。脆友說：${{x.one}}`;const url=location.origin+'/mbti/'+t.toLowerCase()+'/';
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
(APP / "celebs").mkdir(exist_ok=True)
(APP / "celebs/index.html").write_text(celebs_index(), encoding="utf-8"); urls.append(BASE + "/celebs/")
for c in CELEBS:
    p = APP / "celebs" / c["slug"] / "index.html"; p.parent.mkdir(exist_ok=True)
    p.write_text(celeb_page(c), encoding="utf-8"); urls.append(f"{BASE}/celebs/{c['slug']}/")
(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{u}</loc><lastmod>{D['updated']}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
print(f"mbti: 主頁 + 16 型 + 名人 {len(CELEBS)} 位")
