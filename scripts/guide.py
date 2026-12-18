"""Parent-facing reference. Review the rulebook references at season rollover."""

TOPICS = [
('team', 'Find the right team', """
<p>Start with the <a href="/associations/">club crest and association name</a>, then match the age group and team code on your schedule. Two teams in neighbouring communities can both be called U13 A2.</p>
<h3>How to read “Vancouver Thunderbird U13 A2”</h3>
<ul><li><b>Vancouver Thunderbird</b> identifies the club. Check the full name, especially when a city has more than one association.</li>
<li><b>U13</b> identifies the age division. For registration, confirm eligibility by birth year with your association.</li>
<li><b>A2</b> identifies the team within the program. The 2 does not tell you which flight it plays in.</li></ul>
<p>House usually refers to recreational hockey, often labelled C. Rep usually means selected competitive teams, often labelled A. Programs such as Select and AA have their own labels. Use the listing on your schedule when searching.</p>
<p><a href="/teams/">Browse all teams →</a></p>"""),
('flight', 'Leagues, flights and placement', """
<p>A division can have too many teams for everyone to play one another. A league may split them by geography or competitive level. A flight is one of those groups. Colour names can repeat in different leagues.</p>
<p class="rr-example"><b>Which table matters?</b> If your schedule says U13 A League, Flight 3, look up that full label. The U13 A power rankings compare a wider group. A team can be third in its flight and 25th in the wider rankings.</p>
<h3>Why is a game missing from the record?</h3>
<p>Placement games help sort teams into groups. Exhibitions and tournaments can have separate schedules and rules. RinkRank’s league record, weekly results and league game pages exclude those games. Check the game type before reporting a missing score.</p>
<p><a href="/standings/">Browse league and flight tables →</a></p>"""),
('table', 'Read the standings', """
<p>Read across a row from games played to total points. Check the games-played column before comparing two teams that are close.</p>
<table><caption>Illustrative league table</caption><thead><tr><th>Team</th><th>GP</th><th>W–L–T</th><th>SP</th><th>Pts</th></tr></thead>
<tbody><tr><td>Blue</td><td>10</td><td>5–3–2</td><td>8</td><td>20</td></tr>
<tr><td>Gold</td><td>10</td><td>6–3–1</td><td>5</td><td>18</td></tr></tbody></table>
<p>Blue has one fewer win, one extra tie and three more sportsmanship points. Together those differences put Blue two points ahead.</p>
<p><b>GP</b> counts games played. <b>W–L–T</b> lists wins, losses and ties in that order. <b>SP</b> is the number of sportsmanship points awarded. <b>Pts</b> already includes SP where applicable. A dash means the value is unavailable.</p>
<p><b>Games in hand</b> means a team has played fewer games than another. If Blue has played ten and Red has played eight, Red has two games in hand. Those are opportunities to earn points, not points already earned.</p>"""),
('calculator', 'Calculate league points', """
<p>Try the Blue example above, then enter your own team’s league record. Under the standard PCAHA league formula a win earns two points, a tie earns one and a loss earns zero. Add the SP awards from the official table.</p>
<div class="rr-calc">
<label>Wins<input type="number" min="0" max="999" step="1" value="5"></label>
<label>Losses<input type="number" min="0" max="999" step="1" value="3"></label>
<label>Ties<input type="number" min="0" max="999" step="1" value="2"></label>
<label>SP earned<input type="number" min="0" max="999" step="1" value="8"></label>
</div>
<p class="rr-example"><output aria-live="polite" id="rr-total">10 games · 2 × 5 + 2 + 8 = 20 points</output></p>
<noscript>Multiply wins by two, then add ties and SP.</noscript>
<p>Use the published standings for official totals, including any adjustments. <a href="https://games.pcaha.ca/standings">Check PCAHA standings ↗</a></p>
<script>
(() => {
 const inputs = [...document.querySelectorAll('.rr-calc input')];
 const out = document.getElementById('rr-total');
 function update(){
   const [w,l,t,sp] = inputs.map(i=>i.valueAsNumber);
   const gp = w+l+t;
   out.textContent = inputs.some(i=>!i.validity.valid || !Number.isInteger(i.valueAsNumber))
     ? 'Enter a whole number from 0 to 999 in each box.'
     : sp>gp ? 'SP cannot exceed the number of games played.'
     : gp+' games · 2 × '+w+' + '+t+' + '+sp+' = '+(2*w+t+sp)+' points';
 }
 inputs.forEach(i=>i.addEventListener('input',update));
 update();
})();
</script>"""),
('sportsmanship', 'When does a team earn SP?', """
<p>In a qualifying PCAHA league game, each team can earn one extra point for discipline, even in a loss. The team must stay within its penalty-minute limit and avoid disqualifying penalties.</p>
<table><caption>2026–27 PCAHA team limits per game</caption>
<thead><tr><th>Division or format</th><th>Maximum PIM</th></tr></thead>
<tbody><tr><td>U11</td><td>6</td></tr><tr><td>U13</td><td>8</td></tr>
<tr><td>U15 without / with body checking</td><td>10 / 16</td></tr>
<tr><td>U18 without / with body checking</td><td>12 / 18</td></tr>
<tr><td>U21 without / with body checking</td><td>12 / 20</td></tr></tbody></table>
<p>Major, misconduct, game misconduct, gross misconduct and match penalties disqualify the team under Section M. The table uses team penalty minutes, not the number of penalties. For a category not listed here, including U17, confirm the applicable rule with the league.</p>
<p class="rr-example"><b>U13 example.</b> Four ordinary two-minute penalties total eight minutes. With no disqualifying penalty, the team is within the limit. A fifth two-minute penalty puts it above the limit.</p>
<p><a href="https://pcaha.ca/wp-content/uploads/2026/09/2026-2027-PCAHA-Rulebook.pdf#page=115">PCAHA rulebook · Section M, printed page 113 ↗</a></p>"""),
('ties', 'Tiebreakers and playoffs', """
<p>When teams finish level on points, Section M first compares wins, then fewer losses. If teams remain tied, their results against one another matter. Later criteria include the share of goals scored in those meetings and goals allowed. See the full sequence before deciding which team advances.</p>
<p class="rr-example"><b>Example.</b> Two teams have 20 points. One has seven wins and the other has six. Under the standard first tiebreaker, the seven-win team ranks higher, even if the other team won their last meeting.</p>
<h3>Does a top-half projection mean we qualify?</h3>
<p>No. Check the playoff format for your division and season. Find the number of berths, which standings determine seeding and whether the next stage is a series or round robin. Some playoff rounds do not use SP.</p>
<p><a href="https://pcaha.ca/rule-book/">PCAHA rules and playoff provisions · Sections M and N ↗</a></p>"""),
('forecast', 'Read a matchup forecast', """
<p>RinkRank estimates the chances of three outcomes. Check which team is home before interpreting the first number.</p>
<div class="rr-example"><b>Example forecast</b><span class="rr-bars" aria-hidden="true"><i style="flex:55"></i><i style="flex:12"></i><i style="flex:33"></i></span>Home 55% · Tie 12% · Away 33%</div>
<p>The home team is favoured, but a tie or away win still accounts for 45% of the model’s probability. Even a strong favourite will sometimes lose.</p>
<p><b>Expected goals</b> describe average scoring over many games like this one. A forecast of 3.6 to 2.8 is not a prediction of the exact final score.</p>
<p>Check the sample size. Early results, a new flight or a short schedule can leave little evidence about how two teams compare. RinkRank cannot know who will dress or start in goal.</p>
<p><a href="/accuracy/">See how published predictions have performed →</a></p>"""),
('ratings', 'Rankings and remaining schedule', """
<p>Standings measure points earned. Power rankings estimate strength using scoring, defence and the opponents faced. A team can move in the rankings even on a weekend off when results change how strong its past opponents look.</p>
<p><b>Strength of schedule</b> describes the opponents on a team’s schedule. Compare remaining difficulty alongside games left. One difficult opponent has a much bigger influence when only two games remain.</p>
<p><b>Projected points</b> average many possible finishes. A projected 26.4 points describes the average across those scenarios. A team cannot actually earn four tenths of a point.</p>
<p>When trying a what-if scenario, check which other teams still play each other. A win can improve your projected finish without moving you up immediately.</p>
<p><a href="/about/">How RinkRank builds its ratings →</a></p>"""),
('stats', 'Goals, special teams and leaders', """
<details open><summary>GF, GA and goal difference</summary><p>GF is goals scored and GA is goals allowed. A team with 28 GF and 22 GA has a goal difference of +6. That simple subtraction differs from the goal percentage used in certain tiebreaks.</p></details>
<details><summary>Power play and penalty kill</summary><p>A power play is a manpower advantage caused by a penalty. The other team is on the penalty kill. Two power-play goals in ten recorded opportunities is 20%. Check the number of opportunities alongside the percentage.</p></details>
<details><summary>Scoring points versus standings points</summary><p>One goal and two assists give a skater three scoring points. Those points are separate from what the team earns in the standings.</p></details>
<details><summary>Why do Leaders and the league record cover different totals?</summary><p>A final score can arrive before detailed scoring events. Check how many verified league games are covered. Sweater numbers can change or be shared, so totals by number are approximate and should not be used to identify children.</p></details>
<details><summary>What does PIM mean?</summary><p>Penalty minutes. A team’s total affects its eligibility for SP. A single penalty can carry more than two minutes, and some kinds of penalties affect eligibility independently of the total.</p></details>"""),
('gameday', 'Game day and follow-up', """
<h3>Before leaving home</h3><ul><li>Confirm puck drop and the required arrival time with your team.</li><li>Check the facility, ice surface and any schedule change. One complex can have several rinks.</li><li>Use the matchup page to compare recent results and earlier meetings.</li></ul>
<h3>After the game</h3><p>“Awaiting final score” means the scheduled start has passed and the feed has no final yet. It does not mean the game ended 0–0. Allow time for the result to be posted.</p>
<p>If a score looks wrong, check the date, home team, opponent and league on <a href="https://games.pcaha.ca/">PCAHA</a>. Ask your team manager or association to raise an official correction. Avoid sharing game sheets or personal details in public groups.</p>
<h3>Follow the week</h3><p>Choose a team in the <a href="/teams/">directory</a>, open its Monday email preview and enter your address if you want to subscribe. Confirm the email in your inbox. For the bigger picture, browse <a href="/weekly/">weekly league reports</a>.</p>""")
]


