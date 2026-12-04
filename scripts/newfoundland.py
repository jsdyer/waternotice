"""Read NL's public-system boil-water reports, preserving separate events on a supply."""
import collections
import datetime as dt
import hashlib
import re
import subprocess

BASE = 'https://www.mae.gov.nl.ca/wrmd/BWA_Reports/'
SOURCES = {
    'nl-listed': BASE + 'BWA_Summary_Community.pdf',
    'nl-lifted': BASE + 'BWA_Summary_Lifted.pdf',
}
CREDIT = '© Government of Newfoundland and Labrador. Provincial public water supply reports. https://www.gov.nl.ca/disclaimer/'


def date(text):
    return dt.datetime.strptime(text, '%b %d, %Y').date().isoformat()


def ordered(words):
    return ' '.join(word for y,x,word in sorted(words))


def parse(tsv, source):
    # Poppler word boxes preserve wrapped names, partial service areas and reasons.
    # Both reports use a fixed landscape layout with different date columns.
    lifted = source == 'nl-lifted'
    edges = ([0,154,274,400,448,495,566,640,724,769,1010] if lifted else
             [0,160,291,425,482,545,615,710,754,1010])
    pages = collections.defaultdict(list)
    for line in tsv.splitlines():
        f = line.split('\t')
        if f[0]=='5':
            pages[int(f[1])].append((float(f[7]),float(f[6]),f[11]))
    if not pages:
        raise ValueError('NL report has no text')
    records, editions = [], set()
    for page,words in pages.items():
        header = ordered(w for w in words if w[0]<76)
        footer = ordered(w for w in words if w[0]>572 and 460<=w[1]<540)
        if (footer!=f'Page {page} of {len(pages)}' or 'Boil Water Advisories' not in header
                or ('Lifted in the Last 30 Days' in header)!=lifted
                or not all(s in header for s in ('Community','Source Name','Issue Date','Code'))):
            raise ValueError(f'NL report heading or pagination changed on page {page}')
        stamp = ordered(w for w in words if w[0]<40 and w[1]>=860)
        edition = dt.datetime.strptime(stamp,'%B %d, %Y').date().isoformat()
        editions.add(edition)
        body = [w for w in words if 76<=w[0]<=572]
        def column(row,i):
            return ordered(w for w in row if edges[i]<=w[1]<edges[i+1])
        starts = sorted(y for y,x,t in body if edges[-4]<=x<edges[-3] and re.fullmatch('[A-Z][a-z]{2}',t))
        if not starts or min(w[0] for w in body)<starts[0]-3:
            raise ValueError(f'NL missing row date on page {page}')
        for start,stop in zip(starts,starts[1:]+[580]):
            row = [w for w in body if start-3<=w[0]<stop-3]
            fields = [column(row,i) for i in range(len(edges)-1)]
            name, area, supply, region, water, population = fields[:6]
            issued,code,reason = date(fields[-3]),fields[-2],fields[-1]
            ended = date(fields[6]) if lifted else ''
            if (not all((name,area,supply,region,reason)) or water not in ('GW','SW')
                    or not re.fullmatch('[A-Z][A-Z0-9]*',code)
                    or not re.fullmatch('[0-9,]*',population)
                    or issued>edition or (ended and not issued<=ended<=edition)):
                raise ValueError(f'Check NL fields on page {page}: {fields}')
            key = '|'.join(['NL',name,area,supply,issued,code,reason])
            records.append(dict(id=hashlib.sha256(key.encode()).hexdigest()[:20],
                province='NL',source_id=source,name=name,issued=issued,kind='BWA',
                title='Boil water advisory · '+supply,reason=reason,scope=area,region=region,
                supply=supply,reason_code=code,lifted=ended,url=SOURCES[source]))
    if len(editions)!=1 or len({r['id'] for r in records})!=len(records):
        raise ValueError('NL inconsistent dates or duplicate advisories')
    return records, editions.pop()


def collect(fetch):
    rows, sources = [], []
    for key,url in SOURCES.items():
        pdf=fetch(url)
        tsv=subprocess.check_output(['pdftotext','-tsv','-','-'],input=pdf).decode()
        batch,edition=parse(tsv,key)
        rows.extend(batch)
        lifted=key=='nl-lifted'
        sources.append(dict(id=key,url=url,edition=edition,licence=CREDIT,
            title='Newfoundland and Labrador · '+('Boil notices lifted in the last 30 days' if lifted else 'Listed boil notices'),
            scope='Public supplies only. '+('A lifting date applies only to the specified notice.' if lifted else
                'Check the separate provincial non-consumption list and your supplier for instructions.'),
            sha256=hashlib.sha256(pdf).hexdigest()))
    if len({r['id'] for r in rows})!=len(rows):
        raise ValueError('NL lists disagree on a notice. Check both reports.')
    return rows,sources
