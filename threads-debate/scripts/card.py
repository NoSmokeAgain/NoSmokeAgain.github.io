import json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[2]/"tools"));from dates import with_year
from playwright.sync_api import sync_playwright
D=json.load(open(sys.argv[1]));D['range']=with_year(D['range'],D['date']);R=D['rows'];M=R[0]['n']
h=lambda z:f'<svg width={z} height={z} viewBox="0 0 24 24"><path fill="#ff6b7f" d="M12 21s-8.5-5.4-8.5-11.4A4.9 4.9 0 0 1 12 6.6a4.9 4.9 0 0 1 8.5 3C20.5 15.6 12 21 12 21z"/></svg>'
bub='<svg width=25 height=25 viewBox="0 0 24 24"><path fill="#ffc93c" d="M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-8l-5 4v-4H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/></svg>'
q=lambda c,x:f'<div class="q {c}"><div>{x[0]}</div><p><span>@{x[1]}</span><span class=l>{h(22)}{x[2]}</span></p></div>'
rows=''.join(f'<div class=row><div class=rk>{i+1}</div><div class=m><div class=t><span>{r["t"]}</span><span class=n>{bub}<b>{r["n"]:,}</b>{h(23)}<i>{r["k"]}</i></span></div><div class=bar><u style="width:{r["n"]/M*100:.1f}%"></u></div><div class=cx>{r["c"]}</div><div class=qs>{q("a",r["a"])}{q("b",r["b"])}</div></div></div>' for i,r in enumerate(R))
css='''*{box-sizing:border-box;margin:0}body{font-family:"Noto Sans CJK TC",sans-serif}
#c{width:1080px;height:1350px;background:#17191f;color:#f4f1ea;padding:36px 56px;position:relative;overflow:hidden}
.hd{display:flex;justify-content:space-between;align-items:flex-end;margin-bottom:14px}h1{font-size:60px;font-weight:900;line-height:1.1}.hd div{font-size:23px;color:#a9abb3;text-align:right;line-height:1.4}
.row{display:flex;gap:18px;padding:12px 0 13px;border-top:2px solid #30333d}.rk{font-size:50px;font-weight:900;width:38px;color:#ffc93c;line-height:1}.m{flex:1}
.t{display:flex;justify-content:space-between;align-items:center;font-size:34px;font-weight:800;line-height:1.25}.n{display:flex;align-items:center;gap:7px}.n b{font-size:31px;color:#ffc93c;margin-right:8px}.n i{font-style:normal;font-size:24px;color:#d6d4cd}
.bar{height:5px;background:#272a33;border-radius:3px;margin:6px 0 5px}.bar u{display:block;height:5px;border-radius:3px;background:#ffc93c}
.cx{font-size:23px;color:#a9abb3;margin-bottom:7px}.qs{display:flex;gap:12px}.q{flex:1;background:#22252e;border-radius:8px;padding:9px 14px 8px;font-size:25px;line-height:1.35;display:flex;flex-direction:column;justify-content:space-between}
.q p{display:flex;justify-content:space-between;font-size:20px;color:#9699a3;margin-top:4px}.l{display:flex;gap:5px;align-items:center;color:#f4f1ea;font-size:22px;font-weight:700}
.a{border-left:5px solid #d9818a}.b{border-left:5px solid #6fa5d8}
.ex{border-top:2px solid #30333d;padding-top:12px;font-size:24px;line-height:1.45;color:#d6d4cd}.ex b{color:#ffc93c}
.f{position:absolute;left:56px;right:56px;bottom:22px;font-size:19px;color:#90939d;display:flex;justify-content:space-between}'''
ex='<div class=ex><b>留言很多，但沒吵起來</b><br>'+'<br>'.join(D['calm'])+'</div>' if D['calm'] else ''
html=f'<meta charset=utf-8><style>{css}</style><div id=c><div class=hd><h1>本週 Threads 吵什麼</h1><div>{D["range"]}<br>依單篇留言數排序</div></div>{rows}{ex}<div class=f><span>近 7 天 {D["posts"]} 篇貼文，截至 {D["asof"]}；不含選舉口水戰。留言經改寫，帳號已遮蔽</span><span>@happydoogielife</span></div></div>'
with sync_playwright() as p:
    g=p.chromium.launch().new_page(viewport={'width':1080,'height':1350});g.set_content(html)
    print('bottom',g.evaluate("[...document.querySelectorAll('.row,.ex')].pop().getBoundingClientRect().bottom"),'must be <= 1298')
    g.locator('#c').screenshot(path=sys.argv[2])
