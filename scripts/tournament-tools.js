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
  if(!upcoming.length)return
  const {ratings,tie}=await fetch('/tournament-ratings.json').then(r=>r.json())
  const lookup=n=>ratings[n.toUpperCase().replace(/ \(\d+\) (?=U\d)/g,'').replace(/[^A-Z0-9]/g,'')]
  let count=0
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
    target.append(p);count++
  }
  if(count){
    const note=document.createElement('p')
    note.textContent='Forecasts use neutral ice and at least five league games for each team in the same category. Away is listed first. Ties are at the end of regulation.'
    document.querySelector('#daily').prepend(note)
    const expire=()=>document.querySelectorAll('.projection').forEach(p=>{if(p.dataset.start<=clock.format(new Date()))p.remove()})
    expire();setInterval(expire,30000)
  }
}
