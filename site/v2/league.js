'use strict';
window.leagueStats = (() => {
  const coverage = b => b.covered+' of '+b.played+' league games · through '+b.through;
  const threats = b => b.top ? ' '+b.top.map(n=>'#'+n).join(' and ')+' '+(b.top.length===1?'scored':'combined for')+' '+b.share+'% of the goals.' : '';
  function scout(b, us) {
    if (!b?.covered) return '';
    const diff = us?.covered ? Math.round((b.pim-us.pim)*10)/10 : 0;
    return '<div class="ls-note"><strong>Opponent tendencies</strong><p>On average, '+b.depth+
      ' different jerseys score per game.'+threats(b)+'</p><p>They average '+b.pim+
      ' penalty minutes per game'+(diff?', '+Math.abs(diff)+(diff>0?' more':' fewer')+' than your team':'')+
      '.</p><small>'+coverage(b)+'</small></div>';
  }
  function team(b) {
    if (!b?.covered) return '<section class="card"><h2>Leaders &amp; Team Insights</h2><p>Waiting for verified league game sheets.</p></section>';
    const rows=b.rows;
    const table = list => '<table aria-label="League scoring leaders"><thead><tr>'+
      ['#','GP','G','A','PTS','PIM'].map(k=>'<th scope="col">'+k+'</th>').join('')+
      '</tr></thead><tbody>'+list.map(row=>'<tr>'+row.map((v,i)=>'<td>'+(i?'':'#')+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
    return '<section class="card ls"><div class="kicker">League only</div><h2>Team Insights</h2>'+
      '<div class="ls-metrics">'+[[b.depth,'Scorers / game'],[b.pim,'PIM / game'],[rows.filter(r=>r[2]).length,'Scoring jerseys']].map(([v,k])=>'<div><b>'+v+'</b>'+k+'</div>').join('')+'</div>'+
      '<p>'+threats(b)+'</p><small>'+coverage(b)+'</small><h2 class="mt">Leaders</h2>'+
      (rows.length?table(rows.slice(0,5))+(rows.length>5?'<details><summary>Show '+(rows.length-5)+' more</summary>'+table(rows.slice(5))+'</details>':''):'<p>No points or penalties recorded.</p>')+
      '<small>Ranked by points, then goals. GP counts sheet appearances. PIM means penalty minutes. Shared numbers combine totals.</small></section>';
  }
  return {team,scout};
})();
const leagueMount = document.getElementById('league-stats');
if (leagueMount) {
  const {team,opponent,label} = JSON.parse(leagueMount.dataset.stats);
  leagueMount.innerHTML = window.leagueStats.team(team);
  if (opponent?.covered) {
    const title = document.createElement('h2');
    title.textContent = 'Scouting '+label;
    leagueMount.append(title);
    leagueMount.insertAdjacentHTML('beforeend',window.leagueStats.scout(opponent,team));
  }
}

// Keep the signup visible and load the sample only when requested.
document.addEventListener('click', event => {
  const link = event.target.closest('a.mail-preview');
  if (!link || event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey ||
      event.shiftKey || !window.HTMLDialogElement) return;
  event.preventDefault();
  const box = document.createElement('dialog');
  box.className = 'email-sample';
  box.setAttribute('aria-label','Monday email preview');
  box.innerHTML = '<div class="mail-head"><strong>Monday email preview</strong><button type="button" autofocus>Close ×</button></div><iframe title="Team email sample"></iframe>';
  box.querySelector('iframe').src = link.href;
  box.querySelector('button').onclick = () => box.close();
  box.onclose = () => { box.remove(); link.focus({preventScroll:true}); };
  document.body.append(box);
  box.showModal();
});
