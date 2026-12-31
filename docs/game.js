"use strict";
const $=id=>document.getElementById(id);
const blue='#253FF4', ink='#191B21', paper='#F7F6F1', gold='#FFCE77';
const day=86400000;
const speedNames=['Relaxed','Normal','Fast'];
const app=$('app'), board=$('board'), b=board.getContext('2d');
const local={};
function get(k){try{return localStorage.getItem('snakeOS:'+k)??local[k]}catch{return local[k]}}
function put(k,v){local[k]=v;try{localStorage.setItem('snakeOS:'+k,v)}catch{}}
let audio, sound=get('sound')==='on', mode='arcade', speed=1, data, run, bestKey, best, last=0;
let firstDate, fallback=false, cardFile;
function audioButton(){
  $('audio').textContent=sound?'Sound on':'Sound off';
  $('audio').setAttribute('aria-pressed',sound);
}
function unlock(){
  if(!sound)return;
  try{audio??=new AudioContext();audio.resume().catch(()=>{});}catch{sound=false;audioButton()}
}
// Short arcade sound effects only.
function beep(start,end,duration){
  if(!audio||!sound)return;
  const osc=audio.createOscillator(),gain=audio.createGain(),t=audio.currentTime;
  osc.type='square';osc.frequency.setValueAtTime(start,t);
  osc.frequency.exponentialRampToValueAtTime(end,t+duration);
  gain.gain.setValueAtTime(.035,t);gain.gain.exponentialRampToValueAtTime(.0001,t+duration);
  osc.connect(gain).connect(audio.destination);osc.start();osc.stop(t+duration);
}
$('audio').onclick=()=>{sound=!sound;unlock();put('sound',sound?'on':'off');audioButton();beep(450,840,.09)};
audioButton();
const rect=(g,x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(x,y,w,h)};
function stamp(i){
  return new Date(firstDate+i*day).toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});
}
function map(g,x,y,w,h){
  const offset=new Date(firstDate).getUTCDay();
  const values=data[mode], dx=w/53,dy=h/7;
  values.forEach((n,i)=>{
    const a=x+Math.floor((i+offset)/7)*dx,c=y+(i+offset)%7*dy;
    const color=run.done.has(i)?blue:n>=10?'#e99c30':n?gold:'#e4e2da';
    if(run.food.some(f=>f.i===i))rect(g,a,c,dx*.95,dy*.95,ink);
    rect(g,a+dx*.075,c+dy*.075,dx*.8,dy*.8,color);
  });
}
function draw(){
  b.setTransform(1,0,0,1,0,0);
  rect(b,0,0,1800,900,'#efeee7');
  for(let x=1;x<24;x++)rect(b,x*75,0,2,900,'#e0dfd7');
  for(let y=1;y<12;y++)rect(b,0,y*75,1800,2,'#e0dfd7');
  if(!run)return;
  for(const f of run.food){
    const x=75*f.x+37,y=75*f.y+37,s=f.n>=10?24:19;
    rect(b,x-s+5,y-s+5,2*s,2*s,'#c89748');
    rect(b,x-s,y-s,2*s,2*s,ink);
    rect(b,x-s+3,y-s+3,2*s-6,2*s-6,f.n>=10?'#efa532':gold);
    if(f.n>=10)rect(b,x-6,y-6,12,12,paper);
    else rect(b,x-10,y-10,8,8,paper);
  }
  for(let i=run.body.length-1;i>0;i--){
    const [x,y]=run.body[i].map(n=>75*n+37),[a,c]=run.body[i-1].map(n=>75*n+37);
    rect(b,Math.min(x,a)-18,Math.min(y,c)-18,Math.abs(x-a)+36,Math.abs(y-c)+36,blue);
    rect(b,x-26,y-26,52,52,blue);rect(b,x-14,y-14,12,12,'#94a3ff');
  }
  b.save();b.translate(...run.body[0].map(n=>n*75+37));b.rotate(Math.atan2(run.dir[1],run.dir[0]));
  rect(b,-30,-30,60,60,'#1222b5');
  for(const y of [-21,6]){rect(b,3,y,15,15,paper);rect(b,12,y+3,6,6,ink)}
  rect(b,30,-2,15,5,'#ce781d');rect(b,45,-6,6,5,'#ce781d');rect(b,45,1,6,5,'#ce781d');b.restore();
}
const pad=n=>String(n).padStart(3,'0');
function ui(){
  const state=run.state, ended=['won','over'].includes(state);
  $('score').textContent=pad(run.score);$('target').textContent=pad(run.total);$('best').textContent=pad(best);
  $('left').textContent=(run.days-run.done.size)+' DAYS LEFT';
  $('stage').textContent='STAGE '+String(1+Math.floor(run.done.size/12)).padStart(2,'0');
  $('status').textContent=({ready:'READY',playing:'PLAYING',paused:'PAUSED',won:'★ STAGE CLEAR',over:'GAME OVER'})[state];
  $('veil').hidden=state==='playing';
  $('share').hidden=!ended;
  $('publish').hidden=!(ended&&mode==='daily'&&run.score>0&&!run.submitted);
  if(ended&&mode==='arcade')$('event').textContent='Choose Daily challenge to enter the global rankings.';
  if(page!=='play')headerStats();
  $('pause').textContent=state==='paused'?'▶ Resume':'Ⅱ Pause';
  $('pause').disabled=ended||state==='ready';
  $('start').textContent=ended?'↻ Play again':state==='paused'?'▶ Resume':'▶ Start game';
  $('message').textContent=({ready:'Ready to play?',paused:'Paused',won:'Stage clear!',over:'Game over.'})[state]||'';
  $('instructions').textContent=ended?run.score+' points · '+run.done.size+' of '+run.days+' days collected':state==='paused'?'Resume when you’re ready.':'Collect orange pixels. Avoid the walls and your tail.';
  $('badge').textContent=mode==='daily'?'DAILY / '+data.end+' UTC':'ARCADE / '+speedNames[speed].toUpperCase();
  $('speed').disabled=mode==='daily'||!['ready','over','won'].includes(state);
  $('speed').textContent=mode==='daily'?'Daily speed':speedNames[speed]+' ▾';
  $('arcade').setAttribute('aria-pressed',mode==='arcade');$('daily').setAttribute('aria-pressed',mode==='daily');
  const g=$('map').getContext('2d');g.clearRect(0,0,1800,230);map(g,0,0,1800,230);
}
function setup(){
  if(!data)return;
  const daily=mode==='daily';
  const seed=daily?Number(data.end.replaceAll('-','')):Math.floor(Math.random()*4294967296);
  run=new Run(data[mode],seed,daily?185:[245,185,125][speed]);
  run.path='';run.ms=0;
  bestKey=daily?'daily:'+data.end:'arcade:'+speed;best=Number(get(bestKey))||0;
  firstDate=Date.parse(data.end)-364*day;
  $('event').textContent=matchMedia('(pointer:coarse)').matches?'Swipe or use the direction buttons':'Arrow keys or WASD to steer · Space to pause';
  $('source').textContent=(fallback?'Saved snapshot · ':'')+(daily?'Daily · ':'Through ')+data.end+' UTC';
  $('start').disabled=$('restart').disabled=!run.total;
  draw();ui();
}
function start(){
  if(!run||!run.total||page!=='play')return;
  unlock();if(['won','over'].includes(run.state))setup();
  run.state='playing';last=performance.now();ui();
}
function pause(){
  if(run?.state==='playing'){run.state='paused';ui()}
}
function toggle(){if(run?.state==='playing')pause();else start()}
$('pause').onclick=toggle;$('start').onclick=start;
$('restart').onclick=()=>{setup();start()};
$('speed').onclick=()=>{speed=(speed+1)%3;setup()};
for(const id of ['arcade','daily'])$(id).onclick=()=>{
  if(mode===id)return;
  if(run?.state==='playing'){pause();if(!confirm('Switch modes and start a new round?'))return}
  mode=id;setup();
};
function frame(now){
  if(run?.state==='playing'&&now-last>=run.delay){
    last=now;
    run.ms+=run.delay;
    const f=run.tick();
    run.path+=run.dir[0]===1?'R':run.dir[0]===-1?'L':run.dir[1]===1?'D':'U';
    if(run.state!=='playing'||f)rememberRun();
    if(f){
      $('event').textContent='+'+f.n+' points · '+stamp(f.i)+' · '+run.done.size+'/'+run.days+' days';
      if(run.score>best){best=run.score;put(bestKey,best)}
      beep(540,1100,.11);
    }
    if(run.state==='over')beep(270,58,.35);
    if(run.state==='won')beep(350,1500,.45);
    if(f||run.state!=='playing')ui();
    draw();
  }
  requestAnimationFrame(frame);
}
const dirs={up:[0,-1],right:[1,0],down:[0,1],left:[-1,0]};
function turn(k){if(run?.state==='ready')start();run?.turn(...dirs[k])}
for(const el of document.querySelectorAll('[data-dir]')){
  el.onpointerdown=e=>{e.preventDefault();turn(el.dataset.dir)};
  el.onclick=e=>{if(!e.detail)turn(el.dataset.dir)};
}
document.addEventListener('keydown',e=>{
  if(e.altKey||e.metaKey||e.ctrlKey||page!=='play'||$('modal').open||$('submitBox').open)return;
  const k=e.key.toLowerCase(),d=({arrowup:'up',w:'up',arrowleft:'left',a:'left',arrowright:'right',d:'right',arrowdown:'down',s:'down'})[k];
  if(d){e.preventDefault();if(!e.repeat)turn(d)}
  if(k===' '){e.preventDefault();if(!e.repeat)toggle()}
  if(k==='r'&&!e.repeat)$('restart').click();
  if(k==='escape'){pause();exitExpand()}
});
let touch;
board.onpointerdown=e=>{touch=[e.clientX,e.clientY];board.setPointerCapture(e.pointerId)};
board.onpointermove=e=>{
  if(!touch)return;
  const x=e.clientX-touch[0],y=e.clientY-touch[1];
  if(Math.max(Math.abs(x),Math.abs(y))<16)return;
  turn(Math.abs(x)>Math.abs(y)?x>0?'right':'left':y>0?'down':'up');
  touch=[e.clientX,e.clientY];
};
board.onpointerup=board.onpointercancel=()=>touch=null;
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause()});
window.addEventListener('blur',pause);
function fullLabel(){$('full').textContent=document.fullscreenElement||app.classList.contains('expand')?'Exit full screen':'Full screen'}
function exitExpand(){app.classList.remove('expand');fullLabel()}
$('full').onclick=async()=>{
  if(document.fullscreenElement)return document.exitFullscreen();
  if(app.classList.contains('expand'))return exitExpand();
  try{await app.requestFullscreen()}catch{app.classList.add('expand')}
  fullLabel();
};
document.addEventListener('fullscreenchange',fullLabel);
$('help').onclick=()=>{pause();$('guide').hidden=false;$('cardPanel').hidden=true;$('modal').showModal()};
const gameUrl=location.origin+location.pathname;
function result(){return (run.rank?'Daily rank #'+run.rank+' · ':'')+'I scored '+run.score+'/'+run.total+' in Snake OS · '+(mode==='daily'?'Daily '+data.end:'Arcade / '+speedNames[speed])+' — '+gameUrl}
$('share').onclick=()=>{
  const g=$('card').getContext('2d');
  rect(g,0,0,1200,630,'#e9e6d8');rect(g,38,38,1134,564,ink);rect(g,30,30,1134,564,ink);
  rect(g,33,33,1128,558,paper);
  function text(s,x,y,font,color=ink){g.font=font;g.fillStyle=color;g.fillText(s,x,y)}
  text('CODEHOLIC   /   CONTRIBUTION ARCADE',70,91,'bold 24px monospace');
  text(data.end+' UTC',920,91,'22px monospace');
  rect(g,32,118,1132,3,ink);
  text('SNAKE',64,226,'bold 95px Arial');text('.exe',390,226,'italic 94px Georgia',blue);
  text((mode==='daily'?'DAILY CHALLENGE':'ARCADE / '+speedNames[speed].toUpperCase()),70,281,'25px monospace');
  text(pad(run.score),704,242,'bold 120px monospace',blue);
  text('POINTS  /  '+run.total,712,281,'24px monospace');
  map(g,66,332,1060,148);
  rect(g,33,511,1128,80,blue);
  text(run.done.size+' / '+run.days+' DAYS COLLECTED',70,560,'bold 25px monospace',paper);
  text(run.rank?'DAILY #'+run.rank:run.state==='won'?'STAGE CLEAR':'PLAY SNAKE OS ↗',867,560,'bold 25px monospace',gold);
  $('guide').hidden=true;$('cardPanel').hidden=false;$('notice').textContent='';
  $('send').hidden=!navigator.share;$('send').disabled=true;cardFile=null;
  $('card').toBlob(blob=>{
    if(blob)cardFile=new File([blob],'snake-os-'+data.end+'.png',{type:'image/png'});
    $('send').disabled=false;
  },'image/png');
  $('modal').showModal();
};
$('save').onclick=()=>{
  const a=document.createElement('a');a.href=$('card').toDataURL('image/png');
  a.download='snake-os-'+data.end+'.png';a.click();
};
$('send').onclick=async()=>{
  const share={title:'Snake OS',text:result()};
  if(cardFile&&navigator.canShare?.({files:[cardFile]}))share.files=[cardFile];
  try{await navigator.share(share)}catch(e){if(e.name!=='AbortError')$('notice').textContent='Use Save PNG or Copy result to share.'}
};
$('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText(result());$('notice').textContent='Score and game link copied.'}
  catch{$('notice').textContent=result()}
};
async function load(){
  const live='https://raw.githubusercontent.com/gurinderpreetbrraich-cyber/gurinderpreetbrraich-cyber/main/assets/arcade.json';
  const sources=[live,'./calendar.json'];
  for(const src of sources){
    const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),5500);
    try{
      const r=await fetch(src,{cache:'no-store',signal:ctrl.signal,credentials:'omit'});
      if(!r.ok)continue;
      const obj=await r.json();
      if(!/^\d{4}-\d{2}-\d{2}$/.test(obj.end)||!['arcade','daily'].every(k=>Array.isArray(obj[k])&&obj[k].length===365&&obj[k].every(n=>Number.isSafeInteger(n)&&n>=0)))continue;
      data=obj;fallback=src!==live;setup();navigate();return;
    }catch{}finally{clearTimeout(timer)}
  }
  $('message').textContent='Calendar unavailable';$('instructions').textContent='Please reload to try again.';
  $('source').textContent='Offline';$('start').textContent='Reload';$('start').disabled=false;$('start').onclick=()=>location.reload();
}

