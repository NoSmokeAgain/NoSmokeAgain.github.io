#!/usr/bin/env python3
"""電影週榜的自我學習步驟。每週爬完跑一次：python3 movie-rank/scripts/learn.py <週，如 2026-w52>

讀：learn/raw/<週>/<片>.json（crawler.js 存下的全部貼文，含不相關的）
    learn/raw/<週>/_discovery.json（探索用搜尋詞的貼文，可省略）
    learn/reviews/<週>.json（人工複核：{"使用者|時間戳": "pos"/"neg"/"noise"/"pre"}，可省略）
寫：learn/stats/<週>.json（每部片的討論數、好評負評數、星等、候選評論）
    learn/lexicon.json（更新候選：新片、別名、雜訊詞、情緒詞；次數夠才升級）
    learn/history.json（每週名次，算連續上榜和名次變化）
    learn/log.md（這週學到什麼）
"""
import json,re,sys,math,pathlib,collections,datetime
L=pathlib.Path(__file__).resolve().parent.parent/"learn"
WEEK=sys.argv[1]
LEX=json.loads((L/"lexicon.json").read_text(encoding="utf-8"))
# 原始貼文有完整帳號，放私人 repo：learn.py <週> <私人資料夾，如 threads-daily/movie>（內含 raw/<週>/、reviews/、stats/）
P=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else L
RAW=P/"raw"/WEEK
REV=json.loads((P/"reviews"/f"{WEEK}.json").read_text(encoding="utf-8")) if (P/"reviews"/f"{WEEK}.json").exists() else {}
PROMOTE=3  # 候選累積幾次才升級
log=[]
key=lambda p:f'{p["u"]}|{p["d"]}'
def relevant(p,f):
    b=p["b"]
    if not any(a in b for a in f["aliases"]): return False
    if f.get("must_any") and not any(w in b for w in f["must_any"]): return False
    if any(w in b for w in f.get("exclude",[])): return False
    return True
S=LEX["sentiment"]
# 本次判斷用開跑時的詞庫（2026-w53：升級的詞下週才生效，避免同一次跑到一半改變計分）
S0={"pos":dict(S["pos"]),"neg":dict(S["neg"])}
def score(b):
    if any(re.search(x,b) for x in S["sarcasm"]): return "neg"
    p=sum(w for k,w in S0["pos"].items() if k in b); n=sum(w for k,w in S0["neg"].items() if k in b)
    return "pos" if p>n else "neg" if n>p else None
def grams(b,lo=2,hi=4):
    b=re.sub(r"[^一-鿿]","",b)
    return {b[i:i+k] for k in range(lo,hi+1) for i in range(len(b)-k+1)}
def bump(d,k,why):
    d.setdefault(k,{"n":0,"why":[]}); d[k]["n"]+=1
    if why not in d[k]["why"]: d[k]["why"]=(d[k]["why"]+[why])[-5:]
    return d[k]["n"]
