"""League-only parent briefing shared by the dashboard, team directory and digest."""
from datetime import date
from html import escape
from share import short


def league(D, g):
    return D['schedules'].get(str(g['s']), {}).get('t') == 'League'


def scout(opponent, cutoff):
    games = sorted((x for x in opponent['log'] if x['k']=='League' and x['d'] < cutoff), key=lambda x:x['d'])
    recent = games[-5:]
    n = len(recent)
    if n < 3:
        return 'Too few league finals to judge recent form.'
    record = '–'.join(str(sum(x['r']==r for x in recent)) for r in 'WLT')
    strong = sum(x['gf'] >= 4 for x in recent)
    tight = sum(x['ga'] <= 2 for x in recent)
    open_games = sum(x['ga'] >= 4 for x in recent)
    quiet = sum(x['gf'] <= 2 for x in recent)
    text = [f'{record} over their last {n} league games.']
    if strong >= 3:
        text.append(f'They scored four or more in {strong} of {n}.')
    elif tight >= 3:
        text.append(f'They held opponents to two or fewer in {tight} of {n}.')
    if open_games >= 2:
        text.append(f'They gave up at least four in {open_games} of {n}.')
    elif quiet >= 2:
        text.append(f'They scored two or fewer in {quiet} of {n}.')
    if len(text)==1:
        text.append(f"They scored {sum(x['gf'] for x in recent)} and allowed {sum(x['ga'] for x in recent)}.")
    if len(games)>=10:
        change = [(sum(x[k] for x in recent)-sum(x[k] for x in games[-10:-5]))/5 for k in ('gf','ga')]
        i = int(abs(change[1]) > abs(change[0]))
        delta = change[i]
        if abs(delta)>=0.4:
            text.append(f"Compared with the previous five, they {'allowed' if i else 'scored'} {abs(delta):.1f} {'more' if delta>0 else 'fewer'} goals per game.")
    return ' '.join(text)


def briefing(D,t,day):
    tid=t['id']
    def involved(g):
        return tid in (g['h'],g['a']) and league(D,g)
    games=sorted((g for g in D['upcoming'] if involved(g) and g['d']>=day),key=lambda g:(g['d'],g.get('st') or ''))
    result={}
    def other(g):
        return D['teams'][str(g['a'] if g['h']==tid else g['h'])]
    def win(g):
        return g['ph'] if g['h']==tid else g['pa']
    if games:
        first=games[0]
        result['next']=f"{short(other(first))} · {scout(other(first), day)}"
        avg=sum(map(win,games))/len(games)
        text=f"Average win chance across {len(games)} listed league {'games' if len(games)!=1 else 'game'} is {avg:.0f}%."
        def label(g):
            return f"{short(other(g))} on {date.fromisoformat(g['d']).strftime('%b %-d')} ({win(g):g}% to win)"
        best,worst=max(games,key=win),min(games,key=win)
        if win(best)!=win(worst):
            text+=f' Best chance against {label(best)}. Toughest test against {label(worst)}.'
        else:
            text+=f' Next up against {label(first)}.'
        result['schedule']=text
    picks=[g for g in D['track'] if involved(g) and g['src']=='p']
    decisions=[g for g in picks if g['ph']!=g['pa'] and g['hs']!=g['as']]
    n=len(decisions)
    hits=sum((g['ph']>g['pa'])==(g['hs']>g['as']) for g in decisions)
    text=(f"RinkRank picked the winner in {hits} of {n} league games involving {short(t)} ({hits/n:.0%})." if n else 'No published league picks with a clear winner to grade yet.')
    if len(picks)>n:
        text+=f' Excluded {len(picks)-n} tied results or even picks.'
    if 0<n<10:
        text+=' Small sample so far.'
    result['record']=text
    return result


def sections(info):
    for key,title in [('next','Opponent scouting'),('schedule','Schedule difficulty'),('record','Published predictions')]:
        if key in info:
            yield title,escape(info[key])
