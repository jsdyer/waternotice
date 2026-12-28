"""Capture and publish ISC's long-term drinking water advisory map records."""
import json
from collections import Counter, defaultdict
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://isc.gc.ca/eng/1620925418298/1620925434679'
FEED = 'https://www.sac-isc.gc.ca/DAM/DAM-ISC-SAC/DAM-WTR/STAGING/texte-text/lTDWA_map_data_1572010201618_eng.txt'
SCOPE = ('Indigenous Services Canada (ISC) tracks long-term drinking water advisories on public water systems '
         'on reserves it supports. A long-term advisory has been in effect for at least one year. '
         'The record applies to the named system. Other systems serving the same community can have different histories.')
SAFETY = ('For conditions today, contact the First Nation or local water operator. '
          'A missing record gives no assurance about drinking water quality.')
EXAMPLES = ('001', '122')


def parse(payload):
    edition = date.fromisoformat(payload['GenerateDate']).isoformat()
    records = []
    ids = set()
    for community in payload['data']:
        for key, status in [('LTDWACurrent', 'Active'), ('LTDWALifted', 'Lifted')]:
            for item in community[key] or []:
                code = str(community['CommunityNum'])
                if not code.isdigit() or str(item['CommunityNum']) != code:
                    raise ValueError('Mismatched community identifier')
                advisory_id = 'isc-' + str(item['AdvisoryID'])
                if advisory_id in ids:
                    raise ValueError('Duplicate advisory identifier')
                ids.add(advisory_id)
                # The map labels DateExpected "Advisory lifted date" in the lifted series only.
                dates = [item['DateSet'], item['DateLTDWASet'], item['DateExpected'] if status == 'Lifted' else '']
                parsed = [date.fromisoformat(d) for d in dates if d]
                if parsed != sorted(parsed):
                    raise ValueError('Advisory dates are out of sequence')
                row = dict(id=advisory_id, community_id=code, community=community['CommunityName'].strip(),
                           province=community['ProvinceAcronym'], system=item['WaterSystemName'].strip(),
                           kind=item['AdvisoryType'].strip(), status=status, issued=dates[0],
                           long_term=dates[1], lifted=dates[2])
                if not all(row[k] for k in ('community', 'system', 'kind', 'province')):
                    raise ValueError('Incomplete advisory identity')
                records.append(row)
    if not records:
        raise ValueError('Empty ISC advisory list')
    return dict(edition=edition, source=SOURCE, feed=FEED, records=sorted(records, key=lambda r:r['id']))


def refresh():
    path = ROOT / 'web/data/isc.json'
    with urlopen(Request(FEED, headers={'User-Agent':'CoolCode Water Notice (coolcode.ca/waternotice/)'}), timeout=60) as response:
        data = parse(json.load(response))
    if path.exists():
        old = json.loads(path.read_text())
        if old['edition'] > data['edition'] or len(data['records']) < 0.85 * len(old['records']):
            raise ValueError('Older or unexpectedly incomplete ISC feed; retaining prior capture')
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n')
    tmp.replace(path)


def card(r):
    dates = [('Advisory issued', r['issued']), ('Became long-term', r['long_term'])]
    if r['status'] == 'Lifted':
        dates.append(('Lifted', r['lifted']))
    terms = ''.join(f'<dt>{label}</dt><dd>{escape(value or "Date not supplied")}</dd>' for label, value in dates)
    return (f'<article class="record" id="{escape(r["id"])}"><h3>{escape(r["system"])}</h3>'
            f'<p><strong>{escape(r["status"])} in the source edition</strong> · {escape(r["kind"])}</p><dl>{terms}</dl>'
            f'<a href="#{escape(r["id"])}">Link to this advisory · {escape(r["id"])}</a></article>')


def browse_links(groups):
    """Keep alphabetical neighbours within one province and one ISC edition."""
    provinces = defaultdict(list)
    names = {}
    for code, rows in groups.items():
        provinces[rows[0]['province']].append(code)
        names[code] = rows[0]['community']

    links = {}
    for province, codes in provinces.items():
        codes.sort(key=lambda code: (names[code].casefold(), code))
        repeated = Counter(names[code].casefold() for code in codes)
        for code in codes:
            if repeated[names[code].casefold()] > 1:
                names[code] += f' (ISC {code})'
        for index, code in enumerate(codes):
            items = []
            for direction, offset in [('Previous', -1), ('Next', 1)]:
                if 0 <= index + offset < len(codes):
                    other = codes[index + offset]
                    items.append(f'<a href="../{escape(other)}/">{direction} · {escape(names[other])}</a>')
            items.append(f'<a href="../#province-{quote(province, safe="")}">All {escape(province)} communities in this edition</a>')
            links[code] = ('<nav class="history-links" aria-label="ISC histories by name in this province">'
                           + ''.join(items) + '</nav>')
    return names, links


