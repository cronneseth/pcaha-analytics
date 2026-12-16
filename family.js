'use strict';
const $=s=>document.querySelector(s), app=$('#app'), modal=$('#modal'), inside=$('#inside')
const esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;')
function save(k,v){try{if(v===undefined)return localStorage.getItem(k);localStorage.setItem(k,v)}catch{return null}}
const icons={home:'M3 10 12 3l9 7v11h-6v-7H9v7H3z',scores:'M3 5h18v14H3z M12 5v14 M7 10v4 M16 10h2l-2 4h2',standings:'M4 5h16M4 12h16M4 19h16M9 3v18',rankings:'M3 20V10h5v10M9 20V4h6v16M16 20v-7h5v7',search:'M16 16l5 5M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0',share:'M12 16V3m-5 5 5-5 5 5M5 11H3v10h18V11h-2'}
const icon=k=>`<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"><path d="${icons[k]}"/></svg>`
const tabs={home:'My Teams',scores:'Scores',standings:'Standings',rankings:'Rankings',search:'Search'}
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
const name=t=>esc(short(t)),get=(t,id)=>db[t.div].teams[id],teamLink=t=>t?link(url(t),name(t)):'TBD'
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
function upcoming(t,g){if(!g)return panel('<h2>Next game</h2><p class="mt">No upcoming game listed yet.</p>')
 const o=opp(t,g),p=pct(g,t)
 return panel(`<div class="kicker">Next game · ${g.h===t.id?'Home':'Away'}</div><h2>${g.h===t.id?'vs':'at'} ${name(o)}</h2><strong>${when(g)}</strong><div class="mt">${rink(g)}</div><div class="gap">${tag(tone(p))} ${p!=null?' &nbsp; '+p+'% · ties count half':''}</div><div class="tools">${link(idgame(t,g),'Game preview →','action')}${btn('sharegame|'+g.g,icon('share')+' Share')}</div>${directions(g)}`,'hero')}
