'use strict';
const $=s=>document.querySelector(s), app=$('#app'), modal=$('#modal'), inside=$('#inside')
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
function save(k,v){k='v2:'+k;try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch{return null}}
const icons={record:"M4 12l5 5L20 5M4 21h16",home:'M3 10 12 3l9 7v11h-6v-7H9v7H3z',scores:'M3 5h18v14H3z M12 5v14 M7 10v4 M16 10h2l-2 4h2',standings:'M4 5h16M4 12h16M4 19h16M9 3v18',rankings:'M3 20V10h5v10M9 20V4h6v16M16 20v-7h5v7',search:'M16 16l5 5M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0',share:'M12 16V3m-5 5 5-5 5 5M5 11H3v10h18V11h-2'}
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="${icons[k]}"/></svg>`
const tabs={home:'My Teams',scores:'Scores',standings:'Standings',rankings:'Rankings',record:'Track Record',search:'Search'}
const btn=(a,label,cls='')=>`<button data-act="${esc(a)}" class="${cls}">${label}</button>`
const link=(h,s,c='')=>`<a href="#${esc(h)}" class="${c}">${s}</a>`
const heading=(label,title,right='')=>`<div class="between gap"><div><div class="kicker">${label}</div><h1>${title}</h1></div>${right}</div>`
const panel=(s,c='')=>`<section class="card ${c}">${s}</section>`
const row=(a,b)=>`<div class="between">${a}${b}</div>`
const note=s=>`<small>${s}</small>`, tag=s=>`<span class="pill">${s}</span>`
const tz='America/Vancouver',date=(d,day=false)=>new Date(d+'T12:00:00Z').toLocaleDateString('en-CA',{timeZone:tz,month:'short',day:'numeric',weekday:day?'short':undefined})
const time=g=>g.st?new Date(g.st).toLocaleTimeString('en-CA',{hour:'numeric',minute:'2-digit',timeZone:tz}):'Time TBD'
const ordinal=n=>n+([11,12,13].includes(n%100)?'th':({1:'st',2:'nd',3:'rd'}[n%10]||'th'))
const starList=()=>{try{return JSON.parse(save('rr-stars')||'[]').filter(k=>teams[k])}catch{return []}}
const teams={},db={},groups={},key=t=>t.div+':'+t.id, url=t=>t.div+'-team-'+t.id
const club=t=>t.a.replace(/\b(Minor Hockey Association|MHA|AHA|IHA|FHA|HA|Hockey|Association)\b/g,'').replace(/\s+/g,' ').trim()||t.a
const short=t=>{if(!t)return 'TBD';const m=t.n.match(/\b([AC]\d{1,2})\b/i);return m?club(t)+' '+m[1]:t.n}
const crestURL=t=>{const file=t&&window.RRCrests?.[key(t)];return file?'/crests/'+file:''}
const crest=(t,size=25)=>crestURL(t)?'<img alt="" style="vertical-align:middle;margin-right:6px" width="'+size+'" height="'+size+'" src="'+esc(crestURL(t))+'">':''
const name=t=>esc(short(t)),get=(t,id)=>db[t.div].teams[id],teamLink=t=>t?link(url(t),crest(t)+name(t)):'TBD'
const rankList=t=>Object.values(db[t.div].teams).filter(x=>x.c===t.c&&x.rg!=='visitor'&&Number.isFinite(x.net)).sort((a,b)=>b.net-a.net)
const last=t=>t.log.at(-1), rec=t=>[t.w,t.l,t.t].join('–'),form=t=>`<span class="form" aria-label="Recent results, newest on right">${t.log.slice(-5).map(g=>`<i class="${g.r}">${g.r}</i>`).join('')}</span>`
const partial=a=>a.rows.some(x=>x.rk>a.rows.length),league=t=>t.group, label=t=>t.group?[t.group.p.name,t.group.name].filter(Boolean).join(' · '):t.c
const idgame=(t,g)=>t.div+'-game-'+g.g+'-'+t.id
const future=t=>db[t.div].upcoming.filter(g=>g.h===t.id||g.a===t.id).sort((a,b)=>a.d.localeCompare(b.d)||String(a.st).localeCompare(String(b.st)))
const opp=(t,g)=>get(t,g.h===t.id?g.a:g.h),when=g=>date(g.d,true)+' · '+time(g)
const final=(t,g)=>g.h?{h:t.id,a:g.o,hs:g.gf,as:g.ga,d:g.d,g:g.g,s:g.s}:{h:g.o,a:t.id,hs:g.ga,as:g.gf,d:g.d,g:g.g,s:g.s}
function games(t){const a=league(t);let done=[],next=[],seen=new Set()
 for(const r of a?.rows||[t]){const x=get(t,r.id);if(!x)continue
 for(const g of x.log){if((a?g.s!==a.p.s:g.k!=='League')||seen.has(g.g))continue;seen.add(g.g);done.push(final(x,g))}
 for(const g of future(x)){if(a&&g.s!==a.p.s||seen.has(g.g))continue;seen.add(g.g);next.push(g)}}
 return {done:done.sort((a,b)=>b.d.localeCompare(a.d)),next:next.sort((a,b)=>a.d.localeCompare(b.d)||String(a.st).localeCompare(String(b.st)))}}
let index,selected,view,searchText='',scoreTab='final',filter='flight',focusGame,scenario={},timer,cardData
function toast(text){clearTimeout(timer);$('#toast').textContent=text;$('#toast').hidden=false;timer=setTimeout(()=>$('#toast').hidden=true,4000)}
function dialog(s){inside.innerHTML=s;if(!modal.open)modal.showModal();modal.scrollTop=0}
function mode(dark){document.documentElement.toggleAttribute('data-night',dark)}
mode(save('rr-night')?save('rr-night')==='1':matchMedia('(prefers-color-scheme: dark)').matches)
function fav(t){return btn('star|'+key(t),starList().includes(key(t))?'★ Saved':'☆ Follow','link')}
function gameById(div,id){
 const d=db[div];if(!d)return null
 const f=d.upcoming.find(g=>g.g===id);if(f)return f
 for(const t of Object.values(d.teams)){const g=t.log.find(g=>g.g===id);if(g)return final(t,g)}
}
const pct=(g,t)=>{let a=g.h===t.id?g.ph:g.pa;return Number.isFinite(a)?Math.round(a+(g.pt||0)/2):null}
const tone=p=>p==null?'Forecast pending':p>=70?'Clear favourite':p>=57?'Slight favourite':p>=44?'Too close to call':p>=31?'Slight underdog':'Tough matchup'
const rink=g=>g.g===1024234?'Confirm rink with your manager · League lists North Delta Recreation Centre, saved team schedule lists Sungod.':esc(g.ar||'Rink TBD')
const directions=g=>g.ar&&g.g!==1024234?`<a href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(g.ar)}" target="_blank" rel="noopener">Directions ↗</a>`:''
// Read only completed results available before the matchup. Never project a game as a final.
function scout(t,g,full=false){
 if(!g||g.hs!=null||db[t.div].schedules[g.s]?.t!=='League')return ''
 const o=opp(t,g)
 if(!o)return ''
 const us=name(t),them=name(o)
 const finals=x=>(x.log||[]).filter(y=>y.k==='League'&&y.d<g.d&&Number.isFinite(y.gf)&&Number.isFinite(y.ga))
 const season=finals(t),a=season.slice(-5),recent=finals(o),b=recent.slice(-5)
 const sum=(xs,k)=>xs.reduce((s,x)=>s+x[k],0)
 const times=(xs,f)=>xs.filter(f).length
 const record=xs=>['W','L','T'].map(r=>times(xs,x=>x.r===r)).join('–')
 const line=s=>'<p class="mt">'+s+'</p>'
 const games=n=>n===1?'game':'games'
 const lastMeeting=season.filter(x=>x.o===o.id).at(-1)
 const history=lastMeeting?us+' '+({W:'won',L:'lost',T:'tied'})[lastMeeting.r]+' '+lastMeeting.gf+'–'+lastMeeting.ga+' in the last meeting on '+date(lastMeeting.d)+'.':'No earlier league meeting is recorded this season.'
 let lead='',watch=''
 if(b.length>=3){
  const wins=times(b,x=>x.r==='W'),gf=sum(b,'gf'),ga=sum(b,'ga')
  lead=them+' '+(wins===b.length?'won their last '+b.length+' games':'went '+record(b)+' over their last '+b.length+' games')+', scoring '+gf+' goals and allowing '+ga+'.'
  if(a.length>=3){
   const high=times(b,x=>x.gf>=4),tight=times(b,x=>x.ga<=2)
   if(high>=b.length*0.6){
    const held=times(a,x=>x.ga<=3)
    watch=them+' scored at least four goals in '+high+' of those '+b.length+' games. '+us+' held opponents to three or fewer in '+held+' of their last '+a.length+'.'
   }else if(tight>=b.length*0.6){
    watch=them+' allowed two goals or fewer in '+tight+' of those '+b.length+' games. '+us+' reached three goals in '+times(a,x=>x.gf>=3)+' of their last '+a.length+'.'
   }else{
    const close=times(b,x=>Math.abs(x.gf-x.ga)<=1)
    watch=close>=3?close+' of those '+b.length+' games finished tied or one goal apart. '+us+' went '+record(a)+' in their last '+a.length+' games.':us+' averaged '+(sum(a,'gf')/a.length).toFixed(1)+' goals in their last '+a.length+' games. '+them+' allowed '+(ga/b.length).toFixed(1)+' per game over their last '+b.length+'.'
   }
  }
 }
 if(!lead)lead='Only '+b.length+' completed '+games(b.length)+' on file for '+them+'. It’s too early to judge their recent form.'
 if(!watch&&a.length<3)watch='There are too few results for '+us+' to compare recent form.'
 if(a.length>=3&&b.length>=3){
  const latest=a.at(-1),before=a.slice(0,-1)
  if(latest.gf>Math.max(...before.map(x=>x.gf))&&latest.gf>=5&&latest.r==='W')
   lead+=' '+us+' are coming off a '+latest.gf+'–'+latest.ga+' win over '+name(get(t,latest.o))+', their highest goal total in their last '+a.length+' games.'
 }
 const home=g.h===t.id,win=home?g.ph:g.pa,loss=home?g.pa:g.ph
 const odds=[win,loss,g.pt].every(Number.isFinite)?line('<b>Forecast for '+us+'</b><br>'+win+'% win · '+g.pt+'% tie · '+loss+'% loss'):''
 const signals=[]
 if(b.length>=3){
  const rate=k=>(sum(b,k)/b.length).toFixed(1)
  signals.push(row(note('Opponent · last '+b.length+' league games'),tag(record(b)))+
   '<div class="stats"><div>'+note('Scored / game')+'<strong>'+rate('gf')+'</strong></div><div>'+note('Allowed / game')+'<strong>'+rate('ga')+'</strong></div><div>'+note('Wins')+'<strong>'+times(b,x=>x.r==='W')+'</strong></div></div>')
  const leaks=times(b,x=>x.ga>=4),quiet=times(b,x=>x.gf<=2)
  if(leaks>=2)signals.push(line('<b>Opening</b> '+them+' gave up four or more in '+leaks+' of their last '+b.length+' league games.'))
  else if(quiet>=2)signals.push(line('<b>Opening</b> '+them+' scored two or fewer in '+quiet+' of their last '+b.length+' league games.'))
  if(recent.length>=10){
   const before=recent.slice(-10,-5)
   const change=k=>((sum(b,k)-sum(before,k))/5)
   const k=Math.abs(change('ga'))>Math.abs(change('gf'))?'ga':'gf',v=change(k)
   if(Math.abs(v)>=0.4)signals.push(line('<b>Trend</b> Compared with the previous five league games, '+them+(k==='ga'?' allowed ':' scored ')+Math.abs(v).toFixed(1)+(v>0?' more':' fewer')+' goals per game.'))
  }
 }
 const detail=line(history)+odds+(odds&&win+loss+g.pt!==100?note('Percentages may not total 100% due to rounding.'):'')+'<div class="mt">'+link(t.div+'-match-'+t.id+'-'+o.id,'Detailed matchup →')+'</div>'
 return panel('<div class="kicker">League scouting · '+date(g.d)+'</div><h2 class="mt">'+us+(home?' vs ':' at ')+them+'</h2>'+signals.join('')+line(lead)+leagueStats.scout(o.leaders,t.leaders)+(watch?line('<b>What to watch</b> '+watch):'')+(full?detail:'<details><summary>Previous meeting & forecast</summary>'+detail+'</details>'))
}

