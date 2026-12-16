"""12 個星座頁 /zodiac-rank/<slug>/：由全部週榜累積而成，build.py 會呼叫，不用單獨執行。
內容來自 rows[].note、rows[].pts（大家在聊什麼，每週 2–4 則）和 good／bad 的引用。
該星座從來沒有 pts 時頁面照樣產生，但標 noindex、不進 sitemap，避免內容太薄；有 pts 後自動開放收錄。"""
import json,html,pathlib
from sky import S,figure,stars
ROOT=pathlib.Path(__file__).resolve().parent.parent
e=lambda s:html.escape(str(s),quote=True);f=lambda n:f"{n:,}"
TAG={"pos":"好評","neg":"壞評"}
def check(d):
    for r in d["rows"]:
        assert d["date"]<"2026-12-20" or 2<=len(r.get("pts",[]))<=4,f'{d["week"]} {r["k"]} 要有 2–4 則 pts（星座頁「這週在聊什麼」，寫法見 README；素材是 score.js 輸出的 per）'
        for p in r.get("pts",[]):
            w=f'{d["week"]} {r["k"]} pts「{p.get("t")}」'
            assert p["t"] and p["x"] and isinstance(p["l"],int) and isinstance(p["c"],int),w+" 欄位不完整"
            assert len(p["t"])<=20,w+" 標題超過 20 字";assert "@" not in p["t"]+p["x"] and "http" not in p["x"],w+" 有帳號或連結"
            assert p.get("s") in (None,"","pos","neg"),w+" s 只能是 pos／neg"
def ready(ds,k): return any(r.get("pts") for d in ds for r in d["rows"] if r["k"]==k)
def og(k,out):
    import card
    from playwright.sync_api import sync_playwright
    o=f'<section class="card og" id="o">{stars(1200,630,260,sum(map(ord,k)),22,((40,40,700,600),))}{figure(k,470,2,.7,"hero")}<h1 style="font-size:132px;margin-top:70px">{k}座</h1><div class="sub" style="font-size:42px;margin-top:26px">Threads 上大家怎麼說</div><div class="sub" style="color:#ffd79a;margin-top:60px">脆友星座週榜　每週日更新</div></section>'
    with sync_playwright() as p:
        b=p.chromium.launch();g=b.new_page(viewport={"width":1200,"height":630});g.set_content(f'<!DOCTYPE html><meta charset=utf-8><style>{card.CSS}</style>{o}');g.wait_for_timeout(200)
        g.locator("#o").screenshot(path=str(out),type="jpeg",quality=86);b.close()
