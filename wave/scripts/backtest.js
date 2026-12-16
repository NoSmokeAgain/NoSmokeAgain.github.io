// 回測：用每天收盤當下看得到的資料跑大盤判讀（和網頁、明日觀察同一套算法），對答案用隔天收盤。
// 用法：node wave/scripts/backtest.js [天數=120] → JSON [{date,tilt,close,next_date,next_chg,hit}]
// 規則同 fear-index/outlook.py：偏多＝隔天收紅、偏空＝隔天收黑、震盪＝隔天漲跌在 ±1% 內。
const fs=require('fs'),path=require('path');
const {analyze,marketView}=require(path.join(__dirname,'..','core.js'));
const N=+process.argv[2]||120;
const d=JSON.parse(fs.readFileSync(path.join(__dirname,'..','data','wave.json'),'utf8'));
const s=d.series.find(x=>x.code==='TAIEX');const bars=s.bars.filter(b=>b[4]>0);
const out=[];
for(let i=Math.max(60,bars.length-1-N);i<bars.length-1;i++){
  const r=analyze({code:'TAIEX',name:s.name,bars:bars.slice(0,i+1)});if(!r)continue;
  const tilt=marketView(r).view.bias,c=bars[i][4],nc=bars[i+1][4],chg=(nc/c-1)*100;
  const hit=tilt==='偏多'?chg>0:tilt==='偏空'?chg<0:Math.abs(chg)<=1;
  out.push({date:bars[i][0],tilt,close:c,next_date:bars[i+1][0],next_chg:+chg.toFixed(2),hit});
}
console.log(JSON.stringify(out));
