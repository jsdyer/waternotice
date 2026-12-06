import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from maritimes import parse_ns,parse_nb


def table(header,row):
    def tr(values,tag):
        return '<tr>'+''.join(f'<{tag}>{v}</{tag}>' for v in values)+'</tr>'
    return '<table>'+tr(header,'th')+tr(row,'td')+'</table>'


def ns():
    out=''
    for group in ('Municipal','Registered'):
        title=group+' Public Water Supply - Boil Advisories'
        cells=['Mill','ÉTANG','County','<time datetime="2026-11-01">Nov 01, 2026</time>',
               '<time datetime="2026-11-04">Nov 04, 2026</time>']
        supply='<tr class="advisory-removed">'+''.join('<td>'+v+'</td>' for v in cells)+'</tr>'
        empty='<tr><td>Currently No '+title+' in Effect</td></tr>'
        out+=('<table><tr><th>'+title+'</th></tr>'
              '<tr><th>Facility</th><th>Community</th><th>County</th><th>Boil Advisory Issued</th><th>Boil Advisory Removed</th></tr>'
              +(empty if group=='Municipal' else supply)+
              '<tr><td>As of <time datetime="2026-11-04T10:40:00-04:00">November 4</time></td></tr></table>')
    return out.encode()


def current():
    return ('Current boil orders'+table(['Location','Do Not Drink','Date issued<br>(yyyy/mm/dd)','Reason'],
            ['A &amp; B','&nbsp;','2021/12/15','Repairs'])).encode()


def past():
    return ('Past boil orders'+''.join('<h2>'+str(y)+'</h2>'+
            table(['Location','Do Not Drink','Start Date','End Date','Reason'],
                  ['A &amp; B','Yes' if y==2020 else 'No',str(y)+'/12/15',
                   str(y+1) if y==2024 else str(y+1)+'/1/03','Repairs'])
            for y in range(2026,2019,-1))).encode()


class MaritimeTests(unittest.TestCase):
    def test_only_explicit_outage_can_omit_ns(self):
        from maritimes import ns_capture
        outage=b'<dl class="boil-error"><dt>Advisory data outage:</dt><dd>We are currently experiencing an outage with the boil water advisory data.</dd></dl>'
        rows,source=ns_capture(outage)
        self.assertEqual((rows,source['id']),([], 'ns-outage'))
        self.assertEqual(ns_capture(ns())[1]['id'],'ns-supplies')
        for invalid in (b'No tables',outage+b'<table></table>'):
            with self.assertRaises(ValueError):
                ns_capture(invalid)

    def test_facility_and_removal(self):
        rows,source=parse_ns(ns())
        self.assertEqual(source['edition'],'2026-11-04')
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['name'],'ÉTANG · Mill')
        self.assertEqual(rows[0]['lifted'],'2026-11-04')
        self.assertEqual(parse_ns(ns().replace(b'10:40',b'20:40'))[1],source)
        for raw in (ns()[:-5],ns().replace(b'advisory-removed',b'advisory-in-effect'),
                    ns().replace(b'Nov 04',b'Nov 05'),ns().replace(b'County',b'District')):
            with self.assertRaises(ValueError):
                parse_ns(raw)

    def test_order_identity_blank_flags_and_year_precision(self):
        listed=parse_nb(current(),False)[0][0]
        self.assertIn('blank',listed['scope'])
        self.assertNotIn('lifted',listed)
        rows=parse_nb(past(),True)[0]
        self.assertEqual(rows[-2]['id'],listed['id'])
        self.assertEqual(rows[-2]['lifted'],'2022-01-03')
        self.assertEqual(rows[-1]['kind'],'DND')
        self.assertEqual(rows[2]['lifted'],'2025')
        self.assertIn('Only the end year',rows[2]['scope'])

    def test_no_orders_must_be_explicit(self):
        self.assertEqual(parse_nb(b'Current boil orders. There are currently no boil orders.',False)[0],[])
        for raw in (b'Current boil orders',current().replace(b'&nbsp;',b'Unknown')):
            with self.assertRaises(ValueError):
                parse_nb(raw,False)
        for raw in (past().replace(b'<h2>2020',b'<h2>2021'),past().replace(b'2021/1/03',b'2019/1/03')):
            with self.assertRaises(ValueError):
                parse_nb(raw,True)
