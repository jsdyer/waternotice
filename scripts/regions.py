"""Publish distinct regional measures alongside the original retained notice lists."""
from datetime import date
from html import escape as h
import json
import xml.etree.ElementTree as ET

import bc_events
import bc_fiscal
import bc_snapshot
from quebec import INDEX
from search_metadata import add_search_metadata

BC = [
 ('Fraser Health','Langley, Surrey, Burnaby, Abbotsford and the Fraser Valley','https://www.fraserhealth.ca/health-topics-a-to-z/drinking-water/drinking-water-advisories'),
 ('Vancouver Coastal Health','Vancouver, Richmond, North Shore and coastal communities','https://www.vch.ca/en/health-topics/drinking-water'),
 ('Island Health','Victoria, Nanaimo, Vancouver Island and nearby islands','https://inspections.myhealthdepartment.com/island-health/public-notices'),
 ('Interior Health','Kelowna, Kamloops, the Okanagan and Kootenays','https://drinkingwaterforeveryone.ca/advisorymap'),
 ('Northern Health','Prince George, Terrace and northern communities','https://www.northernhealth.ca/services/environmental-health/drinking-water/advisories-and-notifications'),
 ('First Nations Health Authority','Monthly summaries for selected First Nations systems across BC','https://fnha.ca/services-and-support/access-and-support/environmental-health/drinking-water-advisories/')
]


def duration(start,end):
    days=(date.fromisoformat(end)-date.fromisoformat(start)).days
    if days<0:
        raise ValueError('Lift precedes start')
    return days


def chart(value,maximum,colour=''):
    return f'<span class="scale {colour}" aria-hidden="true"><i style="width:{100*value/max(1,maximum):.3f}%"></i></span>'


