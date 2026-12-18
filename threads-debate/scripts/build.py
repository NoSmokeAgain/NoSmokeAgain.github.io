#!/usr/bin/env python3
"""Threads 吵架週榜：讀 data/<年>-w<週>.json，產生每週頁、首頁、圖卡、分享圖、sitemap。
用法：python3 threads-debate/scripts/build.py   （圖已存在且資料沒變就不重畫；--force 全部重畫）
同一週重跑會覆蓋同一頁。JSON 欄位見 README.md。"""
import json,html,sys,hashlib,subprocess,pathlib
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT.parent/"tools"));from dates import with_year
BASE="https://happydog.tw/threads-debate/"
NAME="Threads 吵架週榜"
e=lambda s:html.escape(str(s),quote=True)
GA='''<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->'''
def label(d): y,w=d["week"].split("-w"); return f"{y} 第 {int(w.rstrip('b'))} 週"+("（週五版）" if w.endswith("b") else "")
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
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="{typ}">
<meta property="og:site_name" content="快樂小狗 HappyDog">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/threads-debate/style.css">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},ensure_ascii=False).replace("</","<\\/")}</script>
</head>
<body><div class="wrap">
{body}
<footer>資料整理自 Threads 公開貼文，以單篇貼文的留言數排序，是用關鍵字搜尋得到的範圍，不是全站統計。留言內容經改寫、帳號已遮蔽。不收選舉口水戰，也不收攻擊特定族群的題目。<br><a href="https://happydog.tw/">快樂小狗 HappyDog</a>・<a href="https://www.threads.com/@happydoogielife" rel="me">Threads @happydoogielife</a></footer>
</div></body></html>
'''
def topics(d):
    M=d["rows"][0]["n"];o=""
    for i,r in enumerate(d["rows"]):
        v=lambda c,x:f'<blockquote class="{c}"><p>{e(x[0])}</p><cite>@{e(x[1])}<span>♥ {e(x[2])}</span></cite></blockquote>'
        o+=f'''<section id="t{i+1}"><h2><span class="rk">{i+1}</span>{e(r["t"])}</h2>
<p class="num"><b>{r["n"]:,}</b> 則留言・{e(r["k"])} 個讚</p><div class="bar"><i style="width:{r["n"]/M*100:.1f}%"></i></div>
<p>{e(r["c"])}。</p><div class="two">{v("a",r["a"])}{v("b",r["b"])}</div><p class="note">{e(r.get("note",""))}</p></section>
'''
    if d["calm"]: o+='<section><h2>留言很多，但沒吵起來</h2><ul>'+"".join(f"<li>{e(c)}</li>" for c in d["calm"])+"</ul></section>\n"
    return o
CRUMB=lambda d=None:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"快樂小狗 HappyDog","item":"https://happydog.tw/"},{"@type":"ListItem","position":2,"name":NAME,"item":BASE}]+([{"@type":"ListItem","position":3,"name":label(d),"item":f'{BASE}{d["week"]}/'}] if d else [])}
def itemlist(d,u):return {"@type":"ItemList","name":f'{NAME} {d["range"]}',"numberOfItems":len(d["rows"]),"itemListElement":[{"@type":"ListItem","position":i+1,"name":r["t"],"url":f"{u}#t{i+1}"} for i,r in enumerate(d["rows"])]}
def og(d,out):
    li="".join(f'<div><b>{i+1}</b>{e(r["t"])}<i>{r["n"]:,}</i></div>' for i,r in enumerate(d["rows"][:3]))
    h=f'''<meta charset=utf-8><style>*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:630px;background:#17191f;color:#f4f1ea;font-family:"Noto Sans CJK TC",sans-serif;padding:56px 64px}}
