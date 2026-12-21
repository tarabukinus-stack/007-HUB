'use strict';
const $=id=>document.getElementById(id),root=document.documentElement;
const glassDefs=`<defs>
 <linearGradient id="__UID__-frost" x1="0" y1="0" x2=".9" y2="1"><stop stop-color="#fff" stop-opacity=".89"/><stop offset=".43" stop-color="#e8f5ff" stop-opacity=".42"/><stop offset="1" style="stop-color:rgb(var(--glass-rgb))" stop-opacity=".28"/></linearGradient>
 <linearGradient id="__UID__-rim" x1="0" y1="0" x2=".7" y2="1"><stop stop-color="#fff"/><stop offset=".36" stop-color="#fff" stop-opacity=".72"/><stop offset=".73" style="stop-color:rgb(var(--glass-rgb))" stop-opacity=".64"/><stop offset="1" stop-color="#fff" stop-opacity=".88"/></linearGradient>
 <linearGradient id="__UID__-accent" x1="0" y1="0" x2=".75" y2="1"><stop stop-color="#fff"/><stop offset=".28" stop-color="#fff" stop-opacity=".77"/><stop offset=".57" style="stop-color:rgb(var(--glass-rgb))" stop-opacity=".93"/><stop offset="1" style="stop-color:rgb(var(--glass-rgb))" stop-opacity=".47"/></linearGradient>
 <radialGradient id="__UID__-lens" cx=".31" cy=".21" r=".82"><stop stop-color="#fff" stop-opacity=".83"/><stop offset=".22" style="stop-color:rgb(var(--glass-rgb))" stop-opacity=".72"/><stop offset=".66" stop-color="#293651" stop-opacity=".38"/><stop offset="1" stop-color="#09182c" stop-opacity=".78"/></radialGradient>
 <linearGradient id="__UID__-sheen" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff" stop-opacity=".88"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
 </defs>`;
