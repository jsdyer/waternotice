"""Generate crawlable community results and a compact index of retained observations."""
import json
from html import escape as h
from urllib.parse import urlencode
from search_metadata import add_search_metadata

NL = 'https://www.gov.nl.ca/eccc/waterres/drinkingwater/advisories/'
SOURCE_BY_PROVINCE = {'NS':'ns-supplies','NB':'nb-orders','NL':'nl-listed','SK':'sk-wsa','MB':'mb-public-bwa'}


def card(r):
    label = ('Lifted '+r['lifted']+' · this notice only' if r.get('lifted') else
             'Listed in this source edition')
    extra = ' · '+r['reason_code'] if r.get('reason_code') else ''
    link=h(urlencode(dict(q=r['name'],province=r['province'],capture=r['capture'])))
    return f'''<article class="record"><strong class="flag">{h(label)}</strong>
<h3>{h(r["name"])} · {h(r["province"])}</h3><p>{h(r["title"])} · Issued {h(r["issued"])}</p>
<p>{h(r["reason"]+extra)}</p><p>Coverage · {h(r["scope"])}</p>
<p>Source edition · {h(r["edition"])}</p><a href="{h(r["url"])}">Open official source ↗</a>
<a href="../../?{link}#notice-{h(r['id'])}">Link to this notice</a></article>'''


def sources(c):
    return ''.join(f'<article><h3><a href="{h(s["url"])}">{h(s["title"])}</a></h3>'
                   f'<p>Edition · {h(s["edition"])}</p><p>{h(s["scope"])}</p><p>{h(s["licence"])}</p></article>'
                   for s in c['sources'])


def archive(captures):
    last, events, dates = {}, {}, []
    for c in captures:
        editions={s['id']:s['edition'] for s in c['sources']}
        dates.append(dict(id=c['id'],date=c['retrieved_at'],coverage=list(editions)))
        for row in c['records']:
            r=dict(row,edition=editions[row['source_id']],capture=c['id'],retrieved_at=c['retrieved_at'])
            last[r['id']]=r
            events.setdefault(r['id'],{})[c['id']]=r.get('lifted') or 'listed'
    return dict(records=list(last.values()),events=events,dates=dates)