def generate(stage,tool):
    qc=json.loads((stage/'data/quebec.json').read_text())
    nt=json.loads((stage/'data/northwest.json').read_text())
    tree=ET.parse(stage/'sitemap.xml')
    ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
    ET.register_namespace('',ns[1:-1])
    suggestions=[]

    def publish(slug,title,description,placeholder,body,*,before_filter="",assets="",filter_label="Filter these entries"):
        route=tool['url']+slug+'/'
        commitment = ('<p data-coolcode-commitments><small>No CoolCode account · No ads · '
                      '<a href="/about/#our-commitments">How CoolCode works</a></small></p>') if slug=='british-columbia' else ''
        page=f'''<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{h(title)} · Water Notice</title><meta name="description" content="{h(description)}">
<link rel="stylesheet" href="../style.css?v=lookup"><script type="module" src="../regional.mjs"></script>{assets}</head>
<body data-tool-id="waternotice"><header><a href="../">Water Notice</a><a href="/waternotice/isc/">ISC long-term advisories</a></header>
<main class="regional"><h1>{h(title)}</h1><p>{h(description)}</p>{commitment}
<p class="notice"><strong>Check your supplier or local authority for instructions today.</strong> A past lift, a zero or a missing result cannot establish that your water is safe.</p>
{before_filter}<div id="regional-filter" hidden><label>{h(filter_label)} <input id="place" type="search" placeholder="{h(placeholder)}"></label> <span id="matches" role="status"></span></div>
{body}<p><a href="../">Return to Water Notice and other Canadian sources</a></p></main></body></html>'''
        folder=stage/slug
        folder.mkdir()
        (folder/'index.html').write_text(add_search_metadata(page,dict(tool,title=title,description=description,url=route)))
        ET.SubElement(ET.SubElement(tree.getroot(),ns+'url'),ns+'loc').text='https://coolcode.ca'+route

    regions=qc['regions']
    totals=lambda r:[sum(v[k] for v in r['places'].values()) for k in (0,1)]
    peak=max(max(totals(r)) for r in regions)
    boil,avoid=map(sum,zip(*(totals(r) for r in regions)))
    warning='<p class="notice">The most recent Québec check failed. These are the last complete counts.</p>' if qc.get('failed') else ''
    body=f'''{warning}<p>Québec edition <strong>{h(regions[0]['edition'])}</strong> · Last complete check {h(qc['checked'])} UTC.
    We counted <strong>{boil} boil entries</strong> and <strong>{avoid} do-not-consume entries</strong> across 17 regions.
    The bars share a scale. Each municipal breakdown counts list entries, so several can appear in one town.</p>
    <p>Open the official French list to identify the exact installation and effective date. A notice may affect only part of a system.
    These regulatory lists exclude precautionary notices for repairs and can include seasonal systems outside their operating season.
    The province updates on working days. We cannot infer lifts from these totals.</p>
    <p>CoolCode calculations from the <a href="{INDEX}">Gouvernement du Québec regional directory</a> ·
    <a href="https://www.quebec.ca/droit-auteur">Provincial copyright</a> · <a href="../data/quebec.json">Download municipal totals as JSON</a></p>'''
    for r in sorted(regions,key=lambda r:-sum(totals(r))):
        a,b=totals(r)
        key='region-'+r['url'].split('=')[-1]
        towns=''.join(f'<li>{h(t)} · {x} boil · {y} do not consume</li>' for t,(x,y) in r['places'].items())
        suggestions.append(['Québec QC Quebec '+r['region']+' '+' '.join(r['places']),r['region']+' · Québec regional counts','quebec/#'+key])
        body+=f'''<article class="regional-row" id="{key}"><h2>{h(r['region'])}</h2>
        <div class="measure"><strong>{a} boil</strong>{chart(a,peak)}</div>
        <div class="measure"><strong>{b} do not consume</strong>{chart(b,peak,'avoid')}</div>
        <ul>{towns}</ul><a hreflang="fr" href="{h(r['url'])}">Check the official {h(r['region'])} system list ↗</a></article>'''
    publish('quebec','Québec water notices by region','Find a municipality or region and open its official system list. Boil and do-not-consume notices require different responses. Follow the specific notice.','Try Gaspé or Montréal',body)

    current='https://www.hss.gov.nt.ca/en/services/boil-water-advisories'
    body=f'''<p>Reviewed {nt['reviewed']} · <a href="{current}">Check territorial notices today</a> ·
    <a href="{nt['source']}">Territorial archive</a> · <a href="../data/northwest.json">Download the selected dates</a></p>
    <p>Days measure elapsed calendar time from the archive start to the reported lift. Shared orders appear once.
    The 2026 Sambaa K’e row uses the archive’s September 9 start. The <a href="https://www.hss.gov.nt.ca/en/newsroom/public-health-advisory-rescinded-community-sambaa-k%E2%80%99e">October 29 bulletin</a> refers to a September 16 advisory. The dates differ.</p>'''
    peak=max(duration(a,b) for _,a,b,_ in nt['rows'])
    for name,start,end,kind in sorted(nt['rows'],key=lambda r:r[2],reverse=True):
        days=duration(start,end)
        key='lift-'+end
        suggestions.append(['Northwest Territories NWT NT '+name+' '+start+' '+kind,name+' · lift '+end,'northwest-territories/#'+key])
        body+=f'''<article class="regional-row" id="{key}"><h2>{h(name)}</h2><p>{h(kind)} · Started {start} · Lifted {end}</p>
        <div class="measure"><strong>{days} elapsed days</strong>{chart(days,peak)}</div></article>'''
    publish('northwest-territories','Northwest Territories drinking water advisory history','Compare durations for 21 past advisories with published lifting dates, selected from 2020 through October 2026. This historical selection is reviewed separately from daily lists.','Try Hay River or 2026',body)

    suggestions.append(['BC British Columbia advisory history', 'BC · advisory history by health authority',
                        'british-columbia/#bc-snapshot'])
    suggestions.append(['BC FNHA First Nations Health Authority', 'FNHA · yearly advisories issued and resolved',
                        'british-columbia/#bc-fiscal-fnha'])
    overview = '''<nav class="bc-jumps" aria-label="Explore British Columbia">
    <a href="#authorities">Find your authority</a><a href="#bc-snapshot">March 31 counts</a>
    <a href="#bc-fiscal">Issued and resolved</a><a href="#bc-events">Past notices</a></nav>
    <h2 id="authorities">Find your health authority</h2>
    <p>Check which supplier serves your address. These are examples.</p>'''
    history = f'''    <p class="bc-edition">Reviewed December 23, 2026 · Filters stay in this browser</p>
    {bc_snapshot.render()}{bc_fiscal.render()}{bc_events.render(suggestions)}
    '''
    contacts = '''<p><a href="https://www2.gov.bc.ca/gov/content/environment/air-land-water/water/drinking-water/drinking-water-quality/health-authority-contacts">BC health authority contacts</a></p>
    <p>For First Nations systems, check with Chief and Council or the local environmental health officer.
    FNHA monthly summaries omit leased land and cover systems with at least five connections or smaller systems serving public facilities.</p>'''
    charts = {name: 'bc-snapshot-'+slug for slug,name in bc_snapshot.AREAS}
    body = ''
    for i,(name,area,url) in enumerate(BC):
        key='authority-'+str(i+1)
        suggestions.append(['British Columbia BC '+name+' '+area,name+' · official BC source','british-columbia/#'+key])
        target=charts.get(name,'bc-fiscal-fnha')
        body+=f'<article class="regional-row" id="{key}"><h2><a href="{url}">{name} ↗</a></h2><p>{area}</p><a href="#{target}">Explore this authority’s historical counts</a></article>'
    publish('british-columbia','BC drinking water advisory history',
            'Compare March 31 counts across British Columbia, explore past notices and find your local water authority.',
            'Try Langley or Victoria',body+contacts+history,before_filter=overview,filter_label='Community or authority',
            assets='<link rel="stylesheet" href="../bc.css?v=places"><script type="module" src="../bc.mjs"></script>')
    (stage/'data/regions.json').write_text(json.dumps(suggestions,ensure_ascii=False))
    tree.write(stage/'sitemap.xml',encoding='utf-8',xml_declaration=True)
