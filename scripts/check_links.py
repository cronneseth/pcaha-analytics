"""Audit public page routes and generate only unambiguous club spelling aliases."""
import json,re,sys
from pathlib import Path
from urllib.parse import urljoin,urlsplit

root=Path(sys.argv[1])
pages={p.relative_to(root).as_posix():p for p in root.rglob('*.html')}
routes={'/'+p.removesuffix('index.html').rstrip('/'):f for p,f in pages.items()}
aliases={}
for route in routes:
    if route.startswith('/team/') and '-vancouver-thunderbird-' in route:
        alt=route.replace('-thunderbird-', '-thunderbirds-')
        if alt not in routes:aliases[alt]=route
if aliases:
    config=root/'_redirects'
    existing=config.read_text() if config.exists() else ''
    rules=[f'{a}/ {b}/ 301' for a,b in sorted(aliases.items()) if a+'/' not in existing]
    config.write_text('\n'.join(rules)+'\n'+existing)
links={}
pattern=re.compile(r"""<a\s[^>]*?\bhref=["']([^"'<>\s]+)["']""",re.I)
for route,file in routes.items():
    for href in pattern.findall(file.read_text(errors='ignore')):
        if href.startswith(('#','mailto:','tel:')):continue
        try:u=urlsplit(href)
        except ValueError:continue
        if u.netloc and u.netloc!='rinkrank.net' or u.scheme not in ('','https','http'):continue
        path=u.path if u.path.startswith('/') else urljoin(route+'/',u.path)
        if not re.fullmatch(r'/[a-zA-Z0-9_/-]+',path):continue
        links.setdefault(path.rstrip('/') or '/',route)
broken={p:s for p,s in links.items() if p not in routes and p not in aliases and not (root/(p.strip('/')+'.html')).exists()}
report=dict(pages=len(pages),checked=len(links),redirects=len(aliases),broken=len(broken),examples=dict(list(sorted(broken.items()))[:25]))
(root/'link-health.json').write_text(json.dumps(report))
print('Page links',report)
