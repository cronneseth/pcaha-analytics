"""Local club artwork and RinkRank fallback shields. Source URLs are recorded in club-logos.json."""
import json, hashlib, re, base64, io
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

# Monogram, colourway, feed label. ! means prefix, + matches a PCEHL team.
KEYS = """
AF 2 Abbotsford Female HA
AB 0 Abbotsford MHA
AG 4 Aldergrove MHA
AC 5 Arbutus Club
BF 1 Burnaby Female IHA
BU 6 Burnaby MHA
BW 7 Burnaby Winter Club
CR 8 Capital Region Female MHA
CH 3 Chilliwack MHA
CH 3 Chilliwack MHA Female
CL 1 Cloverdale MHA
CQ 4 Coquitlam MHA
DH 8 DHA -
DF 3 Delta Female
EV 0 !EYH 
HB 5 Hollyburn MHA
HD 1 Hope & District
HY 8 Hydra
LG 9 Langley Girls IHA
LY 6 Langley MHA
MR 8 Meadow Ridge Female MHA
MI 0 Mission MHA
NW 3 NEW Westminster MHA
ND 4 North Delta MHA
NF 2 North Shore Female IHA
NS 1 North Shore Winter Club MHA
NS 1 North Shore Winter Club MHA Female
NV 7 North Vancouver MHA
OS 8 Oceanside -
NT 5 !Pacific Coast AHA Female U15AA North Coast
VS 4 !Pacific Coast AHA Female U15AA North Valley
VH 1 !Pacific Coast AHA Female U15AA South Valley
PC 6 Port Coquitlam MHA
PM 7 Port Moody AHA
RJ 4 Richmond Jets MHA
RR 2 Richmond Ravens
RM 1 Ridge Meadows MHA
RH 1 !Seattle RED Hawks
SE 5 Semiahmoo MHA
SJ 8 !Sjha
SK 0 !Sno-king Jr.
SD 3 South Delta MHA
SQ 7 Squamish MHA
SC 4 Sunshine Coast MHA
SC 4 Sunshine Coast MHA Female
SF 9 Surrey Female HA
SU 6 Surrey MHA
TC 2 TRI Cities Female IHA
TH 8 Thunder Huskies
TY 6 Tricity Hydra
VF 1 Vancouver Female IHA
VM 3 Vancouver MHA
VT 5 Vancouver Thunderbird MHA
WC 4 !Wcaha
WV 7 West Vancouver MHA
WH 6 Whistler MHA
WH 6 Whistler MHA Female
BW 7 +Burnaby Winter Club
NS 1 +North Shore Winter Club
FM 6 +Fnve Mountaineers
FO 9 +Force
FF 1 +Fraser Fury
FA 3 +Fraser Valley Apex
SR 8 +SEA TO SKY Reign
SA 0 +South Fraser Alliance
VO 4 +Vancouver Orcas
WW 5 +West Valley Wranglers
"""
PALETTE=[('124734','8ce1ac'),('991931','ffbd54'),('541673','ff94bf'),('161f37','f8bf38'),('103979','68caff'),('092954','ffbf38'),('18315a','ff6546'),('202632','ed3b4e'),('034856','4fe8d4'),('47368c','a1b8ff')]
exact,prefix,elite={},{},{}
for line in KEYS.strip().splitlines():
    initials,variant,label=line.strip().split(' ',2)
    mapping=prefix if label.startswith('!') else elite if label.startswith('+') else exact
    mapping[label.lstrip('!+').casefold()]=(initials,int(variant))

def identity(t):
    a=(t.get('a') or '').strip().casefold()
    if a in exact:return exact[a]
    if a=='pcehl':
        for club,item in elite.items():
            if t['n'].casefold().endswith(club):return item
    for k,item in prefix.items():
        if a.startswith(k+' '):return item
    chars=re.findall('[A-Z0-9]+',(a or t.get('n','')).upper())
    initials = ''.join(x[0] for x in chars)[:2] or 'HK'
    # An unmapped club must never inherit another club's logo by coincidence.
    if initials.lower() in LOGOS:
        initials = 'HK'
    return initials,int(hashlib.sha256(a.encode()).hexdigest()[:4],16)%10

LOGOS = json.loads(Path(__file__).with_name('club-logos.json').read_text())

def filename(t):
    letters,v=identity(t)
    logo = LOGOS.get(letters.lower())
    suffix = '-' + logo['version'] if logo else ''
    return f'{letters.lower()}-{v}{suffix}.png' 

def badge(t,size=25):
    if not t or t.get('rg')=='visitor':return ''
    return f'<img alt="" width="{size}" height="{size}" style="vertical-align:middle;margin-right:7px" src="/crests/{filename(t)}">'

@lru_cache(None)
def render(letters,v):
    logo = LOGOS.get(letters.lower())
    if logo:
        with Image.open(io.BytesIO(base64.b64decode(logo['png']))) as src:
            return src.convert('RGBA')
    base,accent=['#'+x for x in PALETTE[v]]
    im=Image.new('RGBA',(480,480))
    d=ImageDraw.Draw(im)
    # Offset stripes, a central monogram and a chevron on a hockey shield.
    def polygon(points,colour):
        d.polygon([(x*4,y*4) for x,y in points],fill=colour)
    shape=[(6,13),(60,2),(114,13),(111,69),(101,88),(85,103),(60,118),(35,103),(19,88),(9,69)]
    for scale,col in [(1,'#ffffff'),(.96,base),(.89,accent),(.81,base)]:
        polygon([(60+(x-60)*scale,57+(y-57)*scale) for x,y in shape],col)
    polygon([(30,25),(90,25),(80,30),(40,30)],accent)
    polygon([(37,78),(60,86),(83,78),(60,97)],accent)
    polygon([(48,78),(60,78),(72,78),(60,82)],'white')
    font=ImageFont.truetype(str(Path(__file__).parent/'fonts/BigShoulders.ttf'),181)
    try:font.set_variation_by_axes([900])
    except (OSError,ValueError):pass
    x,y,r,b=font.getbbox(letters)
    d.text((240-(r+x)/2,215-(b+y)/2),letters,font=font,fill='white',stroke_width=2,stroke_fill='white')
    return im.resize((160,160),Image.Resampling.LANCZOS)

def stamp(im,t,x,y,size):
    mark=render(*identity(t)).resize((size,size),Image.Resampling.LANCZOS)
    im.paste(mark,(x,y),mark)

def export(pub,index):
    root=Path(pub)
    dest=root/'crests'
    dest.mkdir(exist_ok=True)
    ids={}
    for div in index['divisions']:
        data=json.loads((root/'data'/(div['id']+'.json')).read_text())
        for t in data['teams'].values():
            if t['rg']=='visitor':continue
            path=dest/filename(t)
            if path.name not in ids.values():render(*identity(t)).save(path)
            ids[div['id']+':'+str(t['id'])]=path.name
    (dest/'clubs.js').write_text('window.RRCrests='+json.dumps(ids,separators=(',',':'))+';\n')
    print('Club marks:',len(ids),'teams,',len(set(ids.values())),'crests')
