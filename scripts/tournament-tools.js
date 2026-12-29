(() => {
  const key = 'rinkrank.tournaments.2026-27'
  const read = () => {
    try { return new Set(JSON.parse(localStorage.getItem(key) || '[]')) }
    catch { return new Set() }
  }
  const bar = document.querySelector('#saved')
  const counter = document.createElement('a')
  counter.href = '/tournaments/?saved=1'
  bar.append(counter)
  const only = location.pathname === '/tournaments/' && new URLSearchParams(location.search).get('saved') === '1'
  if (only) {
    const reset = document.createElement('a')
    reset.href = '/tournaments/'
    reset.textContent = 'Show all tournaments'
    bar.append(reset)
    document.querySelector('#empty').textContent='No saved tournaments match. Browse all tournaments to save one on this device.'
  }
  const buttons = []
  function refresh() {
    const saved = read()
    counter.textContent = '★ Saved on this device ('+saved.size+')'
    for (const [button,id,card] of buttons) {
      button.textContent = saved.has(id) ? '★ Saved' : '☆ Save'
      button.setAttribute('aria-pressed',String(saved.has(id)))
      if (card) card.dataset.exclude = only && !saved.has(id) ? '1' : ''
    }
    if (only) window.filter()
  }
  function add(target,id,card) {
    const button = document.createElement('button')
    button.className='save'
    button.onclick=()=>{
      const saved=read()
      if(saved.has(id)) saved.delete(id)
      else saved.add(id)
      try { localStorage.setItem(key,JSON.stringify([...saved])) }
      catch { button.textContent='Storage unavailable'; return }
      refresh()
    }
    buttons.push([button,id,card])
    target.prepend(button)
  }
  if(document.querySelector('#daily')) add(bar,location.pathname.split('/')[2])
  for(const card of document.querySelectorAll('article[data-sid]')) add(card,card.dataset.sid,card)
  refresh()
  window.addEventListener('pageshow',refresh)
  window.addEventListener('storage',refresh)
})()

// Only published draws with verified game IDs. Scores use away, home order.
function advanceTeams(g) {
  if (!g?.score || !g.home || !g.away || [g.home,g.away].some(n=>/TBD|winner|loser|^TBA/i.test(n))) return []
  const [a,b]=g.score.map(Number)
  if (!Number.isFinite(a+b) || a===b) return []
  return a>b ? [g.away,g.home] : [g.home,g.away]
}
function drawPlayoffs(area,id,all,drawn,el) {
  const draws={
    '204473':['U13T',5049,5050,5051,5052],
    '204477':['U15T',5049,5050,5051,5052],
    '204580':['U11T',1228,1229,1230,1231],
    '204584':['U11T',1241,1242,1244,1245]
  }
  if (!draws[id]) return
  const [prefix,...nums]=draws[id], ids=nums.map(n=>prefix+n)
  const games=ids.map(k=>all[k])
  if (!games.some(Boolean)) return
  const seeds=id==='204580'||id==='204584'?['1st vs 4th','2nd vs 3rd']:['2nd vs 3rd','1st vs 4th']
  const panel=el('section',''), grid=el('div','','bracket')
  panel.append(el('h2','Playoff bracket'),el('small','Semifinal winners play for gold. Losing teams play for bronze. Projected pairings from reported finals are provisional until confirmed.'))
  const rounds=['Semifinals','Medal games'].map(title=>{
    const col=el('div','');col.append(el('h3',title));grid.append(col);return col
  })
  games.forEach((g,i)=>{
    if (!g) return
    const card=el('article',''),gid=ids[i]
    drawn.add(gid)
    const original=document.getElementById('game-'+gid)
    if(original) original.hidden=true
    rounds[i>>1].append(card)
    card.append(el('strong',['Semifinal 1','Semifinal 2','Gold medal','Bronze medal'][i]),el('div',g.date+' · '+g.time+' · '+gid,'checktime'))
    let names=[g.away,g.home]
    if(i<2 && !g.score && names.every(n=>n==='TBD')) names=seeds[i].split(' vs ')
    if(i>=2 && !g.score && names.every(x=>!x||/^(TBD|TBA)$/i.test(x))){
      names=games.slice(0,2).map((sf,j)=>advanceTeams(sf)[i-2]||('SF '+(j+1)+(i===2?' winner':' loser')))
      card.append(el('small','Provisional · sides unconfirmed'))
    }
    names.forEach((name,j)=>{
      const line=el('div','',advanceTeams(g)[0]===name?'row winner':'row')
      line.append(el('span',name),el('b',g.score?.[j]??''));card.append(line)
    })
    card.append(el('small',g.arena))
    if(i===2 && advanceTeams(g).length)card.append(el('div','Champion · '+advanceTeams(g)[0],'winner'))
    card.id='playoff-'+gid
    card.dataset.game=gid
  })
  panel.append(grid);area.append(panel)
}