// World Arcade. The server accepts moves only and calculates the result.
const endpoint='https://codeholic-snake-world-arcade.workspace-732840.chatgpt.site/api/standings';
let page='play', period='daily', requestNumber=0, latest=null;
let guest=get('guest');
if(!guest){
  guest=Array.from(crypto.getRandomValues(new Uint8Array(32)),n=>n.toString(16).padStart(2,'0')).join('');
  put('guest',guest);
}
let records=JSON.parse(get('records')||'null')||{best:0,fast:0,streak:0,last:'',badges:[]};
const awards=[
 ['First Byte','Collect your first contribution.',['0011100','0111110','1111111','1111000','1111111','0111110','0011100']],
 ['Clean Sweep','Clear the whole board.',['1111111','1000001','1000011','1100111','1011101','1001001','1111111']],
 ['Speed Demon','Clear a board in under 60 seconds.',['0000110','0001100','0011000','0111110','0001100','0011000','0110000']],
 ['Consistent Coder','Play seven daily challenges in a row.',['0100010','1111111','1000001','1011101','1000101','1001001','1111111']],
 ['Main Character','Reach the daily top three.',['0001000','0011100','1111111','0111110','0011100','0110110','1100011']],
 ['Root Access','Reach first on the daily board.',['1001001','1101011','1111111','0111110','0011100','0001000','0111110']]
];
function unlockBadge(i){
  if(!records.badges.includes(i))records.badges.push(i);
}
function rememberRun(){
  if(run.score)unlockBadge(0);
  records.best=Math.max(run.score,records.best);
  if(run.state==='won'){
    unlockBadge(1);
    if(run.ms<60000)unlockBadge(2);
    records.fast=Math.min(records.fast||Infinity,run.ms);
  }
  if(mode==='daily'&&run.state!=='playing'&&records.last!==data.end){
    records.streak=Date.parse(data.end)-Date.parse(records.last)===day?records.streak+1:1;
    records.last=data.end;
    if(records.streak>=7)unlockBadge(3);
  }
  put('records',JSON.stringify(records));
}
function el(tag,value,cls){
  const node=document.createElement(tag);
  if(value!==undefined)node.textContent=value;
  if(cls)node.className=cls;
  return node;
}
function icon(name,pattern,color){
  const c=el('canvas',undefined,'pixel');c.width=c.height=9;
  const g=c.getContext('2d');
  let seed=19;
  for(const letter of name)seed=(Math.imul(seed,31)+letter.charCodeAt(0))>>>0;
  if(!pattern)rect(g,0,0,9,9,'#e9e6d8');
  for(let y=0;y<7;y++)for(let x=0;x<7;x++){
    if(pattern?pattern[y][x]==='1':(seed>>>(y*4+Math.min(x,6-x)))&1)
      rect(g,x+1,y+1,1,1,color||[blue,ink,'#6543b9','#ae5a08'][seed%4]);
  }
  return c;
}
function clock(ms){
  const seconds=Math.floor(ms/1000);
  return String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
}
function showRecords(){
  $('identity').textContent=get('nickname')||'Guest';
  $('trophy').replaceChildren(icon('',awards[5][2],gold));
  $('stats').replaceChildren();
  const streak=Date.parse(data?.end)-Date.parse(records.last)>day?0:records.streak;
  for(const [title,v] of [['Best score',pad(records.best)],['Fastest clear',records.fast?clock(records.fast):'—'],['Daily streak',streak+'d']]){
    const box=el('div');box.append(el('span',title,'micro'),el('strong',v));$('stats').append(box);
  }
  $('badges').replaceChildren();$('unlock').textContent=records.badges.length+' / 6';
  awards.forEach(([name,how,sprite],i)=>{
    const earned=records.badges.includes(i),box=el('article',undefined,earned?'earned':'');
    box.append(icon(name,sprite,earned?blue:'#99988e'),el('b',name),el('p',how),el('span',earned?'UNLOCKED':'LOCKED','micro'));
    $('badges').append(box);
  });
}
function headerStats(){
  if(page==='play')return;
  $('stage').textContent='GB—01';$('status').textContent=page==='records'?'MY RECORDS':'WORLD ARCADE';
  $('left').textContent=page==='records'?records.badges.length+' / 6 BADGES':(latest?.rows[0]?.players||0)+' PLAYERS';
}
function drawRanks(info){
  latest=info;
  const rows=info.rows, mine=rows.find(r=>r.mine), pod=$('podium');
  pod.replaceChildren();
  if(!rows.length)pod.append(icon('crown',awards[5][2],gold));
  for(const i of [1,0,2]){
    if(!rows.length)break;
    const r=rows[i], p=el('div',undefined,'pod');
    if(r)p.append(icon(r.name));
    const block=el('div');block.append(el('b',i+1),el('small',r?r.points+' PTS':'OPEN'));
    p.append(el('span',r?.name||'—'),block);pod.append(p);
  }
  const table=$('ranks');table.replaceChildren();
  if(rows.length){
    const head=el('div',undefined,'row toprow');
    for(const title of ['RANK','PLAYER','DAYS','TIME','SCORE'])head.append(el('span',title));
    head.children[1].style.textAlign='left';table.append(head);
    for(const r of rows){
      const row=el('div',undefined,'row'+(r.mine?' mine':''));
      const person=el('div',undefined,'person');person.append(icon(r.name),el('span',r.name));
      row.append(el('span',String(r.rank).padStart(2,'0')),person,el('span',r.days),el('span',clock(r.ms)),el('b',r.points));
      table.append(row);
    }
  }else table.append(el('div','No scores yet. Claim the first spot in Daily Challenge.','empty'));
  $('boardNote').textContent=info.day+' UTC · '+(rows[0]?.players||0)+' players · '+(rows[0]?.players>50?'Top 50 and your rank · ':'')+'Time excludes pauses';
  $('position').textContent=mine?'Your rank is #'+mine.rank+' · '+mine.name:'Join the daily challenge';
  if(mine&&period==='daily'){
    if(mine.rank<=3)unlockBadge(4);
    if(mine.rank===1)unlockBadge(5);
    put('records',JSON.stringify(records));
    if(run?.submitted&&run.score===mine.points&&run.ms===mine.ms)run.rank=mine.rank;
  }
  headerStats();
}
async function api(extra={}){
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),14000);
  try{
    const r=await fetch(endpoint,{method:'POST',credentials:'omit',signal:controller.signal,
      headers:{'Content-Type':'text/plain'},body:JSON.stringify({day:data.end,token:guest,period,...extra})});
    const reply=await r.json();
    if(!r.ok)throw new Error(reply.error||'Cannot connect. Please try again.');
    return reply;
  }finally{clearTimeout(timer)}
}
async function rankings(silent=false){
  if(!data)return;
  const num=++requestNumber;
  document.querySelectorAll('[data-period]').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.period===period));
  $('rankTitle').textContent=({daily:"Today's rankings",weekly:'Weekly rankings',all:'All-time rankings'})[period];
  if(!silent){
    $('ranks').replaceChildren(el('div','Loading rankings…','empty'));
    $('podium').replaceChildren();$('boardNote').textContent='';$('feedback').textContent='';
  }
  try{
    const info=await api();
    if(num===requestNumber&&page==='leaderboard')drawRanks(info);
  }catch{
    if(num===requestNumber&&!silent){
      $('ranks').replaceChildren(el('div','Could not load rankings. Choose a period to retry.','empty'));
      $('position').textContent='The arcade still works offline with saved data.';
    }
  }
}
function navigate(reply){
  const next=location.hash.slice(1);
  page=['leaderboard','records'].includes(next)?next:'play';
  if(page!=='play')pause();
  document.querySelectorAll('[data-page]').forEach(btn=>{
    $(btn.dataset.page).hidden=btn.dataset.page!==page;
    btn.setAttribute('aria-pressed',btn.dataset.page===page);
  });
  document.querySelector('.dpad').hidden=document.querySelector('.legend').hidden=page!=='play';
  if(page==='records')showRecords();
  if(page==='leaderboard'){
    if(reply?.rows){
      ++requestNumber;
      document.querySelectorAll('[data-period]').forEach(btn=>btn.setAttribute('aria-pressed',btn.dataset.period===period));
      $('rankTitle').textContent="Today's rankings";drawRanks(reply);
      $('feedback').textContent=reply.receipt.improved?'Score verified and ranked.':'Your higher-ranked run is already saved.';
    }else rankings();
  }
  if(run)ui();
}
function go(next,reply){
  history.replaceState(null,'','#'+next);navigate(reply);
}
window.addEventListener('hashchange',()=>navigate());
document.querySelectorAll('[data-page]').forEach(btn=>btn.onclick=()=>go(btn.dataset.page));
document.querySelectorAll('[data-period]').forEach(btn=>btn.onclick=()=>{period=btn.dataset.period;rankings()});
document.querySelectorAll('.challenge').forEach(btn=>btn.onclick=()=>{
  mode='daily';go('play');setup();$('start').focus();
});
setInterval(()=>{if(page==='leaderboard'&&!document.hidden)rankings(true)},60000);
$('publish').onclick=()=>{
  $('nickname').value=get('nickname')||'';
  $('nickname').readOnly=!!get('nickname');
  $('submitNote').textContent='';
  $('runSummary').textContent=run.score+' PTS / '+clock(run.ms)+' / '+data.end;
  $('submitBox').showModal();$('nickname').focus();
};
$('nicknameForm').onsubmit=async e=>{
  e.preventDefault();
  if(!run?.score||mode!=='daily'||!['over','won'].includes(run.state)||run.submitted)return;
  const name=$('nickname').value, submitted=run;
  $('submitRun').disabled=true;$('submitNote').textContent='Verifying your run…';
  try{
    const reply=await api({path:submitted.path,name,period:'daily'});
    put('nickname',name);submitted.submitted=true;
    $('submitBox').close();period='daily';go('leaderboard',reply);
  }catch(err){$('submitNote').textContent=err.name==='AbortError'?'Request timed out. Try again.':err.message}
  finally{$('submitRun').disabled=false}
};
draw();navigate();load();requestAnimationFrame(frame);
