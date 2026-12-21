import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import isc


class AdvisoryTests(unittest.TestCase):
    def test_source_status_controls_lifting(self):
        record = dict(CommunityNum='001', AdvisoryID='7', WaterSystemName='Test', AdvisoryType='Boil water advisory',
                      DateSet='2020-09-15', DateLTDWASet='', DateExpected='2022-05-04')
        community = dict(CommunityNum='001', CommunityName='Example', ProvinceAcronym='PE', LTDWACurrent=[record], LTDWALifted=[])
        feed = dict(GenerateDate='2023-02-01', data=[community])
        result = isc.parse(feed)['records'][0]
        self.assertEqual(('isc-7', '', ''), (result['id'], result['long_term'], result['lifted']))
        community.update(LTDWALifted=[record], LTDWACurrent=[])
        self.assertEqual(isc.parse(feed)['records'][0]['lifted'], '2022-05-04')
        community['LTDWACurrent'] = [record]
        with self.assertRaises(ValueError):
            isc.parse(feed)

    def test_province_neighbours_and_ambiguous_names(self):
        groups = {
            '002': [dict(community='River & Lake', province='ON')],
            '001': [dict(community='River & Lake', province='ON')],
            '003': [dict(community='River & Lake', province='BC')],
            '004': [dict(community='Shore', province='ON')],
        }
        labels, links = isc.browse_links(groups)
        self.assertEqual(labels['001'], 'River & Lake (ISC 001)')
        self.assertEqual(labels['002'], 'River & Lake (ISC 002)')
        self.assertEqual(labels['003'], 'River & Lake')
        self.assertIn('href="../001/">Previous · River &amp; Lake (ISC 001)', links['002'])
        self.assertIn('href="../004/">Next · Shore', links['002'])
        self.assertNotIn('href="../003/"', links['002'])
        self.assertNotIn('Previous', links['001'])
        self.assertNotIn('Next', links['004'])
        self.assertEqual(links['003'].count('<a '), 1)
        self.assertIn('href="../#province-BC"', links['003'])

    def test_edition_has_a_unique_page_for_each_community(self):
        from tempfile import TemporaryDirectory
        import shutil
        with TemporaryDirectory() as tmp:
            stage = Path(tmp)
            shutil.copytree(isc.ROOT/'web/data', stage/'data')
            (stage/'index.html').write_text('<!-- isc-summary -->')
            (stage/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"/>')
            isc.generate(stage, json.loads((isc.ROOT/'tool.json').read_text()))
            codes = {r['community_id'] for r in json.loads((stage/'data/isc.json').read_text())['records']}
            self.assertEqual(codes, {p.parent.name for p in (stage/'isc').glob('*/index.html')})
            for code in codes:
                path = f'https://coolcode.ca/waternotice/isc/{code}/'
                self.assertIn(f'rel="canonical" href="{path}"', (stage/'isc'/code/'index.html').read_text())
