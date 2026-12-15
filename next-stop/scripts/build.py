#!/usr/bin/env python3
"""脆友下一站：讀 data/<年>-w<ISO週>.json 與 data/places.json，產生總覽頁、每週頁、目的地頁、年度頁（滿兩週起）、圖卡、分享圖、sitemap、首頁縮圖。
用法：python3 next-stop/scripts/build.py（--force 重畫全部圖）。之後跑 python3 tools/build_site.py --home。欄位見 README.md。"""
import json,html,sys,hashlib,pathlib,io
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT.parent/"tools"));from dates import with_year
sys.path.insert(0,str(ROOT/"scripts"));from routemap import route_map,card_map
import re
BASE="https://happydog.tw/next-stop/";NAME="脆友下一站";HOME="快樂小狗 HappyDog"
P=json.loads((ROOT/"data/places.json").read_text(encoding="utf-8"))
GEO=json.loads((ROOT/"data/geo.json").read_text(encoding="utf-8"))
def costs():
    """從下一站抽籤讀估價：地點 id → (機票, 雙人房一晚)"""
    g=ROOT.parent/"trip-draw/index.html";g=g.read_text(encoding="utf-8") if g.exists() else ""
    ns=dict(re.findall(r"(\w+):'(\w+)'",(re.search(r"const NS=\{(.*?)\};",g) or ["",""])[1]))
    return {ns.get(a,a):(c,k,int(f),int(h)) for a,c,k,f,h in re.findall(r"\{id:'(\w+)',city:'([^']+)',ctry:'([^']+)',code:'\w+',f:(\d+),h:(\d+)",g)}
COST=costs()
def mapof(rows,d,label,zoom=False):
    svg,off=route_map([(i+1,nm(r["id"]),f'/next-stop/{r["id"]}/',GEO.get(r["id"])) for i,r in rows],label,zoom)
    miss=[x["id"] for _,x in rows if x["id"] not in GEO]
    if miss: print("data/geo.json 缺座標：",miss)
    return svg+(f'<p class="off">地圖外：'+"、".join(f'<a href="{u}">第 {r} 名 {e(n)}</a>' for r,n,u in off)+"</p>" if off else "")
