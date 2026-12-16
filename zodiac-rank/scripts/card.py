#!/usr/bin/env python3
"""圖卡：python3 card.py data.json 輸出資料夾  → card.png（討論度）、card2.png（好評 vs 壞評）、og.png。版型定稿，每週只換資料。"""
import json,sys,pathlib,html
from playwright.sync_api import sync_playwright
from sky import S,figure,stars,STAR
R=pathlib.Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/"tools"));from dates import with_year
e=html.escape;f=lambda n:f"{n:,}"
gl=lambda k:f'<span class="g">{S[k][1]}&#xFE0E;</span>'
H='<svg viewBox="0 0 24 24" class="ic"><path d="M12 20.5S3.500 15 3.500 9A4.600 4.600 0 0 1 12 6.600 4.600 4.600 0 0 1 20.500 9c0 6-8.500 11.500-8.500 11.500z"/></svg>'
C='<svg viewBox="0 0 24 24" class="ic"><path d="M4 5h16v11.500h-9L6.500 20.500v-4H4z"/></svg>'
MOON='<svg class="moon" viewBox="0 0 100 100"><path d="M66 8a43 43 0 1 0 26 62A36 36 0 0 1 66 8z" fill="#ffeccb"/></svg>'
CL=((50,50,600,215),(46,216,1034,1222),(50,1222,1034,1310))
CSS='''*{box-sizing:border-box;margin:0}body{background:#0d1030}
.card{width:1080px;height:1350px;position:relative;overflow:hidden;color:#fdf4ea;font-family:"Noto Sans CJK TC","Noto Sans TC",sans-serif;display:flex;flex-direction:column;padding:58px 60px 46px;
background:radial-gradient(900px 560px at 88% 4%,#6a4b9c 0,transparent 70%),radial-gradient(900px 700px at 0 42%,#23498f 0,transparent 70%),radial-gradient(1100px 520px at 62% 104%,#d9798f 0,#8a4b88 38%,transparent 74%),linear-gradient(#131641,#1e1c54 55%,#4a2f70)}
.card>*{position:relative}.stars{position:absolute!important;inset:0}.hero{position:absolute!important;right:64px;top:10px;color:#ffe9c4;filter:drop-shadow(0 0 12px #ffcf9a)}
.moon{position:absolute!important;right:70px;top:56px;width:132px;filter:drop-shadow(0 0 34px #ffdca8)}
h1{font:700 80px/1.1 "Noto Serif CJK TC","Noto Serif TC",serif;letter-spacing:.03em;text-shadow:0 0 34px rgba(255,205,170,.6)}
.sub{font-size:30px;color:#dcd3f0;margin-top:14px}.g{font-family:"DejaVu Sans","Noto Sans Symbols"}
.panel{margin-top:26px;flex:1;display:flex;flex-direction:column;background:rgba(14,14,52,.5);border:1.5px solid rgba(255,233,214,.28);border-radius:34px;padding:8px 32px}
.row{display:grid;grid-template-columns:48px 50px 88px 1fr 122px 112px;align-items:center;column-gap:14px;flex:1;border-top:1px solid rgba(255,233,214,.13)}
.hd{flex:none;height:54px;border:0;color:#cfc6e8;font-size:26px}.r{text-align:right;font-size:30px;font-variant-numeric:tabular-nums}.hd .r{font-size:26px}.hd .ic{width:26px;height:26px;margin:0 0 0 5px}
.n{font:700 34px "Noto Serif CJK TC","Noto Serif TC",serif;color:#cfc6e8}.row .g{font-size:34px;color:#cfc6e8}.k{font-size:37px;font-weight:700}
.b{display:flex;align-items:center;gap:30px;font-size:32px;font-weight:700;font-variant-numeric:tabular-nums}.b i{height:7px;border-radius:9px;background:linear-gradient(90deg,rgba(190,180,240,.12),#c9bff0);display:block;position:relative}.b svg{position:absolute;right:-13px;top:-10px;width:27px;height:27px;fill:#e3dcff}
.top .n,.top .g{color:#ffd79a}.top .b i{background:linear-gradient(90deg,rgba(255,190,150,.15),#ffd79a)}.top .b svg{fill:#ffe7bd;filter:drop-shadow(0 0 7px #ffc98a);width:36px;height:36px;right:-18px;top:-15px}.z{opacity:.4}
.ft{font-size:26px;line-height:1.5;color:#f3e6ee;padding-top:20px;display:flex;justify-content:space-between;align-items:flex-end}.ft b{font-weight:700}
.ic{width:30px;height:30px;fill:none;stroke:currentColor;stroke-width:2;vertical-align:-5px;margin-right:8px}
.two{padding:6px 32px;flex:1 1 auto}h2{font:700 42px/1.2 "Noto Serif CJK TC","Noto Serif TC",serif;color:#ffd79a;padding:16px 0 12px;display:flex;align-items:center;gap:14px}h2 svg{width:30px;height:30px;fill:currentColor}.bad h2{color:#a9d4ff}
.it{min-height:0;display:grid;grid-template-columns:100px 160px 1fr;column-gap:18px;border-top:1px solid rgba(255,233,214,.16);flex:1 1 auto;align-items:center;padding:6px 0}.it .cons{color:#ffe3b8}.bad .cons{color:#bfe0ff}
.nm{font-size:40px;font-weight:700}.nm .g{font-size:34px;margin-right:8px;font-weight:400}.t{font-size:26px;color:#d5ccec;margin-top:2px;white-space:nowrap}.q{font:700 33px/1.32 "Noto Serif CJK TC","Noto Serif TC",serif}.m{font-size:27px;color:#d5ccec;margin-top:5px;display:flex;gap:24px}
.og{width:1200px;height:630px;padding:54px 64px}.og .hero{right:40px;top:60px}.og h1{font-size:92px}.og ol{list-style:none;padding:0;margin-top:34px}.og li{display:flex;gap:22px;align-items:center;font-size:48px;font-weight:700;padding:10px 0}.og li b{color:#ffd79a;font-family:"Noto Serif CJK TC"}.og li span:last-child{font-size:38px;color:#ffd79a}'''
def build(d):
    rng=with_year(d["range"],d["date"]);rows=d["rows"];mx=rows[0]["n"];sg=sum(map(ord,d["week"]))
    st=f'<svg viewBox="-1 -1 2 2"><path d="{STAR}"/></svg>'
    a=f'<section class="card" id="a">{stars(1080,1350,620,sg,44,CL)}{figure(rows[0]["k"],214,2.2,.8,"hero")}<h1>脆友星座週榜</h1><div class="sub">{rng}　本週大家在聊誰</div><div class="panel"><div class="row hd"><span></span><span></span><span>星座</span><span>討論度</span><span class="r">好評{H}</span><span class="r">壞評{H}</span></div>'
    for i,r in enumerate(rows):
        v=lambda n:f'<span class="r{"" if n else " z"}">{f(n)}</span>'
        a+=f'<div class="row{" top" if i<3 else ""}"><span class="n">{i+1}</span>{gl(r["k"])}<span class="k">{r["k"]}</span><span class="b"><i style="width:{r["n"]/mx*250:.0f}px">{st}</i>{f(r["n"])}</span>{v(r["pos"])}{v(r["neg"])}</div>'
    a+=f'</div><div class="ft"><span>{d["posts"]} 篇貼文。討論度＝貼文＋留言，單篇上限 200 則<br>好評、壞評＝誇或嫌該星座的貼文按讚數</span><b>@happydoogielife</b></div></section>'
    tot={r["k"]:r for r in rows}
    def box(key,fld,ttl,c):
        o=f'<div class="panel two {c}"><h2>{st}{ttl}</h2>'
        for x in d[key]:
            o+=f'<div class="it">{figure(x["k"],100,3.4,1.5)}<div><div class="nm">{x["k"]}</div><div class="t">共 {f(tot[x["k"]][fld])} 讚</div></div><div><div class="q">「{e(x["q"]).replace("｜","<br>")}」</div><div class="m"><span>{H}{f(x["l"])}</span><span>{C}{f(x["c"])}</span><span>@{e(x["u"])}</span></div></div></div>'
        return o+'</div>'
    b=f'<section class="card" id="b">{stars(1080,1350,620,sg+1,44,CL)}{MOON}<h1>好評 vs 壞評</h1><div class="sub">{rng}　脆友怎麼說</div>{box("good","pos","好評最多讚","")}{box("bad","neg","壞評最多讚","bad")}<div class="ft"><span>誇星座的 {d["npos"]} 篇、嫌星座的 {d["nneg"]} 篇，依按讚數加總<br>引用節錄自 Threads 原文，帳號已遮蔽</span><b>@happydoogielife</b></div></section>'
    o=f'<section class="card og" id="o">{stars(1200,630,260,sg,22,((40,40,700,600),))}{figure(rows[0]["k"],470,2,.7,"hero")}<h1>脆友星座週榜</h1><div class="sub">{rng}　happydog.tw</div><ol>'+"".join(f'<li><b>{i+1}</b>{gl(r["k"])}<span>{r["k"]}座</span><span>{f(r["n"])}</span></li>' for i,r in enumerate(rows[:3]))+'</ol></section>'
    return f'<!DOCTYPE html><meta charset=utf-8><style>{CSS}</style>{a}{b}{o}'
def render(src,out):
    d=json.loads(pathlib.Path(src).read_text(encoding="utf-8"))
    with sync_playwright() as p:
        b=p.chromium.launch();g=b.new_page(viewport={"width":1200,"height":1350});g.set_content(build(d));g.wait_for_timeout(300)
        bad=g.evaluate("[...document.querySelectorAll('.card')].filter(c=>c.querySelector('.ft')&&c.querySelector('.ft').getBoundingClientRect().bottom>c.getBoundingClientRect().bottom-44||[...c.querySelectorAll('.q,.t,.b')].some(x=>x.scrollWidth>x.clientWidth+1)).map(c=>c.id)")
        for i,n in (("a","card"),("b","card2"),("o","og")): g.locator("#"+i).screenshot(path=str(pathlib.Path(out)/f"{n}.png"))
        b.close()
    print("overflow:",bad or "none");return bad
if __name__=="__main__": sys.exit(1 if render(*sys.argv[1:3]) else 0)
