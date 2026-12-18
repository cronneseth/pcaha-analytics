"""Check the generated search index, links, canonical URLs and page markup."""
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

root = Path(sys.argv[1])
urls = [node.text for node in ET.parse(root/'sitemap.xml').iterfind('.//{*}loc')]
paths = {urlsplit(url).path for url in urls}
assert len(paths) == len(urls)
linked = set()
types = Counter()
edges = {}
for url in urls:
    path = urlsplit(url).path
    html = (root/path.lstrip('/')/'index.html').read_text()
    assert f'rel="canonical" href="{url}"' in html, path
    blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>',html)
    assert blocks, path
    for block in blocks:
        for item in json.loads(block)['@graph']:
            types[item['@type']] += 1
    edges[path] = set()
    for target in re.findall(r'(?:href|src)="(/[^"]*)"',html):
        target = urlsplit(target).path
        linked.add(target)
        if target in paths:
            edges[path].add(target)
missing = sorted(target for target in linked if not (root/target.lstrip('/')).exists())
assert not missing, missing[:10]
todo = ['/']
seen = set()
while todo:
    here = todo.pop()
    if here not in seen:
        seen.add(here)
        todo.extend(edges[here]-seen)
assert seen == paths, sorted(paths-seen)[:10]
print(len(paths),'reachable pages',types)

# Embed pages are deliberately kept out of the sitemap.
teams = [p for p in paths if p.startswith('/team/')]
embeds = list((root/'embed').glob('*.html'))
assert len(teams) == len(embeds) > 0
for embed in embeds:
    html = embed.read_text()
    assert 'content="noindex"' in html and 'Powered by RinkRank' in html
    assert set(re.findall(r'<section id="(\w+)">',html)) == {'scores','schedule','standings','rank','week'}
    for link in re.findall(r'(?:href|src)="(/[^"]*)"',html):
        assert (root/urlsplit(link).path.lstrip('/')).exists(), (embed,link)

for div in json.loads((root/'data/index.json').read_text())['divisions']:
    d = json.loads((root/'data'/(div['id']+'.json')).read_text())
    assert all(path in paths for path in d['gamePaths'].values())
    assert '/division/'+div['id']+'/' in paths
    for t in d['teams'].values():
        if t['rg']=='visitor':
            continue
        assert t['publicPath'] in paths
        preview=(root/'email-preview'/f"{div['id']}-{t['id']}.html").read_text()
        assert t['publicPath'] in preview, t['publicPath']
        for url in re.findall(r'href="https://rinkrank.net(/(?:team|game)/[^"]+)"',preview):
            assert url in paths,url
print(len(teams),'team embeds and email previews checked')
