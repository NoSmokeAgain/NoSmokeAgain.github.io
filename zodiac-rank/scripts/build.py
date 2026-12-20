#!/usr/bin/env python3
"""脆友星座週榜：讀 data/<年>-w<週>.json，產生每週頁、總覽頁、12 個星座頁（signs.py）、圖卡、分享圖、sitemap、首頁縮圖。
用法：python3 zodiac-rank/scripts/build.py   （資料沒變就不重畫圖；--force 全部重畫）欄位見 README.md。"""
import json,html,sys,hashlib,pathlib
from PIL import Image
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT.parent/"tools")]
from dates import with_year
from sky import S,figure,stars
import card,signs
BASE="https://happydog.tw/zodiac-rank/";NAME="脆友星座週榜"
e=lambda s:html.escape(str(s),quote=True);f=lambda n:f"{n:,}"
GA='''<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->'''
def label(d): y,w=d["week"].split("-w"); return f"{y} 第 {int(w)} 週"
def page(title,desc,url,img,ld,body,typ="article"):
    return f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
{GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#14163f">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="{typ}">
<meta property="og:site_name" content="快樂小狗 HappyDog">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/zodiac-rank/style.css">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},ensure_ascii=False).replace("</","<"+chr(92)+"/")}</script>
</head>
<body>{stars(600,1000,90,5,16)}<div class="wrap">
{body}
<footer>資料整理自 Threads 公開貼文，是用關鍵字搜尋得到的範圍，不是全站統計。誇或嫌由人工智慧逐篇判讀，可能有誤差。結果只反映網友這週在聊什麼，不代表星座真的如此。引用為節錄，帳號已遮蔽。<br><a href="https://happydog.tw/">快樂小狗 HappyDog</a>・<a href="https://www.threads.com/@happydog.tw" rel="me">Threads @happydog.tw</a></footer>
</div></body></html>
'''
CRUMB=lambda d=None:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"快樂小狗 HappyDog","item":"https://happydog.tw/"},{"@type":"ListItem","position":2,"name":NAME,"item":BASE}]+([{"@type":"ListItem","position":3,"name":label(d),"item":f'{BASE}{d["week"]}/'}] if d else [])}
def ilist(d,u):return {"@type":"ItemList","name":f'{NAME} {d["range"]}',"numberOfItems":12,"itemListElement":[{"@type":"ListItem","position":i+1,"name":r["k"]+"座","url":f'{u}#{S[r["k"]][0]}'} for i,r in enumerate(d["rows"])]}
def ranks(d,prev,link=""):
    old={r["k"]:i for i,r in enumerate(prev["rows"])} if prev else {};M=d["rows"][0]["n"];o='<div class="box">'
    for i,r in enumerate(d["rows"]):
        ch=""
        if prev: c=old[r["k"]]-i;ch=f"・上升 {c} 名" if c>0 else f"・下降 {-c} 名" if c<0 else "・持平"
        t=f'{r["k"]}座'; t=f'<a href="/zodiac-rank/{S[r["k"]][0]}/">{t}</a>'
        o+=f'''<section class="s{" top" if i<3 else ""}" id="{S[r["k"]][0]}">{figure(r["k"],64,3.2,1.4)}<div><h3><b>{i+1}</b>{t}<small>{S[r["k"]][2]}{ch}</small></h3><div class="bar"><i style="width:{r["n"]/M*100:.1f}%"></i></div><div class="num"><span>討論度 <b>{f(r["n"])}</b></span><span>好評 {f(r["pos"])} 讚</span><span>壞評 {f(r["neg"])} 讚</span></div>{"" if link else f'<p>{e(r["note"])}</p>'}</div></section>
'''
    return o+"</div>"
def quotes(d):
    def b(key,ttl,c): return f'<div class="box {c}"><h2>{ttl}</h2>'+"".join(f'<blockquote><strong>{x["k"]}座</strong><p>「{e(x["q"].replace("｜",""))}」</p><cite>@{e(x["u"])}　{f(x["l"])} 讚・{f(x["c"])} 則留言</cite></blockquote>' for x in d[key])+'</div>'
    return f'<div class="two">{b("good","好評最多讚","")}{b("bad","壞評最多讚","bad")}</div>'
ALIAS={"牡羊":["白羊"],"天秤":["天平座"],"射手":["人馬座"],"摩羯":["魔羯","山羊座"]}  # 原文節錄可能用別名（例：魔羯）
def check(d):
    ns=[r["n"] for r in d["rows"]];assert sorted(r["k"] for r in d["rows"])==sorted(S),d["week"]+" 星座不是 12 個"
    assert ns==sorted(ns,reverse=True),d["week"]+" 沒有依討論度排序";t={r["k"]:r for r in d["rows"]}
    for key,fl in (("good","pos"),("bad","neg")):
        v=[t[x["k"]][fl] for x in d[key]];assert v==sorted((r[fl] for r in d["rows"]),reverse=True)[:len(v)],f'{d["week"]} {key} 不是讚數最高的星座'
        for x in d[key]: assert x["l"]<=t[x["k"]][fl] and any(a in x["q"] for a in [x["k"]]+ALIAS.get(x["k"],[])),f'{d["week"]} {x["q"]} 數字或星座對不上'
def main():
    ds=sorted((json.loads(p.read_text(encoding="utf-8")) for p in (ROOT/"data").glob("*-w*.json")),key=lambda d:d["week"],reverse=True)
    raw={d["week"]:d["range"] for d in ds}
    for k,d in enumerate(ds):
        check(d);signs.check(d);d["range"]=with_year(raw[d["week"]],d["date"]);prev=ds[k+1] if k+1<len(ds) else None
        out=ROOT/d["week"];out.mkdir(exist_ok=True);u=f'{BASE}{d["week"]}/';src=ROOT/"data"/f'{d["week"]}.json'
        sig=hashlib.sha1(src.read_bytes()).hexdigest()[:12];sf=out/".sig"
        if "--force" in sys.argv or not sf.exists() or sf.read_text()!=sig:
            if card.render(src,out): sys.exit("圖卡文字溢出，縮短 q")
            sf.write_text(sig)
        r=d["rows"];top="、".join(x["k"]+"座" for x in r[:3])
        title=f'{r[0]["k"]}座第一｜12 星座 Threads 討論度排名（{d["range"]}）'
        desc=f'{d["range"]} Threads 12 星座討論度前三名：{top}。好評最多讚的是{d["good"][0]["k"]}座，壞評最多讚的是{d["bad"][0]["k"]}座。'
        nav='<nav class="pn">'+(f'<a href="/zodiac-rank/{prev["week"]}/">← 上一週</a>' if prev else "<span></span>")+(f'<a href="/zodiac-rank/{ds[k-1]["week"]}/">下一週 →</a>' if k else "")+"</nav>"
        art={"@type":"Article","headline":title,"description":desc,"inLanguage":"zh-Hant","datePublished":d.get("published",d["date"]),"dateModified":d["date"],"mainEntityOfPage":u,"image":[u+"og.png",u+"card.png",u+"card2.png"],"author":{"@type":"Person","name":"Smartie","url":"https://www.threads.com/@happydog.tw"},"publisher":{"@type":"Organization","name":"快樂小狗 HappyDog","url":"https://happydog.tw/"}}
        body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › <a href="/zodiac-rank/">{NAME}</a> › {label(d)}</p>
<div class="head"><h1>12 星座 Threads 討論度排名<span class="dt">{d["range"]}</span></h1>{figure(r[0]["k"],132,2.4,.9)}</div><p class="lead">{e(d["summary"])}</p>
<p class="meta">近 7 天抓到 {f(d["found"])} 篇，採計 {f(d["posts"])} 篇，<time datetime="{d["date"]}">更新於 {d["date"].replace("-","/")}</time></p>
<h2>這週大家在聊誰</h2>{ranks(d,prev)}
<h2>脆友怎麼說</h2>{quotes(d)}
<h2>怎麼算的</h2><p>討論度是有效貼文數加留言數，單篇留言最多計 200 則，避免一篇爆文決定名次。好評、壞評是這週誇該星座（{d["npos"]} 篇）和嫌該星座（{d["nneg"]} 篇）的貼文按讚數加總。一次點名 4 個以上星座的貼文、運勢、占卜業配、徵友和生日祝賀不算。</p>
<h2>圖卡版</h2><div class="cards"><img src="card.png" width="1080" height="1350" loading="lazy" alt="{e(desc)}"><img src="card2.png" width="1080" height="1350" loading="lazy" alt="{d["range"]} 12 星座好評與壞評"></div>
{nav}'''
        (out/"index.html").write_text(page(title,desc,u,u+"og.png",[art,ilist(d,u),CRUMB(d)],body),encoding="utf-8")
    ok=signs.build(ds,page,BASE,NAME);d=ds[0];u=f'{BASE}{d["week"]}/'
    title=f"{NAME} {d['date'][:4]}｜12 星座每週 Threads 討論度排名";desc="每週統計 Threads 上 12 星座的討論度，附好評和壞評各拿多少讚，歷史週榜都留著。"
    arch="".join(f'<li><a href="/zodiac-rank/{x["week"]}/">{x["range"]}</a><span>{"、".join(r["k"] for r in x["rows"][:3])}</span></li>' for x in ds)
    body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › {NAME}</p>
<div class="head"><h1>{NAME}<span class="dt">每週日更新</span></h1>{figure(d["rows"][0]["k"],132,2.4,.9)}</div><p class="lead">{desc}</p>
<h2>最新一週（{d["range"]}）</h2><p>{e(d["summary"])}</p>{ranks(d,ds[1] if len(ds)>1 else None,f'/zodiac-rank/{d["week"]}/')}
<a class="cta" href="/zodiac-rank/{d["week"]}/">看每個星座在聊什麼</a>
<h2>歷史週榜</h2><div class="box"><ul class="arch">{arch}</ul></div>'''
    (ROOT/"index.html").write_text(page(title,desc,BASE,u+"og.png",[{"@type":"CollectionPage","name":NAME,"url":BASE,"description":desc,"inLanguage":"zh-Hant","dateModified":d["date"]},ilist(d,u),CRUMB()],body,"website"),encoding="utf-8")
    (ROOT/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+f'  <url><loc>{BASE}</loc><lastmod>{d["date"]}</lastmod></url>\n'+"".join(f'  <url><loc>{BASE}{x["week"]}/</loc><lastmod>{x["date"]}</lastmod><image:image><image:loc>{BASE}{x["week"]}/card.png</image:loc></image:image></url>\n' for x in ds)+"".join(f'  <url><loc>{BASE}{x}/</loc><lastmod>{d["date"]}</lastmod></url>\n' for x in ok)+"</urlset>\n",encoding="utf-8")
    Image.open(ROOT/d["week"]/"card.png").convert("RGB").crop((0,0,878,1350)).resize((390,600)).save(ROOT.parent/"assets/thumbs/zodiac-rank.jpg",quality=82)
    print(len(ds),"weeks, latest",u,"| 星座頁可收錄",len(ok),"/ 12")
main()
