from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import bc_fiscal


class FiscalHistoryTests(unittest.TestCase):
    def setUp(self):
        self.section = ET.fromstring(bc_fiscal.render())
        self.panels = self.section.findall('./div[@class="bc-fiscal-grid"]/div')

    def test_separate_accessible_tables(self):
        self.assertEqual(self.section.get('id'), 'bc-fiscal')
        self.assertEqual(self.section.get('aria-labelledby'), self.section.find('h2').get('id'))
        self.assertEqual(len(self.panels), 2)
        for panel in self.panels:
            table = panel.find('table')
            self.assertEqual(table.get('aria-labelledby'), panel.find('h3').get('id'))
            self.assertEqual([el.text for el in table.findall('thead/tr/th[@scope="col"]')],
                             ['Fiscal year', 'Issued', 'Resolved'])
            self.assertEqual(len(table.findall('tbody/tr/th[@scope="row"]')), len(table.findall('tbody/tr')))
            self.assertIsNone(table.find('tfoot'))
        self.assertIn('Northern Health', ''.join(self.panels[0].itertext()))
        self.assertIn('First Nations Health Authority', self.panels[1].findtext('h3'))
        self.assertIn('ISC long-term', ''.join(self.panels[1].itertext()))

    def test_source_figures_and_overlapping_years(self):
        def records(panel):
            return [tuple(cell.text for cell in row) for row in panel.findall('table/tbody/tr')]

        regional, fnha = map(records, self.panels)
        self.assertEqual([row[0] for row in regional], [f'{y}/{(y+1)%100}' for y in range(2023, 2011, -1)])
        self.assertEqual(regional[0], ('2023/24', '781', '629'))
        self.assertEqual(regional[4:7], [('2019/20', '513', '530'), ('2018/19', '503', '477'),
                                         ('2017/18', '501', '467')])
        self.assertEqual(regional[-3], ('2014/15', '274', '346'))
        self.assertEqual(regional[-1], ('2012/13', '268', '247'))
        self.assertEqual(fnha, [('2021/22', '59', '62'), ('2020/21', '33', '35'),
                                ('2019/20', '35', '26'), ('2018/19', '34', '44'),
                                ('2017/18', '39', '45')])
        for panel, pages in zip(self.panels, [['170', '113', '54', '169'], ['117']]):
            links = [a.get('href') for a in panel.iter('a')]
            self.assertTrue(all(url.startswith('https://www2.gov.bc.ca/') for url in links))
            self.assertEqual([url.split('.pdf#page=')[-1] for url in links], pages)

    def test_reject_missing_repeated_or_invalid_fiscal_counts(self):
        for rows in [(), ((2017, 1, 1), (2017, 2, 3)), ((2017, 1, 1), (2019, 2, 3)),
                     ((2017, -1, 1),), ((2017, 1, None),)]:
            with self.subTest(rows=rows), patch.object(bc_fiscal, 'FNHA', rows):
                with self.assertRaises(ValueError):
                    bc_fiscal.render()