const glassSvg=body=>`<svg viewBox="0 0 100 100" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">${glassDefs}${body}</svg>`;
const icons={
 clipboard:glassSvg(`
  <rect x="26" y="12" width="56" height="74" rx="12" transform="rotate(9 54 49)" fill="url(#__UID__-frost)" fill-opacity=".53" stroke="url(#__UID__-rim)" stroke-width="1.4"/>
  <rect x="17" y="15" width="60" height="74" rx="12" transform="rotate(-3 47 52)" fill="url(#__UID__-frost)" stroke="url(#__UID__-rim)" stroke-width="1.9"/>
  <path d="M27 20h40" stroke="#fff" stroke-opacity=".7" stroke-width="1.2" stroke-linecap="round"/>
  <rect x="31" y="10" width="32" height="14" rx="6.5" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".85" stroke-width="1.05"/>
  <path d="m29 42 5 5 10-11m-15 23 5 5 10-11m-15 23 5 5 10-11" fill="none" stroke="#1d5aa4" stroke-opacity=".52" stroke-width="5.1" stroke-linejoin="round" stroke-linecap="round" transform="translate(0 1)"/>
  <path d="m29 41 5 5 10-11m-15 23 5 5 10-11m-15 23 5 5 10-11" fill="none" stroke="#f6fdff" stroke-width="3.7" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M51 41h15M51 58h15M51 75h12" fill="none" stroke="#fff" stroke-opacity=".85" stroke-width="3.4" stroke-linecap="round"/>
  <path d="M21 32v20" stroke="#fff" stroke-opacity=".6" stroke-width="1.2" stroke-linecap="round"/>`),
 chart:glassSvg(`
  <rect x="10" y="16" width="76" height="70" rx="13" fill="url(#__UID__-frost)" fill-opacity=".47" stroke="url(#__UID__-rim)" stroke-width="1.5"/>
  <path d="M20 29v43h54" stroke="#fff" stroke-opacity=".72" stroke-width="2.5" fill="none" stroke-linecap="round"/>
  <rect x="28" y="51" width="12" height="17" rx="3.3" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".83" stroke-width=".9"/>
  <rect x="45" y="40" width="12" height="28" rx="3.3" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".83" stroke-width=".9"/>
  <rect x="62" y="26" width="12" height="42" rx="3.3" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".83" stroke-width=".9"/>
  <path d="M30 54v10M47 43v21M64 29v33" stroke="#fff" stroke-opacity=".55" stroke-width="1.1" stroke-linecap="round"/>
  <path d="m79 78 13 13" stroke="#183c44" stroke-opacity=".30" stroke-width="10" stroke-linecap="round" transform="translate(0 1)"/>
  <path d="m79 78 13 13" stroke="url(#__UID__-accent)" stroke-width="8.5" stroke-linecap="round"/>
  <circle cx="69" cy="68" r="16" fill="url(#__UID__-lens)" stroke="url(#__UID__-rim)" stroke-width="6.3"/>
  <circle cx="69" cy="68" r="12.5" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="1"/>
  <path d="M58 62q2-5 8-6" fill="none" stroke="#fff" stroke-opacity=".87" stroke-width="1.8" stroke-linecap="round"/>
  <path d="m63 69 4 4 8-9" fill="none" stroke="#f2fffa" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>`),
 eye:glassSvg(`
  <circle cx="50" cy="50" r="42" fill="url(#__UID__-frost)" fill-opacity=".22" stroke="url(#__UID__-rim)" stroke-width="1.5"/>
  <circle cx="50" cy="50" r="35.6" fill="none" stroke="#fff" stroke-opacity=".38" stroke-width="1" stroke-dasharray="1.7 4.3"/>
  <path d="M7 50Q26 23 50 23T93 50Q74 77 50 77T7 50Z" fill="url(#__UID__-frost)" stroke="url(#__UID__-rim)" stroke-width="2.4"/>
  <path d="M12 48Q34 23 52 26T87 47" fill="none" stroke="#fff" stroke-opacity=".79" stroke-width="1.3" stroke-linecap="round"/>
  <circle cx="50" cy="50" r="22" fill="url(#__UID__-lens)" stroke="url(#__UID__-rim)" stroke-width="3.7"/>
  <circle cx="50" cy="50" r="17" fill="none" stroke="#fff" stroke-opacity=".62" stroke-width="1.3" stroke-dasharray="1.3 1.8"/>
  <circle cx="50" cy="50" r="12.6" fill="#0f1637" fill-opacity=".87" stroke="url(#__UID__-accent)" stroke-width="2.2"/>
  <ellipse cx="44" cy="42" rx="6.2" ry="4.1" transform="rotate(-27 44 42)" fill="#fff" fill-opacity=".94"/>
  <circle cx="55" cy="55" r="2.8" fill="#fff" fill-opacity=".5"/>
  <path d="M50 5v9m0 72v9M5 50h7m76 0h7" stroke="#fff" stroke-opacity=".74" stroke-width="1.8" stroke-linecap="round"/>`),
 graph:glassSvg(`<path d="M50 50 21 22M50 50l30-26M50 50 22 78m28-28 30 28" stroke="url(#__UID__-rim)" stroke-width="5" stroke-linecap="round" fill="none"/><circle cx="50" cy="50" r="19" fill="url(#__UID__-lens)" stroke="url(#__UID__-rim)" stroke-width="3"/><circle cx="21" cy="22" r="12" fill="url(#__UID__-accent)" stroke="white" stroke-opacity=".8" stroke-width="1.4"/><circle cx="80" cy="24" r="11" fill="url(#__UID__-accent)" stroke="white" stroke-opacity=".8" stroke-width="1.4"/><circle cx="22" cy="78" r="11" fill="url(#__UID__-accent)" stroke="white" stroke-opacity=".8" stroke-width="1.4"/><circle cx="80" cy="78" r="12" fill="url(#__UID__-accent)" stroke="white" stroke-opacity=".8" stroke-width="1.4"/><circle cx="50" cy="50" r="6" fill="#f6fdff"/>`),
 database:glassSvg(`<path d="M20 25v46c0 9 13.5 15 30 15s30-6 30-15V25" fill="url(#__UID__-frost)" stroke="url(#__UID__-rim)" stroke-width="2"/><ellipse cx="50" cy="25" rx="30" ry="13" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".83" stroke-width="1.5"/><path d="M20 43c0 8 13 14 30 14s30-6 30-14M20 63c0 8 13 14 30 14s30-6 30-14" stroke="#fff" stroke-opacity=".81" fill="none" stroke-width="2.4"/>`),
 folder:glassSvg(`<path d="M12 29a8 8 0 0 1 8-8h24l9 9h27a8 8 0 0 1 8 8v34a8 8 0 0 1-8 8H20a8 8 0 0 1-8-8Z" fill="url(#__UID__-frost)" stroke="url(#__UID__-rim)" stroke-width="1.5"/><path d="M17 38h69l-6 39a7 7 0 0 1-7 6H20a7 7 0 0 1-7-8Z" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".83" stroke-width="1.4"/>`),
 layers:glassSvg(`<path d="m50 43 37 21-37 21-37-21Z" fill="url(#__UID__-frost)" stroke="url(#__UID__-rim)" stroke-width="1.7"/><path d="m50 29 37 21-37 21-37-21Z" fill="url(#__UID__-frost)" stroke="url(#__UID__-rim)" stroke-width="1.7"/><path d="m50 14 37 21-37 21-37-21Z" fill="url(#__UID__-accent)" stroke="#fff" stroke-opacity=".86" stroke-width="1.8"/>`)
};
const defaults=[{id:'plan',name:'План',category:'work',color:'blue',icon:'clipboard',url:'https://plan-control-production.up.railway.app/'},{id:'procurement',name:'Закупівлі',category:'analysis',color:'green',icon:'chart',url:'https://tarabukinus-stack.github.io/zakupivli/'},{id:'eye',name:'Око Бога',category:'catalog',color:'purple',icon:'eye',url:'https://tarabukinus-stack.github.io/glaz-boga/'},{id:'graph',name:'007 Graph',category:'analysis',color:'cyan',icon:'graph',url:'https://tarabukinus-stack.github.io/007-HUB/graph/'}];
const colors=['blue','green','purple','amber','cyan'];
const safeUrl=u=>{try{const x=new URL(u);return ['https:','http:'].includes(x.protocol)?x.href:''}catch{return ''}};
const read=(k,f)=>{try{const v=localStorage.getItem('007hub.'+k);return v===null?f:JSON.parse(v)}catch{return f}};
const write=(k,v)=>{try{localStorage.setItem('007hub.'+k,JSON.stringify(v));return true}catch{toast('Не вдалося зберегти налаштування');return false}};
function normalize(list){if(!Array.isArray(list))throw Error('Invalid list');const seen=new Set();return list.map(p=>{if(!p||typeof p.name!=='string'||!p.name.trim())throw Error('Invalid project');let id=typeof p.id==='string'&&p.id?p.id:crypto.randomUUID();if(seen.has(id))id=crypto.randomUUID();seen.add(id);return {id,name:p.name.trim().slice(0,70),description:String(p.description||'').slice(0,220),category:p.category||'other',color:colors.includes(p.color)?p.color:'blue',icon:Object.hasOwn(icons,p.icon)?p.icon:'layers',url:safeUrl(p.url)}})}
let projects;try{projects=normalize(read('projects',defaults))}catch{projects=normalize(defaults)}
if(!read('launcherMigration',false)){projects=projects.map(p=>{const d=defaults.find(d=>d.id===p.id);if(!d)return p;const originalNames={plan:'План роботи',procurement:'Аналіз закупівель',eye:'Глаз Бога'};return {...p,name:p.name===originalNames[p.id]?d.name:p.name,url:p.url||d.url}});write('projects',projects);write('launcherMigration',true)}
if(!read('graphMigrationV1',false)){if(!projects.some(p=>p.id==='graph'||p.url==='https://tarabukinus-stack.github.io/007-HUB/graph/')){projects.push(normalize([defaults.find(p=>p.id==='graph')])[0]);write('projects',projects)}write('graphMigrationV1',true)}
let theme=read('theme','dark');if(!['dark','light'].includes(theme))theme='dark';let size=read('iconSize','regular');if(!['regular','xl','compact'].includes(size))size='regular';let interval=Number(read('wallInterval',30));if(![0,15,30,60,300].includes(interval))interval=30;
let currentWallpaper=0,activeWall=0,wallTimer,editing=null,toastTimer,menuReturn=null,wallRequest=0,iconCounter=0;const wallEls=[document.querySelector('.wall-a'),document.querySelector('.wall-b')];
function pexelsWallpaper(id) {
  return `https://images.pexels.com/photos/${id}/pexels-photo-${id}.jpeg?auto=compress&cs=tinysrgb&w=3840&h=2160&fit=crop`;
}
const wallpapers = {
  dark: [
    'wallpapers/night-lake-hd.webp',
    'wallpapers/aurora-hd.webp',
    ...[37433320, 27489774, 18928472, 15537891, 6407609, 36816356, 13650139, 4552678, 4929572, 847402].map(pexelsWallpaper)
  ],
  light: [
    'wallpapers/coast-hd.webp',
    'wallpapers/alpine-hd.webp',
    ...[19124723, 6965513, 9677898, 35309605, 28902496, 20533422, 30018167, 4312094, 29837805, 33651661].map(pexelsWallpaper)
  ]
};
function toast(msg){$('toast').textContent=msg;$('toast').classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').classList.remove('visible'),2500)}
function iconNode(p){const n=document.createElement('span');n.className='app-icon '+p.color;n.innerHTML=(icons[p.icon]||icons.layers).replaceAll('__UID__','glass'+(++iconCounter));return n}
function save(){write('projects',projects)}
function render(){const apps=$('apps');apps.replaceChildren();apps.dataset.count=projects.length;apps.style.setProperty('--count',projects.length);for(const p of projects){const el=document.createElement(p.url?'a':'button');el.className='app';if(p.url){el.href=p.url;el.target='_blank';el.rel='noopener noreferrer'}else{el.type='button';el.onclick=()=>openProject(p)}const name=document.createElement('span');name.className='app-label';name.textContent=p.name;el.append(iconNode(p),name);apps.append(el)}}
function setMenu(open){$('menu').hidden=!open;$('menuBackdrop').hidden=!open;$('menuBtn').setAttribute('aria-expanded',String(open));if(open){menuReturn=document.activeElement;$('closeMenu').focus()}else if(menuReturn){menuReturn.focus();menuReturn=null}}
$('menuBtn').onclick=()=>setMenu(true);$('menuBackdrop').onclick=$('closeMenu').onclick=()=>setMenu(false);
function showWallpaper(index,immediate=false){
 const list=wallpapers[theme],request=++wallRequest;currentWallpaper=(index+list.length)%list.length;
 const next=immediate?activeWall:1-activeWall,el=wallEls[next],url=list[currentWallpaper];const img=new Image();
 img.onload=()=>{if(request!==wallRequest)return;el.style.backgroundImage=`url('${url}')`;el.classList.add('visible');if(next!==activeWall)wallEls[activeWall].classList.remove('visible');activeWall=next;const preload=new Image();preload.src=list[(currentWallpaper+1)%list.length]};
 img.onerror=()=>{if(request!==wallRequest)return;wallEls[activeWall].classList.add('visible')};img.src=url;
}
function schedule(){clearInterval(wallTimer);if(interval)wallTimer=setInterval(()=>showWallpaper(currentWallpaper+1),interval*1000)}
function applyTheme(next){theme=next;root.dataset.theme=theme;document.querySelectorAll('[data-theme-choice]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.themeChoice===theme)));write('theme',theme);showWallpaper(0);schedule()}
document.querySelectorAll('[data-theme-choice]').forEach(b=>b.onclick=()=>applyTheme(b.dataset.themeChoice));$('nextWallpaper').onclick=$('settingsNext').onclick=()=>{showWallpaper(currentWallpaper+1);schedule()};
function manage(){const list=$('manageList');list.replaceChildren();for(const p of projects){const row=document.createElement('div');row.className='manage-item';const name=document.createElement('span');name.className='manage-name';name.textContent=p.name;const b=document.createElement('button');b.className='secondary';b.type='button';b.textContent='Змінити';b.onclick=()=>{$('manageDialog').close();openProject(p)};row.append(iconNode(p),name,b);list.append(row)}}
$('editProjects').onclick=()=>{setMenu(false);manage();$('manageDialog').showModal()};$('addProject').onclick=()=>{setMenu(false);openProject()};$('manageAdd').onclick=()=>{$('manageDialog').close();openProject()};$('settingsBtn').onclick=()=>{setMenu(false);$('settingsDialog').showModal()};
function previewIcon(){$('iconPreview').replaceChildren(iconNode({icon:$('projectIcon').value,color:$('projectColor').value}))}
function openProject(p=null){editing=p?.id??null;$('dialogTitle').textContent=p?'Редагувати проєкт':'Додати проєкт';$('projectName').value=p?.name||'';$('projectUrl').value=p?.url||'';$('projectUrl').setCustomValidity('');$('projectIcon').value=p?.icon||'layers';$('projectColor').value=p?.color||'blue';$('deleteProject').hidden=!p;previewIcon();$('projectDialog').showModal();$('projectName').focus()}
$('projectIcon').onchange=$('projectColor').onchange=previewIcon;$('projectUrl').oninput=()=>$('projectUrl').setCustomValidity('');
$('projectForm').onsubmit=e=>{e.preventDefault();const name=$('projectName').value.trim(),url=safeUrl($('projectUrl').value.trim());if(!name){$('projectName').focus();return}if(!url){$('projectUrl').setCustomValidity('Вкажіть дійсну адресу https:// або http://');$('projectUrl').reportValidity();return}const old=projects.find(p=>p.id===editing);const p={...old,id:editing||crypto.randomUUID(),name,url,icon:$('projectIcon').value,color:$('projectColor').value,category:old?.category||'other'};projects=editing?projects.map(x=>x.id===editing?p:x):[...projects,p];save();$('projectDialog').close();editing=null;render();toast('Проєкт збережено')};
$('deleteProject').onclick=()=>{const p=projects.find(x=>x.id===editing);if(!p||!confirm('Видалити «'+p.name+'» з HUB? Сам проєкт залишиться.'))return;projects=projects.filter(x=>x.id!==editing);save();editing=null;$('projectDialog').close();render();toast('Проєкт видалено з HUB')};
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$(b.dataset.close).close());document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('menu').hidden)setMenu(false)});for(const d of document.querySelectorAll('dialog:not(#lockDialog)'))d.addEventListener('click',e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}});
$('wallInterval').value=String(interval);$('wallInterval').onchange=()=>{interval=Number($('wallInterval').value);write('wallInterval',interval);schedule()};$('iconSize').value=size;root.dataset.size=size;$('iconSize').onchange=()=>{size=$('iconSize').value;root.dataset.size=size;write('iconSize',size)};
$('exportBtn').onclick=()=>{const data={version:2,projects,theme,iconSize:size,wallInterval:interval,favorites:read('favorites',[]),recent:read('recent',[])};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='007-hub-backup.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
$('importBtn').onclick=()=>$('importFile').click();$('importFile').onchange=async()=>{const f=$('importFile').files[0];if(!f)return;try{const data=JSON.parse(await f.text()),list=normalize(data.projects);if(!confirm('Замінити список проєктів із резервної копії?'))return;projects=list;save();if(['dark','light'].includes(data.theme))applyTheme(data.theme);if(['regular','xl','compact'].includes(data.iconSize)){size=data.iconSize;root.dataset.size=size;$('iconSize').value=size;write('iconSize',size)}if([0,15,30,60,300].includes(data.wallInterval)){interval=data.wallInterval;$('wallInterval').value=String(interval);write('wallInterval',interval);schedule()}render();toast('Каталог відновлено')}catch{toast('Не вдалося прочитати резервну копію')}finally{$('importFile').value=''}};
root.dataset.theme=theme;document.querySelectorAll('[data-theme-choice]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.themeChoice===theme)));wallEls[0].classList.add('visible');showWallpaper(0,true);schedule();render();

// PIN is a local privacy screen, not server authentication. GitHub Pages is public.
const PIN_IDLE_MS=15*60*1000,PIN_SESSION_MS=12*60*60*1000,PIN_ITERATIONS=120000;
const pinDialog=$('lockDialog'),pinError=$('pinError');let pinRecord=read('securityPin',null),securityMode='setup',unlocked=false,lastActivity=0,sessionStarted=0,lastSessionSave=0,pinBusy=false,pinAutoTimer;
const validRecord=r=>r&&r.version===1&&typeof r.salt==='string'&&typeof r.hash==='string'&&r.salt.length===24&&r.hash.length===44;
const toB64=bytes=>btoa(String.fromCharCode(...bytes)),fromB64=b64=>Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
const validPin=pin=>/^\d{4,8}$/.test(pin);
const pinLength=()=>Number.isInteger(pinRecord?.length)&&pinRecord.length>=4&&pinRecord.length<=8?pinRecord.length:0;
async function pinHash(pin,salt){const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(pin),'PBKDF2',false,['deriveBits']);return new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',salt,iterations:PIN_ITERATIONS,hash:'SHA-256'},key,256))}
async function verifyPin(pin){if(!validRecord(pinRecord)||!validPin(pin))return false;try{const a=await pinHash(pin,fromB64(pinRecord.salt)),b=fromB64(pinRecord.hash);if(a.length!==b.length)return false;let difference=0;for(let i=0;i<a.length;i++)difference|=a[i]^b[i];return difference===0}catch{return false}}
function clearSession(){try{sessionStorage.removeItem('007hub.unlockedSession')}catch{}}
function persistSession(){if(!unlocked)return;try{sessionStorage.setItem('007hub.unlockedSession',JSON.stringify({started:sessionStarted,lastActive:lastActivity}));lastSessionSave=Date.now()}catch{}}
function restoreSession(){try{const x=JSON.parse(sessionStorage.getItem('007hub.unlockedSession'));const now=Date.now();return x&&Number.isFinite(x.started)&&Number.isFinite(x.lastActive)&&x.started<=x.lastActive&&x.lastActive<=now&&now-x.lastActive<PIN_IDLE_MS&&now-x.started<PIN_SESSION_MS?x:null}catch{return null}}
function showLock(mode){clearTimeout(pinAutoTimer);unlocked=false;clearSession();root.dataset.locked='true';securityMode=mode;setMenu(false);for(const d of document.querySelectorAll('dialog[open]:not(#lockDialog)'))d.close();
 const setup=mode==='setup',change=mode==='change',create=setup||change;$('lockTitle').textContent=setup?'Створіть PIN-код':change?'Новий PIN-код':'007 HUB';$('lockSubtitle').textContent=setup?'Задайте від 4 до 8 цифр для цього пристрою.':change?'Підтвердіть поточний PIN та оберіть новий.':'Введіть PIN-код — екран розблокується автоматично.';
 $('oldPinLabel').hidden=!change;$('oldPin').required=change;$('pinRepeatLabel').hidden=!create;$('pinRepeat').required=create;$('pinValue').autocomplete=create?'new-password':'current-password';$('pinValue').maxLength=create?8:pinLength()||8;$('pinFieldText').textContent=create?'Новий PIN-код':'PIN-код';$('pinSubmit').textContent=create?'Зберегти PIN':'Розблокувати';$('pinCancel').hidden=!change;$('pinHint').textContent=setup?'PIN зберігається лише в цьому браузері. Автоблокування — 15 хв.':'Автоблокування після 15 хв бездіяльності';
 for(const id of ['oldPin','pinValue','pinRepeat'])$(id).value='';pinError.textContent='';if(!pinDialog.open)pinDialog.showModal();(change?$('oldPin'):$('pinValue')).focus();
}
function unlockScreen(restored=null){clearTimeout(pinAutoTimer);unlocked=true;lastActivity=restored?.lastActive??Date.now();sessionStarted=restored?.started??Date.now();persistSession();root.dataset.locked='false';pinError.textContent='';for(const id of ['oldPin','pinValue','pinRepeat'])$(id).value='';pinDialog.close();$('menuBtn').focus({preventScroll:true})}
function pinAttempt(){const x=read('pinAttempts',{count:0,until:0});return x&&Number.isFinite(x.count)&&Number.isFinite(x.until)?x:{count:0,until:0}}
function failPin(preserve=false){let x=pinAttempt();if(x.until>Date.now()){pinError.textContent='Зачекайте '+Math.ceil((x.until-Date.now())/1000)+' сек.';return}x.count=x.until?1:x.count+1;x.until=x.count>=5?Date.now()+30000:0;write('pinAttempts',x);pinError.textContent=x.until?'Забагато спроб. Спробуйте через 30 сек.':preserve?'Продовжуйте введення PIN або перевірте його.':'Неправильний PIN-код.';if(!preserve||x.until)$('pinValue').value='';$('oldPin').value='';(securityMode==='change'?$('oldPin'):$('pinValue')).focus()}
async function submitPin(auto=false){clearTimeout(pinAutoTimer);if(pinBusy||unlocked)return;const pin=$('pinValue').value,mode=securityMode,attempt=pinAttempt();if(mode!=='setup'&&attempt.until>Date.now()){pinError.textContent='Зачекайте '+Math.ceil((attempt.until-Date.now())/1000)+' сек.';return}if(!validPin(pin)){pinError.textContent='Введіть від 4 до 8 цифр.';return}pinBusy=true;$('pinSubmit').disabled=true;pinError.textContent='';try{
 if(mode==='unlock'){const correct=await verifyPin(pin);if(securityMode!==mode||$('pinValue').value!==pin)return;if(!correct){failPin(auto&&!pinLength()&&pin.length<8);return}if(!pinLength()){const updated={...pinRecord,length:pin.length};if(write('securityPin',updated))pinRecord=updated}write('pinAttempts',{count:0,until:0});unlockScreen();return}
 if(mode==='change'&&!await verifyPin($('oldPin').value)){failPin();return}if(pin!==$('pinRepeat').value){pinError.textContent='PIN-коди не збігаються.';$('pinRepeat').focus();return}
 const salt=crypto.getRandomValues(new Uint8Array(16)),hash=await pinHash(pin,salt);const record={version:1,salt:toB64(salt),hash:toB64(hash),length:pin.length};
 if(!write('securityPin',record)){pinError.textContent='Браузер не дозволив зберегти PIN.';return}pinRecord=record;write('pinAttempts',{count:0,until:0});unlockScreen();toast('PIN-код збережено');
 }catch{pinError.textContent='Не вдалося зберегти PIN. Перевірте налаштування браузера.'}finally{pinBusy=false;$('pinSubmit').disabled=false;if(mode==='unlock'&&!unlocked&&securityMode===mode&&$('pinValue').value!==pin)scheduleAutoPin()}}
function scheduleAutoPin(){clearTimeout(pinAutoTimer);if(unlocked||securityMode!=='unlock'||pinBusy)return;const pin=$('pinValue').value,n=pinLength();if(!validPin(pin)||(n&&pin.length!==n))return;pinAutoTimer=setTimeout(()=>{if(!unlocked&&securityMode==='unlock'&&$('pinValue').value===pin)submitPin(true)},n?120:400)}
$('pinForm').onsubmit=e=>{e.preventDefault();submitPin()};
for(const id of ['oldPin','pinValue','pinRepeat'])$(id).addEventListener('input',()=>{$(id).value=$(id).value.replace(/\D/g,'').slice(0,$(id).maxLength);pinError.textContent='';if(id==='pinValue')scheduleAutoPin()});
pinDialog.addEventListener('cancel',e=>e.preventDefault());pinDialog.addEventListener('close',()=>{if(!unlocked&&!pinDialog.open)pinDialog.showModal()});
$('manualLock').onclick=()=>showLock(validRecord(pinRecord)?'unlock':'setup');$('changePinBtn').onclick=()=>showLock(validRecord(pinRecord)?'change':'setup');$('pinCancel').onclick=()=>showLock(validRecord(pinRecord)?'unlock':'setup');
function checkIdle(){if(!unlocked)return false;const now=Date.now();const expired=now-sessionStarted>=PIN_SESSION_MS;if(expired||now-lastActivity>=PIN_IDLE_MS){showLock('unlock');if(expired)$('lockSubtitle').textContent='12-годинна сесія завершилась. Введіть PIN.';return true}return false}
function activity(e){if(!unlocked)return;if(checkIdle()){if(e.cancelable)e.preventDefault();e.stopImmediatePropagation();return}lastActivity=Date.now();if(lastActivity-lastSessionSave>5000||e.type==='click'||e.type==='pointerdown')persistSession()}
for(const event of ['pointerdown','pointermove','keydown','wheel','click','touchstart'])document.addEventListener(event,activity,{capture:true,passive:false});
setInterval(checkIdle,1000);document.addEventListener('visibilitychange',()=>{if(!checkIdle())persistSession()});window.addEventListener('focus',checkIdle);window.addEventListener('pageshow',checkIdle);window.addEventListener('pagehide',persistSession);
const previousSession=validRecord(pinRecord)?restoreSession():null;if(previousSession)unlockScreen(previousSession);else showLock(validRecord(pinRecord)?'unlock':'setup');