def trend(h):
    """名次走勢：h 由舊到新 [(日期, 名次)]，最多 16 週"""
    h=h[-16:];n=len(h);X=lambda i:34+i*(316/(n-1));Y=lambda r:12+(r-1)*(120/11)
    g="".join(f'<line x1="34" x2="350" y1="{Y(r):.0f}" y2="{Y(r):.0f}" stroke="#fff" stroke-opacity=".14"/><text x="24" y="{Y(r)+4:.0f}" text-anchor="end">{r}</text>' for r in (1,6,12))
    step=max(1,(n+4)//5);show=[i for i in range(n) if (n-1-i)%step==0]
    t="".join(f'<text x="{X(i):.0f}" y="156" text-anchor="{"end" if i==n-1 else "start" if i==0 else "middle"}">{h[i][0]}</text>' for i in show)
    c="".join(f'<circle cx="{X(i):.1f}" cy="{Y(r):.1f}" r="3.5" fill="#ffd79a"/>' for i,(_,r) in enumerate(h))
    return f'<svg class="trend" viewBox="0 0 360 164" role="img" aria-label="近 {n} 週討論度名次，最新第 {h[-1][1]} 名">{g}{t}<polyline fill="none" stroke="#ffd79a" stroke-width="2" stroke-linejoin="round" points="{" ".join(f"{X(i):.1f},{Y(r):.1f}" for i,(_,r) in enumerate(h))}"/>{c}</svg>'
def pts(r): return "".join(f'<section class="pt"><h3>{e(p["t"])}{f"<em class={p["s"]}>{TAG[p["s"]]}</em>" if p.get("s") else ""}</h3><p>{e(p["x"])}</p><p class="meta">{f(p["l"])} 讚・{f(p["c"])} 則留言</p></section>' for p in r.get("pts",[]))
def build(ds,page,BASE,NAME):
    """ds 由新到舊，range 已補年份。回傳可收錄的 slug 清單"""
    ok=[];new=ds[0]
    for k,(slug,sym,born,*_) in S.items():
        out=ROOT/slug;out.mkdir(exist_ok=True);u=f"{BASE}{slug}/"
        if not (out/"og.jpg").exists(): og(k,out/"og.jpg")
        H=[(d,i+1,r) for d in ds for i,r in enumerate(d["rows"]) if r["k"]==k];d,rk,r=H[0];idx=ready(ds,k)
        if idx: ok.append(slug)
        tp,tn=sum(x["pos"] for *_,x in H),sum(x["neg"] for *_,x in H);n=len(H)
        mood="好評、壞評都還沒有" if not tp+tn else f"誇的 {f(tp)} 讚，嫌的 {f(tn)} 讚"
        tops="、".join(p["t"] for p in r.get("pts",[])[:2])
        title=f'{k}座 Threads 評價 {d["date"][:4]}：大家在誇什麼、嫌什麼｜{NAME}'
        desc=f'{k}座（{born}）這週在 Threads 討論度第 {rk} 名，好評 {f(r["pos"])} 讚、壞評 {f(r["neg"])} 讚。'+(f"大家在聊：{tops}。" if tops else "每週日更新，附歷來名次和貼文節錄。")
        mv="";
        if n>1: c=H[1][1]-rk;mv=f"，比上週上升 {c} 名" if c>0 else f"，比上週下降 {-c} 名" if c<0 else "，和上週一樣"
        q=lambda key,ttl,cls:(lambda L:f'<div class="box {cls}"><h2>{ttl}</h2>'+("".join(f'<blockquote><p>「{e(x["q"].replace("｜",""))}」</p><cite>@{e(x["u"])}　{f(x["l"])} 讚・{f(x["c"])} 則留言・<a href="/zodiac-rank/{w["week"]}/">{w["range"]}</a></cite></blockquote>' for w,x in L) or "<p>還沒進過單週前三名。</p>")+"</div>")([(w,x) for w in ds for x in w[key] if x["k"]==k][:8])
        old="".join(f'<h3 class="wk">{w["range"]}</h3>{pts(x)}' for w,_,x in H[1:13] if x.get("pts"))
        rows="".join(f'<tr><td><a href="/zodiac-rank/{w["week"]}/">{w["range"]}</a></td><td>{i}</td><td>{f(x["pos"])}</td><td>{f(x["neg"])}</td></tr>' for w,i,x in H)
        stat=f'<p>統計 {n} 週，平均第 {sum(i for _,i,_ in H)/n:.1f} 名，最高第 {min(i for _,i,_ in H)} 名，進前三名 {sum(i<=3 for _,i,_ in H)} 次。累計{mood}。</p>' if n>1 else "<p>從這週開始統計，之後每週日累積。</p>"
        rel="".join(f'<a href="/zodiac-rank/{v[0]}/">{x}座</a>' for x,v in S.items() if x!=k)
        body=f'''<p class="meta"><a href="https://happydog.tw/">首頁</a> › <a href="/zodiac-rank/">{NAME}</a> › {k}座</p>
<div class="head"><h1>{k}座：脆友怎麼說<span class="dt">Threads 評價與討論・{born}・每週日更新</span></h1>{figure(k,132,2.4,.9)}</div>
<p class="lead">這週討論度第 {rk} 名{mv}。{e(r["note"])}</p>
<div class="num big"><span>名次 <b>{rk}</b></span><span>好評 <b>{f(r["pos"])}</b> 讚</span><span>壞評 <b>{f(r["neg"])}</b> 讚</span></div>
<p class="meta">{d["range"]}，採計 {r["posts"]} 篇提到{k}座的貼文，<time datetime="{d["date"]}">更新於 {d["date"].replace("-","/")}</time></p>
{f"<h2>這週在聊什麼</h2><div class=box>{pts(r)}</div>" if r.get("pts") else ""}
<div class="two gap">{q("good","好評節錄","")}{q("bad","壞評節錄","bad")}</div>
<h2>歷來名次</h2>{stat}{trend([(w["date"][5:].replace("-","/").lstrip("0"),i) for w,i,_ in reversed(H)]) if n>1 else ""}
<div class="box"><table><thead><tr><th>統計期間</th><th>名次</th><th>好評讚</th><th>壞評讚</th></tr></thead><tbody>{rows}</tbody></table></div>
{f"<h2>前幾週在聊什麼</h2><div class=box>{old}</div>" if old else ""}
<h2>其他星座</h2><p class="rel">{rel}</p><a class="cta" href="/zodiac-rank/{new["week"]}/#{slug}">看這週 12 星座完整排名</a>'''
        ld=[{"@type":"WebPage","name":title,"url":u,"description":desc,"inLanguage":"zh-Hant","dateModified":d["date"],"primaryImageOfPage":u+"og.jpg","isPartOf":{"@type":"CollectionPage","name":NAME,"url":BASE},"about":{"@type":"Thing","name":k+"座"}},
            {"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i+1,"name":a,"item":b} for i,(a,b) in enumerate((("快樂小狗 HappyDog","https://happydog.tw/"),(NAME,BASE),(k+"座",u)))]}]
        h=page(title,desc,u,u+"og.jpg",ld,body)
        if not idx: h=h.replace('content="index,follow,max-image-preview:large"','content="noindex,follow"')
        (out/"index.html").write_text(h,encoding="utf-8")
    return ok
