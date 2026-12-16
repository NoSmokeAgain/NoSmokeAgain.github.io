/* 波浪點位計算核心：網頁 (wave/index.html) 與每日恐慌指數貼文 (wave/scripts/view.js) 共用，改這裡兩邊一起變 */
const f=(v,d)=>v==null?'—':Number(v).toLocaleString('zh-TW',{maximumFractionDigits:d??2});
const pct=v=>v==null?'':(v>0?'+':'')+v.toFixed(2)+'%';
const cls=v=>v>0?'up':v<0?'down':'mute';
const r2=v=>Math.round(v*100)/100;

/* ---------------- 計算 ---------------- */
function atrPct(b,n=20){const t=[];for(let i=1;i<b.length;i++){const[h,l,pc]=[b[i][2],b[i][3],b[i-1][4]];t.push(Math.max(h-l,Math.abs(h-pc),Math.abs(l-pc))/pc)}
  const s=t.slice(-n);return s.length?s.reduce((a,x)=>a+x,0)/s.length:0.02}
function zigzag(b,pct){
  const H=b.map(x=>x[2]),L=b.map(x=>x[3]),piv=[];let up=null,hi=0,lo=0;
  for(let i=1;i<b.length;i++){
    if(up===null){if(H[i]>H[hi])hi=i;if(L[i]<L[lo])lo=i;
      if(H[hi]>=L[lo]*(1+pct)&&lo<hi){piv.push([lo,L[lo],'L']);up=true}
      else if(L[lo]<=H[hi]*(1-pct)&&hi<lo){piv.push([hi,H[hi],'H']);up=false}}
    else if(up){if(H[i]>=H[hi])hi=i;else if(L[i]<=H[hi]*(1-pct)){piv.push([hi,H[hi],'H']);up=false;lo=i}}
    else{if(L[i]<=L[lo])lo=i;else if(H[i]>=L[lo]*(1+pct)){piv.push([lo,L[lo],'L']);up=true;hi=i}}}
  const cur=up===true?[hi,H[hi],'H']:up===false?[lo,L[lo],'L']:null;return[piv,cur]}
function trendOf(piv){const hs=piv.filter(p=>p[2]=='H').slice(-2).map(p=>p[1]),ls=piv.filter(p=>p[2]=='L').slice(-2).map(p=>p[1]);
  if(hs.length<2||ls.length<2)return'不明';if(hs[1]>hs[0]&&ls[1]>ls[0])return'多頭';if(hs[1]<hs[0]&&ls[1]<ls[0])return'空頭';return'震盪'}
function avgVol(b,a,z){const s=b.slice(a,z+1).map(x=>x[5]).filter(x=>x);return s.length?s.reduce((p,x)=>p+x,0)/s.length:0}
function degree(b,pct,label){
  const[piv,cur]=zigzag(b,pct),close=b[b.length-1][4],last=b.length-1;
  const d={label,pct:+(pct*100).toFixed(1),trend:trendOf(piv),pivots:piv.slice(-8).map(([i,p,t])=>[b[i][0],r2(p),t]),levels:[]};
  if(cur)d.extreme=[b[cur[0]][0],r2(cur[1]),cur[2]];
  if(piv.length<3)return d;
  const p1=piv[piv.length-1],p0=piv[piv.length-2],dir=p1[2]=='H'?'down':'up',prev=Math.abs(p1[1]-p0[1]);
  d.leg={dir,from:[b[p1[0]][0],r2(p1[1])],bars:last-p1[0]};
  const vn=avgVol(b,p1[0]+1,last),vp=avgVol(b,p0[0]+1,p1[0]);d.volRatio=vp?+(vn/vp).toFixed(2):null;
  const L=d.levels;
  for(const r of[0.382,0.5,0.618,0.786])L.push(dir=='down'?{p:p1[1]-r*prev,k:`${label}回檔 ${Math.round(r*100)}%`,d:label}:{p:p1[1]+r*prev,k:`${label}反彈 ${Math.round(r*100)}%`,d:label});
  const a=Math.abs(piv[piv.length-2][1]-piv[piv.length-3][1]);
  for(const r of[1,1.618]){const p=dir=='down'?p1[1]-r*a:p1[1]+r*a;if(p>0)L.push({p,k:`${label}${dir=='down'?'下跌':'上漲'}目標（前一段的 ${r==1?'1':'1.6'} 倍）`,d:label})}
  const cand=cur?piv.concat([cur]):piv;
  const hs=cand.filter(x=>x[2]=='H'&&x[1]>close),ls=cand.filter(x=>x[2]=='L'&&x[1]<close);
  if(hs.length){const h=hs[hs.length-1];d.bull={p:r2(h[1]),date:b[h[0]][0]};L.push({p:h[1],k:`${label}前高`,d:label})}
  if(ls.length){const l=ls[ls.length-1];d.bear={p:r2(l[1]),date:b[l[0]][0]};L.push({p:l[1],k:`${label}前低`,d:label})}
  if(dir=='up'&&p0[2]=='H')d.ov=r2(p1[1]+0.7*prev);else if(dir=='down'&&p0[2]=='L')d.ov=r2(p1[1]-0.7*prev);
  L.forEach(x=>x.p=r2(x.p));return d}
