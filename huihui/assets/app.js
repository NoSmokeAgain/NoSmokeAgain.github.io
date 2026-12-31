'use strict';
const scenarios={
 dating:{text:'你今天怎麼都沒找我哈哈',tones:['自然隨性','溫柔體貼','幽默有梗'],replies:['哈哈今天有點忙啦，這不是來找你了嗎？','今天事情有點多，剛剛終於忙完了。你今天過得怎麼樣？','被工作綁架，現在才成功逃出來！']},
 work:{text:'下班前能把今天的進度整理給我嗎？',tones:['自然隨性','溫柔體貼','俐落專業'],replies:['沒問題，我把今天完成的項目和待確認的事情整理一下再給您。','好的，我會先整理今天的進度，也把需要確認的部分一起標出來。','收到。我先彙整完成項目、待辦及風險，整理後提供您。']},
 friend:{text:'欸，週末要不要一起吃飯？',tones:['自然隨性','溫柔體貼','幽默有梗'],replies:['可以啊！你想吃什麼？我們先對一下時間。','好呀，好久沒一起吃飯了！你週末哪個時段方便呢？','可以，我的胃已經先答應了，剩下時間要確認哈哈。']}
};
const reports={
 daily:{title:'工作日報',period:'示例 · 今天',complete:['完成新版需求整理','確認測試結果'],todo:['待確認下週交付時間'],decision:['下次同步前更新待辦清單']},
 weekly:{title:'工作週報',period:'示例 · 本週',complete:['完成客服流程盤點','整理兩個專案的需求方向'],todo:['追蹤開發版本驗收','確認下週工作分配'],decision:['週一確認各項交付里程碑']},
 monthly:{title:'工作月報',period:'示例 · 本月',complete:['彙整專案需求與測試進度','完成本月重要決議紀錄'],todo:['追蹤未完成事項與阻礙','整理下月優先目標'],decision:['持續以每週報告檢查進度']}
};
let selectedTone=0,selectedReport='daily';
const qs=s=>document.querySelector(s),qsa=s=>[...document.querySelectorAll(s)];
function renderReply(){const value=scenarios[qs('#scenario').value];qs('#incoming').textContent=value.text;qsa('[data-tone]').forEach((b,i)=>{b.textContent=value.tones[i];b.classList.toggle('active',i===selectedTone);b.setAttribute('aria-pressed',String(i===selectedTone));});qs('#reply-output').textContent=value.replies[selectedTone];qs('#copy-status').textContent='';}
qsa('[data-tone]').forEach(b=>b.addEventListener('click',()=>{selectedTone=Number(b.dataset.tone);renderReply();}));
qs('#scenario').addEventListener('change',()=>{selectedTone=0;renderReply();});
qs('#next-tone').addEventListener('click',()=>{selectedTone=(selectedTone+1)%3;renderReply();});
async function copyText(text,status){let copied=false;try{await navigator.clipboard.writeText(text);copied=true}catch(e){const el=document.createElement('textarea');el.value=text;el.setAttribute('readonly','');el.style.position='fixed';el.style.left='-9999px';document.body.appendChild(el);el.select();try{copied=document.execCommand('copy');}catch(err){}el.remove();}status.textContent=copied?'已複製，可自行貼到聊天視窗。':'無法自動複製，請長按文字手動複製。';}
qs('#copy-reply').addEventListener('click',()=>copyText(qs('#reply-output').textContent,qs('#copy-status')));
function renderReport(){const r=reports[selectedReport];const el=qs('#report-output');el.replaceChildren();const heading=document.createElement('h4');heading.textContent=r.title;el.append(heading);const p=document.createElement('p');p.textContent=r.period;el.append(p);[['完成事項',r.complete],['待處理事項',r.todo],['重要決議',r.decision]].forEach(([label,items])=>{const title=document.createElement('strong');title.textContent=label;const ul=document.createElement('ul');items.forEach(item=>{const li=document.createElement('li');li.textContent=item;ul.append(li);});el.append(title,ul);});qs('#report-status').textContent='';qsa('[data-report]').forEach(b=>{const active=b.dataset.report===selectedReport;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});}
qsa('[data-report]').forEach(b=>b.addEventListener('click',()=>{selectedReport=b.dataset.report;renderReport();}));
qs('#copy-report').addEventListener('click',()=>{const r=reports[selectedReport];copyText([r.title,r.period,'完成事項',...r.complete,'待處理事項',...r.todo,'重要決議',...r.decision].join('\n'),qs('#report-status'));});
function setDemo(name){qsa('[data-demo]').forEach(button=>{const active=button.dataset.demo===name;button.classList.toggle('active',active);button.setAttribute('aria-selected',String(active));});qs('#demo-reply').hidden=name!=='reply';qs('#demo-report').hidden=name!=='report';}
qsa('[data-demo]').forEach(b=>b.addEventListener('click',()=>setDemo(b.dataset.demo)));
qsa('[data-demo-tab]').forEach(a=>a.addEventListener('click',()=>setDemo(a.dataset.demoTab)));
qs('#assistant-name').addEventListener('input',e=>{const n=e.target.value.trim()||'回回';qs('#name-display').textContent=n;qs('#demo-assistant').textContent=n+(n==='回回'?' HuiHui':' · HuiHui');});
qsa('[data-avatar]').forEach(b=>b.addEventListener('click',()=>{const v=b.dataset.avatar;qsa('[data-avatar]').forEach(x=>{x.classList.toggle('active',x===b);x.setAttribute('aria-pressed',String(x===b));});qs('.avatar-area').dataset.avatarStyle=v;qs('.tiny-avatar').dataset.avatarStyle=v;}));
const dialog=qs('#join-dialog');qsa('[data-join]').forEach(b=>b.addEventListener('click',()=>dialog.showModal()));qs('.dialog-close').addEventListener('click',()=>dialog.close());qs('#dialog-demo').addEventListener('click',()=>dialog.close());dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
const menu=qs('.menu-toggle'),nav=qs('.nav');menu.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open));menu.setAttribute('aria-label',open?'關閉選單':'開啟選單')});qsa('.nav a').forEach(a=>a.addEventListener('click',()=>{nav.classList.remove('open');menu.setAttribute('aria-expanded','false');menu.setAttribute('aria-label','開啟選單')}));
renderReply();renderReport();
