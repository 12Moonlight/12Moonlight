import json, os
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen
from html import escape

def api(path):
    req = Request('https://api.github.com/'+path, headers={'Authorization':'Bearer '+os.environ['GH_TOKEN']})
    with urlopen(req, timeout=25) as r:
        return json.load(r)

def update():
    user = '12Moonlight'
    repos = []
    page = 1
    while True:
        chunk = api(f'users/{user}/repos?type=owner&per_page=100&page={page}')
        repos.extend(r for r in chunk if not r['private'])
        if len(chunk)<100:
            break
        page += 1
    langs = Counter(r['language'] for r in repos if r['language'])
    prs = api('search/issues?q=author:12Moonlight+type:pr+is:public&per_page=1')['total_count']
    title_right = 'Primary languages · by repository'
    if not langs and prs:
        title_right = 'Public pull requests'
        for label,query in [('Merged','is:merged'),('Open','is:open'),('Closed unmerged','is:closed+is:unmerged')]:
            langs[label] = api(f'search/issues?q=author:12Moonlight+type:pr+is:public+{query}&per_page=1')['total_count']
        if not sum(langs.values()):
            langs.clear()
    pieces = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 204" width="900" height="204" font-family="DejaVu Sans,sans-serif" fill="#edf3ff">']
    for x,title in [(0,'Public activity'),(456,title_right)]:
        pieces.append(f'<rect x="{x}" width="444" height="204" fill="#161e40" rx="16"/><text x="{x+24}" y="38" font-size="19" fill="#a6e9eb">{title}</text>')
    for i,(label,n) in enumerate([('Repositories including forks',len(repos)),('Pull requests',prs),('Original repositories',sum(not r['fork'] for r in repos))]):
        y = 83+i*43
        pieces.append(f'<text x="24" y="{y}" font-size="17">{label}</text><text x="415" y="{y}" text-anchor="end" font-size="22">{n}</text>')
    for i,(lang,count) in enumerate(langs.most_common(5)):
        y = 83+i*43 if len(langs)<=3 else 71+i*28
        w = round(181*count/sum(langs.values()))
        pieces.append(f'<text x="480" y="{y}" font-size="15">{escape(lang[:17])}</text><rect x="650" y="{y-10}" width="181" height="9" rx="4" fill="#333f67"/><rect x="650" y="{y-10}" width="{w}" height="9" rx="4" fill="#99caff"/><text x="870" y="{y}" text-anchor="end">{count}</text>')
    if not langs:
        pieces.append('<text x="480" y="100">No primary language reported yet</text>')
    Path('activity.svg').write_text(''.join(pieces)+'</svg>')
    path = Path('README.md')
    md = path.read_text()
    start,end = '<!--PUBLIC:START-->','<!--PUBLIC:END-->'
    assert md.count(start)==md.count(end)==1
    path.write_text(md.split(start)[0]+start+'\n<img width="100%" src="./activity.svg" alt="Public GitHub activity and primary languages" />\n'+end+md.split(end)[1])

if __name__ == '__main__':
    update()
