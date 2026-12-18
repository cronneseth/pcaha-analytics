"""Static, script-free team embeds. Only the configurator runs JavaScript."""
from html import escape as e
from crests import badge
from share import short
from discovery import a

MODES = {'scores':'Latest scores','schedule':'Upcoming games','standings':'Flight standings',
         'rank':'Power ranking','week':'Weekly recap'}


def publish(site):
    root=site.pub/'embed'
    root.mkdir(exist_ok=True)
    choices=[]
    for tid,t in sorted(site.teams.items(),key=lambda item:item[1]['n']):
        path=site.links[tid]
        choices.append(f'<option value="{tid}">{e(t["n"])}</option>')
        games=site.by_team[tid]
        done=sorted((g for g in games if 'hs' in g),key=lambda g:g['d'],reverse=True)
        future=sorted((g for g in games if 'hs' not in g and not g.get('pending')),key=lambda g:g['d'])
        rows=site.tables.get(tid,[])
        group=site.groups[tid]
        standings=''
        if rows:
            standings=a(*group[0])+'<table><thead><tr><th>Team</th><th>GP</th><th>SP</th><th>Pts</th></tr></thead><tbody>'
            for r in rows:
                standings+=f'<tr class="{"us" if r["id"]==tid else ""}"><td>{site.team(r["id"])}</td><td>{r["gp"]}</td><td>{r.get("sp") if r.get("sp") is not None else "–"}</td><td>{r["pts"]}</td></tr>'
            standings+='</tbody></table>'
        reports=site.reports[t['divId']]
        week=[g for g in done if site.week_start<=g['d']<=site.today]
        parts=dict(scores=''.join(site.scorecard(g) for g in done[:3]),
                   schedule=''.join(site.scorecard(g) for g in future[:3]),
                   standings=standings,
                   rank=(f'<strong>#{t["rank"]} of {t["of"]}</strong> · {e(t["c"])}' if t.get('rank') else '')+
                        f'<p>League record · {t["w"]}–{t["l"]}–{t["t"]}</p>'+a(t.get('_cat_url','/teams/'),'See category rankings'),
                   week=f'<p>Since Monday, {site.week_start} · {len(week)} league finals</p>'+
                        ''.join(site.scorecard(g) for g in week)+''.join(reports[:1]))
        blocks=''.join(f'<section id="{key}"><h2>{label}</h2>{parts[key] or "No entries available yet."}</section>' for key,label in MODES.items())
        (root/f'{tid}.html').write_text(f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8">
<meta name="robots" content="noindex"><meta name="viewport" content="width=device-width,initial-scale=1">
<base target="_blank"><title>{e(t["n"])} | RinkRank</title>
<link rel="stylesheet" href="/v2/family.css"><link rel="stylesheet" href="/scoreboard.css">
<style>body{{padding:10px}}section{{display:none}}section:target,body:not(:has(:target)) #scores{{display:block}}
h2,p,.rr-score{{margin:10px 0}}strong{{font-size:26px}}.us{{background:var(--pale)}}td,th{{padding:7px 3px;overflow-wrap:anywhere}}small{{margin:8px 0}}</style>
</head><body><a href="{path}">{badge(t,36)}{e(t['n'])}</a>{blocks}<small>Feed updated {e(site.stamp)}</small>
<a rel="nofollow noopener" href="/">Powered by RinkRank</a></body></html>''')
    modes=''.join(f'<option value="{key}">{label}</option>' for key,label in MODES.items())
    body=f'''<div class="grid"><div class="panel card"><h2>Choose your widget</h2>
    <label>Team<select id="embed-team">{''.join(choices)}</select></label>
    <label>Show<select id="embed-mode">{modes}</select></label>
    <label>Paste this into an HTML block on your website<textarea id="embed-code" rows="7" readonly></textarea></label>
    <button class="action" id="embed-copy">Copy embed code</button><p role="status" id="embed-status"></p>
    <p>Widgets refresh when the host page reloads after a RinkRank update. Links open the full report in a new tab. For long flight tables, increase the iframe height.</p></div>
    <div><h2>Preview</h2><iframe title="RinkRank widget preview" id="embed-preview" height="530" referrerpolicy="no-referrer"></iframe></div></div>
    <style>main label{{display:block;margin:18px 0}}main select,textarea,iframe{{display:block;width:100%;max-width:100%;margin-top:8px;padding:8px;border:1px solid var(--line);border-radius:12px}}iframe{{padding:0}}.grid>*{{min-width:0}}</style>
    <script src="/widgets.js" defer></script>'''
    site.emit('/widgets/','Free minor hockey widgets','Add a team’s league scores, upcoming games, standings, ranking or weekly recap to your website.',body)
