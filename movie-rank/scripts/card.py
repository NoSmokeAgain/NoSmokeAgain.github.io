"""產生兩張 1080x1350 圖卡：card.png（討論度 Top N）、card2.png（好評 vs 負評）。用法：card.py data.json outdir"""
import json,sys,math,pathlib,html
from playwright.sync_api import sync_playwright
D=json.load(open(sys.argv[1],encoding="utf-8"));sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"tools"));from dates import with_year;D["range"]=with_year(D["range"],D["date"]);OUT=pathlib.Path(sys.argv[2]);R=D["rows"];e=html.escape
def stars(v,lab=None,size=""):
    if v is None: return f'<span class="st na{size}">★★★★★<b>{e(lab or "—")}</b></span>'
    n=math.floor(v+0.3); return f'<span class="st{size}">{"★"*n}<i>{"★"*(5-n)}</i><b>{v:.1f}</b></span>'
CSS='''*{margin:0;padding:0;box-sizing:border-box}body{font-family:"Noto Sans CJK TC",sans-serif;background:#000}
.card{width:1080px;height:1350px;background:#121212;color:#f2efe8;padding:64px 72px 60px;position:relative;overflow:hidden}
.card::before{content:"";position:absolute;inset:22px;border:1px solid #4a4334}.card::after{content:"";position:absolute;inset:30px;border:2px solid #e8b931;opacity:.55}
.cn{position:absolute;width:38px;height:38px;border:0 solid #e8b931;z-index:2}.tl{top:14px;left:14px;border-width:4px 0 0 4px}.tr{top:14px;right:14px;border-width:4px 4px 0 0}.bl{bottom:14px;left:14px;border-width:0 0 4px 4px}.br{bottom:14px;right:14px;border-width:0 4px 4px 0}
.top{display:flex;justify-content:space-between;align-items:flex-end;position:relative;padding-bottom:22px;margin-bottom:8px}
.top::after{content:"";position:absolute;left:0;right:0;bottom:-8px;height:8px;border-top:3px solid #f2efe8;border-bottom:1px solid #e8b931}
.k{font-size:28px;letter-spacing:6px;color:#e8b931;font-weight:700}.k::before{content:"";display:inline-block;width:40px;height:3px;background:#e8b931;vertical-align:9px;margin-right:14px}
h1{font-size:70px;font-weight:900;line-height:1.1;margin-top:6px}.dt{font-size:28px;font-weight:700;text-align:right;line-height:1.4;color:#bdb8ad}
.row{display:flex;align-items:center;gap:26px;padding:22px 0;border-bottom:2px solid #2e2e2e}.row.f{background:linear-gradient(90deg,rgba(232,185,49,.1),transparent);border-left:3px solid #e8b931;padding-left:10px}
.rk{font-size:60px;font-weight:900;width:50px;text-align:center;color:#5c5c5c}.f .rk{color:#e8b931}.in{flex:1}
.nm{font-size:36px;font-weight:900}.tag{display:inline-block;font-size:21px;font-weight:700;padding:3px 12px;border-radius:6px;margin-right:12px;vertical-align:6px;color:#121212;background:#e8b931}.tag.nf{background:#e50914;color:#fff}
.st{font-size:28px;color:#e8b931;letter-spacing:2px}.st i{font-style:normal;color:#444}.st b{font-size:26px;color:#f2efe8;margin-left:10px;letter-spacing:0}.st.na{color:#444}
.bo{display:inline-block;font-size:22px;color:#9fc5e8;margin-left:20px;vertical-align:3px}.cnt{text-align:right;min-width:170px}.cnt .n{font-size:40px;font-weight:900}.cnt .l{font-size:21px;color:#8a857b}
.ft{position:absolute;left:72px;right:72px;bottom:46px;display:flex;justify-content:space-between;font-size:21px;color:#77736b;border-top:1px solid #4a4334;padding-top:12px}
.mv{padding:16px 0 14px;border-bottom:2px solid #2e2e2e}.mt{font-size:32px;font-weight:900;margin-bottom:8px}.mt .st{font-size:23px;margin-left:10px}.mt .st b{font-size:22px}
.q{display:flex;gap:14px;align-items:flex-start;font-size:24px;line-height:1.4;color:#dcd8cf;margin:6px 0;padding-left:14px;border-left:4px solid #6fbf73}.q.b{border-left-color:#e0533d}
.q .tx{flex:1}.q .m{white-space:nowrap;font-size:21px;color:#bdb8ad}.q .m s{text-decoration:none;color:#ff6b6b;margin-right:12px}
.q .lb{font-size:18px;font-weight:700;color:#121212;background:#6fbf73;padding:1px 8px;border-radius:4px;margin-right:8px;vertical-align:2px}.q.b .lb{background:#e0533d;color:#fff}
.none{font-size:21px;color:#77736b;margin:4px 0 0 18px}'''
CN='<i class="cn tl"></i><i class="cn tr"></i><i class="cn bl"></i><i class="cn br"></i>'
top=lambda h:f'<div class="top"><div><div class="k">脆友電影週榜</div><h1>{h}</h1></div><div class="dt">{e(D["range"])}</div></div>'
rows="".join(f'<div class="row{" f" if i==0 else ""}"><div class="rk">{i+1}</div><div class="in"><div class="nm"><span class="tag{" nf" if r["type"]=="Netflix" else ""}">{e(r["type"])}</span>{e(r["t"])}</div>{stars(r["star"],r.get("label"))}<div class="bo">{e(r["bo"])}</div></div><div class="cnt"><div class="n">{r["n"]:,}</div><div class="l">則討論</div></div></div>' for i,r in enumerate(R))
c1=f'<div class="card" id="c1">{CN}{top(f"本週討論度<br>Top {len(R)}")}{rows}<div class="ft"><span>討論＝Threads 相關貼文＋留言・星等＝好評比例・票房：開眼、片商</span><span>@happydoogielife</span></div></div>'
def q(x,cls,lab): return f'<div class="q {cls}"><div class="tx"><span class="lb">{lab}</span>{e(x[0])}</div><div class="m"><s>♥ {x[2]}</s>💬 {x[3]}</div></div>'
mv=""
for r in R:
    if not r["good"] and not r["bad"]: continue
    mv+=f'<div class="mv"><div class="mt">{e(r["t"])}{stars(r["star"],r.get("label"))}</div>'+(q(r["good"],"g","好評") if r["good"] else "")+(q(r["bad"],"b","負評") if r["bad"] else '<div class="none">本週沒抓到明顯負評</div>')+'</div>'
c2=f'<div class="card" id="c2">{CN}{top("看完的人<br>怎麼說")}{mv}<div class="ft"><span>各取按讚最多的一則・帳號已遮蔽</span><span>@happydoogielife</span></div></div>'
with sync_playwright() as p:
    b=p.chromium.launch();g=b.new_page(viewport={"width":1080,"height":1350})
    g.set_content(f'<meta charset=utf-8><style>{CSS}</style>{c1}{c2}');g.wait_for_timeout(300)
    g.locator("#c1").screenshot(path=str(OUT/"card.png"));g.locator("#c2").screenshot(path=str(OUT/"card2.png"));b.close()