def generate(stage,tool):
    data=stage/'data'
    index=json.loads((data/'index.json').read_text())
    captures=sorted((json.loads((data/'captures'/(entry['id']+'.json')).read_text())
                     for entry in index['captures']),key=lambda c:c['retrieved_at'])
    latest=next(c for c in captures if c['id']==index['latest'])
    ns_outage=any(s['id']=='ns-outage' for s in latest['sources'])
    config=json.loads((stage/'config.json').read_text())
    saved=archive(captures)
    (data/'history.json').write_text(json.dumps(saved,ensure_ascii=False,separators=(',',':')))
    urls=['https://coolcode.ca'+tool['url']]
    links=[]
    for guide in config['guides']:
        def matches(r):
            return r['province']==guide['province'] and guide['query'].lower() in r['name'].lower()
        history=[(c,[r for r in c['records'] if matches(r)]) for c in captures
                 if any(s['id']==SOURCE_BY_PROVINCE[guide['province']] for s in c['sources'])]
        retained=[r for r in saved['records'] if matches(r)]
        if not retained:
            raise ValueError('Guide never has source records: '+guide['slug'])
        unavailable=ns_outage and guide['province']=='NS'
        observed=history[-1][0] if unavailable else latest
        current=sorted((r for r in retained if r['capture']==observed['id']),key=lambda r:r['issued'],reverse=True)
        current.sort(key=lambda r:bool(r.get('lifted')))
        older=[r for r in retained if r['capture']!=observed['id']]
        folder=stage/'communities'/guide['slug']
        folder.mkdir(parents=True)
        route=tool['url']+'communities/'+guide['slug']+'/'
        title=guide['title']
        query=h(urlencode({'province':guide['province'],'q':guide['query']}))
        body=f'''<h1>{h(title)}</h1><p class="notice"><strong>Check the water supplier for instructions today.</strong>
These are dated records. A lift applies only to the notice with that issue date. Other notices can overlap on the same supply.</p>'''
        if guide['province']=='NL':
            body+=f'<p><a href="{NL}">Provincial boil and non-consumption notices</a>'
            if guide.get('town'):
                body+=f' · <a href="{h(guide["town"])}">Town updates</a>'
            body+='</p>'
            body+='<details><summary>Why might an older notice be missing?</summary><p>Newfoundland and Labrador posts a rolling 30-day lifting list. Our saved editions begin in December 2026. A short precautionary order lifted in July could have left both lists before our first capture.</p></details>'
        elif guide['province']=='NS':
            body+='<p>Check the named facility and supply. A match can be limited to one property. Search results include neighbouring places with the same words in their names.</p>'
        elif guide['province']=='NB':
            body+='<p>The latest lists include past orders from 2020 onward. Check the exact streets or system named. A blank Do Not Drink field gives no answer about that restriction.</p>'
        if unavailable:
            body+='<p class="notice">Nova Scotia reported a data outage at the latest check. The records below come from the earlier successful capture shown. Confirm current instructions with the supplier.</p>'
            query+='&amp;capture='+observed['id']
        body+=f"<h2>Latest available for this source · {h(observed['retrieved_at'][:10])} UTC</h2>"
        body+='<div class="results">'+(''.join(card(r) for r in current) or '<p>No matching record in the latest capture. This does not establish clearance.</p>')+'</div>'
        body+=f'<p><a href="../../?{query}">Search this community and change the capture</a> · <a href="records.json">Download capture history</a></p>'
        if older:
            body+='<h2>Earlier entries absent from the latest lists</h2><p>Each card shows the last edition in which we saw this entry. Absence alone does not establish a lifting date.</p><div class="results">'
            body+=''.join(card(r) for r in older)+'</div>'
        body+='<h2>Captured source history</h2><ul>'
        for c,rows in reversed(history):
            link='../../?'+query+'&amp;capture='+c['id']
            body+=f'<li><a href="{link}">{h(c["retrieved_at"][:16].replace("T"," "))} UTC</a> · {len(rows)} matching records</li>'
        body+='</ul><p>History begins when we first collected this source. Earlier notices or short-lived changes may be missing.</p>'
        body+=sources(dict(sources=[s for s in observed['sources'] if s['id'].startswith(guide['province'].lower()+'-')]))
        others = [g for g in config['guides'] if g['province'] == guide['province'] and g['slug'] != guide['slug']]
        if others:
            body += f'<h2>Other community guides in {h(guide["province"])}</h2><ul>'
            body += ''.join(f'<li><a href="../{h(g["slug"])}/">{h(g["title"])}</a></li>'
                            for g in sorted(others, key=lambda g: g['title'].casefold()))
            body += '</ul>'
        body += '<p><a href="../">Browse all provincial community guides</a></p>'
        body+='<p><a href="https://coolcode.ca/welllayers/">Well Layers</a> · <a href="https://coolcode.ca/inspectiontrail/">Inspection Trail</a> · <a href="https://coolcode.ca/field-notes/provincial-records-without-false-equivalence/">Reading provincial records</a></p>'
        page='<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+h(title)+' · Water Notice</title><meta name="description" content="'+h(title+' with issue dates, affected supplies and links to the provincial records.')+'"><link rel="stylesheet" href="../../style.css?v=lookup"><script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script></head><body data-tool-id="waternotice"><header><a href="../../">Water Notice</a><a href="https://coolcode.ca/">CoolCode</a></header><main class="archive-guide">'+body+'<p data-coolcode-commitments>No account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p></main></body></html>'
        (folder/'index.html').write_text(add_search_metadata(page,dict(tool,title=title,description=title+' with dated original source records.',url=route)))
        (folder/'records.json').write_text(json.dumps([dict(retrieved_at=c['retrieved_at'],sources=c['sources'],records=rows) for c,rows in history],ensure_ascii=False,indent=1)+'\n')
        urls.append('https://coolcode.ca'+route)
        links.append('<li><a href="./communities/'+guide['slug']+'/">'+h(title)+'</a></li>')
    path=stage/'index.html'
    text=path.read_text().replace('<!-- capture-summary -->','<small>Provincial lists last checked '+h(index['checked_at'][:16].replace('T',' '))+' UTC. Each result gives the source edition.</small>')
    if ns_outage:
        status=json.loads((data/'status.json').read_text())
        warning=('<p class="notice"><strong>Nova Scotia reported an advisory data outage.</strong> '
                 'The latest capture excludes Nova Scotia. The last successful check was '+h(status['ns_checked_at'][:10])+
                 ' UTC. <a href="?province=NS&amp;capture=history">Search earlier Nova Scotia notices</a> and confirm current instructions locally.</p>')
        text=text.replace('<main>', '<main>'+warning,1)
    text=text.replace('<!-- source-summary -->',sources(latest)).replace('<!-- guide-links -->','<ul>'+''.join(links)+'</ul>')
    path.write_text(text)
    (stage/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+h(u)+'</loc></url>' for u in urls)+'</urlset>')
