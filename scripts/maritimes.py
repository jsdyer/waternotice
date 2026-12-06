"""Read public provincial tables. Only explicit removal or end dates close notices."""
from datetime import date, datetime
from hashlib import sha256
from html.parser import HTMLParser
import json
import re

NS = 'https://novascotia.ca/nse/water/boiladvisory.asp'
NB = 'https://www.gnb.ca/en/topic/laws-safety/health-environment-advisories/boil-orders.html'
PAST = NB[:-5] + '/past-boil-orders.html'
NS_TERMS = 'Crown copyright © Government of Nova Scotia · https://www.novascotia.ca/copyright · Independent summary by CoolCode. The province has no affiliation with this site.'
NB_TERMS = '© Government of New Brunswick · https://www.gnb.ca/en/admin/disclaimer.html'


def check(condition, message):
    if not condition:
        raise ValueError(message)


def clean(s):
    return ' '.join(s.split())


class Tables(HTMLParser):
    """Ignore copies of tables in analytics attributes. Retain visible text and time values."""
    def __init__(self, raw):
        super().__init__()
        self.tables, self.words, self.years = [], [], []
        self.table = self.row = self.cell = self.heading = None
        self.feed(raw.decode('utf-8-sig'))
        self.close()
        check(self.table is None, 'Missing or truncated advisory table')

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'h2':
            self.heading = ''
        if tag == 'table':
            check(self.table is None, 'Nested advisory table')
            self.table = []
        elif self.table is not None:
            if tag == 'tr':
                check(self.row is None, 'Overlapping rows')
                self.row = (attrs.get('class',''), [])
            elif tag in ('td','th'):
                check(self.row is not None and self.cell is None, 'Misplaced cell')
                self.cell = ['', '']
            elif tag == 'time' and self.cell is not None:
                self.cell[1] = attrs.get('datetime','')
            elif tag in ('br','p') and self.cell is not None:
                self.cell[0] += ' '

    def handle_data(self, text):
        self.words.append(text)
        if self.heading is not None:
            self.heading += text
        if self.cell is not None:
            self.cell[0] += text

    def handle_endtag(self, tag):
        if tag == 'h2' and self.heading is not None:
            if re.fullmatch(r'20\d\d',clean(self.heading)):
                self.years.append(clean(self.heading))
            self.heading = None
        if self.table is None:
            return
        if tag in ('th','td'):
            check(self.cell is not None, 'Unexpected cell end')
            self.row[1].append((clean(self.cell[0]),self.cell[1]))
            self.cell = None
        elif tag == 'tr':
            check(self.row is not None and self.cell is None, 'Incomplete row')
            self.table.append(self.row)
            self.row = None
        elif tag == 'table':
            check(self.row is None, 'Incomplete table')
            self.tables.append(self.table)
            self.table = None


def fingerprint(value):
    return sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def finish(rows, **source):
    for r in rows:
        check(r['name'] and r['issued'], 'Missing name or issue date')
        # NB moves orders to another table and may fill a previously blank flag.
        r['id'] = fingerprint([r['province'],r['name'].casefold(),r['issued']])[:20]
        if r.get('lifted'):
            check(r['lifted'] >= r['issued'][:len(r['lifted'])], 'End precedes issue')
        r.update(source_id=source['id'],url=source['url'])
    check(len({r['id'] for r in rows}) == len(rows), 'Duplicate provincial notice')
    # Fingerprint the extracted data, avoiding volatile page clocks and analytics.
    source.update(sha256=fingerprint(rows),hash_scope='parsed rows')
    return rows,source


def parse_ns(raw):
    tables = Tables(raw).tables
    check(len(tables)==2, 'Expected two Nova Scotia supply tables')
    rows, dates = [], set()
    for group,table in zip(('Municipal','Registered'),tables):
        title = group+' Public Water Supply - Boil Advisories'
        check(len(table)>=4 and table[0][1][0][0]==title, 'Wrong Nova Scotia supply table')
        check([v for v,_ in table[1][1]]==['Facility','Community','County','Boil Advisory Issued','Boil Advisory Removed'], 'NS columns changed')
        footer = table[-1][1][0]
        check(footer[0].startswith('As of '), 'Missing NS report date')
        dates.add(datetime.fromisoformat(footer[1]).date().isoformat())
        if len(table)==4 and table[2][1][0][0]=='Currently No '+title+' in Effect':
            continue
        for status,cells in table[2:-1]:
            check(len(cells)==5 and all(v for v,_ in cells[:3]), 'Incomplete NS supply row')
            facility,town,county = [v for v,_ in cells[:3]]
            issued,removed = cells[3:]
            check(status==('advisory-removed' if removed[1] else 'advisory-in-effect'), 'NS removal status changed')
            for visible,iso in (issued,removed):
                if visible or iso:
                    check(datetime.strptime(visible,'%b %d, %Y').date().isoformat()==iso, 'Inconsistent NS date')
            row = dict(province='NS',name=f'{town} · {facility}',region=county,issued=issued[1],
                       kind='BWA',title='Boil water advisory',scope=f'{group} public supply · {county} County',
                       reason='Nova Scotia does not give a reason in this table. Check the named facility for the affected supply.')
            if removed[1]:
                row['lifted'] = removed[1]
            rows.append(row)
    check(len(dates)==1,'NS table dates disagree')
    return finish(rows,id='ns-supplies',title='Nova Scotia public water supplies',edition=dates.pop(),url=NS,
                  scope='Municipal and registered supplies. The date is the province’s list display date. A facility entry can cover just that supply. Removed dates come from the same tables.',licence=NS_TERMS)