function upcoming(t,g){if(!g)return panel('<h2>Next game</h2><p class="mt">No upcoming game listed yet.</p>')
 const p=pct(g,t)
 return panel(`<div class="kicker">Next game · ${g.h===t.id?'Home':'Away'}</div>${gameLine(t,g)}<div class="gap">${tag(tone(p))} ${p!=null?' &nbsp; '+p+'% · ties count half':''}</div>${confidence(t,g)}<div class="tools">${link(idgame(t,g),'Game preview →','action')}${btn('sharegame|'+g.g,icon('share')+' Share')}</div>${directions(g)}`,'hero')}
function summary(t){let g=last(t),r=t.row,a=rankList(t),pos=a.indexOf(t)+1
 const pending=(db[t.div].awaiting||[]).filter(x=>[x.h,x.a].includes(t.id)&&db[t.div].schedules[x.s]?.t==='League')
 return pending.map(x=>panel(gameLine(t,x,true))).join('')+panel(`${row('<h2>Last result</h2>',g?tag(date(g.d)+' · '+esc(g.k)):'')}
 ${g?gameLine(t,final(t,g),false,true)+row(teamLink(get(t,g.o)),btn('sharegame|'+g.g,'Share final','link')):'No final yet'}
 <div class="stats"><div>${note('League W–L–T')}<strong>${rec(t)}</strong></div>${link('standings',note(esc(t.group?.name||'League place'))+'<strong>'+(r?.rk?ordinal(r.rk):'—')+'</strong>')}${link('rankings',note('Power rank')+'<strong>'+(pos?'#'+pos:'—')+'</strong>')}</div>
 ${row(note('Last five · newest right'),form(t))}`)}
function table(t,mini=false){
 const a=t.group;if(!a)return panel('<h2>Standings</h2><p class="mt">The feed has no official row for '+name(t)+'.</p><p class="mt">'+link('scores','See team results →')+' · <a href="https://games.pcaha.ca/standings">League source ↗</a></p>')
 const i=a.rows.indexOf(t.row),start=Math.max(0,Math.min(i-2,a.rows.length-5)),rs=mini?a.rows.slice(start,start+5):a.rows
 return panel(`${row('<h2>'+esc(a.name||a.p.name)+'</h2>',mini?link('standings','Full table →'):tag('PCAHA'))}
 <p class="sub mt">${esc(a.p.name)} · League standings</p>${partial(a)?'<p class="pad">Partial table. Some teams are missing from this feed. <a href="https://games.pcaha.ca/standings">Check full standings ↗</a></p>':''}
 <table><thead><tr><th>#</th><th class="name">Team</th><th>GP</th><th>W–L–T</th><th>SP</th><th>Pts</th></tr></thead><tbody>${rs.map(r=>`<tr class="${r.id===t.id?'me':''}"><td>${r.rk}</td><td class="name">${teamLink(get(t,r.id))}</td><td>${r.gp}</td><td style="white-space:nowrap">${rec(r)}</td><td>${r.sp??'—'}</td><td><b>${r.pts}</b></td></tr>`).join('')}</tbody></table>
 <p class="sub mt">SP = sportsmanship points, included in points where awarded.</p>
 ${mini||partial(a)?'':btn('sharetable','Share standings','link mt')}`)}
function gameLine(t,g,pending=false,showResult=false){
 const done=g.hs!=null,h=get(t,g.h),a=get(t,g.a)
 if(!h||!a)return ''
 const team=[g.a,g.h].includes(t.id)?t:h
 const status=done?(db[t.div].reported?.includes(g.g)?'Team reported':'Final'):pending?'Awaiting score':g.estimated?'Estimate':'Preview'
 const side=(x,n,other)=>{
  const label=crest(x,38)+'<span>'+name(x)+'</span>'
  const content=(pending||g.estimated?link(url(x),label):label)+'<b>'+(done?n:'')+'</b>'
  return '<span class="rr-row'+(done&&n>other?' rr-win':'')+'">'+content+'</span>'
 }
 const probs=[g.ph,g.pt,g.pa]
 const forecast=!done&&!pending&&probs.every(Number.isFinite)?
  '<em><span class="rr-bars" aria-hidden="true">'+probs.map(n=>'<i style="flex:'+n+'"></i>').join('')+
  '</span>Home win '+Math.round(g.ph)+'% · Tie '+Math.round(g.pt)+'% · Away win '+Math.round(g.pa)+'%</em>':''
 const meta=[h.c,h.grp].filter(Boolean).join(' · ')
 const result=showResult&&done&&[g.h,g.a].includes(t.id)?Math.sign((g.hs-g.as)*(g.h===t.id?1:-1)):null
 const context=result===null?'':(' · '+name(t)+' '+(result>0?'win':result<0?'loss':'tie'))
 const body='<small>'+esc(date(g.d,true))+'<span>'+status+(pending||g.estimated?'':' ↗')+'</span></small>'+
  '<span class="rr-context">'+esc(meta)+' · Home first'+context+'</span>'+
  side(h,g.hs,g.as)+side(a,g.as,g.hs)+
  (done?'':'<span class="rr-venue">'+esc(time(g))+' PT · '+rink(g)+'</span>')+forecast
 return pending||g.estimated?'<div class="rr-score">'+body+'</div>':link(idgame(team,g),body,'rr-score')
}
function around(t){
 const {done,next}=games(t),a=t.group
 let news=[]
 if(a){
 let leaders=a.rows.slice(0,2).map(r=>r.id)
 const big=next.find(g=>leaders.includes(g.h)&&leaders.includes(g.a))
 if(big&&!partial(a))news.push(link(idgame(get(t,big.h),big),'Top two meet · '+date(big.d)+' →'))
 const streak=a.rows.map(r=>get(t,r.id)).filter(Boolean).map(x=>[x,x.log.filter(g=>g.s===a.p.s).map(g=>g.r).join('').match(/W+$/)?.[0].length||0]).sort((x,y)=>y[1]-x[1])[0]
 if(streak?.[1]>=3)news.push(teamLink(streak[0])+' have won '+streak[1]+' straight league games.')
 const above=a.rows[a.rows.indexOf(t.row)-1]
 const surprise=done.slice(0,12).find(g=>{const win=get(t,g.hs>g.as?g.h:g.a),loss=get(t,g.hs>g.as?g.a:g.h);return g.hs!==g.as && win&&loss&&loss.net-win.net>1.5})
 if(surprise)news.push(date(surprise.d)+' · '+teamLink(get(t,surprise.hs>surprise.as?surprise.h:surprise.a))+' beat higher-rated '+teamLink(get(t,surprise.hs>surprise.as?surprise.a:surprise.h))+' '+Math.max(surprise.hs,surprise.as)+'–'+Math.min(surprise.hs,surprise.as)+'.')
 if(above&&!partial(a)&&above.pts>=t.row.pts)news.push(above.pts===t.row.pts?'Level on points with '+teamLink(get(t,above.id))+'.':(above.pts-t.row.pts)+(above.pts-t.row.pts===1?' point behind ':' points behind ')+teamLink(get(t,above.id))+' with '+t.row.left+' league games listed to play.')
 }
 return panel('<h2>'+ (a?'Around your flight':'Recent results')+'</h2>'+news.map(s=>'<p class="pad">'+s+'</p>').join('')+done.slice(0,3).map(g=>gameLine(t,g)).join('')+link('scores','See all scores →','link mt'))
}
function outlook(t){const r=t.row;if(!r||partial(t.group))return ''
 return panel(`<div class="kicker">RinkRank projection</div><h2 class="mt">Where could we finish?</h2><div class="stats"><div>${note('Avg. finish')}<strong>${r.avg??'—'}</strong></div><div>${note('Top half')}<strong>${r.top!=null?r.top+'%':'—'}</strong></div><div>${note('Est. points')}<strong>${r.xPts??'—'}</strong></div></div>${note('Based on the known schedule. Playoff qualification depends on league rules.')}${r.left&&!partial(t.group)?link('simulate','Try different results →','action mt'):''}`)}
