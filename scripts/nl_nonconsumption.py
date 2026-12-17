"""Read the province's distinct non-consumption list, preserving affected scope."""
import collections
import datetime as dt
import hashlib
import re
import subprocess

URL='https://www.gov.nl.ca/eccc/files/B_NCA_Table_for_Webpage-1.pdf'

def parse(tsv):
    pages=collections.defaultdict(list)
    for line in tsv.splitlines():
        f=line.split('\t')
        if f[0]=='5':
            pages[int(f[1])].append((float(f[7]),float(f[6]),f[11]))
    # Fail closed if the publisher changes the one-page report layout.
    if len(pages)!=1:raise ValueError('Review revised NL non-consumption report pagination')
    words=next(iter(pages.values()))
    def ordered(ws):
        # PDF word boxes on a single printed line differ by fractions of a point.
        return ' '.join(t for y,x,t in sorted(ws,key=lambda w:(round(w[0]),w[1])))
    lines=collections.defaultdict(list)
    for w in words:lines[round(w[0])].append(w)
    headings={}
    for y,ws in lines.items():
        line=ordered(ws)
        if 'Updated:' in line:
            stamp=line.split('Updated:',1)[1].strip()
            edition=dt.datetime.strptime(stamp,'%B %d, %Y').date().isoformat()
            headings['main']=y
        elif line=='Site Specific Non-Consumption Advisories':headings['site']=y
        elif line=='Provincial Parks':headings['park']=y
    if list(sorted(headings,key=headings.get))!=['main','site','park']:
        raise ValueError('NL non-consumption section headings changed')
    rows=[]
    sections=sorted(headings,key=headings.get)
    for i,section in enumerate(sections):
        begin=headings[section]
        end=headings[sections[i+1]] if i+1<len(sections) else 612
        headers=[y for y,ws in lines.items() if begin<y<end and 'Date Issued' in ordered(ws) and 'Water Supply Name' in ordered(ws)]
        if len(headers)!=1:raise ValueError('NL non-consumption header changed')
        body=[w for w in words if headers[0]+5<w[0]<end-2]
        # The month word sits at the centre of each row; wrapped cells stay
        # with that row using midpoint boundaries between successive dates.
        months='January February March April May June July August September October November December'.split()
        centers=sorted(y for y,x,t in body if 492<=x<562 and t in months)
        if not centers:raise ValueError('Review empty NL non-consumption section: '+section)
        bounds=[headers[0]+5]+[(a+b)/2 for a,b in zip(centers,centers[1:])]+[end-2]
        for lo,hi in zip(bounds,bounds[1:]):
            row=[w for w in body if lo<=w[0]<hi]
            edges=[0,142,185,282,355,426,492,562,792] if section=='main' else [0,142,185,282,355,426,492,562,640,792]
            fields=[ordered(w for w in row if a<=w[1]<b) for a,b in zip(edges,edges[1:])]
            name,region,supply,ws,sa,pop,issued,reason=fields[:8]
            issued=dt.datetime.strptime(issued,'%B %d, %Y').date().isoformat()
            if not all((name,region,supply,reason)) or issued>edition:raise ValueError('Invalid NL non-consumption row')
            if section!='park' and (not re.fullmatch(r'WS-[GS]-\d+',ws) or not re.fullmatch(r'SA-\d+',sa) or not re.fullmatch(r'[0-9,]+|n/a',pop)):raise ValueError('NL supply or service identifier changed')
            if section=='park' and any((ws,sa,pop)):raise ValueError('Unexpected park columns')
            scope=fields[8] if section!='main' else 'Listed public water supply · '+supply
            if not scope:raise ValueError('Missing site-specific or park restriction')
            key='|'.join(['NL','DND',section,ws,sa,name,supply,issued])
            rows.append(dict(id=hashlib.sha256(key.encode()).hexdigest()[:20],province='NL',source_id='nl-nca',name=name,issued=issued,kind='DND',title='Non-consumption advisory · '+supply,scope=scope,region=region,supply=supply,reason=reason,url=URL,lifted='',reason_code='',supply_id=ws,service_area_id=sa))
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('Duplicate NL non-consumption notices')
    return rows,edition

def collect(fetch):
    raw=fetch(URL)
    tsv=subprocess.check_output(['pdftotext','-tsv','-','-'],input=raw).decode()
    records,edition=parse(tsv)
    return records,dict(id='nl-nca',url=URL,edition=edition,licence='© Government of Newfoundland and Labrador. https://www.gov.nl.ca/disclaimer/',title='Newfoundland and Labrador · Non-consumption advisories',scope='Public supplies, identified buildings and provincial parks. Follow the separate scope of each restriction; do not equate with a boil-water notice.',sha256=hashlib.sha256(raw).hexdigest())
