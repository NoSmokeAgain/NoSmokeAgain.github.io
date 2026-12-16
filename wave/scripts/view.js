// 用法：node wave/scripts/view.js [wave.json路徑] → 印出大盤波浪判讀 JSON（給每日恐慌指數貼文用）
const fs=require('fs'),path=require('path');
const {analyze,marketView,fmt}=require(path.join(__dirname,'..','core.js'));
const src=process.argv[2]||path.join(__dirname,'..','data','wave.json');
const d=JSON.parse(fs.readFileSync(src,'utf8'));
const s=d.series.find(x=>x.code==='TAIEX');
s.bars=s.bars.filter(b=>b[4]>0);
const r=marketView(analyze(s));
const {sub,big,close,zones}=r;
const out={date:r.date,close,chg:+r.chg.toFixed(2),bias:r.view.bias,big_trend:big.trend,sub_trend:sub.trend,
  strong:sub.bull||null,weak:sub.bear||null,ov:sub.ov||null,ov_dir:sub.leg?.dir||null,vol_ratio:sub.volRatio??null,
  zones:zones.filter(z=>Math.abs((z.lo+z.hi)/2/close-1)<0.08).map(z=>({lo:z.lo,hi:z.hi,mid:Math.round((z.lo+z.hi)/2)})),
  levels:[...sub.levels,...big.levels].filter(l=>Math.abs(l.p/close-1)<0.06).sort((a,b)=>b.p-a.p),
  lines:r.view.lines};
console.log(JSON.stringify(out,null,1));