function publicSharePath(caption){
 const [div,kind,id]=String(caption||'').split('-')
 if(kind==='team'&&db[div]?.teams[id]?.publicPath)return db[div].teams[id].publicPath
 if(kind==='game'&&db[div]?.gamePaths?.[id])return db[div].gamePaths[id]
 return caption?'/#'+caption:'/'
}
function whatsapp(t){
 const team=t&&t.rg!=='visitor'
 const dest=team?'https://rinkrank.net'+(t.publicPath||'/s/'+url(t)+'.html'):'https://rinkrank.net/'
 const lines=['🏒 Where does your team rank? Follow minor hockey scores, standings and game forecasts on RinkRank.']
 if(team){
  lines[0]='🏒 '+short(t)+' · '+(t.row?ordinal(t.row.rk)+' in '+(t.group.name||t.c):t.c)+' ('+rec(t)+')'
  const g=future(t)[0],f=t.fut?.[0]
  if(g||f){
   const home=g?g.h===t.id:f[2],o=g?opp(t,g):get(t,f[1]),arena=g?g.ar:f[3]
   lines.push('Next: '+when(g||{d:f[0],st:f[5]})+(home?' vs ':' at ')+short(o)+(arena?' · '+arena:''))
  }
 }
 lines.push(dest+'?card=crest1-'+index.today)
 const text=team?lines.join('\n'):'RinkRank is back with v2 and better than ever! Check minor hockey scores, standings and game forecasts for House and Rep teams. https://rinkrank.net/'
 const href='https://api.whatsapp.com/send/?'+new URLSearchParams({text,type:'custom_url',app_absent:'0'}).toString()
 return '<div class="shareChoices"><a class="wa" href="'+esc(href)+'" rel="noopener noreferrer" target="_blank">'+icon('share')+'WhatsApp</a>'+btn(team?'linkteam':'linksite','Share card','link')+btn(team?'wateam':'wasite','Image card','link')+'</div>'
}
function monday(t){
 const final=t.log.filter(g=>g.k==='League').at(-1)
 const result=final ? 'Latest final · '+esc(final.r)+' '+final.gf+'–'+final.ga+' vs '+name(get(t,final.o)) : 'See a sample for '+name(t)
 const preview=`<a class="mail-preview mail-tile" href="/email-preview/${t.div}-${t.id}.html" aria-haspopup="dialog">
 <svg aria-hidden="true" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="2" y="4" width="20" height="16" rx="3"/><path d="m3 6 9 7 9-7"/></svg>
 <span>Preview Monday email<small>${result}</small></span><b aria-hidden="true">→</b></a>`
 return panel('<div class="kicker">Free every Monday</div><h2 class="mt">'+name(t)+' in your inbox</h2><p class="mt">Get weekend scores, league leaders, team insights and a look at your next opponent.</p><form class="monday" data-team="'+key(t)+'" data-name="'+name(t)+'"><div class="tools"><input type="email" name="email" autocomplete="email" aria-label="Your email" placeholder="Your email" required><input type="text" name="website" autocomplete="off" tabindex="-1" aria-hidden="true" hidden><button class="action" type="submit">Subscribe</button></div><p role="status" aria-live="polite"></p></form>'+note('Confirm by email. Unsubscribe in one tap. <a href="/privacy/">Privacy</a>')+preview,'team-mail')
}
document.addEventListener('submit',async ev=>{
 const f=ev.target.closest('form.monday')
 if(!f)return
 ev.preventDefault()
 const b=f.querySelector('button'),msg=f.querySelector('[role=status]')
 if(b.disabled)return
 b.disabled=true;msg.textContent='Requesting confirmation…'
 try{
  const r=await fetch('/api/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:f.elements.email.value.trim(),team:f.dataset.team,name:f.dataset.name,website:f.elements.website.value})})
  const j=await r.json()
  if(r.ok&&j.ok){window.rrCount?.('signup');f.querySelector('.tools').remove();msg.textContent='Check your inbox and tap the confirmation link to finish subscribing.';return}
  msg.textContent=j.error||'Unable to subscribe. Please try again.'
 }catch{msg.textContent='Could not reach RinkRank. Please try again.'}
 b.disabled=false
})
function invitation(){
 if(save('invite-hidden')==='1')return ''
 return '<aside class="invite"><div><strong>Spread the word</strong><br>'+note('Know a hockey family? Send them RinkRank.')+'</div>'+whatsapp()+'<button aria-label="Dismiss invitation" data-act="hideinvite">×</button></aside>'
}

function parentBrief(t){
 const b=t.brief
 if(!b)return ''
 const path=t.div+'-weekly-'+t.id
 return panel('<div class="kicker">League outlook</div>'+
  (b.schedule?'<h2 class="mt">Schedule difficulty</h2><p class="mt">'+esc(b.schedule)+'</p>':'')+
  '<h2 class="mt">Prediction track record</h2><p class="mt">'+esc(b.record)+'</p>'+
  '<div class="tools">'+link(path,'Schedule & game-by-game picks →','link')+'</div>')
}
const discoveryLinks = `<div class="rr-discover" role="group" aria-label="Explore RinkRank">
 <a href="/associations/">${icon('standings')}<span>Associations</span> →</a>
 <a href="/weekly/">${icon('record')}<span>Weekly reports</span> →</a>
</div><div class="rr-hubs"><a href="/hockey/">BC communities</a><a href="/division/">Age divisions</a><a href="/guide/">Parent guide</a><a href="/widgets/">Widgets</a></div>`
function dashboard(t){
 const nextGame=future(t)[0],report=scout(t,nextGame)
 const list=starList()
 return `${list.length>1?'<div class="tabs" id="favorites">'+list.map(k=>link(url(teams[k]),crest(teams[k])+name(teams[k])+' · '+teams[k].div.toUpperCase(),teams[k]===t?'on':'')).join('')+link('search','＋ Add team')+'</div>':''}
 ${heading(esc(label(t)),crest(t,50)+name(t),fav(t))}
 <div class="tools brief">${link(t.div+'-weekly-'+t.id,'Weekly outlook →','action')}${link(t.div+'-profile-'+t.id,'Ranking history','pill')}${link(t.div+'-cards-'+t.id,'Share cards','pill')}${whatsapp(t)}</div>
 ${discoveryLinks}
 <div id="swipe">
 <div class="grid team-top">${upcoming(t,nextGame)}${monday(t)}</div>
 <div class="grid team-columns"><div>${report}${summary(t)}${leagueStats.team(t.leaders)}${report?'':around(t)}</div>
 <div>${parentBrief(t)}${table(t,true)}${outlook(t)}${report?around(t):''}</div></div></div>
 ${panel('<h2>Team tools</h2><div class="tools">'+btn('shareteam','Share team','action')+(streakCount(t)>=3?btn('streak','Share streak','link'):'')+(week(t).length?btn('weekcard','Share week','link'):'')+btn('schedule','Add calendar','link')+btn('alerts','Score alerts','link')+btn('allgames','All games','link')+link('search','＋ Add team','link')+'</div>'+link(t.div+'-profile-'+t.id,'Detailed profile, charts and Monday email →'))}`
}

let searchDiv='All',searchLevel='',resultLimit=8
function norm(s){return s.toLowerCase().replace(/thunderbirds/g,'thunderbird').replace(/[^a-z0-9]/g,'')}
const levelOf=t=>/\bC\b/.test(t.c)?'House':'Rep'
function recentFinals(){
 const latest=[]
 for(const d of Object.values(db)){
  const games=[]
  for(const t of Object.values(d.teams)){
   if(t.rg==='visitor')continue
   const g=t.log.filter(g=>g.k==='League'&&g.h&&get(t,g.o)?.rg!=='visitor').at(-1)
   if(g)games.push({t,g:final(t,g)})
  }
  games.sort((a,b)=>b.g.d.localeCompare(a.g.d))
  if(games.length)latest.push(games[0])
 }
 const cards=latest.sort((a,b)=>b.g.d.localeCompare(a.g.d)).slice(0,3).map(({t,g})=>gameLine(t,g))
 return cards.length?'<section class="rr-recent"><h2>Recent league finals</h2><div>'+cards.join('')+'</div></section>':''
}
function findUI(home){
 const count=Object.values(teams).filter(t=>t.rg!=='visitor').length
 const chip=(k,v,text,on)=>`<button type="button" data-act="${k}|${v}" aria-pressed="${on}">${text}</button>`
 return `<section class="card hero rr-finder" aria-label="Team finder">
 <div class="kicker">PCAHA · ${esc(index.season)} · ${count} teams</div>
 <h1><label for="query">${home?'Find your team':'Find a team'}</label></h1>
 <p>Follow scores, standings and the next matchup. No account needed.</p>
 <form role="search" id="team-search">${icon('search')}<input type="search" id="query" autocomplete="off" aria-controls="matches" placeholder="Club or team name" value="${esc(searchText)}"><button type="submit">Search</button></form>
 <div class="rr-filters"><div role="group" aria-label="Age group">${['All',...Object.keys(db).sort()].map(d=>chip('div',d,d==='All'?'All ages':d.toUpperCase(),searchDiv===d)).join('')}</div>
 <div role="group" aria-label="Level">${['House','Rep'].map(l=>chip('level',l,l,searchLevel===l)).join('')}</div></div></section>
 ${discoveryLinks}
 <div id="matches">${searchResults()}</div>`
}
function searchResults(){
 const terms=searchText.trim().split(/\s+/).map(norm).filter(Boolean)
 if(!terms.length&&searchDiv==='All'&&!searchLevel&&resultLimit===8){
  return '<div class="rr-browse">'+btn('browse','Browse all teams →','link')+'<a href="/teams/">Team directory</a></div>'+recentFinals()
 }
 const matches=Object.values(teams).filter(t=>t.rg!=='visitor'&&(searchDiv==='All'||t.div===searchDiv)&&(!searchLevel||levelOf(t)===searchLevel)&&terms.every(s=>norm([t.n,t.a,t.c,t.grp,t.lg,short(t),levelOf(t)].join(' ')).includes(s))).sort((a,b)=>a.n.localeCompare(b.n,undefined,{numeric:true}))
 const status=matches.length?matches.length+(matches.length===1?' team':' teams'):'No matches. Try another age group or a shorter club name.'
 return panel(row('<strong role="status">'+status+'</strong>',btn('resetfinder','Clear','link'))+
 matches.slice(0,resultLimit).map(t=>`<div class="between line rr-found">${link(url(t),crest(t,34)+'<span>'+esc(t.n)+note(esc(label(t)))+'</span>')}${fav(t)}</div>`).join('')+
 (matches.length>resultLimit?btn('moreteams','Show more teams','link'):''))
}
function updateFinder(){
 const field=$('#query')
 if(!field)return
 field.value=searchText
 for(const b of app.querySelectorAll('.rr-filters button')){
  const [kind,v]=b.dataset.act.split('|')
  b.setAttribute('aria-pressed',String(v===(kind==='div'?searchDiv:searchLevel)))
 }
 $('#matches').innerHTML=searchResults()
}
document.addEventListener('submit',e=>{
 if(e.target.id!=='team-search')return
 e.preventDefault()
 resultLimit=12
 updateFinder()
 const links=app.querySelectorAll('.rr-found a')
 if(links.length===1)links[0].click()
 else if(links.length)links[0].focus()
 else $('#query').focus()
})
const options=(arr,v)=>arr.map(([id,n])=>`<option value="${esc(id)}" ${id===v?'selected':''}>${esc(n)}</option>`).join('')
function filters(t){
 const a=Object.values(teams).filter(x=>x.div===t.div&&x.rg!=='visitor'),cats=[...new Set(a.map(x=>x.c))]
 const list=[...new Map(a.filter(x=>x.c===t.c&&x.group).map(x=>[label(x),x])).values()].sort((a,b)=>label(a).localeCompare(label(b),undefined,{numeric:true}))
 return `<div class="tools"><select aria-label="Age group" id="age">${options(Object.keys(db).sort().map(d=>[d,d.toUpperCase()]),t.div)}</select><select aria-label="Category" id="cat">${options(cats.map(c=>[c,c+(/\bC\b/.test(c)?' · House':' · Rep')]),t.c)}</select>
 ${!['rankings','record'].includes(view)?'<select style="flex-basis:100%" id="flight" aria-label="League and flight">'+(!t.group?'<option value="" disabled selected>No published flight for this team</option>':'')+options(list.map(x=>[label(x),label(x)]),label(t))+'</select>':''}</div>`
}
document.addEventListener('input',event=>{
 const field=event.target
 if(!field.matches?.('.rr-query input'))return
 const normalize=s=>s.toLowerCase().replace(/thunderbirds/g,'thunderbird').replace(/[^a-z0-9]/g,'')
 const query=normalize(field.value),label=field.parentElement
 const cards=label.nextElementSibling.querySelectorAll('.rr-score')
 let count=0
 for(const card of cards){
  card.hidden=![...card.querySelectorAll('.rr-row span')].some(row=>normalize(row.textContent).includes(query))
  if(!card.hidden)count++
 }
 label.querySelector('small').textContent=count+' of '+cards.length+' games'
})
function scores(t){
 let {done,next}=games(t)
 if(filter==='team'||!t.group){done=t.log.filter(g=>g.k==='League').reverse().map(g=>final(t,g));next=future(t).filter(g=>db[t.div].schedules[g.s]?.t==='League')}
 const pending=(db[t.div].awaiting||[]).filter(g=>db[t.div].schedules[g.s]?.t==='League').filter(g=>filter==='team'||!t.group?[g.a,g.h].includes(t.id):t.group?.rows.some(r=>[g.h,g.a].includes(r.id)))
 const rows=scoreTab==='final'?done:scoreTab==='next'?next:pending
 return heading('League scoreboard','Scores')+filters(t)+panel(`<div class="tabs">${t.group?btn('scope|flight','Flight',filter==='flight'?'on':''):''}${btn('scope|team',name(t),filter==='team'?'on':'')}</div><div class="tabs">${[['final','Finals'],['next','Upcoming'],['pending','Awaiting score']].map(([v,l])=>btn('scoretab|'+v,l,scoreTab===v?'on':'')).join('')}</div>
 ${row(note('Home team first'),note(rows.length+' games'))}`)+`
 ${rows.length>8?'<label class="rr-query">Find a team<input type="search" placeholder="Team name" autocomplete="off"><small role="status"></small></label>':''}
 ${rows.length?'<div class="rr-scoregrid">'+rows.map(g=>gameLine(t,g,scoreTab==='pending',filter==='team'||!t.group)).join('')+'</div>':'<p class="gap">No games in this view.</p>'}`
}
function rankings(t){
 const list=rankList(t),prev=list.filter(x=>x.prevNet!=null).sort((a,b)=>b.prevNet-a.prevNet)
 return heading('RinkRank model','Power rankings')+filters(t)+movers(t)+improved(t)+panel(row('<h2>'+esc(t.c)+'</h2>',btn('sharerank','Share top 10','link'))+'<p class="sub mt">Strength adjusted for opponents across the category. The table compares ratings with two weeks ago. '+link('standings','League standings →')+'</p><table><tr><th>#</th><th class="name">Team</th><th>Change</th><th>Rating</th></tr>'+list.map((x,i)=>{let d=prev.indexOf(x)-i;return `<tr class="${x===t?'me':''}"><td>${i+1}</td><td class="name">${teamLink(x)}</td><td class="${d>0?'W':''}">${x.prevNet==null?'New':d>0?'↑ '+d:d<0?'↓ '+(-d):'–'}</td><td>${x.net.toFixed(2)}</td></tr>`}).join('')+'</table>')
}
// Include later fixtures from the per-team schedule. Never count a game twice.
function seasonPlan(t){
 const a=t.group,rows=a.rows,ps=a.p.ps,D=db[t.div],pos=new Map(rows.map((r,i)=>[r.id,i]))
 const map=new Map(),scheduled=new Map(D.upcoming.map(g=>[g.g,g]))
 for(const g of D.upcoming)if(g.s===a.p.s&&(pos.has(g.h)||pos.has(g.a)))map.set(g.g,g)
 const hist=D.track.filter(g=>g.s===a.p.s)
 const tieRate=hist.length?hist.filter(g=>g.hs===g.as).length/hist.length:0.12
 for(const r of rows)for(const [d,o,home,ar,p,st,id] of get(t,r.id)?.fut||[]){
  if(!pos.has(o)||scheduled.has(id)||map.has(id)||!Number.isFinite(p))continue
  // The longer schedule gives a share including half the tie probability.
  const share=home?p:100-p,pt=Math.min(100*tieRate,2*share,2*(100-share))
  map.set(id,{g:id,d,ar,st,h:home?r.id:o,a:home?o:r.id,ph:share-pt/2,pt,pa:100-share-pt/2,estimated:true})
 }
 const fixtures=[...map.values()].sort((x,y)=>x.d.localeCompare(y.d)||x.g-y.g)
 const hasOdds=fixtures.every(g=>[g.ph,g.pt,g.pa].every(Number.isFinite)&&g.ph+g.pt+g.pa>0)
 const count=(list,id)=>list.filter(g=>g.h===id||g.a===id).length
 const valid=hasOdds&&rows.every(r=>r.left===count(fixtures,r.id))
 // Only relax the difficulty comparison when identified pending games explain every gap.
 const pending=new Map()
 if(!valid&&hasOdds)for(const g of D.awaiting||[]){
  if(g.s===a.p.s&&g.g&&!map.has(g.g)&&(pos.has(g.h)||pos.has(g.a)))pending.set(g.g,g)
 }
 const waiting=[...pending.values()]
 const comparable=valid||(hasOdds&&waiting.length>0&&rows.every(r=>r.left===count(fixtures,r.id)+count(waiting,r.id)))
 const leagueRows=a.p.groups.flatMap(x=>x.rows)
 const gp=leagueRows.reduce((s,r)=>s+r.gp,0),rate=gp?leagueRows.reduce((s,r)=>s+(r.sp||0),0)/gp:0.8
 const sp=id=>{const r=leagueRows.find(x=>x.id===id);return r?Math.min(1,((r.sp||0)+4*rate)/(r.gp+4)):rate}
 const events=fixtures.map(g=>{
 const total=g.ph+g.pt+g.pa
 return {g,h:pos.get(g.h),a:pos.get(g.a),win:g.ph/total,tie:(g.ph+g.pt)/total,homeSP:sp(g.h),awaySP:sp(g.a)}
 })
 return {fixtures,events,rows,ps,valid,comparable,waiting,me:pos.get(t.id),seed:a.p.s}
}
const trials=4000
function runSeason(plan,picks){
 const {events,rows,ps,me}=plan,n=rows.length,half=Math.max(1,Math.floor(n/2))
 // Common random draws across scenarios keep unrelated results fixed during comparisons.
 let seed=(plan.seed^0x8581123)>>>0
 const rand=()=>{seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
 const stats=rows.map(r=>({r,points:0,ranks:0,top:0,places:new Float64Array(n)}))
 const pts=new Float64Array(n),order=rows.map((_,i)=>i),base=rows.map(r=>r.pts)
 const schedule=events.map(e=>({...e,forced:picks[e.g.g],hs:picks[e.g.g+'h'],as:picks[e.g.g+'a']}))
 const bonus=(override,p,u)=>ps.sp?(override==='yes'||(!override&&u<p)?Number(ps.sp):0):0
 for(let k=0;k<trials;k++){
  pts.set(base)
  for(const e of schedule){
   const u=rand(),result=e.forced||(u<e.win?'H':u<e.tie?'T':'A')
   const h=bonus(e.hs,e.homeSP,rand()),a=bonus(e.as,e.awaySP,rand())
   if(e.h!=null)pts[e.h]+=(result==='H'?ps.w:result==='T'?ps.t:ps.l)+h
   if(e.a!=null)pts[e.a]+=(result==='A'?ps.w:result==='T'?ps.t:ps.l)+a
  }
  order.sort((i,j)=>pts[j]-pts[i])
  // Split tied positions evenly instead of predicting an official tiebreak.
  for(let i=0,j;i<n;i=j){
   for(j=i+1;j<n&&pts[order[j]]===pts[order[i]];j++){}
   const weight=1/(j-i)
   for(let z=i;z<j;z++){
    const id=order[z],s=stats[id]
    s.points+=pts[id];s.ranks+=(i+j+1)/2;s.top+=Math.max(0,Math.min(j,half)-i)*weight
    for(let pos=i;pos<j;pos++)s.places[pos]+=weight
   }
  }
 }
 for(const s of stats){
  s.points/=trials;s.ranks/=trials;s.top/=trials
  s.mode=s.places.indexOf(Math.max(...s.places))+1
 }
 return stats
}
let currentPlan
function pickRow(t,g){
 const home=get(t,g.h),away=get(t,g.a),ours=[g.h,g.a].includes(t.id),homeUs=g.h===t.id
 const order=ours?[[homeUs?'H':'A','Win'],['T','Tie'],[homeUs?'A':'H','Loss']]:[['H',short(home)+' win'],['T','Tie'],['A',short(away)+' win']]
 const lab=ours?(homeUs?'vs ':'at ')+name(opp(t,g)):name(away)+' at '+name(home)
 const choice=(side,x)=>'<label>'+name(x)+' SP<select data-bonus="'+g.g+side+'">'+options([['','Auto'],['yes','Yes'],['no','No']],scenario[g.g+side]||'')+'</select></label>'
 const chance=homeUs||!ours?g.ph:g.pa,loss=homeUs||!ours?g.pa:g.ph
 return `<div class="line pick">${gameLine(t,g)}<b>${lab}</b>
 <select class="mt" aria-label="Result ${date(g.d)} · ${lab}" data-pick="${g.g}">${options([['','Use forecast'],...order],scenario[g.g]||'')}</select>
 ${note((ours?'Our chances':'Home team')+' · '+Math.round(chance)+'% win · '+Math.round(g.pt)+'% tie · '+Math.round(loss)+'% loss')}
 ${t.group.p.ps.sp?'<details><summary>Sportsmanship points</summary><div class="spgrid">'+choice('h',home)+choice('a',away)+'</div></details>':''}</div>`
}
function simulator(t){
 if(!t.group||partial(t.group))return table(t)
 const plan=seasonPlan(t)
 if(!plan.valid||!plan.fixtures.length)return heading(esc(label(t)),'What if we win?')+panel('<h2>'+name(t)+'</h2><p class="gap">'+(!plan.valid?'The schedule and remaining game totals disagree. Projections are paused for this flight.':'There are no more listed games to simulate.')+'</p>'+link('standings','See standings →')) 
 plan.baseline=runSeason(plan,{})
 currentPlan=plan
 const mine=plan.fixtures.filter(g=>[g.h,g.a].includes(t.id)),others=plan.fixtures.filter(g=>![g.h,g.a].includes(t.id)),ps=plan.ps
 return heading(esc(label(t)),'What if we win?')+
 panel('<div class="kicker">'+plan.fixtures.length+' games · '+plan.rows.length+' teams</div><h2>'+name(t)+'</h2><p>Pick a result or leave it to the forecast. We simulate every remaining game in the flight 4,000 times.</p><div class="tools">'+(mine.length?btn('sweep','Win all '+mine.length,'action'):'')+btn('reset','Reset picks')+'</div>','hero')+
 `<div class="grid scenario"><div class="picks">${panel('<h2>Our remaining games</h2>'+mine.map(g=>pickRow(t,g)).join('')+'<details id="rivals"><summary>Other matchups ('+others.length+')</summary>'+note('Leave on forecast or choose a winner for any other game.')+others.map(g=>pickRow(t,g)).join('')+'</details>')}</div>
 <div id="model" aria-live="polite">${simulate(t)}</div></div>
 ${panel('<details><summary>How this works</summary><p>'+ps.w+' points for a win, '+ps.t+' for a tie and '+ps.l+' for a loss. Each game has one result shared by both teams. '+(ps.sp?'Auto estimates SP separately for each team from its record, weighted with four games at the league average. Override either side under each game.':'This league does not include SP.')+'</p><p class="gap">We draw win, tie and loss results from game forecasts. '+(plan.fixtures.some(g=>g.estimated)?'For later games with only a two-way forecast, we estimate ties from the league tie rate. ':'')+'Teams tied on points split the available positions equally. The top half is the first '+Math.floor(plan.rows.length/2)+' places. These are estimates, not playoff qualifications.</p><p>Both columns use the same random draws. The season outlook also models changing team strength and goal differences, so its numbers may differ.</p></details>')}
 ${link('standings','← Back to standings')}`
}
function simulate(t){
 const p=currentPlan,b=p.baseline,locked=p.events.filter(e=>scenario[e.g.g]).length
 const result=Object.values(scenario).some(Boolean)?runSeason(p,scenario):b
 const me=result[p.me],before=b[p.me],fmt=n=>n.toFixed(1),pct=v=>v>0&&v<.005?'&lt;1%':v<1&&v>.995?'&gt;99%':Math.round(v*100)+'%'
 const compare=(title,x,y)=>[title,x,y]
 const summary=compactTable(['Finish','Forecast','Your picks'],[compare('Average points',fmt(before.points),fmt(me.points)),compare('Average place',fmt(before.ranks),fmt(me.ranks)),compare('Most likely',ordinal(before.mode),ordinal(me.mode)),compare('Top half',pct(before.top),pct(me.top))])
 const places=Array.from(me.places,(v,i)=>v?metric(ordinal(i+1),pct(v/trials),100*v/trials):'').join('')
 const sorted=result.slice().sort((x,y)=>x.ranks-y.ranks||y.points-x.points)
 return panel('<h2>Projected finish</h2><p class="sub mt">'+locked+' results picked · '+(p.events.length-locked)+' games forecast</p>'+summary+'<details><summary>Chances by position</summary>'+places+'</details>')+
 panel('<h2>Projected table</h2>'+note('Sorted by average place. Points are season averages.')+'<table><thead><tr><th class="name">Team</th><th>Now</th><th>Est. pts</th><th>Avg. place</th></tr></thead><tbody>'+sorted.map(x=>'<tr class="'+(x===me?'me':'')+'"><td class="name">'+teamLink(get(t,x.r.id))+'</td><td>'+x.r.pts+'</td><td><b>'+fmt(x.points)+'</b></td><td>'+fmt(x.ranks)+'</td></tr>').join('')+'</tbody></table>')
}
function comparisonRows(t,o){
 const rate=(x,k)=>x.log.length?(x.log.reduce((a,l)=>a+l[k],0)/x.log.length).toFixed(1):'—'
 return [['League W–L–T',rec(t),rec(o)],['Last five',form(t),form(o)],['Goals / game',rate(t,'gf'),rate(o,'gf')],['Allowed / game',rate(t,'ga'),rate(o,'ga')]]
}
function matchup(t,g){
 const o=opp(t,g),done=g.hs!=null,p=pct(g,t),head=t.log.filter(x=>x.o===o?.id&&x.d<g.d).at(-1)
 if(!o)return panel('Opponent details unavailable.')
 const fields=comparisonRows(t,o)
 return heading(done?(db[t.div].reported?.includes(g.g)?'Team reported · ':'Final · ')+date(g.d):esc(when(g)),done?'Game result':'Game preview')+panel(`<div class="kicker">${esc(t.c)} · Away / Home</div><div class="match gap"><span>${crest(get(t,g.a),40)}${name(get(t,g.a))}</span><b>${done?g.as+' – '+g.hs:'@'}</b><span>${crest(get(t,g.h),40)}${name(get(t,g.h))}</span></div>${done?'':rink(g)}<div class="tools">${btn('sharegame|'+g.g,icon('share')+' Share '+(done?'final':'preview'),'action')}${directions(g)}</div>`,'hero')+
 '<div class="grid"><div>'+panel(`<h2>Head to head</h2><table><tr><th class="name">Season</th><td>${teamLink(t)}</td><td>${teamLink(o)}</td></tr>${fields.map(r=>'<tr><td class="name">'+r[0]+'</td><td>'+r[1]+'</td><td>'+r[2]+'</td></tr>').join('')}</table><p class="sub mt">Scoring averages use all recorded games. Newest result on the right.</p>`)+
 '</div><div>'+(!done&&p!=null?panel(`<div class="kicker">RinkRank forecast · ${name(t)}</div><h2 class="mt">${tone(p)}</h2><div class="meter"><span style="width:${p}%"></span><span style="width:${100-p}%"></span></div>${row('<b>'+p+'% '+name(t)+'</b>','<b>'+name(o)+' '+(100-p)+'%</b>')}<p class="sub mt">Each side gets half the tie probability. Estimated tie chance ${g.pt??'—'}%.</p>${confidence(t,g)}`):'')+
 (done?panel(`<h2>Previous meeting</h2><p class="mt">${head?name(t)+' '+({W:'won',L:'lost',T:'tied'})[head.r]+' '+head.gf+'–'+head.ga+' on '+date(head.d)+'.':'No earlier meeting recorded.'}</p><div class="mt">${link(t.div+'-match-'+t.id+'-'+o.id,'Detailed matchup →')}</div>`):scout(t,g,true))+'</div></div>'+link(url(t),'← '+name(t))
}
async function drawCard(title,subtitle,lines,caption,clubs=[]){
 cardData=null
 dialog('<h2 class="gap">Share a card</h2><canvas width="1080" height="1080" aria-label="Share preview"></canvas><div class="tools">'+btn('sendcard','Share image','wa')+'<a class="link" download="RinkRank.png" id="download">Save PNG</a>'+(navigator.clipboard?.write&&window.ClipboardItem?btn('copyimage','Copy image','link'):'')+btn('copy','Copy caption')+'</div><small>Choose WhatsApp from the share menu, then select a chat. If image sharing is unavailable, save the PNG and attach it in WhatsApp.</small>')
 const c=$('canvas'),ctx=c.getContext('2d')
 const actions=c.nextElementSibling;actions.inert=true
 const paint=(s,x,y,size,color='#fff',weight=700)=>{ctx.fillStyle=color;ctx.font=weight+' '+size+'px Arial';ctx.fillText(s,x,y,x===540?950:1080-2*x)}
 const bg=ctx.createLinearGradient(0,0,1080,1080);bg.addColorStop(0,'#081e44');bg.addColorStop(1,'#144caf');ctx.fillStyle=bg;ctx.fillRect(0,0,1080,1080)
 ctx.strokeStyle='#ffffff16';ctx.lineWidth=12;ctx.beginPath();ctx.arc(870,160,330,0,Math.PI*2);ctx.stroke()
 ctx.fillStyle='#fa454d';ctx.fillRect(0,0,1080,16);const brand=new Image();brand.src='/v2/rink-crest.png'
 try{await brand.decode();ctx.drawImage(brand,54,29,94,94)}catch{}
 paint('RinkRank',brand.naturalWidth?158:62,98,57);paint(title,62,202,74);paint(subtitle,62,268,37,'#c9e3ff')
 if(title==='RINKRANK IS BACK'){
  paint('Follow your team',62,440,86);paint('from the first puck drop.',62,535,76,'#aed8ff')
  paint('Scores   /   Standings   /   Forecasts',62,708,48)
  paint('rinkrank.net',62,907,105)
 }else if(title==='GAME DAY'||title==='FINAL SCORE'){
 ctx.textAlign='center'
 paint(lines[0],540,432,57)
 paint(lines[1]==='at'?'AT':lines[1],540,610,lines[1]==='at'?72:140,'#a5ceff')
 paint(lines[2],540,755,57)
 paint('AWAY',540,348,26,'#a5ceff');paint('HOME',540,680,26,'#a5ceff')
 if(lines[3])paint(lines[3],540,910,36,'#dceaff')
 ctx.textAlign='left'
 }
 let h=Math.min(156,665/Math.max(lines.length,1))
 if(title==='RINKRANK IS BACK'){}else if(title==='WEEKLY OUTLOOK'){
  h=Math.min(210,665/lines.length)
  lines.forEach((l,i)=>{
   const y=314+i*h,[day,opponent]=l.split(' | ')
   ctx.fillStyle=i%2?'#ffffff0d':'#ffffff1c';ctx.fillRect(50,y,980,h-6)
   paint(day,78,y+h*.34,Math.min(h*.30,36),'#b7dcff')
   paint(opponent,78,y+h*.78,Math.min(h*.38,56))
  })
 }else if(title!=='GAME DAY'&&title!=='FINAL SCORE')lines.forEach((l,i)=>{ctx.fillStyle=i%2?'#ffffff0d':'#ffffff1c';ctx.fillRect(50,314+h*i,980,h-4);paint(l,78,314+h*(i+.65),Math.min(h*.5,66))})
 if(caption.includes('-team-')&&lines.length<=3)paint('Follow this team at rinkrank.net',62,910,49,'#baddff')
 paint('RinkRank.net   /   '+date(index.today)+'   /   '+esc(index.season),62,1030,32,'#e5eeff')
 const images=await Promise.all(clubs.map(async team=>{
  const src=crestURL(team);if(!src)return null
  const img=new Image();img.src=src
  try{await img.decode();return img}catch{return null}
 }))
 if(!c.isConnected)return
 images.forEach((img,i)=>{if(img)ctx.drawImage(img,984-(images.length-1-i)*90,30,78,78)})
 $('#download').href=c.toDataURL();cardData={text:title+' · '+subtitle+'\n'+lines.join('\n')+'\n'+'https://rinkrank.net'+publicSharePath(caption),c}
 const raw=atob($('#download').href.split(',')[1]);cardData.file=new File([Uint8Array.from(raw,c=>c.charCodeAt(0))],'RinkRank.png',{type:'image/png'})
 actions.inert=false
 if(!navigator.canShare?.({files:[cardData.file]}))$('#inside [data-act=sendcard]').textContent='Save for WhatsApp'
}
function shareCard(t,kind,id){
 if(kind==='shareoutlook'){
 const gs=future(t).filter(inWeek)
 drawCard('WEEKLY OUTLOOK',short(t)+' · '+t.div.toUpperCase(),gs.slice(0,8).map(g=>date(g.d,true)+'  ·  '+time(g)+'  ·  '+(g.h===t.id?g.ph:g.pa)+'% win | '+(g.h===t.id?'vs ':'at ')+short(opp(t,g))),t.div+'-weekly-'+t.id,[t])
 }else if(kind==='sharegame'){
 const g=gameById(t.div,+id),done=g.hs!=null
 drawCard(done?'FINAL SCORE':'GAME DAY',t.div.toUpperCase()+' · '+(done?date(g.d):when(g)),[short(get(t,g.a)),done?g.as+' – '+g.hs:'at',short(get(t,g.h)),...(!done?[g.g===1024234?'Confirm rink with manager':g.ar||'Rink TBD']:[])],t.div+'-game-'+g.g,[get(t,g.a),get(t,g.h)])
 }else if(kind==='sharerank')drawCard('POWER RANKINGS',t.c+' · Top 10',rankList(t).slice(0,10).map((x,i)=>(i+1)+'   '+short(x)+'     '+x.net.toFixed(2)),t.div+'-rankings')
 else if(kind==='sharetable')drawCard('STANDINGS',label(t)+(t.group.rows.length>10?' · Top 10':''),t.group.rows.slice(0,10).map(r=>r.rk+'   '+short(get(t,r.id))+'     '+r.pts+' pts'),t.div+'-leagues')
 else if(kind==='streak')drawCard('WINNING STREAK',short(t)+' · '+t.c,[streakCount(t)+' consecutive wins',...t.log.slice(-4).filter(g=>g.r==='W').slice(-streakCount(t)).map(g=>date(g.d)+'  '+g.gf+'–'+g.ga+' vs '+short(get(t,g.o)))],url(t),[t])
 else if(kind==='weekcard')drawCard('WEEK IN REVIEW',short(t)+' · '+t.c,week(t).map(g=>date(g.d)+'  '+g.r+' '+g.gf+'–'+g.ga+' vs '+short(get(t,g.o))),url(t))
 else drawCard(short(t),label(t),['League record   '+rec(t),...(t.row?[ordinal(t.row.rk)+' place   ·   '+t.row.pts+' pts']:[]),'Last five   '+t.log.slice(-5).map(g=>g.r).join('  ')],url(t),[t])
}
const streakCount=t=>t.log.map(g=>g.r).join('').match(/W+$/)?.[0].length||0
const week=t=>t.log.filter(g=>new Date(g.d)<=new Date(index.today)&&new Date(index.today)-new Date(g.d)<7*864e5).slice(-8)
const extra={weekly:'My weekly outlook',cards:'Share cards',week:'This week',leagues:'League projections',record:'Track Record',clubs:'Associations',method:'How ratings work'}
const moreViews={...extra,profile:'Team detail',compare:'Detailed matchup'}
let clubFilter='',clubType='All',clubSex='All',trackSource='p'
function menu(){
 dialog('<h2 class="gap">Explore more</h2><p class="sub">'+esc(selected.c)+' · '+name(selected)+'</p>'+discoveryLinks+'<div class="menu reports">'+Object.entries(extra).map(([k,n])=>link(k,n+' <span>→</span>')).join('')+'</div><div class="tools">'+whatsapp()+'</div><div class="kicker mt">Preferences</div><div class="menu">'+btn('mode',document.documentElement.hasAttribute('data-night')?'Light mode':'Dark mode')+btn('alerts','Score alerts')+btn('install','Add to Home Screen')+'</div><p class="sub mt">Favourites are saved on this device.</p>')
}
const statBox=items=>'<div class="stats">'+items.map(([k,v])=>'<div>'+note(k)+'<strong>'+v+'</strong></div>').join('')+'</div>'
const percent=(n,d)=>d?Math.round(100*n/d)+'%':'—'
const metric=(label,value,bar)=>'<div class="metric">'+row('<span>'+label+'</span>','<b>'+value+'</b>')+'<div><i style="width:'+Math.min(100,Math.max(0,bar||0))+'%"></i></div></div>'
const compactTable=(head,rows)=>'<table class="compact"><thead><tr>'+head.map(k=>'<th>'+k+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>'
const advance=n=>new Date(Date.parse(index.today)+86400000*n).toISOString().slice(0,10)
function movers(t){
 const list=rankList(t),dates=[...new Set(list.flatMap(x=>(x.hist||[]).map(h=>h[0])))].filter(d=>new Date(d+'T12:00Z').getUTCDay()===0).sort()
 const [a,b]=dates.slice(-2)
 if(!a||!b)return panel('<h2>Biggest movers</h2>'+note('Waiting for two completed weeks.'))
 const moves=list.map(x=>{
  const rank=d=>x.hist?.find(h=>h[0]===d)?.[2]
  return {x,from:rank(a),to:rank(b),delta:rank(a)-rank(b)}
 }).filter(m=>m.delta).sort((x,y)=>Math.abs(y.delta)-Math.abs(x.delta)||x.to-y.to)
 const side=dir=>'<div><h3>'+(dir>0?'Climbing':'Falling')+'</h3>'+(moves.filter(m=>dir*m.delta>0).slice(0,5).map(m=>'<div class="line">'+row(teamLink(m.x),'<b class="movement">'+(dir>0?'↑':'↓')+Math.abs(m.delta)+'</b>')+note('#'+m.from+' → #'+m.to)+'</div>').join('')||note('No changes in this direction.'))+'</div>'
 return panel('<h2>Biggest movers</h2>'+note(esc(t.c)+' · Power rankings from '+date(a)+' to '+date(b))+'<div class="grid climb">'+side(1)+side(-1)+'</div>')
}
const inWeek=g=>g.d>=index.today&&g.d<advance(7)
function roadData(t){
 if(!t.group||partial(t.group))return null
 const p=seasonPlan(t)
 if(!p.comparable)return null
 const rates=p.rows.map((r,i)=>{
  const team=get(t,r.id),events=p.events.filter(e=>e.h===i||e.a===i)
  const matches=events.map(e=>{
   const home=e.h===i,o=opp(team,e.g),tie=e.tie-e.win,w=home?e.win:1-e.tie
   const xp=w*p.ps.w+tie*p.ps.t+(1-w-tie)*p.ps.l+(home?e.homeSP:e.awaySP)*p.ps.sp
   return {g:e.g,o,w,tie,xp,home}
  })
  const avg=matches.length&&matches.every(m=>Number.isFinite(m.o?.net))?matches.reduce((s,m)=>s+m.o.net,0)/matches.length:null
  return {team,matches,avg,total:matches.reduce((s,m)=>s+m.xp,0)}
 })
 const mine=rates[p.me],order=rates.filter(r=>r.avg!=null).sort((a,b)=>a.avg-b.avg)
 return {p,mine,order,week:mine.matches.filter(m=>inWeek(m.g))}
}
function road(t,data){
 const overview=t.brief?.schedule?'<p class="mt">'+esc(t.brief.schedule)+'</p>':''
 if(!data)return panel('<h2>Schedule difficulty</h2>'+overview+note(overview?'Flight ranking is unavailable until schedules are comparable.':'No comparable league schedule available.'))
 const {mine,order,p}=data
 const n=p.waiting.length
 const notice=n?'<p class="mt">'+(n===1?'One game in this flight is awaiting a final score.':n+' games in this flight are awaiting final scores.')+' Only upcoming games count below. Projections will update when results are posted.</p>':''
 if(!mine.matches.length)return panel('<h2>Schedule difficulty</h2>'+notice+note('No upcoming league games listed.'))
 const pos=order.findIndex(x=>x.avg===mine.avg)+1
 const body=mine.matches.slice().sort((a,b)=>a.o.net-b.o.net).map(m=>
  '<div class="line">'+gameLine(t,m.g)+row(teamLink(m.o),note(m.xp.toFixed(1)+' expected pts'))+'</div>').join('')
 return panel('<div class="kicker">Remaining league games</div><h2 class="mt">Schedule difficulty</h2>'+overview+notice+'<p class="gap">'+(pos?'#'+pos+' of '+order.length+' from easiest to hardest · ':'')+mine.total.toFixed(1)+' expected points'+(p.ps.sp?' including estimated SP':'')+'</p>'+body+note('Easiest opponent first by current power rating. Win chances exclude ties. Expected points include ties.')+
 '<details><summary>Compare remaining schedules</summary>'+compactTable(['Team','Games','Avg. rating'],order.map(r=>[teamLink(r.team),r.matches.length,r.avg.toFixed(2)]))+note('Average opponent rating, lowest first. Only teams with rated opponents remaining are included.')+'</details>')
}
function weekly(t){
 const data=roadData(t),soon=future(t).filter(inWeek),up=data?.week||[]
 const points=up.reduce((s,m)=>s+m.xp,0)
 let impact=data?.p.waiting.length?'<p class="mt">Projected place pending final scores. Expected points cover upcoming games only.</p>':''
 if(data?.p.valid&&data.p.events.some(e=>inWeek(e.g))){
  const p=data.p,sim=runSeason({...p,events:p.events.filter(e=>inWeek(e.g))},{})[p.me]
  impact='<p class="mt">'+ordinal(t.row.rk)+' now · '+sim.ranks.toFixed(1)+' average place after this week</p>'+note('All flight games simulated. Tied places are shared.'+(p.ps.sp?' Includes estimated SP.':''))
 }
 const fixtures=soon.map(g=>{const m=up.find(x=>x.g.g===g.g)
 return '<div class="line">'+gameLine(t,g)+btn('sharegame|'+g.g,'Share','link')+note((g.h===t.id?g.ph:g.pa)+'% win · '+g.pt+'% tie'+(m?' · '+m.xp.toFixed(1)+' expected pts':' · outside projection'))+confidence(t,g)+'</div>'}).join('')
 return panel('<div class="kicker">'+esc(date(index.today)+' – '+date(advance(6)))+'</div><h2>'+name(t)+'</h2><p class="mt">'+soon.length+' upcoming'+(data?' · '+points.toFixed(1)+' expected league points':'')+'</p>'+impact,'hero')+
 '<div class="grid"><div>'+panel('<h2>Next seven days</h2>'+(fixtures||'<p>No upcoming games listed.</p>')+'<div class="tools">'+(soon.length?btn('shareoutlook','Share outlook','action'):'')+link('cards','All share cards →','link')+'</div>')+teamAccuracy(t)+'</div><div>'+road(t,data)+'</div></div>'+link(url(t),'← '+name(t))
}
function teamAccuracy(t){
 const all=db[t.div].track.filter(g=>db[t.div].schedules[g.s]?.t==='League'&&[g.h,g.a].includes(t.id)).sort((a,b)=>b.d.localeCompare(a.d))
 const block=(src,label)=>{
  const gs=all.filter(g=>g.src===src),calls=gs.filter(g=>g.hs!==g.as&&g.ph!==g.pa)
  const hit=g=>(g.ph>g.pa)===(g.hs>g.as),right=calls.filter(hit).length
  return '<div class="line">'+row('<b>'+label+'</b>',calls.length?tag(Math.round(right*100/calls.length)+'%'):'—')+note(right+' of '+calls.length+' correct · '+(gs.length-calls.length)+' ties or even odds excluded')+(calls.length?'<details><summary>Game by game</summary>'+calls.map(g=>'<div class="line">'+row(link(idgame(t,g),date(g.d)+' · '+name(opp(t,g))),tag(hit(g)?'Correct':'Miss'))+note('Picked '+name(get(t,g.ph>g.pa?g.h:g.a))+' · '+Math.max(g.ph,g.pa)+'% win chance')+'</div>').join('')+'</details>':'')+'</div>'
 }
 return panel('<h2>Team track record</h2>'+note(name(t)+' · league games · sources shown separately')+block('p','Published before the game')+block('r','Reconstructed estimates')+note('Reconstructed picks use earlier results and were not necessarily published.'))
}
function cards(t){
 const games=(gs,heading)=>panel('<h2>'+heading+'</h2>'+(gs.map(g=>'<div class="line">'+gameLine(t,g)+btn('sharegame|'+g.g,'Preview card','link')+'</div>').join('')||note('No games listed.')))
 return panel('<h2>'+name(t)+'</h2>'+note('Preview a square graphic, save the PNG or share it with your team.')+'<div class="tools">'+btn('shareteam','Team summary','action')+(future(t).some(inWeek)?btn('shareoutlook','Weekly outlook','pill'):'')+(t.group?btn('sharetable','Standings','pill'):'')+btn('sharerank','Power rankings','pill')+'</div>')+'<div class="grid"><div>'+games(future(t).slice(0,5),'Game day')+'</div><div>'+games(t.log.slice(-5).reverse().map(g=>final(t,g)),'Final scores')+'</div></div>'
}

function weekReport(t){
 const {done,next}=games(t),prev=done.filter(g=>g.d>=advance(-6)&&g.d<=index.today),soon=next.filter(g=>g.d>=index.today&&g.d<advance(7))
 const list=(gs,title,period)=>panel('<div class="kicker">'+period+'</div><h2 class="mt">'+title+'</h2>'+(gs.map(g=>gameLine(t,g)).join('')||'<p class="gap">No games listed for these dates.</p>'))
 return filters(t)+link('weekly','My weekly outlook →','link')+panel('<div class="kicker">'+esc(label(t))+'</div><h2>'+prev.length+' finals · '+soon.length+' coming up</h2><p>Seven days of results and the week ahead.</p>','hero')+
 '<div class="grid"><div>'+list(soon,'Coming up',date(index.today)+' – '+date(advance(6)))+'</div><div>'+
 movers(t)+
 list(prev,'Latest finals',date(advance(-6))+' – '+date(index.today))+'</div></div>'
}
function forecasts(t){
 const a=t.group
 if(!a||partial(a))return filters(t)+table(t)
 const rows=a.rows.slice().sort((a,b)=>b.xPts-a.xPts),chosen=t.row
 return filters(t)+link('weekly','My weekly outlook →','link')+panel('<div class="kicker">'+esc(label(t))+' · Model estimate</div><h2>'+name(t)+'</h2><p>'+chosen.pts+' points now · '+chosen.left+' games left</p><div class="tools">'+link('standings','Actual standings','action')+(chosen.left?link('simulate','Try a scenario →','pill'):'')+'</div>','hero')+
 outlook(t)+panel('<h2>Projected finish</h2><p class="sub gap">Sorted by estimated final points. Select a team to open its profile. SP already awarded is included in current points.</p>'+compactTable(['Team','Pts','Left','Est. pts','1st','Top half'],rows.map(r=>[teamLink(get(t,r.id)),r.pts,r.left,'<b>'+r.xPts+'</b>',r.p1+'%',r.top+'%']))+
 '<details class="mt"><summary>How to read the table</summary>RinkRank simulates the remaining known schedule 4,000 times. The last two columns show how often each team finished first or in the top half. Games still to be scheduled can change the outlook.</details>')+
 panel('<h2>Explore another team</h2><div class="tools">'+rows.map(r=>btn('focus|'+r.id,name(get(t,r.id)),r===chosen?'action':'link')).join('')+'</div>')
}
function confidence(t,g){
 const a=t.log.length,b=opp(t,g)?.log?.length||0,n=Math.min(a,b)
 return '<details class="confidence"><summary>Forecast confidence · '+(n<5?'Limited history':n<10?'Developing':'Established history')+'</summary><p>'+name(t)+' · '+a+' games<br>'+name(opp(t,g))+' · '+b+' games</p>'+note('Uses the smaller of the two game counts. Under 5 games is limited, 5–9 developing, and 10+ established. This describes available data, not the likelihood of winning.')+'</details>'
}
function historyChart(t){
 const h=t.hist||[]
 if(!h.length)return panel('<h2>Power ranking history</h2>'+note('Waiting for a rated game.'))
 const best=Math.min(...h.map(r=>r[2])),worst=Math.max(...h.map(r=>r[2])),end=h.length-1
 const pts=h.map(([d,v,r],i)=>[end?22+316*i/end:180,18+95*(r-best)/Math.max(1,worst-best)])
 return panel('<h2>Power ranking history</h2>'+note(esc(t.c)+' · Ratings relative to category average · Best #'+best)+
 '<div id="historyPlot"><svg viewBox="0 0 360 134" aria-hidden="true"><path d="M15 18H345M15 66H345M15 113H345" stroke="currentColor" opacity=".15"/><polyline fill="none" stroke="currentColor" stroke-width="3" stroke-linejoin="round" points="'+pts.map(p=>p.join(',')).join(' ')+'"/>'+pts.map(([x,y],i)=>'<circle cx="'+x+'" cy="'+y+'" r="'+(i===end?6:4)+'" data-act="point|'+i+'"><title>'+date(h[i][0])+' · #'+h[i][2]+'</title></circle>').join('')+'</svg>'+
 (end?'<input type="range" aria-label="Ranking date" min="0" max="'+end+'" value="'+end+'" id="rankDate">'+row(note(date(h[0][0])),note(date(h[end][0]))):'')+
 '<output aria-live="polite" id="rankValue">'+historyValue(h[end])+'</output></div><details><summary>All snapshots</summary>'+compactTable(['Date','Rank','Rating'],h.map(([d,v,r])=>[date(d),'#'+r,v.toFixed(2)]))+'</details>')
}
const historyValue=([d,v,r])=>date(d)+' · #'+r+' · Relative rating '+v.toFixed(2)
function showHistory(i){
 const slider=$('#rankDate')
 if(slider)slider.value=i
 $('#rankValue').textContent=historyValue(selected.hist[i])
 document.querySelectorAll('#historyPlot circle').forEach((c,k)=>c.setAttribute('r',k===+i?6:4))
}
function improved(t){
 const list=rankList(t).map(x=>{
  const h=x.hist||[],a=h.find(([d])=>x.log.filter(g=>g.d<=d).length>=3),b=h.at(-1)
  if(!a||Date.parse(b[0])-Date.parse(a[0])<28*864e5)return null
  return {x,a,b,gain:Math.round((b[1]-a[1])*100)/100}
 }).filter(m=>m&&m.gain>0).sort((x,y)=>y.gain-x.gain)
 const lines=xs=>xs.map(({x,a,b,gain})=>'<div class="line">'+row(teamLink(x),'<b style="color:var(--green)">+'+gain.toFixed(2)+'</b>')+note(date(a[0])+' · '+a[1].toFixed(2)+' → '+b[1].toFixed(2)+' · #'+a[2]+' → #'+b[2])+'</div>').join('')
 return panel('<h2>Most improved</h2>'+note(esc(t.c)+' · Gain in rating relative to the category average since each team’s first snapshot with at least three games. Requires four weeks of history.')+(list.length?lines(list.slice(0,5)):'<p>No qualifying gains yet.</p>')+(list.length>5?'<details><summary>All '+list.length+' improving teams</summary>'+lines(list.slice(5))+'</details>':''))
}
const correctCall=g=>(g.ph>g.pa)===(g.hs>g.as)
function auditCharts(games,dec){
 const weeks=new Map(),bands=new Map()
 for(const g of dec){
  const d=new Date(g.d);d.setUTCDate(d.getUTCDate()-(d.getUTCDay()+6)%7)
  const key=d.toISOString().slice(0,10)
  if(!weeks.has(key))weeks.set(key,[])
  weeks.get(key).push(g)
 }
 for(const g of games){
  if(g.ph===g.pa)continue
  const p=Math.max(g.ph,g.pa),k=Math.min(90,10*Math.floor(p/10))
  if(!bands.has(k))bands.set(k,[])
  bands.get(k).push(g)
 }
 const weekly=[...weeks].map(([d,a])=>{const n=a.filter(correctCall).length;return metric(date(d),n+'/'+a.length+' · '+percent(n,a.length),100*n/a.length)}).join('')
 const rows=[...bands].sort((a,b)=>a[0]-b[0]).map(([k,a])=>[k+'–'+(k===90?100:k+9)+'%',percent(a.reduce((s,g)=>s+Math.max(g.ph,g.pa),0),100*a.length),percent(a.filter(g=>g.hs!==g.as&&correctCall(g)).length,a.length),a.length])
 return panel('<h2>Week by week</h2>'+note('Week starting Monday · correct picks / decisions')+(weekly||'<p>No decisions yet.</p>'))+
 panel('<h2>Do the odds hold up?</h2>'+note('Compare the favourite’s average win chance with how often they won.')+(rows.length?compactTable(['Odds','Predicted','Won','Games'],rows):'<p>No favourites yet.</p>')+note('Ties count as games the favourite did not win here. Small samples can swing widely.'))
}
function publishedSummary(){
 const picks=Object.values(db).flatMap(d=>d.track.filter(g=>g.src==='p'&&d.schedules[g.s]?.t==='League'))
 const calls=picks.filter(g=>g.hs!==g.as&&g.ph!==g.pa)
 if(!calls.length)return ''
 const hits=calls.filter(correctCall).length
 const recent=calls.slice().sort((a,b)=>b.d.localeCompare(a.d)||b.g-a.g).slice(0,100)
 return panel('<div class="kicker">All RinkRank divisions · League only</div><h2 class="mt">'+percent(hits,calls.length)+' of winners picked correctly</h2><p class="mt">'+hits.toLocaleString()+' of '+calls.length.toLocaleString()+' published picks. '+(picks.length-calls.length)+' tied games or even picks excluded.</p>'+
  (calls.length>100?'<p class="mt"><b>Last 100 decisions</b> · '+recent.filter(correctCall).length+' correct</p>':'')+
  note('The favourite is the team with the higher win probability. Reconstructed forecasts are excluded from this total.'))
}
function accuracy(t){
 const ds=db[t.div],all=ds.track.filter(g=>ds.schedules[g.s]?.t==='League'&&[g.h,g.a].some(id=>ds.teams[id]?.c===t.c))
 const games=all.filter(g=>trackSource==='all'||g.src===trackSource).sort((a,b)=>b.d.localeCompare(a.d))
 const dec=games.filter(g=>g.hs!==g.as&&g.ph!==g.pa),n=dec.filter(correctCall).length,base=dec.filter(g=>g.b),strong=dec.filter(g=>Math.max(g.ph,g.pa)>=70)
 const summary=(title,rs,fn=correctCall)=>{const hits=rs.filter(fn).length;return metric(title,percent(hits,rs.length)+' · '+hits+'/'+rs.length,rs.length?100*hits/rs.length:0)}
 const result=g=>'<div class="line">'+row(note(date(g.d)+' · '+(g.src==='p'?'Published':'Reconstructed')),tag(g.hs===g.as?'Tie':g.ph===g.pa?'Even':correctCall(g)?'Correct':'Miss'))+gameLine(t,g)+note(g.ph===g.pa?'No favourite':'Pick · '+name(get(t,g.ph>g.pa?g.h:g.a))+' · '+Math.max(g.ph,g.pa)+'% win chance')+'</div>'
 const misses=dec.filter(g=>!correctCall(g)).sort((a,b)=>Math.max(b.ph,b.pa)-Math.max(a.ph,a.pa))
 return publishedSummary()+filters(t)+'<div class="tabs sources">'+[['p','Published'],['r','Reconstructed'],['all','All']].map(([v,l])=>btn('source|'+v,l,trackSource===v?'on':'')).join('')+'</div>'+
 panel('<div class="kicker">'+esc(t.c)+' · League games · '+esc(index.season)+'</div><h2>'+(dec.length?percent(n,dec.length)+' correct':'No decisions yet')+'</h2><p>'+n+' of '+dec.length+' winners picked · '+games.filter(g=>g.hs===g.as).length+' ties and '+games.filter(g=>g.hs!==g.as&&g.ph===g.pa).length+' even calls excluded</p><p>'+(trackSource==='p'?'Only forecasts saved before play.':trackSource==='r'?'Recreated from earlier results. These picks were not saved before play.':'Includes published and reconstructed forecasts.')+'</p>','hero')+
 '<div class="grid"><div>'+panel('<h2>How did the model do?</h2>'+summary('All decisions',dec)+summary('70%+ favourite',strong)+summary('Model on comparable games',base)+summary('Better record alone',base,g=>(g.b==='h')===(g.hs>g.as))+note('Last two rows use the same games with a clear record leader.'))+auditCharts(games,dec)+'</div><div>'+teamAccuracy(t)+panel('<h2>Biggest misses</h2>'+(misses.slice(0,5).map(result).join('')||note('No missed calls in this view.')))+panel('<h2>Recent predictions</h2>'+(games.slice(0,8).map(result).join('')||note('No forecasts available.'))+(games.length>8?'<details><summary>More results</summary>'+games.slice(8,40).map(result).join('')+'</details>':''))+'</div></div>'
}
function clubCards(){
 const clubs=new Map()
 for(const t of Object.values(teams)){
 if(t.rg!=='pcaha'||!Number.isFinite(t.cpct)||!norm(t.a).includes(norm(clubFilter)))continue
 if(clubType!=='All'&&clubType!==(/\bC\b/.test(t.c)?'House':'Rep'))continue
 if(clubSex!=='All'&&clubSex!==(/Female/i.test(t.c)?'Female':'Mixed'))continue
 if(!clubs.has(t.a))clubs.set(t.a,[])
 clubs.get(t.a).push(t)
 }
 const grouped=[...clubs].map(([title,ts])=>({title,ts,score:ts.reduce((a,x)=>a+x.cpct,0)/ts.length})).sort((a,b)=>b.score-a.score)
 return note(grouped.length+' associations · All age groups')+grouped.map(({title,ts,score})=>'<details class="line"><summary>'+(title==='PCEHL'?'':crest(ts[0],32))+esc(title)+' · '+Math.round(score)+'/100'+note(ts.length+' rated '+(ts.length===1?'team':'teams'))+'</summary>'+compactTable(['Team','Group','Percentile'],ts.sort((a,b)=>b.cpct-a.cpct).map(x=>[teamLink(x),esc(x.c),x.cpct]))+'</details>').join('')
}
function associations(){
 return panel('<h2>Compare clubs</h2><p class="sub gap">Each score averages team percentiles within their own categories. A club with only a few teams can move quickly.</p><input aria-label="Find an association" type="search" id="clubsearch" value="'+esc(clubFilter)+'" placeholder="Find an association"><div class="tools"><select aria-label="Level" id="clubtype">'+options([['All','House & rep'],['House','House'],['Rep','Rep']],clubType)+'</select><select aria-label="Program" id="clubsex">'+options([['All','All programs'],['Female','Female'],['Mixed','Mixed']],clubSex)+'</select></div><div id="clubs">'+clubCards()+'</div>')
}
function guide(t){
 const ev=index.evaluation
 return panel('<div class="kicker">Reading RinkRank</div><h2>Two ways to follow your team</h2><p>League standings count points. Power rankings estimate how teams match up against one another.</p>','hero')+
 '<div class="grid"><div>'+panel('<h2>League standings</h2><p class="gap">League points come from results and published sportsmanship points (SP). Placement games can inform ratings without adding league points.</p>'+link('standings','See standings →'))+
 panel('<h2>Power rankings</h2><p class="gap">RinkRank estimates offence and defence from scores, adjusting for the strength of each opponent. Early in the season it also uses previous seasons as a starting point. Teams are compared within their category.</p>'+link('rankings','Compare teams →'))+'</div><div>'+
 panel('<h2>What does 58% mean?</h2><p class="gap">If a team has a 50% chance to win and a 16% chance to tie, its matchup bar shows 58%. Each side receives half the chance of a tie. This is an estimate based on team scores.</p>'+link('leagues','Explore the season outlook →'))+
 panel('<h2>How often was it right?</h2>'+(ev?.seasons?compactTable(['Season','Games','Winner picked'],ev.seasons.map(s=>[s.season,s.games.toLocaleString(),(100*s.accuracy).toFixed(1)+'%'])):'')+'<p class="sub gap">Historical tests exclude ties from winner accuracy. Forecasts are for families following the game.</p>'+link('record','Check this season →'))+'</div></div>'
}
function profileReport(t){
 
 const splits=[['Home',t.log.filter(x=>x.h)],['Away',t.log.filter(x=>!x.h)],['Last five',t.log.slice(-5)],['Season',t.log]]
 return row(teamLink(t),fav(t))+'<div class="tools brief">'+whatsapp(t)+'</div><div class="grid team-top">'+historyChart(t)+monday(t)+'</div><div class="grid team-top">'+
 panel('<h2>Season splits</h2>'+compactTable(['Games','W–L–T','GF','GA'],splits.map(([n,gs])=>[n,['W','L','T'].map(k=>gs.filter(g=>g.r===k).length).join('–'),...['gf','ga'].map(k=>gs.reduce((a,x)=>a+x[k],0))])))+
 panel('<h2>Next games</h2>'+(future(t).map(g=>gameLine(t,g)).join('')||note('No scheduled games yet.')))+'</div>'+
 panel('<h2>Game by game</h2><div class="profile-results">'+t.log.slice().reverse().map(g=>gameLine(t,final(t,g),false,true)).join('')+'</div>')
}
function compareReport(t,o){
 if(!o)return panel('Opponent unavailable.')
 const head=t.log.filter(g=>g.o===o.id),shared=[...new Set(t.log.map(g=>g.o))].filter(id=>o.log.some(g=>g.o===id))
 const record=(x,id)=>['W','L','T'].map(v=>x.log.filter(g=>g.o===id&&g.r===v).length).join('–')
 return panel('<div class="kicker">'+esc(t.c)+'</div><h2>'+name(t)+' vs '+name(o)+'</h2><div class="tools">'+link(url(t),'Team page','action')+link(url(o),'Opponent page','pill')+'</div>','hero')+
 panel('<h2>Season comparison</h2>'+compactTable(['Stat',name(t),name(o)],comparisonRows(t,o))+note('Scoring averages include all recorded games. Most recent result on the right.'))+
 panel('<h2>Previous meetings</h2>'+(head.slice().reverse().map(g=>gameLine(t,final(t,g),false,true)).join('')||note('No meetings recorded.')))+panel('<h2>Common opponents</h2>'+note('Records shown as wins, losses and ties.')+(shared.length?compactTable(['Opponent',name(t),name(o)],shared.map(id=>[teamLink(get(t,id)),record(t,id),record(o,id)])):note('No shared opponents yet.')))+
 '<div class="grid">'+[t,o].map(x=>panel('<h2>'+name(x)+'</h2>'+note('Last five results')+x.log.slice(-5).reverse().map(g=>gameLine(x,final(x,g))).join(''))).join('')+'</div>'
}
function explore(t,h){
 const fn={weekly,cards,week:weekReport,leagues:forecasts,record:accuracy,clubs:associations,method:guide,profile:profileReport,compare:compareReport}
 return heading('Explore · '+esc(t.div.toUpperCase()),moreViews[view],btn('explore','More','link'))+fn[view](t,get(t,+h.split('-')[3]))
}
const alertsOn=()=>save('rr-alerts')==='1'
function alertPanel(){
 dialog('<h2 class="gap">Score alerts</h2><p>Get a notice when a new final or correction appears for a followed team. RinkRank checks every 15 minutes while the page is open. Scores update nightly.</p><p class="sub gap">No email or account required. Closing this page stops checks. Your browser may pause background tabs.</p>'+(!starList().length?'<p>Follow a team first.</p>':'')+(alertsOn()||starList().length?btn('notify',alertsOn()?'Turn alerts off':'Enable alerts','action'):'')+ (alertsOn()?btn('check','Check now','link'):''))
}
const fingerprint=t=>Object.fromEntries(t.log.filter(g=>g.k==='League').map(g=>[g.g,g.gf+'–'+g.ga]))
function baseline(){save('rr-seen',JSON.stringify(Object.fromEntries(starList().map(k=>[k,fingerprint(teams[k])]))))}
async function checkUpdates(manual=false){
 if(!alertsOn())return
 try{
 const seen=JSON.parse(save('rr-seen')||'{}'),fresh={},items=[]
 for(const k of starList()){
 const t=teams[k],d=t.div
 fresh[d]??=await request(d)
 const x=fresh[d].teams[t.id];if(!x)continue
 for(const g of x.log.filter(g=>g.k==='League')){
 if(seen[k]&&seen[k][g.g]!==g.gf+'–'+g.ga)items.push((seen[k][g.g]?'Corrected · ':'Final · ')+short(t)+' '+g.gf+'–'+g.ga+' vs '+short(fresh[d].teams[g.o]))
 }
 seen[k]=fingerprint(x)
 }
 if(!alertsOn())return
 save('rr-seen',JSON.stringify(seen))
 if(items.length){let msg=items.slice(-2).join(' · ')+' · Reload for updates';toast(msg)
 if('Notification' in window&&Notification.permission==='granted'){
 try{const reg=await navigator.serviceWorker?.getRegistration();if(reg){await reg.showNotification('RinkRank',{body:msg,tag:'rinkrank-final'})}else new Notification('RinkRank',{body:msg})}catch{}}
 }else if(manual)toast('No new league finals for your teams.')
 }catch{if(manual)toast('Check failed. Please try again.')}
}
function render(){
 if(!selected)return
 const h=location.hash.slice(1)||'home',m=h.match(/^(u\d+)-(team|game)-(\d+)(?:-(\d+))?$/)
 view=h;focusGame=null
 const detail=h.match(/^(u\d+)-(profile|match|weekly|cards)-(\d+)(?:-(\d+))?$/),report=h.match(/^(u\d+)-(week|leagues|record|results|rankings|home|games|clubs|search|method|how|standings)$/)
 if(detail&&teams[detail[1]+':'+detail[3]]){
 selected=teams[detail[1]+':'+detail[3]];view=detail[2]==='match'?'compare':detail[2]
 }else if(report&&db[report[1]]){
 view=({results:'scores',games:'scores',how:'method'})[report[2]]||report[2]
 if(selected.div!==report[1])selected=Object.values(db[report[1]].teams).find(x=>x.group)||Object.values(db[report[1]].teams)[0]
 if(report[2]==='games')scoreTab='next'
 }else if(m&&db[m[1]]){
 if(m[2]==='team'){view='team';selected=teams[m[1]+':'+m[3]]||selected}
 else{focusGame=gameById(m[1],+m[3]);view='game'
 if(focusGame)selected=teams[m[1]+':'+([focusGame.h,focusGame.a].includes(+m[4])?m[4]:focusGame.h)]||selected}
 }else if(h==='home'&&starList().length)selected=teams[starList().includes(save('rr-current'))?save('rr-current'):starList()[0]]
 else if(!Object.hasOwn(tabs,h)&&!Object.hasOwn(moreViews,h)&&h!=='simulate')view='home'
 const t=selected
 save('rr-current',key(t))
 if(view!=='simulate')scenario={}
 if(view==='team'||view==='home'){filter='flight';scoreTab='final'}
 const active=({team:'home',profile:'home',compare:'scores',week:'scores',leagues:'standings',record:'record',game:'scores',simulate:'standings'})[view]||view
 $('#nav').innerHTML=Object.entries(tabs).map(([k,s])=>`<a href="#${k}" ${active===k?'aria-current="page"':''}>${icon(k)}${s}</a>`).join('')
 document.title='RinkRank · '+(view==='team'?short(t):tabs[active])
 if(Object.hasOwn(moreViews,view)){document.title='RinkRank · '+moreViews[view];app.innerHTML=explore(t,h)}
 else if(view==='home'&&!starList().length)app.innerHTML=findUI(true)
 else if(view==='search')app.innerHTML=findUI(false)
 else if(view==='scores')app.innerHTML=scores(t)
 else if(view==='standings')app.innerHTML=heading('PCAHA league','Standings')+filters(t)+table(t)+outlook(t)
 else if(view==='simulate')app.innerHTML=simulator(t)
 else if(view==='rankings')app.innerHTML=rankings(t)
 else if(view==='game')app.innerHTML=focusGame?matchup(t,focusGame):panel('This game is unavailable. '+link('scores','Back to scores'))
 else app.innerHTML=dashboard(t)
 if(view==='home'){
  if(starList().length)app.innerHTML=link('search',icon('search')+' Find another team','rr-another')+app.innerHTML
  app.innerHTML+=invitation()
 }
 if($('#favorites .on'))$('#favorites').scrollLeft=Math.max(0,$('#favorites .on').offsetLeft-55)
}
addEventListener('hashchange',()=>{modal.close();render();scrollTo(0,0)})
$('#more').onclick=()=>{if(selected)menu()}
inside.addEventListener('click',e=>{if(e.target.closest('a[href^="#"]'))modal.close()})
document.addEventListener('input',e=>{if(e.target.id==='clubsearch'){clubFilter=e.target.value;$('#clubs').innerHTML=clubCards()}})
document.addEventListener('input',e=>{if(e.target.id==='rankDate')showHistory(e.target.value);if(e.target.id==='query'){searchText=e.target.value;resultLimit=8;updateFinder()}})
document.addEventListener('change',e=>{
 const el=e.target, v=el.value
 if(el.dataset.pick||el.dataset.bonus){
 scenario[el.dataset.pick||el.dataset.bonus]=v
 $('#model').innerHTML=simulate(selected);return}
 if(el.id==='clubtype'||el.id==='clubsex'){if(el.id==='clubtype')clubType=v;else clubSex=v;$('#clubs').innerHTML=clubCards();return}
 if(!['age','flight','cat'].includes(el.id))return
 const ts=Object.values(teams).filter(x=>x.rg!=='visitor'&&x.div===(el.id==='age'?v:selected.div))
 const valid=ts.filter(x=>el.id==='flight'?label(x)===v&&x.c===selected.c:el.id==='cat'?x.c===v:x.c.slice(3)===selected.c.slice(3))
 const candidates=valid.length?valid:ts
 selected=candidates.find(x=>starList().includes(key(x)))||candidates.find(x=>x.group)||candidates[0]
 filter='flight';scenario={};render()
})
document.addEventListener('click',async e=>{
 const b=e.target.closest('[data-act]');if(!b)return
 const [a,v]=b.dataset.act.split('|'),t=selected
 if(a==='explore'){menu();return}
 if(a==='focus'){selected=get(t,+v);render();scrollTo(0,0);return}
 if(a==='linksite'||a==='linkteam'){
  const team=a==='linkteam',dest=team?'https://rinkrank.net'+(t.publicPath||'/s/'+url(t)+'.html'):'https://rinkrank.net/'
  try{if(navigator.share){await navigator.share({title:team?t.n:'RinkRank',url:dest+'?card=crest1-'+index.today});return}}catch(err){if(err.name==='AbortError')return}
  try{await navigator.clipboard.writeText(dest+'?card=crest1-'+index.today);b.textContent='Link copied';toast('Paste the link into your team chat.')}catch{dialog('<h2>Share this card</h2><p class="mt">'+esc(dest)+'</p>')}
  return
 }
 if(a==='copyimage'){
  try{await navigator.clipboard.write([new ClipboardItem({'image/png':cardData.file})]);b.textContent='Copied · paste into chat'}
  catch{b.textContent='Use Save PNG instead'}
  return
 }
 if(a==='wasite'){drawCard('RINKRANK IS BACK','Lower Mainland minor hockey  ·  House + Rep',['Follow your team for scores, standings and forecasts.'],'');return}
 if(a==='wateam'){shareCard(t,'shareteam');return}
 if(a==='hideinvite'){save('invite-hidden','1');b.closest('aside').remove();return}
 if(a==='point'){showHistory(v);return}
 if(a==='source'){trackSource=v;render();return}
 if(a==='star'){
 let list=starList(),on=list.includes(v)
 save('rr-stars',JSON.stringify(on?list.filter(x=>x!==v):[v,...list]))
 if(alertsOn())baseline()
 if(!on){searchText='';searchDiv='All';searchLevel='';resultLimit=8;save('rr-current',v);selected=teams[v];location.hash=url(teams[v])}
 render();toast(on?'Removed from My Teams':'Saved to My Teams on this device')
 }else if(['div','level','browse','resetfinder','moreteams'].includes(a)){
  resultLimit=a==='moreteams'?resultLimit+24:a==='browse'?24:8
  if(a==='div')searchDiv=v
  if(a==='level')searchLevel=searchLevel===v?'':v
  if(a==='resetfinder'){searchDiv='All';searchText='';searchLevel='';$('#query').focus()}
  updateFinder()
  if(a==='browse')app.querySelector('.rr-found a')?.focus()
 }
 else if(a==='allgames'){filter='team';scoreTab='final';location.hash='scores'}
 else if(a==='scope'){filter=v;render()}
 else if(a==='scoretab'){scoreTab=v;render()}
 else if(a==='reset'||a==='sweep'){
 if(a==='reset')scenario={}
 else for(const g of currentPlan.fixtures)if([g.h,g.a].includes(t.id))scenario[g.g]=g.h===t.id?'H':'A'
 for(const select of document.querySelectorAll('[data-pick],[data-bonus]'))select.value=scenario[select.dataset.pick||select.dataset.bonus]||''
 $('#model').innerHTML=simulate(t)
 }
 else if(a==='mode'){const on=!document.documentElement.hasAttribute('data-night');mode(on);save('rr-night',on?'1':'0');modal.close()}
 else if(a==='alerts')alertPanel()
 else if(a==='check'){modal.close();checkUpdates(true)}
 else if(a==='notify'){
 if(alertsOn()){save('rr-alerts','0');save('rr-seen','{}');modal.close();toast('Alerts disabled');return}
 let granted=false
 try{if('Notification' in window)granted=await Notification.requestPermission()==='granted'}catch{}
 if(granted&&navigator.serviceWorker)try{await navigator.serviceWorker.register('/family-worker.js',{scope:'/'})}catch{}
 baseline();save('rr-alerts','1');modal.close();toast(granted?'Score alerts enabled while open':'Browser notifications unavailable. In-page alerts enabled.')
 }
 else if(a==='install')dialog('<h2 class="gap">Keep RinkRank handy</h2><p>On iPhone, open the site in Safari, tap Share and choose Add to Home Screen.</p><p class="gap">On Android, open the browser menu and choose Add to Home screen or Install app.</p><small>This saves RinkRank. No account needed.</small>')
 else if(a==='schedule'){
 const events=future(t).filter(g=>g.st)
 if(!events.length){toast('No timed games listed');return}
 const stamp=s=>new Date(s).toISOString().replace(/[-:]/g,'').split('.')[0]+'Z'
 const clean=s=>String(s).replace(/[\r\n]/g,' ').replace(/([,;\\])/g,'\\$1')
 const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//RinkRank//Schedule//EN']
 for(const g of events)lines.push('BEGIN:VEVENT','UID:'+g.g+'@rinkrank.net','DTSTAMP:'+stamp(Date.now()),'DTSTART:'+stamp(g.st),'SUMMARY:'+clean(short(t)+' vs '+short(opp(t,g))),'LOCATION:'+clean(g.g===1024234?'Confirm rink with manager':g.ar||'TBD'),'END:VEVENT')
 lines.push('END:VCALENDAR','');const file=URL.createObjectURL(new Blob([lines.join('\r\n')],{type:'text/calendar'}))
 dialog('<h2 class="gap">Team calendar</h2><p>Save '+events.length+' game starts. This is a snapshot. Check the team schedule for changes and arrival times.</p><a class="action mt" download="RinkRank.ics" href="'+file+'">Download .ics</a>')
 }
 else if(['shareoutlook','sharegame','shareteam','sharetable','sharerank','weekcard','streak'].includes(a))shareCard(t,a,v)
 else if(a==='copy'){try{await navigator.clipboard.writeText(cardData.text);b.textContent='Copied'}catch{inside.append(document.createTextNode(cardData.text))}}
 else if(a==='sendcard'){
 const files=[cardData.file]
 if(!navigator.canShare?.({files})){ $('#download').click();return }
 try{await navigator.share({files,text:cardData.text})}
 catch(err){if(err.name!=='AbortError')$('#download').click()}

 }
})
let startX
app.addEventListener('touchstart',e=>{startX=e.target.closest('#swipe')?e.touches[0]:null},{passive:true})
app.addEventListener('touchend',e=>{if(!startX)return;let dx=e.changedTouches[0].clientX-startX.clientX,dy=e.changedTouches[0].clientY-startX.clientY,list=starList(),i=list.indexOf(key(selected))
 if(i>=0&&list.length>1&&Math.abs(dx)>Math.max(70,2*Math.abs(dy)))location.hash=url(teams[list[(i+(dx<0?1:-1)+list.length)%list.length]])},{passive:true})
async function request(d){const path='/data/'+d+'.json'
 const r=await fetch(path,{cache:'no-cache'})
 if(!r.ok)throw Error('Data unavailable')
 return r.json()}
async function init(){
 index=await request('index')
 const data=await Promise.all(index.divisions.map(d=>request(d.id)))
 for(const D of data){
 const div=D.div.toLowerCase();db[div]=D
 for(const t of Object.values(D.teams)){t.div=div;teams[key(t)]=t}
 for(const p of D.projections)for(const group of p.groups){
 const a={p,name:group.name,rows:group.rows.slice().sort((a,b)=>a.rk-b.rk)}
 for(const r of a.rows){const t=D.teams[r.id];if(t&&(!t.group||t.lg===p.name)){t.row=r;t.group=a}}
 }}
 if(!save('migrated-stars'))try{
  const old=JSON.parse(localStorage.getItem('rr-stars')||'[]')
  if(Array.isArray(old))save('rr-stars',JSON.stringify([...new Set([...starList(),...old.filter(k=>teams[k])])]))
  if(!save('rr-current')&&teams[localStorage.getItem('rr-home')])save('rr-current',localStorage.getItem('rr-home'))
  save('migrated-stars','1')
 }catch{}
 selected=teams[save('rr-current')]||teams[starList()[0]]||teams['u13:178148']||Object.values(teams)[0]
 $('#stamp').textContent='Updated '+new Date(index.dataUpdated).toLocaleString('en-CA',{timeZone:tz,month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' Pacific'
 render();setInterval(()=>checkUpdates(),900000)
}
init().catch(err=>{console.error(err);app.innerHTML=panel('<h2>Unable to load this view</h2><p>Refresh or visit <a href="https://rinkrank.net/">RinkRank</a>.</p>')})
