
// Association badges for visiting teams, even without a league profile.
;(() => {
  if (!document.querySelector('#daily')) return
  const normalize = text => text.toUpperCase().replace(/[.']/g,'').replace(/[-–\s]+/g,' ').trim()
  function association(text) {
    const name=normalize(text)
    if (!name || /\/|\b(TBD|TBA|WINNER|LOSER)\b/.test(name)) return ''
    return name.replace(/\s+\(\d+\)(?=\s|$)/g,'').split(/\s+U\d{1,2}(?=\b|[AC]\d)/)[0].replace(/\s+(MHA|IHA|AHA|HA|MINOR HOCKEY ASSOCIATION)$/,'').trim()
  }
  fetch('/association-crests.json').then(r=>{if(!r.ok)throw Error();return r.json()}).then((clubs)=>{
    const process = el => {
      if (el.querySelector('img')) return
      const name=el.textContent.trim()
      const key=association(name)
      if (!key || !Object.hasOwn(clubs,key)) return
      const src=clubs[key]
      if(!/^(?:\/crests\/[a-z0-9-]+\.png$)/.test(src))return
      const img=document.createElement('img')
      img.alt=''
      img.width=img.height=30
      img.style.cssText='object-fit:contain;vertical-align:middle;margin-right:8px;background:white;border-radius:4px'
      img.decoding='async'
      img.src=src
      img.onerror=()=>{img.hidden=true}
      el.prepend(img)
    }
    const selector='.row > p,.row > span,td'
    const apply = node => {
      if (node.nodeType!==1) return
      if (node.matches(selector)) process(node)
      node.querySelectorAll(selector).forEach(process)
    }
    const root=document.querySelector('main')
    apply(root)
    // Live results replace team labels and append additional game cards.
    new MutationObserver(records=>{
      for(const record of records){
        for (const node of record.addedNodes) {
          if (node.nodeType===3 && record.target.matches(selector)) process(record.target)
          else if (node.tagName!=='IMG')apply(node)
        }
      }
    }).observe(root,{childList:true,subtree:true})
  }).catch(()=>{}) // Keep every schedule usable if the optional artwork is unavailable.
})()