function summary(t){let g=last(t),r=t.row,a=rankList(t),pos=a.indexOf(t)+1
 return panel(`${row('<h2>Last result</h2>',g?tag(date(g.d)+' · '+esc(g.k)):'')}
 ${g?row(`<div class="mt"><strong class="score ${g.r}">${g.r} ${g.gf}–${g.ga}</strong><div>${g.h?'vs':'at'} ${teamLink(get(t,g.o))}</div></div>`,btn('sharegame|'+g.g,'Share final','link')):'No final yet'}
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
function gameLine(t,g){
 const done=g.hs!=null,h=get(t,g.h),a=get(t,g.a)
 if(!h||!a)return ''
 const team=[g.a,g.h].includes(t.id)?t:h
 return `<div class="line">${row(note(done?date(g.d,true)+' · Final':when(g)),note(esc(h.grp||h.c)))}${link(idgame(team,g),`<span>${name(a)}</span><b>${done?g.as+' – '+g.hs:'@'}</b><span>${name(h)}</span>`,'match')}</div>`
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
function dashboard(t){
 const list=starList()
 return `${list.length>1?'<div class="tabs" id="favorites">'+list.map(k=>link(url(teams[k]),name(teams[k])+' · '+teams[k].div.toUpperCase(),teams[k]===t?'on':'')).join('')+link('search','＋ Add team')+'</div>':''}
 ${heading(esc(label(t)),name(t),fav(t))}
 <div class="grid" id="swipe"><div>${upcoming(t,future(t)[0])}${summary(t)}${outlook(t)}</div><div>${table(t,true)}${around(t)}</div></div>
 ${panel('<h2>Team tools</h2><div class="tools">'+btn('shareteam','Share team','action')+(streakCount(t)>=3?btn('streak','Share streak','link'):'')+(week(t).length?btn('weekcard','Share week','link'):'')+btn('schedule','Add calendar','link')+btn('alerts','Score alerts','link')+btn('allgames','All games','link')+link('search','＋ Add team','link')+'</div>'+classic(url(t),'Detailed profile, charts and Monday email →'))}`
}
const classic=(hash,text)=>'<a href="https://rinkrank.net/#'+esc(hash)+'">'+text+'</a>'
function findUI(home){
 return (home?panel('<div class="kicker">PCAHA · '+esc(index.season)+'</div><h2>Your team at a glance.</h2><p>Follow a team for scores, standings and the next matchup. No account needed.</p><div class="mt">'+link('u13-team-178148','Preview with Thunderbirds U13 A2 →')+'</div>','hero'):heading('House & rep','Find a team'))+
 panel(`<label for="query"><b>Team, club or division</b></label><div class="search mt">${icon('search')}<input type="search" id="query" placeholder="Try Thunderbirds U13 A2" value="${esc(searchText)}"></div><div class="tabs mt">${['All',...Object.keys(db).sort()].map(d=>btn('div|'+d,d.toUpperCase(),searchDiv===d?'on':'')).join('')}</div><div id="matches">${searchResults()}</div>`)
}
let searchDiv='All'
function norm(s){return s.toLowerCase().replace(/thunderbirds/g,'thunderbird').replace(/[^a-z0-9]/g,'')}
function searchResults(){
 const terms=searchText.trim().split(/\s+/).map(norm)
 const matches=Object.values(teams).filter(t=>t.rg!=='visitor'&&(searchDiv==='All'||t.div===searchDiv)&&terms.every(s=>norm([t.n,t.c,t.grp,t.lg,short(t),/\bC\b/.test(t.c)?'house':'rep'].join(' ')).includes(s))).sort((a,b)=>a.n.localeCompare(b.n))
 return note(matches.length?matches.length+(matches.length===1?' team':' teams')+(matches.length>35?' · Showing first 35, type to narrow down':''):'No match. Try a shorter club name or another age group.')+matches.slice(0,35).map(t=>`<div class="between line">${link(url(t),esc(t.n)+note(esc(label(t))))}${fav(t)}</div>`).join('')
}
const options=(arr,v)=>arr.map(([id,n])=>`<option value="${esc(id)}" ${id===v?'selected':''}>${esc(n)}</option>`).join('')
function filters(t){
 const a=Object.values(teams).filter(x=>x.div===t.div&&x.rg!=='visitor'),cats=[...new Set(a.map(x=>x.c))]
 const list=[...new Map(a.filter(x=>x.c===t.c&&x.group).map(x=>[label(x),x])).values()].sort((a,b)=>label(a).localeCompare(label(b),undefined,{numeric:true}))
 return `<div class="tools"><select aria-label="Age group" id="age">${options(Object.keys(db).sort().map(d=>[d,d.toUpperCase()]),t.div)}</select><select aria-label="Category" id="cat">${options(cats.map(c=>[c,c+(/\bC\b/.test(c)?' · House':' · Rep')]),t.c)}</select>
 ${view!=='rankings'?'<select style="flex-basis:100%" id="flight" aria-label="League and flight">'+(!t.group?'<option value="" disabled selected>No published flight for this team</option>':'')+options(list.map(x=>[label(x),label(x)]),label(t))+'</select>':''}</div>`
}
function scores(t){
 let {done,next}=games(t)
 if(filter==='team'||!t.group){done=t.log.slice().reverse().map(g=>final(t,g));next=future(t)}
 const pending=(db[t.div].awaiting||[]).filter(g=>filter==='team'?[g.a,g.h].includes(t.id):t.group?.rows.some(r=>[g.h,g.a].includes(r.id)))
 const rows=scoreTab==='final'?done:scoreTab==='next'?next:pending
 return heading('League scoreboard','Scores')+filters(t)+panel(`<div class="tabs">${t.group?btn('scope|flight','Flight',filter==='flight'?'on':''):''}${btn('scope|team',name(t),filter==='team'?'on':'')}</div><div class="tabs">${[['final','Finals'],['next','Upcoming'],['pending','Awaiting score']].map(([v,l])=>btn('scoretab|'+v,l,scoreTab===v?'on':'')).join('')}</div>
 ${row(note('Away · Home'),note(rows.length+' games'))}
 ${rows.length?rows.map(g=>scoreTab==='pending'?'<p class="line">'+date(g.d)+' · '+teamLink(get(t,g.a))+' at '+teamLink(get(t,g.h))+' · Pending</p>':gameLine(t,g)).join(''):'<p class="gap">No games in this view.</p>'}`)
}
function rankings(t){
 const list=rankList(t),prev=list.filter(x=>x.prevNet!=null).sort((a,b)=>b.prevNet-a.prevNet)
 return heading('RinkRank model','Power rankings')+filters(t)+panel(row('<h2>'+esc(t.c)+'</h2>',btn('sharerank','Share top 10','link'))+'<p class="sub mt">Strength adjusted for opponents across the category. Movement compares with the previous rating snapshot. '+link('standings','League standings →')+'</p><table><tr><th>#</th><th class="name">Team</th><th>Change</th><th>Rating</th></tr>'+list.map((x,i)=>{let d=prev.indexOf(x)-i;return `<tr class="${x===t?'me':''}"><td>${i+1}</td><td class="name">${teamLink(x)}</td><td class="${d>0?'W':''}">${x.prevNet==null?'New':d>0?'↑ '+d:d<0?'↓ '+(-d):'–'}</td><td>${x.net.toFixed(2)}</td></tr>`}).join('')+'</table>')
}
function simulator(t){
 if(!t.group||partial(t.group))return table(t)
 const fixtures=games(t).next.filter(g=>[g.h,g.a].includes(t.id)&&t.group.rows.some(r=>r.id===opp(t,g)?.id))
 const ps=t.group.p.ps
 return heading(esc(label(t)),'What if we win?')+panel(`<h2>${name(t)}</h2><p class="sub mt">Pick results to update today’s table for both teams. Other games stay unchanged. Ties in points share a place. This does not decide playoff spots.</p>
 <div class="pad">${esc(ps.w)} points per win · ${esc(ps.t)} per tie · ${esc(ps.l)} per loss. SP is optional for each side.</div>
 ${fixtures.map(g=>`<div class="line"><b>${date(g.d)} · ${g.h===t.id?'vs':'at'} ${name(opp(t,g))}</b><div class="tools"><select aria-label="Result ${date(g.d)}" data-pick="${g.g}">${options([['','Unplayed'],['W','Win'],['T','Tie'],['L','Loss']],scenario[g.g]||'')}</select>${ps.sp?['Our','Their'].map(k=>`<label><input type="checkbox" data-bonus="${g.g+k}" ${scenario[g.g+k]?'checked':''}> ${k} SP</label>`).join(''):''}</div></div>`).join('')||'<p>No remaining matchups in this flight.</p>'}
 ${fixtures.length!==t.row.left?note('Some fixtures are unavailable. Only listed flight matchups can be simulated.'):''}
 <div id="model" aria-live="polite">${simulate(t)}</div>${btn('reset','Reset picks','link mt')}`)+link('standings','← Back to standings')
}
function simulate(t){
 let rows=t.group.rows.map(x=>({...x})),ps=t.group.p.ps
 for(const g of games(t).next){
 const pick=scenario[g.g];if(!pick||![g.h,g.a].includes(t.id))continue
 for(const r of rows.filter(r=>[g.h,g.a].includes(r.id))){
 let ours=t.id===r.id,won=ours?pick==='W':pick==='L'
 r.pts+=Number(pick==='T'?ps.t:won?ps.w:ps.l)+(scenario[g.g+(ours?'Our':'Their')]?Number(ps.sp||0):0);r.gp++
 }}
 rows.sort((a,b)=>b.pts-a.pts)
 const me=rows.find(r=>r.id===t.id),place=r=>rows.findIndex(x=>x.pts===r.pts)+1
 return `<div class="pad"><b>Scenario · ${me.pts} pts · ${rows.filter(r=>r.pts===me.pts).length>1?'Tied for ':''}${ordinal(place(me))}</b>${note('Currently '+t.row.pts+' pts · '+ordinal(t.row.rk))}</div>
 <table><tr><th>#</th><th class="name">Team</th><th>GP</th><th>Pts</th></tr>${rows.map(r=>`<tr class="${r.id===t.id?'me':''}"><td>${place(r)}</td><td class="name">${name(get(t,r.id))}</td><td>${r.gp}</td><td>${r.pts}</td></tr>`).join('')}</table>`
}
function matchup(t,g){
 const o=opp(t,g),done=g.hs!=null,p=pct(g,t),head=t.log.filter(x=>x.o===o?.id&&x.d<g.d).at(-1)
 if(!o)return panel('Opponent details unavailable.')
 const rate=(x,k)=>x.log.length?(x.log.reduce((a,l)=>a+l[k],0)/x.log.length).toFixed(1):'—'
 const fields=[['League W–L–T',rec(t),rec(o)],['Last five',form(t),form(o)],['Goals / game',rate(t,'gf'),rate(o,'gf')],['Allowed / game',rate(t,'ga'),rate(o,'ga')]]
 const trend=x=>x.log.slice(-5).filter(y=>y.r==='W').length
 return heading(done?'Final · '+date(g.d):esc(when(g)),done?'Game result':'Game preview')+panel(`<div class="kicker">${esc(t.c)} · Away / Home</div><div class="match gap"><span>${name(get(t,g.a))}</span><b>${done?g.as+' – '+g.hs:'@'}</b><span>${name(get(t,g.h))}</span></div>${done?'':rink(g)}<div class="tools">${btn('sharegame|'+g.g,icon('share')+' Share '+(done?'final':'preview'),'action')}${directions(g)}</div>`,'hero')+
 '<div class="grid"><div>'+panel(`<h2>Head to head</h2><table><tr><th class="name">Season</th><td>${teamLink(t)}</td><td>${teamLink(o)}</td></tr>${fields.map(r=>'<tr><td class="name">'+r[0]+'</td><td>'+r[1]+'</td><td>'+r[2]+'</td></tr>').join('')}</table><p class="sub mt">Scoring averages use all recorded games. Newest result on the right.</p>`)+
 '</div><div>'+(!done&&p!=null?panel(`<div class="kicker">RinkRank forecast · ${name(t)}</div><h2 class="mt">${tone(p)}</h2><div class="meter"><span style="width:${p}%"></span><span style="width:${100-p}%"></span></div>${row('<b>'+p+'% '+name(t)+'</b>','<b>'+name(o)+' '+(100-p)+'%</b>')}<p class="sub mt">Each side gets half the tie probability. Estimated tie chance ${g.pt??'—'}%.</p>`):'')+
 panel(`<h2>${done?'Previous meeting':'What to watch'}</h2><p class="mt">${head?name(t)+' '+({W:'won',L:'lost',T:'tied'})[head.r]+' '+head.gf+'–'+head.ga+' on '+date(head.d)+'.':'No earlier meeting recorded.'}</p>${done?'':'<p class="mt">'+name(t)+' have won '+trend(t)+' of their last '+Math.min(5,t.log.length)+' games. '+name(o)+' have won '+trend(o)+' of their last '+Math.min(5,o.log.length)+'.</p>'}<div class="mt">${classic(t.div+'-game-'+g.g,'Detailed matchup →')}</div>`)+'</div></div>'+link(url(t),'← '+name(t))
}
function drawCard(title,subtitle,lines,caption){
 dialog('<h2 class="gap">Share a card</h2><canvas width="1080" height="1080" aria-label="Share preview"></canvas><div class="tools">'+btn('sendcard','Share','action')+'<a class="link" download="RinkRank.png" id="download">Save PNG</a>'+btn('copy','Copy text')+'</div><small>Check the preview before sharing. Links open the public RinkRank site.</small>')
 const c=$('canvas'),ctx=c.getContext('2d')
 const paint=(s,x,y,size,color='#fff',weight=700)=>{ctx.fillStyle=color;ctx.font=weight+' '+size+'px Arial';ctx.fillText(s,x,y,x===540?950:1080-2*x)}
 const bg=ctx.createLinearGradient(0,0,1080,1080);bg.addColorStop(0,'#081e44');bg.addColorStop(1,'#144caf');ctx.fillStyle=bg;ctx.fillRect(0,0,1080,1080)
 ctx.strokeStyle='#ffffff16';ctx.lineWidth=12;ctx.beginPath();ctx.arc(870,160,330,0,Math.PI*2);ctx.stroke()
 ctx.fillStyle='#fa454d';ctx.fillRect(0,0,1080,16);paint('RinkRank',62,102,57);paint(title,62,202,74);paint(subtitle,62,268,37,'#c9e3ff')
 if(title==='GAME DAY'||title==='FINAL SCORE'){
 ctx.textAlign='center'
 paint(lines[0],540,432,57)
 paint(lines[1]==='at'?'AT':lines[1],540,610,lines[1]==='at'?72:140,'#a5ceff')
 paint(lines[2],540,755,57)
 if(lines[3])paint(lines[3],540,910,36,'#dceaff')
 ctx.textAlign='left'
 }
 let h=Math.min(156,665/Math.max(lines.length,1))
 if(title!=='GAME DAY'&&title!=='FINAL SCORE')lines.forEach((l,i)=>{ctx.fillStyle=i%2?'#ffffff0d':'#ffffff1c';ctx.fillRect(50,314+h*i,980,h-4);paint(l,78,314+h*(i+.65),Math.min(h*.5,66))})
 paint('RinkRank.net   /   '+date(index.today)+'   /   '+esc(index.season),62,1030,32,'#e5eeff')
 $('#download').href=c.toDataURL();cardData={text:title+' · '+subtitle+'\n'+lines.join('\n')+'\nhttps://rinkrank.net/#'+caption,c}
}
function shareCard(t,kind,id){
 if(kind==='sharegame'){
 const g=gameById(t.div,+id),done=g.hs!=null
 drawCard(done?'FINAL SCORE':'GAME DAY',t.div.toUpperCase()+' · '+(done?date(g.d):when(g)),[short(get(t,g.a)),done?g.as+' – '+g.hs:'at',short(get(t,g.h)),...(!done?[g.g===1024234?'Confirm rink with manager':g.ar||'Rink TBD']:[])],t.div+'-game-'+g.g)
 }else if(kind==='sharerank')drawCard('POWER RANKINGS',t.c+' · Top 10',rankList(t).slice(0,10).map((x,i)=>(i+1)+'   '+short(x)+'     '+x.net.toFixed(2)),t.div+'-rankings')
 else if(kind==='sharetable')drawCard('STANDINGS',label(t)+(t.group.rows.length>10?' · Top 10':''),t.group.rows.slice(0,10).map(r=>r.rk+'   '+short(get(t,r.id))+'     '+r.pts+' pts'),t.div+'-leagues')
 else if(kind==='streak')drawCard('WINNING STREAK',short(t)+' · '+t.c,[streakCount(t)+' consecutive wins',...t.log.slice(-4).filter(g=>g.r==='W').slice(-streakCount(t)).map(g=>date(g.d)+'  '+g.gf+'–'+g.ga+' vs '+short(get(t,g.o)))],url(t))
 else if(kind==='weekcard')drawCard('WEEK IN REVIEW',short(t)+' · '+t.c,week(t).map(g=>date(g.d)+'  '+g.r+' '+g.gf+'–'+g.ga+' vs '+short(get(t,g.o))),url(t))
 else drawCard(short(t),label(t),['League record   '+rec(t),...(t.row?[ordinal(t.row.rk)+' place   ·   '+t.row.pts+' pts']:[]),'Last five   '+t.log.slice(-5).map(g=>g.r).join('  ')],url(t))
}
const streakCount=t=>t.log.map(g=>g.r).join('').match(/W+$/)?.[0].length||0
const week=t=>t.log.filter(g=>new Date(g.d)<=new Date(index.today)&&new Date(index.today)-new Date(g.d)<7*864e5).slice(-8)
function menu(){
 const d=selected.div
 dialog('<h2 class="gap">Explore more</h2><div class="menu">'+btn('mode',document.documentElement.hasAttribute('data-night')?'Light mode':'Dark mode')+btn('alerts','Score alerts')+btn('install','Add to Home Screen')+classic(d+'-week','This week')+classic(d+'-leagues','League projections')+classic(d+'-record','Forecast accuracy')+classic('clubs','Associations')+classic('method','How ratings work')+'</div><p class="sub mt">Detailed reports open the current RinkRank site. Favourites are saved on this device in this preview.</p>')
}
const alertsOn=()=>save('rr-alerts')==='1'
function alertPanel(){
 dialog('<h2 class="gap">Score alerts</h2><p>Get a notice when a new final or correction appears for a followed team. This preview checks every 15 minutes while the page is open. Scores update nightly.</p><p class="sub gap">No email or account required. Closing this page stops checks. Your browser may pause background tabs.</p>'+(!starList().length?'<p>Follow a team first.</p>':'')+(alertsOn()||starList().length?btn('notify',alertsOn()?'Turn alerts off':'Enable alerts','action'):'')+ (alertsOn()?btn('check','Check now','link'):''))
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
 if(m&&db[m[1]]){
 if(m[2]==='team'){view='team';selected=teams[m[1]+':'+m[3]]||selected}
 else{focusGame=gameById(m[1],+m[3]);view='game'
 if(focusGame)selected=teams[m[1]+':'+([focusGame.h,focusGame.a].includes(+m[4])?m[4]:focusGame.h)]||selected}
 }else if(h==='home'&&starList().length)selected=teams[starList().includes(save('rr-current'))?save('rr-current'):starList()[0]]
 else if(!tabs[h]&&h!=='simulate'){
 if(/^(u\d+-(results|home|rankings|week|games|leagues|record|match|game|team)(-\d+)*|method|clubs)$/.test(h)){location.replace('https://rinkrank.net/#'+h);return}
 view='home'
 }
 const t=selected
 save('rr-current',key(t))
 if(view!=='simulate')scenario={}
 if(view==='team'||view==='home'){filter='flight';scoreTab='final'}
 const active=({team:'home',game:'scores',simulate:'standings'})[view]||view
 $('#nav').innerHTML=Object.entries(tabs).map(([k,s])=>`<a href="#${k}" ${active===k?'aria-current="page"':''}>${icon(k)}${s}</a>`).join('')
 document.title='RinkRank · '+(view==='team'?short(t):tabs[active])
 if(view==='home'&&!starList().length)app.innerHTML=findUI(true)
 else if(view==='search')app.innerHTML=findUI(false)
 else if(view==='scores')app.innerHTML=scores(t)
 else if(view==='standings')app.innerHTML=heading('PCAHA league','Standings')+filters(t)+table(t)+outlook(t)
 else if(view==='simulate')app.innerHTML=simulator(t)
 else if(view==='rankings')app.innerHTML=rankings(t)
 else if(view==='game')app.innerHTML=focusGame?matchup(t,focusGame):panel('This game is unavailable. '+link('scores','Back to scores'))
 else app.innerHTML=dashboard(t)
 if($('#favorites .on'))$('#favorites').scrollLeft=Math.max(0,$('#favorites .on').offsetLeft-55)
}
addEventListener('hashchange',()=>{modal.close();render();scrollTo(0,0)})
$('#more').onclick=menu
document.addEventListener('input',e=>{if(e.target.id==='query'){searchText=e.target.value;$('#matches').innerHTML=searchResults()}})
document.addEventListener('change',e=>{
 const el=e.target, v=el.value
 if(el.dataset.pick||el.dataset.bonus){
 scenario[el.dataset.pick||el.dataset.bonus]=el.dataset.pick?v:el.checked
 $('#model').innerHTML=simulate(selected);return}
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
 if(a==='star'){
 let list=starList(),on=list.includes(v)
 save('rr-stars',JSON.stringify(on?list.filter(x=>x!==v):[v,...list]))
 if(alertsOn())baseline()
 if(!on){searchText='';save('rr-current',v);selected=teams[v];location.hash=url(teams[v])}
 render();toast(on?'Removed from My Teams':'Saved to My Teams on this device')
 }else if(a==='div'){searchDiv=v;render()}
 else if(a==='allgames'){filter='team';scoreTab='final';location.hash='scores'}
 else if(a==='scope'){filter=v;render()}
 else if(a==='scoretab'){scoreTab=v;render()}
 else if(a==='reset'){scenario={};render()}
 else if(a==='mode'){const on=!document.documentElement.hasAttribute('data-night');mode(on);save('rr-night',on?'1':'0');modal.close()}
 else if(a==='alerts')alertPanel()
 else if(a==='check'){modal.close();checkUpdates(true)}
 else if(a==='notify'){
 if(alertsOn()){save('rr-alerts','0');save('rr-seen','{}');modal.close();toast('Alerts disabled');return}
 let granted=false
 try{if('Notification' in window)granted=await Notification.requestPermission()==='granted'}catch{}
 if(granted&&navigator.serviceWorker)try{await navigator.serviceWorker.register('/family-worker.js')}catch{}
 baseline();save('rr-alerts','1');modal.close();toast(granted?'Score alerts enabled while open':'Browser notifications unavailable. In-page alerts enabled.')
 }
 else if(a==='install')dialog('<h2 class="gap">Keep RinkRank handy</h2><p>On iPhone, open the site in Safari, tap Share and choose Add to Home Screen.</p><p class="gap">On Android, open the browser menu and choose Add to Home screen or Install app.</p><small>This saves the preview address. No account needed.</small>')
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
 else if(['sharegame','shareteam','sharetable','sharerank','weekcard','streak'].includes(a))shareCard(t,a,v)
 else if(a==='copy'){try{await navigator.clipboard.writeText(cardData.text);b.textContent='Copied'}catch{inside.append(document.createTextNode(cardData.text))}}
 else if(a==='sendcard'){
 cardData.c.toBlob(async blob=>{const files=[new File([blob],'RinkRank.png',{type:'image/png'})]
 try{if(navigator.canShare?.({files}))await navigator.share({files,text:cardData.text});else if(navigator.share)await navigator.share({text:cardData.text});else $('#download').click()}catch(err){if(err.name!=='AbortError')$('#download').click()}})
 }
})
let startX
app.addEventListener('touchstart',e=>{startX=e.target.closest('#swipe')?e.touches[0]:null},{passive:true})
app.addEventListener('touchend',e=>{if(!startX)return;let dx=e.changedTouches[0].clientX-startX.clientX,dy=e.changedTouches[0].clientY-startX.clientY,list=starList(),i=list.indexOf(key(selected))
 if(i>=0&&list.length>1&&Math.abs(dx)>Math.max(70,2*Math.abs(dy)))location.hash=url(teams[list[(i+(dx<0?1:-1)+list.length)%list.length]])},{passive:true})
async function request(d){const path=(location.hostname.endsWith('.netlify.app')?'/family-data/':'/data/')+d+'.json'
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
 selected=teams[save('rr-current')]||teams[starList()[0]]||teams['u13:178148']||Object.values(teams)[0]
 $('#stamp').textContent='Updated '+new Date(index.dataUpdated).toLocaleString('en-CA',{timeZone:tz,month:'short',day:'numeric',hour:'numeric',minute:'2-digit'})+' Pacific'
 render();setInterval(()=>checkUpdates(),900000)
}
init().catch(err=>{console.error(err);app.innerHTML=panel('<h2>Unable to load this view</h2><p>Refresh or visit <a href="https://rinkrank.net/">RinkRank</a>.</p>')})
