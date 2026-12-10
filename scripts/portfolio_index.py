import json, urllib.request, urllib.parse, urllib.error, time, os
from datetime import datetime, timezone
from pathlib import Path
def get(path):
    headers={'Accept':'application/vnd.github+json','User-Agent':'public-portfolio-index'}
    token=os.environ.get('PORTFOLIO_GITHUB_TOKEN')
    if token: headers['Authorization']='Bearer '+token
    req=urllib.request.Request('https://api.github.com/'+path,headers=headers)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if attempt==3 or e.code not in (403,429,502,503,504): raise
            if e.code==403 and e.headers.get('X-RateLimit-Remaining')!='0' and not e.headers.get('Retry-After'): raise
            delay=int(e.headers.get('Retry-After','0'))
            if e.headers.get('X-RateLimit-Remaining')=='0':
                delay=max(delay,int(e.headers.get('X-RateLimit-Reset','0'))-int(time.time())+2)
            time.sleep(max(delay, 2**attempt*5))
EXCLUDED_REPOSITORIES = {'nritsche/premieretimelineprep'}
items=[]
repos={}
for kind in ('pr','issue'):
    for page in range(1,11):
        q=urllib.parse.urlencode({'q':'author:nritsche is:public is:'+kind,'per_page':100,'page':page})
        data=get('search/issues?'+q)
        if data.get('incomplete_results') or data['total_count']>1000: raise RuntimeError('Incomplete search')
        for x in data['items']:
            if (x.get('user') or {}).get('login','').casefold()!='nritsche': continue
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

# Static, crawlable contribution archive. Escape all external text.
from html import escape
from urllib.parse import urlsplit
base = 'https://nritsche.github.io/'
links = []
for item in sorted(items, key=lambda x: x['date'], reverse=True):
    url = item['url']
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.netloc != 'github.com' or not parsed.path.startswith('/'+item['repo']+'/'):
        raise RuntimeError('Unexpected contribution URL')
    links.append('<li><a href="'+escape(url, quote=True)+'">'+escape(item['title'])+'</a> — '+escape(item['repo'])+' · '+escape(item['date'])+'</li>')
Path('site/contributions.html').write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Public open-source contributions | Rick Nitsche</title><meta name="description" content="Explore Rick Nitsche&#39;s public GitHub pull requests and issues in scientific software, Python, C++, data processing, infrastructure and CI."><link rel="canonical" href="'+base+'contributions.html"><style>body{color-scheme:light dark;font:16px/1.6 system-ui;max-width:900px;margin:2rem auto;padding:0 1rem}li{margin:.5rem 0}</style></head><body><main><a href="/">Rick Nitsche — portfolio</a><h1>Public open-source contributions</h1><ul>'+''.join(links)+'</ul></main></body></html>',encoding='utf-8')
Path('site/robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+base+'sitemap.xml\n')
Path('site/sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+base+'</loc></url><url><loc>'+base+'contributions.html</loc></url></urlset>')