h1{{font-size:76px;font-weight:900;line-height:1.1}}p{{font-size:28px;color:#a9abb3;margin:12px 0 26px}}div{{display:flex;align-items:center;border-top:2px solid #30333d;padding:20px 0;font-size:42px;font-weight:800}}div b{{color:#ffc93c;width:56px}}div i{{margin-left:auto;font-style:normal;color:#ffc93c}}</style>
<h1>本週 Threads 吵什麼</h1><p>{e(d["range"])}　依單篇留言數排序　happydog.tw</p>{li}'''
    with sync_playwright() as p:
        g=p.chromium.launch().new_page(viewport={"width":1200,"height":630});g.set_content(h);g.screenshot(path=str(out))
def main():
    ds=sorted((json.loads(f.read_text(encoding="utf-8")) for f in (ROOT/"data").glob("*-w*.json")),key=lambda d:d["week"],reverse=True)
    for d in ds: d["range"]=with_year(d["range"],d["date"])
    for k,d in enumerate(ds):
        ns=[r["n"] for r in d["rows"]];assert ns==sorted(ns,reverse=True),d["week"]+" 沒有依留言數排序"
        out=ROOT/d["week"];out.mkdir(exist_ok=True);u=f'{BASE}{d["week"]}/'
        src=ROOT/"data"/f'{d["week"]}.json';sig=hashlib.sha1(src.read_bytes()).hexdigest()[:12];sf=out/".sig"
        if "--force" in sys.argv or not sf.exists() or sf.read_text()!=sig or not (out/"card.png").exists():
            for n in ("card","og"):
                t=out/f".{n}.png"
                if n=="card": subprocess.run([sys.executable,str(ROOT/"scripts/card.py"),str(src),str(t)],check=True)
                else: og(d,t)
                Image.open(t).convert("RGB").quantize(256,method=Image.Quantize.MEDIANCUT,dither=0).save(out/f"{n}.png",optimize=True)  # 縮成 256 色，約原檔三分之一;t.unlink()
            sf.write_text(sig)
        tt=[r["t"] for r in d["rows"]]
        title=f'{tt[0]}？本週 Threads 吵什麼（{d["range"]}）'
        desc=f'{d["range"]} Threads 留言最多的五個爭議話題：'+"、".join(tt)+"。兩邊說法和留言數一次看。"
        nav='<nav class="pn">'+(f'<a href="/threads-debate/{ds[k+1]["week"]}/">← 上一週 {e(ds[k+1]["range"])}</a>' if k+1<len(ds) else "<span></span>")+(f'<a href="/threads-debate/{ds[k-1]["week"]}/">下一週 {e(ds[k-1]["range"])} →</a>' if k else "")+"</nav>"
        toc='<ol class="toc">'+"".join(f'<li><a href="#t{i+1}">{e(r["t"])}</a><b>{r["n"]:,}</b></li>' for i,r in enumerate(d["rows"]))+"</ol>"
        art={"@type":"Article","headline":title,"description":desc,"inLanguage":"zh-Hant","datePublished":d.get("published",d["date"]),"dateModified":d["date"],"mainEntityOfPage":u,"image":[u+"og.png",u+"card.png"],"author":{"@type":"Person","name":"Smartie","url":"https://www.threads.com/@happydoogielife"},"publisher":{"@type":"Organization","name":"快樂小狗 HappyDog","url":"https://happydog.tw/"}}
        body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › <a href="/threads-debate/">{NAME}</a> › {label(d)}</p>
<h1>本週 Threads 吵什麼 <span class="dt">{e(d["range"])}</span></h1><p class="lead">{e(d["summary"])}</p><p class="meta">近 7 天 {d["posts"]} 篇貼文，<time datetime="{d["date"]}">更新於 {d["date"].replace("-","/")}</time></p>
{toc}{topics(d)}<section><h2>圖卡版</h2><img src="card.png" width="1080" height="1350" loading="lazy" alt="{e(desc)}"></section>
{nav}'''
        (out/"index.html").write_text(page(title,desc,u,u+"og.png",[art,itemlist(d,u),CRUMB(d)],body),encoding="utf-8")
    d=ds[0];u=f'{BASE}{d["week"]}/'
    title=f"{NAME} {d['date'][:4]}｜每週 Threads 網友在吵什麼";desc="每週整理 Threads 留言最多的五個爭議話題，附兩邊說法、留言數和讚數，歷史週榜都留著。"
    arch="".join(f'<li><a href="/threads-debate/{x["week"]}/">{e(x["range"])}</a><span>{e("、".join(r["t"] for r in x["rows"][:3]))}</span></li>' for x in ds)
    body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › {NAME}</p>
<h1>{NAME}</h1><p class="lead">{desc}每週五更新。</p>
<h2>最新一週（{e(d["range"])}）</h2><p>{e(d["summary"])}</p><ol class="toc">{"".join(f'<li><a href="/threads-debate/{d["week"]}/#t{i+1}">{e(r["t"])}</a><b>{r["n"]:,}</b></li>' for i,r in enumerate(d["rows"]))}</ol>
<a class="cta" href="/threads-debate/{d["week"]}/">看兩邊怎麼說</a>
<h2>歷史週榜</h2><ul class="arch">{arch}</ul>
<h2>怎麼排的</h2><p>每週用一組固定關鍵字，加上當週的爭議話題，搜尋近 7 天的 Threads 貼文，依單篇留言數排序，再逐篇看留言，確認真的有兩種說法才上榜。留言一面倒的會另外列。</p>'''
    (ROOT/"index.html").write_text(page(title,desc,BASE,u+"og.png",[{"@type":"CollectionPage","name":NAME,"url":BASE,"description":desc,"inLanguage":"zh-Hant","dateModified":d["date"]},itemlist(d,u),CRUMB()],body,"website"),encoding="utf-8")
    (ROOT/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+f'  <url><loc>{BASE}</loc><lastmod>{d["date"]}</lastmod></url>\n'+"".join(f'  <url><loc>{BASE}{x["week"]}/</loc><lastmod>{x["date"]}</lastmod><image:image><image:loc>{BASE}{x["week"]}/card.png</image:loc></image:image></url>\n' for x in ds)+"</urlset>\n",encoding="utf-8")
    Image.open(ROOT/d["week"]/"card.png").convert("RGB").crop((0,0,878,1350)).resize((390,600)).save(ROOT.parent/"assets/thumbs/threads-debate.jpg",quality=82)
    print(len(ds),"weeks, latest",u)
main()