TOPICS += [
('team-levels','What do A1, A2 and A3 mean?', '''
<p>The letter and number help identify a team within an association and age division. For example, a club might enter three U13 Rep teams as A1, A2 and A3. A different club might enter just one.</p>
<h3>Does A2 mean Flight 2?</h3><p>No. Team names can stay the same when the league moves teams into new flights. Compare the league and flight on the current schedule, then check opponents and dates. The team number alone cannot tell you who will finish higher.</p>
<p>For tryout criteria, ask your local <a href="/associations/">association</a>. For actual results, open the <a href="/standings/">flight standings</a>.</p>'''),
('placement','Why are placement scores missing?', '''
<p>Placement results help organizers group teams before regular league play. Parents can see a real final on the association calendar while the league table still shows zero games.</p>
<p>Suppose a team wins three placement games and then loses its league opener. Its league record is 0–1–0. Filtering by date alone would give the wrong answer. RinkRank checks the schedule type when building weekly league reports.</p>
<p>Check the competition name and game type on <a href="https://games.pcaha.ca/">PCAHA</a>. If a league final is still missing after the next refresh, check with your team manager.</p>'''),
('power-play','What is a good power-play percentage?', '''
<p>Look at comparable teams in the same age group and competition. There is no single useful target across all ages, levels and sample sizes.</p>
<p>Two goals in five opportunities is 40%. Two in ten is 20%. The second team has the same number of power-play goals, but twice as many opportunities. A team with no recorded opportunities has no measurable percentage.</p>
<p>Ask how many game sheets are represented, whether opportunities are consistently recorded, and how opponent strength varies. Avoid drawing conclusions about an individual player from a team rate. <a href="/guide/stats/">More scoring terms</a>.</p>''')
]


def guide():
    nav = ''.join(f'<a href="/guide/{key}/"><b>{i:02}</b>{title}</a>'
                  for i,(key,title,_) in enumerate(TOPICS,1))
    sections = ''.join(f'<section class="panel card rr-read"><h2 id="{key}">{title}</h2>{body}'
                       '<p><a href="#topics">Back to topics ↑</a></p></section>'
                       for key,title,body in TOPICS)
    return ('<h2 id="topics">Choose a topic</h2><div class="rr-guide">' + nav + '</div>'
            '<p class="note">Independent guide · League rule examples use the '
            '<a href="https://pcaha.ca/rule-book/">2026–27 PCAHA rulebook</a>. '
            'Check current division notices for exceptions.</p>' + sections)
