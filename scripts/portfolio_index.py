import json, urllib.request, urllib.parse, time
from datetime import datetime, timezone
from pathlib import Path
def get(path):
    req=urllib.request.Request('https://api.github.com/'+path,headers={'Accept':'application/vnd.github+json','User-Agent':'public-portfolio-index'})
    with urllib.request.urlopen(req,timeout=30) as r:
        return json.load(r)
EXCLUDED_REPOSITORIES = {'nritsche/premieretimelineprep'}
items=[]
repos={}
for kind in ('pr','issue'):
    for page in range(1,11):
        q=urllib.parse.urlencode({'q':'author:nritsche is:public is:'+kind,'per_page':100,'page':page})
        data=get('search/issues?'+q)
        if data.get('incomplete_results') or data['total_count']>1000: raise RuntimeError('Incomplete search')
        for x in data['items']:
            repo=x['repository_url'].removeprefix('https://api.github.com/repos/')
            if repo.casefold() in EXCLUDED_REPOSITORIES:
                continue
            if repo not in repos:
                repos[repo]=get('repos/'+repo)
            meta=repos[repo]
            if meta.get('private') is not False or meta.get('visibility')!='public': continue
            items.append(dict(repo=repo,title=x['title'],description=x.get('body') or '',language=meta.get('language') or '',topics=meta.get('topics',[]),kind=kind,date=x['created_at'][:10],url=x['html_url']))
        if len(data['items'])<100: break
        time.sleep(7)
    time.sleep(7)
for repo in ('kotekan/kotekan','radiocosmology/caput','radiocosmology/draco','chime-experiment/comet','chime-experiment/coco'):
    meta=repos.get(repo) or get('repos/'+repo)
    if meta.get('private') is not False or meta.get('visibility')!='public': raise RuntimeError('Curated repository is not public')
assert all(x['repo'].casefold() not in EXCLUDED_REPOSITORIES for x in items)
Path('site').mkdir(exist_ok=True)
Path('site/contributions.json').write_text(json.dumps(dict(updated=datetime.now(timezone.utc).isoformat(),items=sorted(items,key=lambda x:x['date'],reverse=True))))
