(() => {
  const byId = id => document.getElementById('embed-'+id);
  const team = byId('team'), mode = byId('mode'), code = byId('code');
  const status = byId('status'), frame = byId('preview');
  function refresh(){
    const path = '/embed/'+team.value+'.html#'+mode.value;
    frame.src = path;
    const tag = document.createElement('iframe');
    tag.src = 'https://rinkrank.net'+path;
    tag.title = team.selectedOptions[0].text+' · '+mode.selectedOptions[0].text;
    tag.loading = 'lazy';
    tag.referrerPolicy = 'no-referrer';
    tag.style.cssText = 'width:100%;height:530px;border:0';
    code.value = tag.outerHTML;
    status.textContent = '';
  }
  const id = location.hash.slice(1);
  if ([...team.options].some(o=>o.value===id)) team.value=id;
  team.onchange = mode.onchange = refresh;
  byId('copy').onclick = async () => {
    try { await navigator.clipboard.writeText(code.value); status.textContent='Embed code copied.'; }
    catch {code.focus(); code.select(); status.textContent='Use Copy to copy the selected code.';}
  };
  refresh();
})();