def generate(stage, tool):
    snapshot = json.loads((stage / 'data/isc.json').read_text())
    groups = defaultdict(list)
    for row in snapshot['records']:
        groups[row['community_id']].append(row)
    base = tool['url'] + 'isc/'
    edition = escape(snapshot['edition'])
    counts = Counter(r['status'] for r in snapshot['records'])
    overview = f'{counts["Active"]} active and {counts["Lifted"]} lifted long-term advisories in the ISC source edition dated {edition}.'
    attribution = (f'<p>Source edition {edition}. <a href="{SOURCE}">Indigenous Services Canada advisory map and definitions</a> · '
                   f'<a href="{FEED}">Publisher data</a></p>')
    related = ('<p><a href="https://coolcode.ca/welllayers/">Well Layers</a> · '
               '<a href="https://coolcode.ca/field-notes/provincial-records-without-false-equivalence/">How to compare provincial records</a></p>')
    sitemap = ET.parse(stage / 'sitemap.xml')
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    def write(code, title, description, body):
        prefix = '../../' if code else '../'
        route = base + (code + '/' if code else '')
        folder = stage / 'isc' / code
        folder.mkdir(parents=True, exist_ok=True)
        page = (f'<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                f'<title>{escape(title)} · Water Notice</title><meta name="description" content="{escape(description, quote=True)}">'
                f'<link rel="stylesheet" href="{prefix}style.css?v=lookup"></head><body data-tool-id="waternotice"><header>'
                f'<a href="{prefix}">Water Notice</a><a href="https://coolcode.ca/">CoolCode</a></header><main class="archive-guide"><h1>{escape(title)}</h1>'
                f'<p>{escape(description)}</p><p class="notice">{SAFETY}</p>{body}{attribution}{related}</main></body></html>')
        (folder / 'index.html').write_text(add_search_metadata(page, dict(tool, url=route, title=title, description=description)))
        ET.SubElement(ET.SubElement(sitemap.getroot(), ns+'url'), ns+'loc').text = 'https://coolcode.ca' + route
    listings = defaultdict(list)
    labels, links_by_code = browse_links(groups)
    for code, rows in sorted(groups.items(), key=lambda pair:(pair[1][0]['community'].casefold(), pair[0])):
        first = rows[0]
        name, province = first['community'], first['province']
        title = f'{labels[code]}, {province} drinking water advisory history'
        counts = Counter(r['status'] for r in rows)
        description = (f'In its {edition} edition, Indigenous Services Canada listed {counts["Active"]} active '
                       f'and {counts["Lifted"]} lifted long-term advisories for named water systems at {name}.')
        sections = []
        jumps = []
        for status in ('Active', 'Lifted'):
            records = sorted((r for r in rows if r['status']==status), key=lambda r:r['issued'], reverse=True)
            if not records:
                continue
            key = status.lower()
            jumps.append(f'<a href="#{key}">{status} ({len(records)})</a>')
            sections.append(f'<section id="{key}"><h2>{status} in the {edition} edition</h2>'
                            + ''.join(card(r) for r in records) + '</section>')
        nav = '<p class="isc-jumps">' + ' · '.join(jumps + [f'<a href="{SOURCE}">Check the official ISC map</a>']) + '</p>'
        write(code, title, description, nav + ''.join(sections) + f'<p>{SCOPE}</p>' + links_by_code[code]
              + '<p><a href="../">Browse all communities in the ISC list</a></p>')
        label = f'{labels[code]} ({len(rows)})'
        terms = ' '.join(sorted({r['system'] for r in rows} | {r['status'] for r in rows} | {province, name, code}))
        listings[province].append(f'<li data-search="{escape(terms, quote=True)}"><a href="./{code}/">{escape(label)}</a></li>')
    jumps = ''.join(f'<a href="#province-{quote(province, safe="")}">{escape(province)}</a>' for province in sorted(listings))
    directory = ''.join(f'<section id="province-{escape(province)}"><h2>{escape(province)}</h2><ul>{"".join(links)}</ul></section>'
                        for province, links in sorted(listings.items()))
    write('', 'First Nations drinking water advisories by community', overview, f'<p>{SCOPE}</p><form id="isc-filter" hidden><label for="isc-query">Find a community or water system</label>'
          f'<input type="search" id="isc-query" placeholder="Try Abegweit or Cape Croker"><p id="isc-count" role="status"></p></form>'
          f'<nav id="isc-provinces" class="history-links" aria-label="Jump to a province">{jumps}</nav>'
          f'<div id="isc-list">{directory}</div><script type="module" src="../isc-filter.mjs"></script>')
    sitemap.write(stage / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    featured = ''.join(f'<li><a href="./isc/{code}/">{escape(groups[code][0]["community"])}</a></li>' for code in EXAMPLES if code in groups)
    index = stage / 'index.html'
    index.write_text(index.read_text().replace('<!-- isc-summary -->', '<section><h2>First Nations water system histories</h2>'
                    f'<p>{overview} {SCOPE}</p><p><a href="./isc/">Browse systems by province and community</a></p><ul>{featured}</ul></section>'))


if __name__ == '__main__':
    refresh()
