"""
拿出你的手路菜 SEO：在 chef/index.html 標記之間塞入
- <!--seo:ld-->       JSON-LD（VideoGame、麵包屑、常見問題）
- <!--seo:section-->  開始畫面下方的純文字說明：玩法、可以挑戰的經典菜、常見問題
食材或經典菜（RAW、CLASSICS）有改就重跑：python chef/scripts/build_seo.py
"""
import html, json, re, subprocess
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
MAIN = APP / "index.html"
URL = "https://happydog.tw/chef/"
SITE = "https://happydog.tw"
BRAND = "快樂小狗 HappyDog"
e = html.escape
JS = r"""
const fs=require('fs');const s=fs.readFileSync(process.argv[1],'utf8');
const raw=s.slice(s.indexOf('const RAW=`')+11);const R=raw.slice(0,raw.indexOf('`'));
const n=R.split('\n').filter(l=>l.trim()&&l[0]!=='#').length;
const c=s.slice(s.indexOf('const CLASSICS=['),s.indexOf('];',s.indexOf('const CLASSICS=['))+2);
const cats=s.slice(s.indexOf('const CATS='),s.indexOf(';',s.indexOf('const CATS='))+1);
process.stdout.write((0,eval)(c+cats+';JSON.stringify({n,classics:CLASSICS.map(x=>[x[0],x[2]]),cats:CATS.map(x=>x[1])})'));
"""
d = json.loads(subprocess.check_output(["node", "-e", JS, str(MAIN)]))
TOOL = {"wok": "炒鍋", "pot": "湯鍋", "steam": "蒸籠", "oven": "烤箱", "cold": "涼拌", "fry": "油炸"}
groups = {}
for name, t in d["classics"]:
    groups.setdefault(TOOL.get(t, "其他"), []).append(name)
faq = [
    ("拿出你的手路菜是什麼遊戲？", f"免費的網頁料理遊戲，不用下載。從冰箱 {d['n']} 種食材裡挑材料，自己決定份量、刀工、火候和擺盤，最後產生一張屬於你的食譜卡，可以存圖分享。家裡的拿手菜、阿嬤的手路菜都能煮煮看。"),
    ("要怎麼玩？", "打開冰箱選食材 → 砧板上決定份量和刀工 → 選炒鍋、湯鍋、蒸籠或烤箱開火控制火候 → 擺盤 → 拿到成品評分和食譜卡。"),
    ("可以煮哪些菜？", f"想煮什麼都可以。照著經典菜的材料煮，例如{'、'.join(n for n, _ in d['classics'][:8])}等，會認出你煮的是哪道菜。"),
    ("需要註冊或下載嗎？", "不用。手機、電腦瀏覽器打開就能玩，作品只存在你自己的裝置。"),
]
section = ('<section class="seo" style="max-width:40em;margin:36px auto 0;color:var(--mute);font-size:14px;line-height:1.8">'
           f'<h2 style="font-size:18px;color:inherit">冰箱裡有什麼</h2><p>{d["n"]} 種食材，分成{"、".join(d["cats"])}。</p>'
           '<h2 style="font-size:18px;color:inherit">可以挑戰的經典菜</h2>'
           + "".join(f'<p><b>{e(k)}</b>：{e("、".join(v))}</p>' for k, v in groups.items())
           + '<h2 style="font-size:18px;color:inherit">常見問題</h2>'
           + "".join(f'<h3 style="font-size:15px;margin:12px 0 2px">{e(q)}</h3><p style="margin:0">{e(a)}</p>' for q, a in faq)
           + "</section>")
ld = ('<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": [
    {"@type": "VideoGame", "name": "拿出你的手路菜", "url": URL, "inLanguage": "zh-Hant-TW", "genre": ["料理遊戲", "模擬"],
     "gamePlatform": "網頁瀏覽器", "applicationCategory": "Game", "operatingSystem": "Any", "isAccessibleForFree": True,
     "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TWD"},
     "description": f"免費網頁料理遊戲：冰箱 {d['n']} 種食材，份量、刀工、火候、擺盤自己來，煮出只屬於你的一道菜。",
     "image": URL + "og.png", "publisher": {"@type": "Organization", "name": BRAND, "url": SITE + "/"}},
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": BRAND, "item": SITE + "/"},
                                                    {"@type": "ListItem", "position": 2, "name": "拿出你的手路菜", "item": URL}]},
    {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
]}, ensure_ascii=False).replace("</", "<\\/") + "</script>")
s = MAIN.read_text(encoding="utf-8")
for tag, content in (("ld", ld), ("section", section)):
    a, b = f"<!--seo:{tag}-->", f"<!--/seo:{tag}-->"
    if a not in s: raise SystemExit(f"index.html 缺少標記 {a}")
    s = re.sub(re.escape(a) + r".*?" + re.escape(b), lambda m: a + content + b, s, flags=re.S)
MAIN.write_text(s, encoding="utf-8")
print(d["n"], "種食材，", len(d["classics"]), "道經典菜")