// Independent Poisson scores, with the same small-sample adjustment as the league fallback.
function probabilities(x,y,power,tie) {
  let a=Math.exp(-x), b=Math.exp(-y), lessA=0,lessB=0
  const weights=[0,0,0]
  for(let n=0;n<100;n++){
    weights[0]+=a*lessB
    weights[1]+=a*b
    weights[2]+=b*lessA
    lessA+=a;lessB+=b
    a*=x/(n+1);b*=y/(n+1)
  }
  const w=weights.map((v,i)=>Math.pow(v,1/power)*(i===1?tie:1))
  const total=w.reduce((s,n)=>s+n)
  const away=Math.round(100*w[0]/total),home=Math.round(100*w[2]/total)
  return [away,100-away-home,home]
}
async function projections(all) {
  const clock=new Intl.DateTimeFormat('sv-SE',{timeZone:'America/Vancouver',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'})
  const upcoming=[]
  for(const [key,g] of Object.entries(all)){
    const card=document.getElementById('game-'+key)
    const target=card&&!card.hidden?card:[...document.querySelectorAll('[data-game]')].find(c=>c.dataset.game===key)
    if(!target)continue
    const m=/^(\d{1,2}):(\d\d)\s*([AP])M$/i.exec(g.time)
    if(g.score||!m||/TBD|TBA/i.test(g.away+g.home))continue
    const hour=Number(m[1])%12+(/p/i.test(m[3])?12:0)
    const start=g.date+' '+String(hour).padStart(2,'0')+':'+m[2]
    if(start>clock.format(new Date()))upcoming.push({target,g,start})
  }
  if(!upcoming.length)return previewSection(all,[],clock.format(new Date()))
  const {ratings,tie}=await fetch('/tournament-ratings.json').then(r=>r.json())
  const lookup=n=>ratings[n.toUpperCase().replace(/ \(\d+\) (?=U\d)/g,'').replace(/[^A-Z0-9]/g,'')]
  const picks=[]
  for(const {target,g,start} of upcoming){
    const a=lookup(g.away),b=lookup(g.home)
    if(!a||!b||a.id===b.id||a.c!==b.c)continue
    const x=a.off*b.def/a.average,y=b.off*a.def/b.average
    const [away,draw,home]=probabilities(x,y,Math.max(a.power,b.power),tie)
    const p=document.createElement('div')
    p.className='projection'
    p.dataset.start=start
    const bar=document.createElement('div')
    bar.style.background='linear-gradient(90deg,#1458bb '+away+'%,#b9c6db '+away+'% '+(100-home)+'%,#08765d '+(100-home)+'%)'
    p.append('Regulation forecast',bar,'Away '+away+'% · Tie '+draw+'% · Home '+home+'%')
    if(![x,y,away,draw,home].every(Number.isFinite))continue
    target.append(p)
    picks.push({g,target,start,x,y,away,draw,home,total:x+y,gap:Math.abs(away-home)})
  }
  previewSection(all,picks,clock.format(new Date()))
  if(picks.length){
    const note=document.createElement('p')
    note.textContent='Forecasts use neutral ice and at least five league games for each team in the same category. Away is listed first. Ties are at the end of regulation.'
    document.querySelector('#daily').prepend(note)
    let remaining=picks.length
    const expire=()=>{
      const now=clock.format(new Date()),active=picks.filter(r=>r.start>now)
      if(active.length===remaining)return
      remaining=active.length
      document.querySelectorAll('.projection').forEach(p=>{if(p.dataset.start<=now)p.remove()})
      previewSection(all,active,now)
    }
    expire();setInterval(expire,30000)
  }
}

// A single forecast supplies both the game card and the written preview.
const prettyTeam = name => name.replace(/\s+\(\d+\)\s+/g,' ').replace(/\b(?:MHA|IHA)\s+/gi,'')
  .replace(/\b[A-Z]{3,}\b/g,w=>w==='TBD'?w:w[0]+w.slice(1).toLowerCase())
const gameDate = g => new Date(g.date+'T12:00:00Z').toLocaleDateString('en-CA',{timeZone:'UTC',weekday:'short',month:'short',day:'numeric'})+' · '+g.time
function previewSection(all, games, now) {
  const area=document.querySelector('#daily')
  if(!area)return
  const el=(tag,text,cls)=>{const n=document.createElement(tag);n.textContent=text;if(cls)n.className=cls;return n}
  const finals=Object.values(all).filter(g=>g.score&&g.date<=now.slice(0,10))
  const ranked=games.filter(v=>v.start>now).sort((a,b)=>a.gap-b.gap||a.start.localeCompare(b.start))
  const box=el('section','','watch')
  box.id='watch'
  const picks=[]
  if(ranked.length) {
    const first=ranked[0]
    picks.push([first.gap<=10?'Closest call':'Matchup to watch',first])
    const rest=ranked.slice(1).filter(r=>![first.g.away,first.g.home].every(t=>[r.g.away,r.g.home].includes(t)))
    const scoring=rest.filter(r=>r.gap<=25 && r.total>=5).sort((a,b)=>b.total-a.total||a.gap-b.gap)[0]
    if(scoring)picks.push(['Scoring watch',scoring])
    box.append(el('small','RINKRANK  /  TOURNAMENT PREVIEW'),el('h2','Games to watch'))
    const intro=first.gap===0?'Our model gives both teams the same chance of a regulation win.':
      first.gap<=10?'Only '+first.gap+' percentage point'+(first.gap===1?'':'s')+' separate'+(first.gap===1?'s':'')+' the win chances in our closest matchup.':
      'Even in the closest rated game, '+prettyTeam(first.away>first.home?first.g.away:first.g.home)+' has the edge.'
    box.append(el('p',intro+' Based on '+ranked.length+' upcoming game'+(ranked.length===1?'':'s')+' with comparable league ratings.'))
    const grid=el('div','','grid')
    for(const [label,r] of picks){
      const g=r.g,card=el('a','','pick')
      card.href='#'+encodeURIComponent(r.target.id)
      const away=prettyTeam(g.away),home=prettyTeam(g.home)
      const text=r===first?away+' '+r.away+'% · Tie '+r.draw+'% · '+home+' '+r.home+'%':
        'The model projects '+r.total.toFixed(1)+' combined goals. '+prettyTeam(r.x>=r.y?g.away:g.home)+' is projected to score '+Math.max(r.x,r.y).toFixed(1)+' of them.'
      card.append(el('small',label),el('h3',away+' vs '+home),el('p',text),el('strong',gameDate(g)+' →'))
      if(g.arena)card.append(el('div',g.arena,'checktime'))
      grid.append(card)
    }
    box.append(grid)
  }else if(!finals.length){
    const next=Object.values(all).filter(g=>!g.score&&g.date>=now.slice(0,10)&&!/TBD|TBA|unknown/i.test(g.away+g.home)&&/\d:\d\d\s*[AP]M/i.test(g.time)).sort((a,b)=>a.date.localeCompare(b.date))
    if(next.length && next[0].date>now.slice(0,10)){
      const g=next[0]
      box.append(el('small','TOURNAMENT PREVIEW'),el('h2','On the schedule'),el('p',prettyTeam(g.away)+' vs '+prettyTeam(g.home)+' · '+gameDate(g)+(g.arena?' · '+g.arena:'')),el('small','No comparable league forecasts available for the remaining matchups.'))
    }
  }
  if(finals.length){
    const close=finals.filter(g=>Math.abs(g.score[0]-g.score[1])===1).length
    const latest=finals.map(g=>g.date).sort().pop()
    const game=finals.filter(g=>g.date===latest).sort((a,b)=>Math.abs(a.score[0]-a.score[1])-Math.abs(b.score[0]-b.score[1]))[0]
    box.append(el('h2','Results so far'),el('p',finals.length+' reported final'+(finals.length===1?'':'s')+' · '+close+' decided by one goal. On '+latest+', '+prettyTeam(game.away)+' '+game.score[0]+' – '+game.score[1]+' '+prettyTeam(game.home)+'.'))
  }
  document.getElementById('watch')?.remove()
  if(box.childElementCount)area.prepend(box)
}
