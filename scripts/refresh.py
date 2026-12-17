"""Retain dated advisory captures without interpreting disappearance as clearance."""
import datetime as dt,hashlib,json,re,subprocess,tempfile,urllib.request
from pathlib import Path
if __package__:
    from . import newfoundland, maritimes, quebec, nl_nonconsumption
else:
    import newfoundland, maritimes, quebec, nl_nonconsumption
ROOT=Path(__file__).resolve().parents[1]
SK='https://waterquality.saskatchewan.ca/GoCReports/EnvActive.pdf'
MB='https://services.arcgis.com/mMUesHYPkXjaFGfS/arcgis/rest/services/Current_BWAPWS/FeatureServer/0'
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'CoolCode WaterNotice public source capture'}),timeout=90)as response:return response.read()
def record_id(province,name,issued,kind):return hashlib.sha256((province+'|'+name+'|'+issued+'|'+kind).encode()).hexdigest()[:20]
def parse_sk(text):
    if 'Water Security Agency'not in text or 'PDWA'not in text or 'EBWO'not in text:raise ValueError('SK report changed')
    edition=re.search(r'Created on:\s*(\w{3}, \d{1,2} \w{3} \d{4} \d\d:\d\d:\d\d CST)',text)
    if not edition:raise ValueError('SK edition absent')
    results=[]
    for page in text.split('\f'):
        if 'Community, system or area affected'not in page:continue
        lines=page.split('Community, system or area affected',1)[1].splitlines()[1:];current=None
        for line in lines:
            if line.startswith('Created on:'):break
            match=re.search(r'\d{2}-[A-Za-z]{3}-\d{2}',line[40:57])
            if match:
                if current:results.append(current)
                kind=[]
                if line[110:120].strip()=='1':kind.append('PDWA')
                if line[120:130].strip()=='1':kind.append('EBWO')
                if not kind:raise ValueError('SK advisory type columns changed')
                current=dict(province='SK',source_id='sk-wsa',name='',issued=dt.datetime.strptime(match[0],'%d-%b-%y').date().isoformat(),kind=' + '.join(kind),title='',reason='',scope='WSA / Ministry of Environment regulated waterworks',url=SK)
            if current:
                for key,start,end in [('name',0,42),('title',57,110),('reason',130,len(line))]:
                    value=line[start:end].strip()
                    if value:current[key]+=(' 'if current[key]else'')+value
        if current:results.append(current)
    # A date is required per record; fail closed on changing layout or duplicate identities.
    date_rows=len(re.findall(r'^.{40,44}\d{2}-[A-Za-z]{3}-\d{2}',text,re.M))
    if len(results)!=date_rows or not results:raise ValueError('SK parsed record count mismatch')
    for r in results:r['id']=record_id('SK',r['name'],r['issued'],r['kind'])
    if len({r['id']for r in results})!=len(results):raise ValueError('Duplicate SK advisories')
    return results,edition[1]
def parse_mb(data):
    if data.get('error')or data.get('exceededTransferLimit'):raise ValueError('Incomplete Manitoba response')
    rows=[]
    for f in data['features']:
        a=f['attributes'];name=a['System_Name'];issued=dt.datetime.fromtimestamp(a['Issue_Date']/1000,dt.timezone.utc).date().isoformat()
        rows.append(dict(id=record_id('MB',name,issued,'BWA'),province='MB',source_id='mb-public-bwa',name=name,issued=issued,kind='BWA',title='Boil Water Advisory',reason='Reason not supplied in this source layer.',scope=a['Advisory_Category'],region=a['Regional_Health_Authority'],operating_period=a['Operating_Period'],source_timeframe=a['Timeframe_to_Resolve'],url='https://www.gov.mb.ca/sd/water/drinking-water/advisory/index.html'))
    if not rows or len({r['id']for r in rows})!=len(rows):raise ValueError('Empty or duplicate MB capture')
    return rows
