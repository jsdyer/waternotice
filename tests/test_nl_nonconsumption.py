import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from nl_nonconsumption import parse

class NonConsumptionTests(unittest.TestCase):
    def test_three_sections_and_scope(self):
        raw=(ROOT/'tests/fixtures/nl-nca-2026-12-14.tsv').read_text()
        rows,edition=parse(raw)
        self.assertEqual(edition,'2026-12-14')
        self.assertEqual(len(rows),15)
        self.assertTrue(all(r['kind']=='DND' and not r['lifted'] for r in rows))
        grates=next(r for r in rows if r['name']=='Grates Cove')
        self.assertEqual(grates['issued'],'2026-12-11')
        self.assertIn('Arsenic',grates['reason'])
        self.assertEqual(sum(r['name'].startswith('Piccadilly') for r in rows),2)
        self.assertTrue(all('Building only' in r['scope'] for r in rows if r['name'].startswith(('Fogo','Burlington'))))
        self.assertIn('remainder of the season',next(r['scope'] for r in rows if r['name']=='Notre Dame'))
        with self.assertRaises(ValueError):parse(raw.replace('Provincial','Other'))
