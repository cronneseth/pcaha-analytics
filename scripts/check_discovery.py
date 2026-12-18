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