function confluence(levels,close,tol=0.006){
  const pts=[...levels].sort((a,b)=>a.p-b.p),gs=[];let cur=[];
  for(const x of pts){if(cur.length&&(x.p-cur[0].p)/close>tol){gs.push(cur);cur=[]}cur.push(x)}if(cur.length)gs.push(cur);
  return gs.filter(g=>g.length>=2&&new Set(g.map(x=>x.d)).size>=2).map(g=>({lo:g[0].p,hi:g[g.length-1].p}))}
function analyze(s){
  const b=s.bars;if(b.length<60)return null;
  const a=atrPct(b),child=Math.min(Math.max(2*a,0.03),0.12),mother=Math.min(child*2.2,0.3);
  const sub=degree(b,child,'短波段'),big=degree(b,mother,'大波段'),close=b[b.length-1][4];
  return{code:s.code,name:s.name,date:b[b.length-1][0],close,chg:b.length>1?(close/b[b.length-2][4]-1)*100:0,
    sub,big,zones:confluence(sub.levels.concat(big.levels),close),chart:b.slice(-160),live:s.live}}
const fmt=p=>f(p,p>=1000?0:2);
function marketView(r){
  const{sub,big,close:c}=r,sc={多頭:1,空頭:-1};let score=(sc[big.trend]||0)+(sc[sub.trend]||0);
  if(sub.leg?.dir=='up'&&sub.ov&&c>sub.ov)score++;if(sub.leg?.dir=='down'&&sub.ov&&c<sub.ov)score--;
  const bias=score>=2?'偏多':score<=-2?'偏空':'震盪',lines=[];
  if(sub.bull)lines.push(`站上 ${fmt(sub.bull.p)}（短波段前高 ${sub.bull.date.slice(5)}）→ 轉強，距離 ${pct((sub.bull.p/c-1)*100)}`);
  if(sub.bear)lines.push(`跌破 ${fmt(sub.bear.p)}（短波段前低 ${sub.bear.date.slice(5)}）→ 轉弱，距離 ${pct((sub.bear.p/c-1)*100)}`);
  if(sub.ov){const up=sub.leg.dir=='up',done=up?c>sub.ov:c<sub.ov;
    lines.push(`${up?'跌幅回補 7 成':'漲幅吃回 7 成'}的位置 ${fmt(sub.ov)}：${up?'站上代表這波下跌已被化解':'跌破代表這波上漲已被破壞'}（${done?'已'+(up?'站上':'跌破'):'尚未'}）`)}
  if(sub.volRatio)lines.push(`這段量能是上一段的 ${sub.volRatio.toFixed(2)} 倍${sub.volRatio<0.8?'（量縮）':sub.volRatio>1.2?'（量增）':''}`);
  r.view={bias,lines};return r}
function stockView(r){
  const{sub,big,close:c}=r,piv=sub.pivots,v={state:'資料不足',rank:9};r.view=v;
  if(piv.length<2||!sub.leg)return r;
  const p1=piv[piv.length-1],p0=piv[piv.length-2];
  if(p1[2]=='H'){const L0=p0[1],H1=p1[1],rng=H1-L0,zh=H1-0.382*rng,zl=H1-0.618*rng;
    Object.assign(v,{zone:[zl,zh],stop:L0,t1:H1,t2:(zl+zh)/2+rng});
    if(c<L0)Object.assign(v,{state:'結構失效',note:'跌破起漲點，這波上漲已被吃光',rank:8});
    else if(c>zh)Object.assign(v,{state:'等回檔',note:`還沒回檔到位，回到 ${fmt(zh)}（回檔約 4 成）以下才進買區`,rank:3});
    else if(c>=zl){const ok=sub.volRatio!=null&&sub.volRatio<0.8;Object.assign(v,{state:'進入買區'+(ok?'＋量縮':''),note:'已回檔 4～6 成，在買區內',rank:ok?0:1})}
    else Object.assign(v,{state:'深回檔',note:`已回檔超過 6 成；回檔 8 成在 ${fmt(H1-0.786*rng)}，跌破起漲點 ${fmt(L0)} 就失效`,rank:4})}
  else{const H0=p0[1],L1=p1[1],rng=H0-L1,prog=rng?(c-L1)/rng:0,hl=piv.length>=3&&L1>piv[piv.length-3][1];v.stop=L1;
    if(c>H0){const tg=[1.618,2,2.618,3.618].map(x=>L1+rng*x).filter(x=>x>c*1.01);
      Object.assign(v,{state:'突破前高',note:`已突破前高，等回測 ${fmt(H0)} 不破再進`,zone:[H0*0.985,H0],rank:2,t1:tg[0],t2:tg[1]})}
    else if(hl&&prog<=0.382)Object.assign(v,{state:'起漲初段',note:'低點比前一次高，剛起漲，離失效價近',zone:[L1,L1+0.382*rng],t1:H0,t2:L1+rng*1.618,rank:1});
    else Object.assign(v,{state:'反彈中',note:`還在跌勢中的反彈，上方壓力 ${fmt(L1+0.618*rng)}（跌幅回補 6 成）`,t1:H0,rank:5})}
  if(big.trend=='空頭'&&v.rank<5){v.note=(v.note?v.note+'；':'')+'大波段向下，只適合短進短出';v.rank+=2}
  if(['進入買區','進入買區＋量縮','起漲初段','突破前高'].includes(v.state)&&v.t1&&v.t1>c&&c>v.stop)v.rr=(v.t1-c)/(c-v.stop);
  return r}
if(typeof module!=="undefined")module.exports={analyze,marketView,stockView,f,pct,fmt,r2};
