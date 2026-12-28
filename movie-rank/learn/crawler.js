// 在 Threads 搜尋頁執行（網址：/search?q=<query>&serp_type=default&filter=recent）。
// 停止條件：連續 stop_after_old_posts 則範圍外舊文才停（2026-w53 改：最新排序會夾雜被引用的舊貼文，累計舊文會太早停）。
// 先設定 CFG = {name, aliases, must_any, exclude, max_scrolls, stop_after_old_posts, since}，背景跑，結果放 window.__res（JSON）。
window.__res=null;
(async()=>{
await new Promise(r=>setTimeout(r,5000));
const since=Date.parse(CFG.since);
const num=s=>{s=(s||'').replace(/,/g,'');if(!s)return 0;return s.endsWith('萬')?Math.round(parseFloat(s)*10000):parseFloat(s)||0;};
const m=new Map(),S=new Set();let stale=0,seen=0,old=0,run=0;
for(let i=0;i<CFG.max_scrolls;i++){
  const before=seen;
  for(const c of document.querySelectorAll('div[data-pressable-container="true"]')){
    const tm=c.querySelector('time');if(!tm)continue;
    const d=Date.parse(tm.getAttribute('datetime'));const u=c.innerText.split('\n')[0];const k=u+'|'+d;
    const st={};for(const b of c.querySelectorAll('[role=button]')){const t=b.querySelector('svg title')?.textContent;if(t)st[t]=num(b.innerText.trim());}
    const lines=c.innerText.split('\n').map(x=>x.trim()).filter(Boolean);
    const body=lines.slice(1).filter(x=>!/^[\d,.]+萬?$/.test(x)&&x!=='/'&&x!=='翻譯'&&!/^\d+(分鐘|小時|天|週)$/.test(x)).join(' ');
    if(!S.has(k)){S.add(k);seen++;if(d<since){old++;run++;}else run=0;}
    m.set(k,{film:CFG.name,u,d,b:body,l:st['讚']||0,c:st['回覆']||0});
  }
  window.__prog=i+':'+seen+':old'+old+':run'+run;
  if(run>=CFG.stop_after_old_posts)break;
  const cs=document.querySelectorAll('div[data-pressable-container="true"]');cs[cs.length-1]?.scrollIntoView();window.scrollBy(0,1500);
  await new Promise(r=>setTimeout(r,2000));
  if(seen===before){if(++stale>=7)break;}else stale=0;
}
// 全部存下來（含不相關的），learn.py 用不相關的來學雜訊詞
window.__res=JSON.stringify([...m.values()].filter(p=>p.d>=since));
})();