def parse_nb(raw,past):
    page = Tables(raw)
    text = clean(' '.join(page.words))
    headers = ['Location','Do Not Drink'] + (['Start Date','End Date'] if past else ['Date issued']) + ['Reason']
    if past:
        check('Past boil orders' in text and len(page.years)==len(page.tables) and
              set(str(y) for y in range(2020,2027))<=set(page.years), 'Incomplete NB archive')
        edition = 'No single edition date supplied'
    else:
        check('Current boil orders' in text, 'Expected current NB section')
        empty = re.search(r'\b(?:there are )?(?:currently )?no (?:current |active )?boil (?:water )?orders\b',text,re.I)
        check(len(page.tables)==1 or (not page.tables and empty), 'Expected current NB table or explicit empty report')
        match = re.search(r'Last updated: (\w+ \d{1,2}, \d{4})',text)
        edition = datetime.strptime(match[1],'%B %d, %Y').date().isoformat() if match else 'Page date unavailable'
    rows = []
    for table in page.tables:
        check(table and [v.replace(' (yyyy/mm/dd)','') for v,_ in table[0][1]]==headers, 'NB columns or empty state changed')
        if not past and empty and (len(table)==1 or
                (len(table)==2 and len(table[1][1])==1 and empty[0].lower() in table[1][1][0][0].lower())):
            continue
        check(len(table)>1, 'Empty NB table without explicit explanation')
        for _,cells in table[1:]:
            values = [v for v,_ in cells]
            check(len(values)==len(headers) and values[1].lower() in ('','no','yes'), 'Unexpected NB order or flag')
            name,flag,start = values[:3]
            dnd = flag.lower()=='yes'
            row = dict(province='NB',name=name,issued=datetime.strptime(start,'%Y/%m/%d').date().isoformat(),
                       kind='DND' if dnd else 'NB order',
                       title='Do not drink' if dnd else 'Order on provincial boil list',
                       reason=values[-1] or 'No reason supplied.',
                       scope='New Brunswick “Do Not Drink” field · '+(flag or 'blank. Confirm instructions with the supplier.'))
            if not past:
                row['scope'] += ' · The printed page date can lag changes to the list.'
            if past:
                end = values[3]
                row['lifted'] = end if re.fullmatch(r'20\d\d',end) else datetime.strptime(end,'%Y/%m/%d').date().isoformat()
                if len(row['lifted'])==4:
                    row['scope'] += ' · Only the end year was published.'
            rows.append(row)
    return finish(rows,id='nb-past' if past else 'nb-orders',title='New Brunswick past orders' if past else 'New Brunswick current orders',
                  edition=edition,url=PAST if past else NB,licence=NB_TERMS,
                  scope=('The province’s archive begins in 2020. End dates come directly from its past orders tables.' if past else
                         'The edition is the printed page date, which can lag table changes.')+
                        ' A blank Do Not Drink field gives no answer. Check local instructions.')


def ns_capture(raw):
    # Only accept the province's explicit outage page. Unknown layouts still fail.
    if (b'class="boil-error"' in raw and b'Advisory data outage:' in raw and
            b'currently experiencing an outage with the boil water advisory data' in raw and
            b'<table' not in raw.lower()):
        print('::warning::Nova Scotia reports an advisory data outage. This capture excludes that source.')
        return [],dict(id='ns-outage',title='Nova Scotia advisory data unavailable',
                       edition='Publisher reported an outage',url=NS,licence=NS_TERMS,
                       scope='No Nova Scotia supplies were checked in this capture. See all saved editions for earlier records and confirm instructions locally.',
                       sha256=fingerprint('Nova Scotia publisher outage'),hash_scope='outage status')
    return parse_ns(raw)


def collect(fetch):
    groups = [ns_capture(fetch(NS)),parse_nb(fetch(NB),False),parse_nb(fetch(PAST),True)]
    rows = [r for batch,_ in groups for r in batch]
    check(len({r['id'] for r in rows})==len(rows),'Conflicting listed and ended orders')
    return rows,[s for _,s in groups]