e=lambda s:html.escape(str(s),quote=True)
nm=lambda i:P[i][1]
full=lambda i:P[i][1] if P[i][0]==P[i][1] else P[i][0]+P[i][1]
w=lambda n:f"{n/1e4:.1f}".replace(".0","")+" 萬" if n>=1e4 else f"{n:,}"
CSSV=hashlib.sha1((ROOT/"style.css").read_bytes()).hexdigest()[:8]
GA='''<!--site:analytics-->
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}gtag('js',new Date());dataLayer.push({'gtm.start':new Date().getTime(),event:'gtm.js'});</script>
<script async src="https://www.googletagmanager.com/gtm.js?id=GTM-W59FJ5XL"></script>
<!--/site:analytics-->'''
def page(path,title,desc,h1,lead,body,img,ld,crumbs,typ="article",hero=""):
    u=BASE+path;bc=[(HOME,"https://happydog.tw/"),(NAME,BASE)]+crumbs
    ld=ld+[{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":a,"item":b} for i,(a,b) in enumerate(bc)]}]
    nav=" › ".join([f'<a href="{b}">{e("首頁" if a==HOME else a)}</a>' for a,b in bc[:-1]]+[e(bc[-1][0])])
    o=ROOT/path;o.mkdir(parents=True,exist_ok=True)
    (o/"index.html").write_text(f'''<!DOCTYPE html>
<html lang="zh-Hant">
<head>
{GA}
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{u}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="#191b1f">
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="{typ}">
<meta property="og:site_name" content="{HOME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+TC:wght@700;900&display=swap">
<link rel="stylesheet" href="/next-stop/style.css?v={CSSV}">
<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":ld},ensure_ascii=False).replace("</","<\\/")}</script>
</head>
<body><header class="top"><div><p class="meta">{nav}</p><h1>{e(h1)}</h1><p class="lead">{e(lead)}</p>{hero}</div></header>
<main class="wrap">
{body}
<footer>整理自 Threads 公開貼文，是用關鍵字搜尋得到的範圍，不是全站統計。內容經改寫，不放帳號。票價、營業時間、入境規定會變，出發前以官方公告為準。<br><a href="https://happydog.tw/">{HOME}</a>・<a href="https://www.threads.com/@happydoogielife" rel="me">Threads @happydoogielife</a></footer>
</main></body></html>
''',encoding="utf-8")
def board(rows,note=True):
    return '<ol class="board">'+"".join(f'<li><a href="/next-stop/{r["id"]}/"><span class="rk">{i+1}</span><span class="pl"><small>{e(P[r["id"]][0])}</small>{e(nm(r["id"]))}</span><span class="nt">{e(r["note"])}</span><span class="st"><b>{r["n"]:,}</b>則留言<br>❤ {w(r["k"])}</span></a></li>' for i,r in enumerate(rows))+"</ol>"
def ilist(name,ids): return {"@type":"ItemList","name":name,"numberOfItems":len(ids),"itemListElement":[{"@type":"ListItem","position":i+1,"name":full(x),"url":f"{BASE}{x}/"} for i,x in enumerate(ids)]}
def art(t,desc,u,pub,mod,img): return {"@type":"Article","headline":t,"description":desc,"inLanguage":"zh-Hant","datePublished":pub,"dateModified":mod,"mainEntityOfPage":u,"image":img,"author":{"@type":"Person","name":"Smartie","url":"https://www.threads.com/@happydoogielife"},"publisher":{"@type":"Organization","name":HOME,"url":"https://happydog.tw/"}}
def shot(b,h,W,H,out):
    g=b.new_page(viewport={"width":W,"height":H});g.set_content(h);g.wait_for_timeout(200)
    if W==1080:
        ov=g.evaluate("[...document.querySelectorAll('.q,.cy')].filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent)");assert not ov,f"圖卡文字太長：{ov}"
    Image.open(io.BytesIO(g.screenshot())).convert("RGB").quantize(256,method=Image.Quantize.MEDIANCUT,dither=0).save(out,optimize=True);g.close()
def og(title,sub,lines):
    li="".join(f'<div><b>{i}</b><span>{e(t)}</span><i>{e(n)}</i></div>' for i,t,n in lines)
    return f'''<meta charset=utf-8><style>*{{box-sizing:border-box;margin:0}}body{{width:1200px;height:630px;background:#191b1f;color:#f1efea;font-family:"Noto Sans CJK TC",sans-serif}}
header{{padding:52px 64px 26px}}h1{{font:900 80px/1.2 "Noto Serif CJK TC","Noto Serif TC",serif}}p{{font-size:28px;color:#969aa1;margin-top:8px}}div{{display:flex;align-items:center;border-top:1px solid #3a3d44;margin:0 64px;padding:22px 0;font-size:40px;font-weight:700}}div b{{color:#c9ad78;width:60px;flex:none}}div i{{margin-left:auto;font-style:normal;color:#c9ad78;white-space:nowrap;padding-left:20px}}span{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}</style><header><h1>{e(title)}</h1><p>{e(sub)}</p></header>{li}'''
def fresh(d,sig):
    f=d/".sig"
    if "--force" not in sys.argv and f.exists() and f.read_text()==sig and (d/"og.png").exists(): return False
    d.mkdir(parents=True,exist_ok=True);f.write_text(sig);return True
def main():
    ds=sorted((json.loads(f.read_text(encoding="utf-8")) for f in (ROOT/"data").glob("*-w*.json")),key=lambda d:d["week"],reverse=True)
    for d in ds: d["range"]=with_year(d["range"],d["date"])
    sm=[];hist={}
    for d in ds:
        ns=[r["n"] for r in d["rows"]];assert ns==sorted(ns,reverse=True),d["week"]+" 沒有依留言數排序"
        for i,r in enumerate(d["rows"]): hist.setdefault(r["id"],[]).append((d,i+1,r))
    years=sorted({d["week"][:4] for d in ds if sum(x["week"][:4]==d["week"][:4] for x in ds)>1},reverse=True)
    with sync_playwright() as pw:
        b=pw.chromium.launch();tpl=(ROOT/"scripts/card.html").read_text(encoding="utf-8")
        for d in ds:
            o=ROOT/d["week"]
            if fresh(o,hashlib.sha1((json.dumps(d,sort_keys=True)+tpl).encode()).hexdigest()[:12]) or not (o/"card.png").exists():
                c=dict(map=card_map([GEO.get(r["id"]) for r in d["rows"]],(ROOT/"land.svg").read_text()),cap=d.get("cap"),range=d["range"],posts=d["posts"],out=d.get("out",""),rows=[dict(r,place=P[r["id"]]) for r in d["rows"]])
                shot(b,tpl.replace("/*DATA*/null",json.dumps(c,ensure_ascii=False)),1080,1350,o/"card.png")
                shot(b,og("這週大家想去哪",f'{NAME}　{d["range"]}　happydog.tw',[(i+1,full(r["id"]),f'{r["n"]:,} 則留言') for i,r in enumerate(d["rows"][:3])]),1200,630,o/"og.png")
        for i,h in hist.items():
            d,rk,r=h[0]
            if fresh(ROOT/i,hashlib.sha1(json.dumps(r,sort_keys=True).encode()).hexdigest()[:12]):
                shot(b,og(f"{nm(i)}，大家在問什麼",f'{NAME}　第 {rk} 名　{d["range"]}　happydog.tw',[("·",p["t"],"") for p in r["points"][:3]]),1200,630,ROOT/i/"og.png")
        b.close()
    for k,d in enumerate(ds):
        u=f'{BASE}{d["week"]}/';t3="、".join(nm(r["id"]) for r in d["rows"][:3]);img=u+"og.png"
        title=f'{d["date"][:4]} 年 {d["month"]} 月出國去哪玩？{t3}最多人聊（{d["range"]}）｜{NAME}'
        desc=f'{d["range"]} Threads 上最多人討論的 10 個國外旅遊目的地：'+"、".join(nm(r["id"]) for r in d["rows"])+"。附留言數和大家在問的問題。"
        nav='<nav class="pn">'+(f'<a href="/next-stop/{ds[k+1]["week"]}/">← 上一週 {ds[k+1]["range"]}</a>' if k+1<len(ds) else "<span></span>")+(f'<a href="/next-stop/{ds[k-1]["week"]}/">下一週 {ds[k-1]["range"]} →</a>' if k else "")+"</nav>"
        more=f'<h2>第 11 到 {10+len(d["more"])} 名</h2><ol class="more" start="11">'+"".join(f"<li>{e(full(i))}（{n}）</li>" for i,n in d["more"])+"</ol><p class=\"meta\">括號內是留言數</p>" if d.get("more") else ""
        out=f'<p>沒列入：{e(d["out"])}。至少要有 5 篇貼文才排名，避免單篇爆紅就上榜。</p>' if d.get("out") else ""
        body=f'''<p class="meta">採計 {d["posts"]} 篇旅遊貼文，依留言數加總排名・<time datetime="{d["date"]}">{d["date"].replace("-","/")} 更新</time></p>
{board(d["rows"])}{more}{out}
<h2>圖卡版</h2><img src="card.png" width="1080" height="1350" loading="lazy" alt="{e(desc)}">
{nav}<p><a class="cta" href="/trip-draw/?top=1">隨機抽一個，順便估機票加住宿</a></p>'''
        page(d["week"]+"/",title,desc,f'{d["date"][:4]} 年 {d["month"]} 月出國，大家最想去哪（{d["range"]}）',d["summary"],body,img,[art(title,desc,u,d["published"],d["date"],[img,u+"card.png"]),ilist(f'{NAME} {d["range"]}',[r["id"] for r in d["rows"]])],[(d["range"],u)],hero=mapof(list(enumerate(d["rows"])),d,"從台北飛往本週前十名的航線圖"))
        sm.append((u,d["date"],u+"card.png"))
    for i,h in hist.items():
        d,rk,r=h[0];u=f"{BASE}{i}/";n=nm(i)
        title=f'{d["date"][:4]} {n}旅遊：{r["seo"]}｜{NAME}'
        desc=f'{n}旅遊討論整理：'+"、".join(p["t"] for p in r["points"])+f'。{d["range"]} 排名第 {rk}，{r["n"]:,} 則留言。'
        c=COST.get(i);cost="";hero=mapof([(rk-1,r)],d,f"從台北飛往{n}的航線",True) if GEO.get(i) else ""
        if c:
            one=round((c[2]+c[3]*2)/100)*100;desc+=f"一個人住 4 晚，機票加住宿約 NT${one:,}（估算）。"
            cost=f'<h2>去{e(n)}大概要花多少</h2><dl class="cost"><div><dt>來回機票</dt><dd>約 NT${c[2]:,}</dd></div><div><dt>雙人房一晚</dt><dd>約 NT${c[3]:,}</dd></div><div class="sum"><dt>一個人，住 4 晚</dt><dd>約 NT${one:,}</dd></div></dl><p class="meta">台北出發、經濟艙、中等飯店雙人房平分的粗估，不含吃和買。連假和旺季會更貴，以訂票網站為準。</p>'
        def pts(r): return "".join(f'<section class="pt"><h3>{e(p["t"])}</h3>'+(f'<p class="meta">❤ {w(p["k"])}・{p["n"]:,} 則留言</p>' if p.get("n") else "")+f'<p>{e(p["x"])}</p></section>' for p in r["points"])
        old="".join(f'<h2>{e(x["range"])} 在聊的</h2>{pts(y)}' for x,_,y in h[1:5])
        tr="".join(f'<tr><td><a href="/next-stop/{x["week"]}/">{x["range"]}</a></td><td>第 {a} 名</td><td>{y["n"]:,}</td><td>{y["p"]}</td></tr>' for x,a,y in h)
        same=[x["id"] for x in d["rows"] if x["id"]!=i and P[x["id"]][0]==P[i][0]];oth=[x["id"] for x in d["rows"] if x["id"]!=i and x["id"] not in same]
        body=f'''<p class="meta">整理自 {r["p"]} 篇貼文・<time datetime="{d["date"]}">{d["date"].replace("-","/")} 更新</time></p>
<h2>{e(d["range"])} 在聊的</h2>{pts(r)}{cost}{old}
<h2>歷週排名</h2><table><thead><tr><th>週次</th><th>名次</th><th>留言數</th><th>貼文數</th></tr></thead><tbody>{tr}</tbody></table>
<h2>其他目的地</h2><div class="chips">{"".join(f'<a href="/next-stop/{x}/">{e(nm(x))}</a>' for x in same+oth)}</div>
<p style="margin-top:28px"><a class="cta" href="/next-stop/">看這週完整排名</a></p>'''
        page(i+"/",title,desc,f"{full(i)}旅遊，大家都在問什麼",f'這週第 {rk} 名，{r["n"]:,} 則留言。{r["note"]}' if d is ds[0] else f'{d["range"]} 第 {rk} 名，{r["n"]:,} 則留言。{r["note"]}',body,u+"og.png",[art(title,desc,u,h[-1][0]["published"],d["date"],[u+"og.png"])|{"about":{"@type":"Place","name":full(i)}|({"geo":{"@type":"GeoCoordinates","longitude":GEO[i][0],"latitude":GEO[i][1]}} if i in GEO else {})}],[(n,u)],hero=hero)
        sm.append((u,d["date"],None))
    for y in years:
        ws=[d for d in ds if d["week"][:4]==y];a={}
        for d in ws:
            for j,r in enumerate(d["rows"]):
                z=a.setdefault(r["id"],[0,0,99,0]);z[0]+=r["n"];z[1]+=1;z[2]=min(z[2],j+1);z[3]+=r["k"]
        top=sorted(a.items(),key=lambda x:-x[1][0])[:30];u=f"{BASE}{y}/"
        title=f"{y} 國外旅遊熱門目的地排行（每週更新）｜{NAME}";desc=f'{y} 年 Threads 上最多人討論的國外旅遊目的地：{"、".join(nm(i) for i,_ in top[:5])}。依 {len(ws)} 期週榜的留言數累計。'
        page(y+"/",title,desc,f"{y} 國外旅遊熱門目的地",f"累計 {len(ws)} 期週榜的留言數，每週更新。",board([dict(id=i,n=z[0],k=z[3],note=f"上榜 {z[1]} 週，最高第 {z[2]} 名") for i,z in top]),f'{BASE}{ws[0]["week"]}/og.png',[ilist(f"{y} {NAME}年度排行",[i for i,_ in top])],[(y+" 年度排行",u)],"website")
        sm.append((u,ws[0]["date"],None))
    d=ds[0];t3="、".join(nm(r["id"]) for r in d["rows"][:3])
    title=f"{d['date'][:4]} 國外旅遊去哪玩？每週熱門目的地 Top 10｜{NAME}";desc=f'每週整理 Threads 上最多人討論的 10 個國外旅遊目的地，細到城市。本週前三名：{t3}。附留言數和大家在問的問題。'
    arch="".join(f'<li><a href="/next-stop/{x["week"]}/">{x["range"]}</a><span>{e("、".join(nm(r["id"]) for r in x["rows"][:5]))}</span></li>' for x in ds)
    yl="<h2>年度排行</h2><ul>"+"".join(f'<li><a href="/next-stop/{y}/">{y} 熱門目的地</a></li>' for y in years)+"</ul>" if years else ""
    body=f'''<h2 style="margin-top:8px">最新一週（{d["range"]}）</h2><p>{e(d["summary"])}</p>{board(d["rows"])}
<p><a href="/next-stop/{d["week"]}/">看 11 名以後和圖卡</a></p>
<p><a class="cta" href="/trip-draw/?top=1">隨機抽一個，順便估機票加住宿</a></p>{yl}
<h2>歷史週榜</h2><ul class="arch">{arch}</ul>
<h2>怎麼排的</h2><p>先用「旅遊推薦」「自由行」「獨旅」這類通用詞，看大家在聊哪些地方，再把候選城市用同一種搜法各搜一次，看近 7 天的 Threads 貼文。逐篇判斷是不是在講去那裡旅遊，離題、業配、重複轉貼和外文貼文都剔除。</p><p>排名看留言數加總，不看愛心，因為愛心容易被一篇漂亮照片帶走。單篇要有 15 則以上留言才採計，一個地方至少 5 篇才排名。{f"單篇最多計 {d['cap']} 則，避免一篇就把名次推上去。" if d.get("cap") else ""}北海道和沖繩各算一個目的地，札幌、小樽算在北海道。</p>'''
    page("",title,desc,f"{NAME}：{d['date'][:4]} 國外旅遊熱門目的地","每週整理 Threads 上最多人討論的 10 個國外旅遊目的地，細到城市。",body,f'{BASE}{d["week"]}/og.png',[{"@type":"CollectionPage","name":NAME,"url":BASE,"description":desc,"inLanguage":"zh-Hant","dateModified":d["date"]},ilist(f'{NAME} {d["range"]}',[r["id"] for r in d["rows"]])],[],"website",hero=mapof(list(enumerate(d["rows"])),d,"從台北飛往本週前十名的航線圖"))
    sm.insert(0,(BASE,d["date"],None))
    (ROOT/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+"".join(f"  <url><loc>{u}</loc><lastmod>{m}</lastmod>"+(f"<image:image><image:loc>{i}</image:loc></image:image>" if i else "")+"</url>\n" for u,m,i in sm)+"</urlset>\n",encoding="utf-8")
    (ROOT/"game.json").write_text(json.dumps(dict(title=NAME,desc="每週 Threads 上最多人討論的 10 個國外旅遊目的地，附大家在問的問題。",cat="實用",date=d["date"]+"T16:00:00+08:00"),ensure_ascii=False)+"\n",encoding="utf-8")
    rank={r["id"]:[i+1,r["n"]] for i,r in enumerate(d["rows"])}|{i:[11+j,n] for j,(i,n) in enumerate(d.get("more",[]))}
    (ROOT/"latest.json").write_text(json.dumps(dict(week=d["week"],range=d["range"],rank=rank,pages=sorted(hist)),ensure_ascii=False)+"\n",encoding="utf-8")  # 下一站抽籤讀這個檔
    game=(ROOT.parent/"trip-draw/index.html");g=game.read_text(encoding="utf-8") if game.exists() else ""
    miss=[nm(i) for i in rank if f":'{i}'" not in g]
    if g and miss: print("下一站抽籤還沒有這些城市：","、".join(miss))
    if g and "<!--seo:list-->" in g:
        pg={r for r in hist};by={}
        for i,(c,k,f,h) in COST.items(): by.setdefault(k,[]).append((f,f'<li>'+(f'<a href="/next-stop/{i}/">{e(c)}</a>' if i in pg else e(c))+f' 約 NT${round((f+h*2)/100)*100:,}</li>'))
        li="".join(f"<h3>{e(k)}</h3><ul>"+"".join(x for _,x in sorted(v))+"</ul>" for k,v in sorted(by.items(),key=lambda z:-len(z[1])))
        blk=f'<!--seo:list--><section class="info"><h2>隨機抽一個國外旅遊城市，順便估費用</h2><p>不知道出國去哪玩，就抽一個。{len(COST)} 座城市，可以限制預算和天數，也可以只抽<a href="/next-stop/">本週脆友 Top 10</a>。抽到後會估出未來半年每個月的機票加住宿費用，標出最便宜的月份。</p><h2>去這些城市大概要花多少</h2><p>一個人的來回機票，加上住 4 晚、雙人房平分。台北出發的粗估，實際以訂票網站為準。</p>{li}</section><!--/seo:list-->'
        g2=re.sub(r"<!--seo:list-->.*?<!--/seo:list-->",lambda m:blk,g,flags=re.S)
        if g2!=g:
            game.write_text(g2,encoding="utf-8");gj=ROOT.parent/"trip-draw/game.json";x=json.loads(gj.read_text(encoding="utf-8"));x["updated"]=d["date"];gj.write_text(json.dumps(x,ensure_ascii=False,indent=1),encoding="utf-8")
    Image.open(ROOT/d["week"]/"card.png").convert("RGB").crop((0,0,878,1350)).resize((390,600)).save(ROOT.parent/"assets/thumbs/next-stop.jpg",quality=82)
    print(len(ds),"weeks",len(hist),"places",len(sm),"urls, years",years)
main()