def main():
    now=dt.datetime.now(dt.timezone.utc).isoformat();pdf=fetch(SK)
    with tempfile.TemporaryDirectory()as tmp:
        p=Path(tmp)/'report.pdf';p.write_bytes(pdf);text=subprocess.check_output(['pdftotext','-layout',str(p),'-'],text=True)
    sk,edition=parse_sk(text);schema=json.loads(fetch(MB+'?f=json'));mb_raw=fetch(MB+'/query?where=1%3D1&outFields=System_Name,Issue_Date,Advisory_Category,Regional_Health_Authority,Operating_Period,Timeframe_to_Resolve&returnGeometry=false&f=json');mb=parse_mb(json.loads(mb_raw))
    mb_edition=dt.datetime.fromtimestamp(schema['editingInfo']['dataLastEditDate']/1000,dt.timezone.utc).isoformat()
    sources=[dict(id='sk-wsa',title='Saskatchewan WSA / Environment active advisories',edition=edition,url=SK,scope='WSA / Environment regulated systems only. Saskatchewan Health Authority systems and unlisted private wells are outside this capture.',licence='© Government of Saskatchewan. Reproduced accurately for non-commercial use; https://www.saskatchewan.ca/Copyright',sha256=hashlib.sha256(pdf).hexdigest()),dict(id='mb-public-bwa',title='Manitoba public water systems: current BWA layer',edition=mb_edition,url=MB,scope='Public-system boil-water advisories only. Avoidance advisories, semi-public systems and private wells are outside this layer.',licence='Government of Manitoba — Manitoba Open Data Licence; https://www.gov.mb.ca/legal/copyright.html',sha256=hashlib.sha256(mb_raw).hexdigest())]
    nl, nl_sources = newfoundland.collect(fetch)
    sources.extend(nl_sources)
    nca, nca_source = nl_nonconsumption.collect(fetch)
    sources.append(nca_source)
    nl.extend(nca)
    atlantic, atlantic_sources = maritimes.collect(fetch)
    sources.extend(atlantic_sources)
    rows=sorted(sk+mb+nl+atlantic,key=lambda r:(r['province'],r['name'],r['issued']));digest=hashlib.sha256(json.dumps([sources,rows],sort_keys=True).encode()).hexdigest()[:20];data=ROOT/'web/data';captures=data/'captures';captures.mkdir(parents=True,exist_ok=True)
    path=captures/(digest+'.json');index_path=data/'index.json';index=json.loads(index_path.read_text())if index_path.exists()else{'captures':[]}
    status_path=data/'status.json'
    previous=json.loads(status_path.read_text()) if status_path.exists() else {}
    outage=any(s['id']=='ns-outage' for s in sources)
    if outage and 'ns-supplies' not in previous.get('source_editions',{}) and not previous.get('ns_checked_at'):
        raise ValueError('No previously verified Nova Scotia edition')
    if not path.exists():
        capture=dict(id=digest,retrieved_at=now,sources=sources,records=rows);path.write_text(json.dumps(capture,ensure_ascii=False,indent=1)+'\n');index['captures'].append(dict(id=digest,retrieved_at=now,count=len(rows)))
    index.update(latest=digest,checked_at=now,record_count=len(rows))
    index_path.write_text(json.dumps(index,indent=2)+'\n')
    last_ns=previous.get('ns_checked_at',previous.get('checked_at')) if outage else now
    status=dict(checked_at=now,ns_checked_at=last_ns,unavailable=['ns-supplies'] if outage else [],
                record_count=len(rows),source_editions={s['id']:s['edition'] for s in sources},
                source_counts={s['id']:sum(r['source_id']==s['id'] for r in rows)
                               for s in sources if s['id']!='ns-outage'})
    status_path.write_text(json.dumps(status,indent=2)+'\n')
    print(f'{len(rows)} provincial records. {len(index["captures"])} retained captures.')
    # This independent regional summary is outside the retained notice captures.
    target=data/'quebec.json'
    try:
        quebec.update(target)
    except (OSError,ValueError) as error:
        previous=json.loads(target.read_text())
        previous['failed']=now[:10]
        target.write_text(json.dumps(previous,ensure_ascii=False,indent=2)+'\n')
        print(f'::warning::Québec check failed. Retained the last complete regional summary. {error}')

if __name__=='__main__':main()