stats={};allposts=[]
# 常用詞過濾（2026-w53）：本週有內文的貼文裡出現超過 3% 的詞（例「真的」「大家」）不當情緒詞候選
_txt=[p["b"] for fp in RAW.glob("*.json") for p in json.loads(fp.read_text(encoding="utf-8")) if not p["u"].startswith("_")]
_df=collections.Counter(g for b in _txt for g in grams(b,2,3))
COMMON={g for g,c in _df.items() if c>max(5,0.03*len(_txt))}|set(S.get("stop",[]))
for fid,f in LEX["films"].items():
    fp=RAW/f"{fid}.json"
    if not fp.exists(): continue
    posts=json.loads(fp.read_text(encoding="utf-8")); allposts+=posts
    rel,noise=[],[]
    for p in posts:
        lab=REV.get(key(p))
        if lab=="noise" or not relevant(p,f): noise.append(p); continue
        rel.append(p)
    pos=neg=0;cand={"pos":[],"neg":[]}
    rd=f.get("release");released=not rd or rd<=datetime.date.today().isoformat()
    for p in rel:
        auto=score(p["b"]);lab=REV.get(key(p),auto)
        if lab=="pre" or not released: continue
        if lab=="pos": pos+=1;cand["pos"].append(p)
        if lab=="neg": neg+=1;cand["neg"].append(p)
        # 人工改判和自動判斷不同 → 學新的情緒詞
        if key(p) in REV and REV[key(p)] in("pos","neg") and REV[key(p)]!=auto:
            other=" ".join(q["b"] for q in rel if REV.get(key(q),score(q["b"]))!=REV[key(p)])
            for g in grams(p["b"],2,3):
                if g not in other and g not in COMMON and not any(g in a or a in g for a in f["aliases"]):
                    sc=S["candidates"].setdefault(REV[key(p)],{})
                    if bump(sc,g,f'{WEEK} {f["title"]}')>=PROMOTE and g not in S[REV[key(p)]]:
                        S[REV[key(p)]][g]=1;log.append(f'情緒詞升級：「{g}」→ {"好評" if REV[key(p)]=="pos" else "負評"}')
    # 雜訊：提到別名但被排除的貼文，常出現的詞 → 排除詞候選
    relg=collections.Counter(g for p in rel for g in grams(p["b"]))
    for g,c in collections.Counter(g for p in noise if any(a in p["b"] for a in f["aliases"]) for g in grams(p["b"])).most_common(40):
        if c>=3 and relg[g]==0 and not any(g in a or a in g for a in f["aliases"]):
            n=bump(f.setdefault("exclude_candidates",{}),g,WEEK)
            if n>=PROMOTE and g not in f["exclude"]: f["exclude"].append(g);log.append(f'{f["title"]}：排除詞升級「{g}」')
    # 別名：相關貼文裡《》中出現的其他寫法
    for t,c in collections.Counter(t for p in rel for t in re.findall(LEX["discovery"]["title_pattern"],p["b"])).items():
        if t not in f["aliases"] and c>=2 and (t in f["title"] or f["title"].split("：")[0] in t):
            if bump(f.setdefault("alias_candidates",{}),t,WEEK)>=2: f["aliases"].append(t);log.append(f'{f["title"]}：新別名「{t}」')
    n=len(rel)+sum(p["c"] for p in rel)
    star=round(5*pos/(pos+neg),1) if released and pos+neg>=10 else None
    pick=lambda xs:[{"b":p["b"][:160],"u":p["u"][:3]+"*****","l":p["l"],"c":p["c"],"key":key(p)} for p in sorted(xs,key=lambda p:-p["l"])[:5]]
    stats[fid]={"title":f["title"],"type":f["type"],"posts":len(rel),"comments":sum(p["c"] for p in rel),"n":n,"pos":pos,"neg":neg,"star":star,
                "label":None if star is not None else ("未上映" if not released else "樣本少"),
                "cover_from":min((p["d"] for p in rel),default=None),"good_candidates":pick(cand["pos"]),"bad_candidates":pick(cand["neg"]),"noise_dropped":len(noise)}
# 探索新片：所有貼文（含探索搜尋詞）裡《》常出現、還不在名單的
dp=RAW/"_discovery.json"
if dp.exists(): allposts+=json.loads(dp.read_text(encoding="utf-8"))
known={a for f in LEX["films"].values() for a in f["aliases"]+[f["title"]]}|set(LEX["discovery"]["not_movies"])
cnt=collections.Counter(t for p in allposts for t in set(re.findall(LEX["discovery"]["title_pattern"],p["b"])))
newc=LEX.setdefault("film_candidates",{})
for t,c in cnt.items():
    if c>=LEX["discovery"]["min_mentions"] and t not in known:
        newc.setdefault(t,{"mentions":0,"weeks":[]});newc[t]["mentions"]+=c
        if WEEK not in newc[t]["weeks"]: newc[t]["weeks"].append(WEEK)
        log.append(f"發現新片候選：《{t}》（本週 {c} 次，下週一起爬）")
# 歷史名次
H=json.loads((L/"history.json").read_text(encoding="utf-8")) if (L/"history.json").exists() else {}
order=sorted(stats,key=lambda k:-stats[k]["n"])
H[WEEK]={k:{"rank":i+1,"n":stats[k]["n"],"star":stats[k]["star"]} for i,k in enumerate(order)}
weeks=sorted(H)
for k in order:
    streak=0
    for w in reversed(weeks):
        if k in H[w]: streak+=1
        else: break
    prev=H[weeks[-2]].get(k,{}).get("rank") if len(weeks)>1 else None
    stats[k]["streak"]=streak;stats[k]["prev_rank"]=prev
(P/"stats").mkdir(exist_ok=True)
(P/"stats"/f"{WEEK}.json").write_text(json.dumps({"week":WEEK,"order":order,"films":stats},ensure_ascii=False,indent=1),encoding="utf-8")
(L/"history.json").write_text(json.dumps(H,ensure_ascii=False,indent=1),encoding="utf-8")
(L/"lexicon.json").write_text(json.dumps(LEX,ensure_ascii=False,indent=1),encoding="utf-8")
with open(L/"log.md","a",encoding="utf-8") as fo:
    fo.write(f"\n## {WEEK}\n"+("".join(f"- {x}\n" for x in log) if log else "- 沒有新東西升級\n"))
print(f"{WEEK}: {len(stats)} 部片，學到 {len(log)} 項");[print(" ",x) for x in log]
