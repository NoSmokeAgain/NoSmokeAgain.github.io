#!/usr/bin/env python3
"""脆友電影週榜：讀 data/<年>-w<週>.json，產生每週頁、總覽頁、圖卡 card.png / card2.png、分享圖 og.png、sitemap、首頁縮圖。
用法：python3 movie-rank/scripts/build.py（資料沒變就不重畫圖；--force 全部重畫）。欄位見 README.md。"""
import json,html,sys,hashlib,subprocess,pathlib,math
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT.parent/"tools"));from dates import with_year
BASE="https://happydog.tw/movie-rank/";NAME="脆友電影週榜"
e=lambda s:html.escape(str(s),quote=True)
GA='''<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->'''
def label(d): y,w=d["week"].split("-w"); return f"{y} 第 {int(w)} 週"
def stars(r):
    v=r["star"]
    if v is None: return f'<span class="st na">★★★★★<b>{e(r.get("label","—"))}</b></span>'
    n=math.floor(v+0.3); return f'<span class="st">{"★"*n}<i>{"★"*(5-n)}</i><b>{v:.1f}</b></span>'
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
<link rel="stylesheet" href="/movie-rank/style.css">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},ensure_ascii=False).replace("</","<\\/")}</script>
</head>
<body><div class="wrap">
{body}
<footer>資料整理自 Threads 公開貼文。討論數＝近 7 天提到片名的貼文數加上這些貼文的留言數，是用關鍵字搜尋得到的範圍，不是全站統計。星等＝貼文中好評的比例換算成 5 顆星，未上映或樣本太少的不評。評論各取按讚最多的一則，帳號已遮蔽。票房來自開眼電影網台北週末票房與片商公告。<br><a href="https://happydog.tw/">快樂小狗 HappyDog</a>・<a href="https://www.threads.com/@happydoogielife" rel="me">Threads @happydoogielife</a></footer>
</div></body></html>
'''
def films(d):
    M=d["rows"][0]["n"];o=""
    for i,r in enumerate(d["rows"]):
        v=lambda c,x,lab:f'<blockquote class="{c}"><p>{e(x[0])}</p><cite>{lab}・@{e(x[1])}<span>♥ {e(x[2])}<i>💬 {e(x[3])}</i></span></cite></blockquote>'
        two=""
        if r["good"] or r["bad"]:
            two='<div class="two">'+(v("g",r["good"],"好評") if r["good"] else '<p class="none">本週沒抓到明顯好評</p>')+(v("n",r["bad"],"負評") if r["bad"] else '<p class="none">本週沒抓到明顯負評</p>')+'</div>'
        o+=f'''<section id="{e(r["slug"])}"><h2><span class="rk">{i+1}</span><span class="tg{" nf" if r["type"]=="Netflix" else ""}">{e(r["type"])}</span>{e(r["t"])}</h2>
<p class="num"><b>{r["n"]:,}</b> 則討論</p><div class="bar"><i style="width:{r["n"]/M*100:.1f}%"></i></div>
<div class="facts"><span>脆友評價 {stars(r)}</span><span>{e(r["bo"])}</span></div>
<p class="note">{e(r["note"])}</p>{two}</section>
'''
    return o
CRUMB=lambda d=None:{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"快樂小狗 HappyDog","item":"https://happydog.tw/"},{"@type":"ListItem","position":2,"name":NAME,"item":BASE}]+([{"@type":"ListItem","position":3,"name":label(d),"item":f'{BASE}{d["week"]}/'}] if d else [])}
def itemlist(d,u):return {"@type":"ItemList","name":f'{NAME} {d["range"]}',"numberOfItems":len(d["rows"]),"itemListElement":[{"@type":"ListItem","position":i+1,"name":r["t"],"url":f'{u}#{r["slug"]}'} for i,r in enumerate(d["rows"])]}
def og(d,out):
    li="".join(f'<div><b>{i+1}</b>{e(r["t"])}<i>{r["n"]:,}</i></div>' for i,r in enumerate(d["rows"][:3]))
    h=f'''<meta charset=utf-8><style>*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:630px;background:#121212;color:#f2efe8;font-family:"Noto Sans CJK TC",sans-serif;padding:56px 64px;border:10px solid #e8b931}}
