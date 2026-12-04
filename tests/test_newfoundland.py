import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from newfoundland import parse
from results import archive


def report(lifted):
    header='Boil Water Advisories'+(' Lifted in the Last 30 Days' if lifted else '')
    words=[(20,20,header),(864,20,'December 03, 2026'),(24,65,'Community Source Name Issue Date Code'),
           (468,577,'Page 1 of 1'),(24,86,'Rocky Harbour'),(24,98,'Extension'),
           (156 if lifted else 162,86,'Rocky Harbour'),(276 if lifted else 294,86,'Gull Pond'),
           (413 if lifted else 442,86,'W'),(459 if lifted else 501,86,'SW'),
           (654 if lifted else 627,86,'Oct'),(675 if lifted else 646,86,'26, 2026'),
           (739 if lifted else 721,86,'D1'),(774 if lifted else 758,86,'Partial area'),
           (774 if lifted else 758,98,'repairs')]
    if lifted:
        words.append((576,86,'Nov 20, 2026'))
    return '\n'.join(f'5\t1\t0\t0\t0\t0\t{x}\t{y}\t0\t0\t100\t{word}' for x,y,word in words)


class NewfoundlandTests(unittest.TestCase):
    def test_wrapping_and_distinct_lift(self):
        active,edition=parse(report(False),'nl-listed')
        lifted,_=parse(report(True),'nl-lifted')
        self.assertEqual(edition,'2026-12-03')
        self.assertEqual(active[0]['name'],'Rocky Harbour Extension')
        self.assertEqual(active[0]['reason'],'Partial area repairs')
        self.assertEqual(active[0]['lifted'],'')
        self.assertEqual(lifted[0]['issued'],'2026-10-26')
        self.assertEqual(lifted[0]['lifted'],'2026-11-20')
        self.assertEqual(active[0]['id'],lifted[0]['id'])
        other,_=parse(report(False).replace('26, 2026','11, 2026'),'nl-listed')
        self.assertNotEqual(other[0]['id'],lifted[0]['id'])
        sources=[dict(id='nl-listed',edition=edition),dict(id='nl-lifted',edition=edition)]
        history=archive([dict(id=str(i),retrieved_at=str(i),sources=sources,records=rows)
                         for i,rows in enumerate([active+other,lifted+other,other])])
        self.assertEqual(len(history['records']),2)
        self.assertEqual(history['events'][active[0]['id']],{'0':'listed','1':'2026-11-20'})

    def test_reject_changed_layout_partial_reports_and_impossible_dates(self):
        for before,after in [('Page 1 of 1','Page 1 of 2'),('Community','District'),('Nov 20','Jan 20'),('SW','?')]:
            with self.assertRaises(ValueError):
                parse(report(True).replace(before,after),'nl-lifted')
        with self.assertRaises(ValueError):
            parse(report(False),'nl-lifted')
