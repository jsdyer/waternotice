"""Compute local totals. Keep the official installation details at the regional source."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from html import unescape
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen

BASE = 'https://www.environnement.gouv.qc.ca/eau/potable/avisebullition/'
INDEX = 'https://www.quebec.ca/agriculture-environnement-et-ressources-naturelles/eau/potable-usees-pluviales/eau-potable/qualite-eau-potable/avis-ebullition-avis-non-consommation/liste-avis-ebullition-non-consommation'
REGIONS = ['Bas-Saint-Laurent','Saguenay—Lac-Saint-Jean','Capitale-Nationale','Mauricie','Estrie','Montréal','Outaouais','Abitibi-Témiscamingue','Côte-Nord','Nord-du-Québec','Gaspésie—Îles-de-la-Madeleine','Chaudière-Appalaches','Laval','Lanaudière','Laurentides','Montérégie','Centre-du-Québec']
MONTHS = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()


def plain(s):
    return ' '.join(unescape(re.sub('<[^>]+>', ' ', s)).split())


def parse(tag, raw):
    text = raw.decode('utf-8-sig')
    region = REGIONS[tag-1]
    heading = re.search(r'<h3[^>]*>(.*?)</h3>', text, re.S)
    when = re.search(r'Dernière mise à jour\s*:\s*(\d+)\s+(\w+)\s+(\d{4})', plain(text))
    if not heading or not plain(heading[1]).endswith(region) or not when:
        raise ValueError(f'Unexpected Québec region or date at {tag}')
    edition = date(int(when[3]), MONTHS.index(when[2])+1, int(when[1]))
    tables = re.findall(r'<span class="TitreInter">(Installations.*?)</span>\*?\s*<table[^>]*>(.*?)</table>', text, re.S)
    if len(tables) != 2:
        raise ValueError('Expected municipal and non-municipal tables')
    places, seen = {}, set()
    for index, (caption, table) in enumerate(tables):
        headers = [plain(h).replace('’', chr(39)) for h in re.findall(r'<th\b[^>]*>(.*?)</th>', table, re.S)]
        expected = ['Municipalité',"Nom de l'installation de distribution",'Numéro',"Type d'avis",
                    'Avis en vigueur depuis','Ébullition','Non-consommation']
        if ('non municipales' in caption) != bool(index) or headers != expected:
            raise ValueError('Québec advisory columns changed')
        body = [re.findall(r'<td\b[^>]*>(.*?)</td>', tr, re.S) for tr in re.findall(r'<tr\b[^>]*>(.*?)</tr>',table,re.S)[2:]]
        if len(body)==1 and len(body[0])==1 and plain(body[0][0])=="Aucun avis n'est en vigueur dans cette région.":
            continue
        if not body:
            raise ValueError('Missing Québec table body')
        for cells in body:
            if len(cells)!=6:
                raise ValueError('Unexpected Québec row')
            town, system, number = map(plain,cells[:3])
            flags = [re.findall(r'/((?:case|casepleine)\.gif)"', cell) for cell in cells[3:5]]
            if any(len(f) != 1 for f in flags):
                raise ValueError('Expected one marker per Québec notice column')
            flags = [f[0] for f in flags]
            if not town or not system or not number or flags not in (['casepleine.gif','case.gif'],['case.gif','casepleine.gif']):
                raise ValueError('Unknown Québec notice type or system')
            issued = datetime.strptime(plain(cells[5]),'%Y/%m/%d').date()
            identity = (town,number,issued,tuple(flags))
            if identity in seen or issued>edition:
                raise ValueError('Duplicate or future Québec entry')
            seen.add(identity)
            places.setdefault(town,[0,0])[flags.index('casepleine.gif')]+=1
    if len(seen)!=text.count('casepleine.gif'):
        raise ValueError('Unparsed Québec notice')
    return dict(region=region,edition=edition.isoformat(),url=BASE+f'transit.asp?tag={tag}',places=dict(sorted(places.items())))


def read(tag):
    request=Request(BASE+'liste_avis.asp',data=f'tag={tag}'.encode(),headers={'User-Agent':'CoolCode Water Notice regional statistics'})
    with urlopen(request,timeout=40) as response:
        return parse(tag,response.read())


def update(path, reader=read):
    with ThreadPoolExecutor(max_workers=3) as pool:
        regions=list(pool.map(reader,range(1,18)))
    if len({r['edition'] for r in regions})!=1:
        raise ValueError('Québec dates differ across regions')
    if path.exists() and json.loads(path.read_text())['regions'][0]['edition'] > regions[0]['edition']:
        raise ValueError('Québec edition moved backwards')
    data=dict(checked=datetime.now(timezone.utc).date().isoformat(),regions=regions)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':
    update(Path(__file__).resolve().parents[1]/'web/data/quebec.json')