h1{{font-size:76px;font-weight:900;line-height:1.1}}p{{font-size:28px;color:#bdb8ad;margin:12px 0 26px}}div{{display:flex;align-items:center;border-top:2px solid #2e2e2e;padding:18px 0;font-size:42px;font-weight:800}}div b{{color:#e8b931;width:56px}}div i{{margin-left:auto;font-style:normal;color:#e8b931}}</style>
<h1>本週脆上最多人聊的電影</h1><p>{e(d["range"])}　依 Threads 討論數排序　happydog.tw</p>{li}'''
    with sync_playwright() as p:
        g=p.chromium.launch().new_page(viewport={"width":1200,"height":630});g.set_content(h);g.screenshot(path=str(out))
def main():
    ds=sorted((json.loads(f.read_text(encoding="utf-8")) for f in (ROOT/"data").glob("*-w*.json")),key=lambda d:d["week"],reverse=True)
    for d in ds: d["range"]=with_year(d["range"],d["date"])
    for k,d in enumerate(ds):
        ns=[r["n"] for r in d["rows"]];assert ns==sorted(ns,reverse=True),d["week"]+" 沒有依討論數排序"
        out=ROOT/d["week"];out.mkdir(exist_ok=True);u=f'{BASE}{d["week"]}/'
        src=ROOT/"data"/f'{d["week"]}.json';sig=hashlib.sha1(src.read_bytes()).hexdigest()[:12];sf=out/".sig"
        if "--force" in sys.argv or not sf.exists() or sf.read_text()!=sig or not (out/"card2.png").exists():
            subprocess.run([sys.executable,str(ROOT/"scripts/card.py"),str(src),str(out)],check=True)
            og(d,out/"og.png");sf.write_text(sig)
        tt=[r["t"] for r in d["rows"]]
        title=f'本週最多人聊的電影：{tt[0]}、{tt[1]}｜{NAME}（{d["range"]}）'
        desc=f'{d["range"]} Threads 討論度最高的電影：'+"、".join(tt)+"。附脆友星等、票房，好評負評各一則。"
        nav='<nav class="pn">'+(f'<a href="/movie-rank/{ds[k+1]["week"]}/">← 上一週 {e(ds[k+1]["range"])}</a>' if k+1<len(ds) else "<span></span>")+(f'<a href="/movie-rank/{ds[k-1]["week"]}/">下一週 {e(ds[k-1]["range"])} →</a>' if k else "")+"</nav>"
        toc='<ol class="toc">'+"".join(f'<li><a href="#{e(r["slug"])}">{e(r["t"])}</a><b>{r["n"]:,}</b></li>' for r in d["rows"])+"</ol>"
        art={"@type":"Article","headline":title,"description":desc,"inLanguage":"zh-Hant","datePublished":d.get("published",d["date"]),"dateModified":d["date"],"mainEntityOfPage":u,"image":[u+"og.png",u+"card.png",u+"card2.png"],"author":{"@type":"Person","name":"Smartie","url":"https://www.threads.com/@happydoogielife"},"publisher":{"@type":"Organization","name":"快樂小狗 HappyDog","url":"https://happydog.tw/"}}
        body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › <a href="/movie-rank/">{NAME}</a> › {label(d)}</p>
<h1>本週脆上最多人聊的電影（{e(d["range"])}）</h1><p class="lead">{e(d["summary"])}</p><p class="meta"><time datetime="{d["date"]}">更新於 {d["date"].replace("-","/")}</time></p>
{toc}{films(d)}<section><h2>圖卡版</h2><img src="card.png" width="1080" height="1350" loading="lazy" alt="{e(NAME)} {e(d["range"])} 討論度排行"><img src="card2.png" width="1080" height="1350" loading="lazy" alt="{e(NAME)} {e(d["range"])} 好評與負評"></section>
{nav}'''
        (out/"index.html").write_text(page(title,desc,u,u+"og.png",[art,itemlist(d,u),CRUMB(d)],body),encoding="utf-8")
    d=ds[0];u=f'{BASE}{d["week"]}/'
    title=f"{NAME} {d['date'][:4]}｜本週 Threads 最多人討論的電影、評價與票房";desc="每週整理 Threads 上討論度最高的院線片與 Netflix 電影，附脆友星等、票房，好評負評各一則，歷史週榜都留著。"
    arch="".join(f'<li><a href="/movie-rank/{x["week"]}/">{e(x["range"])}</a><span>{e("、".join(r["t"] for r in x["rows"][:3]))}</span></li>' for x in ds)
    body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › {NAME}</p>
<h1>{NAME}</h1><p class="lead">{desc}每週一更新。</p>
<h2>最新一週（{e(d["range"])}）</h2><p>{e(d["summary"])}</p><ol class="toc">{"".join(f'<li><a href="/movie-rank/{d["week"]}/#{e(r["slug"])}">{e(r["t"])}</a><b>{r["n"]:,}</b></li>' for r in d["rows"])}</ol>
<a class="cta" href="/movie-rank/{d["week"]}/">看評價和票房</a>
<h2>歷史週榜</h2><ul class="arch">{arch}</ul>
<h2>怎麼排的</h2><p>每週用片名搜尋近 7 天的 Threads 貼文，把提到片名的貼文數加上它們的留言數，當作討論數排序。星等是好評貼文佔好評加負評的比例，換算成 5 顆星；還沒上映、或提到的貼文太少的片不給星。好評和負評各挑按讚最多的一則，逐篇看過、確定真的在評這部片才放上來。</p>'''
    (ROOT/"index.html").write_text(page(title,desc,BASE,u+"og.png",[{"@type":"CollectionPage","name":NAME,"url":BASE,"description":desc,"inLanguage":"zh-Hant","dateModified":d["date"]},itemlist(d,u),CRUMB()],body,"website"),encoding="utf-8")
    (ROOT/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+f'  <url><loc>{BASE}</loc><lastmod>{d["date"]}</lastmod></url>\n'+"".join(f'  <url><loc>{BASE}{x["week"]}/</loc><lastmod>{x["date"]}</lastmod><image:image><image:loc>{BASE}{x["week"]}/card.png</image:loc></image:image><image:image><image:loc>{BASE}{x["week"]}/card2.png</image:loc></image:image></url>\n' for x in ds)+"</urlset>\n",encoding="utf-8")
    Image.open(ROOT/d["week"]/"card.png").convert("RGB").crop((0,0,878,1350)).resize((390,600)).save(ROOT.parent/"assets/thumbs/movie-rank.jpg",quality=82)
    print(len(ds),"weeks, latest",u)
main()
