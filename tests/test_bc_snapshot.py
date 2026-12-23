from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import bc_snapshot


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.section = ET.fromstring(bc_snapshot.render())
        self.panels = {el.get('data-area'): el for el in self.section.findall('div[@data-area]')}

    def test_controls_sources_and_fallback(self):
        self.assertEqual(self.section.get('id'), 'bc-snapshot')
        label = self.section.find('label[@id="area-tools"]')
        self.assertIsNotNone(label.get('hidden'))
        self.assertEqual(label.get('for'), 'bc-area')
        options = label.findall('select[@id="bc-area"]/option')
        self.assertEqual([(opt.get('value'), opt.text) for opt in options],
                         [(key, panel.findtext('h3')) for key, panel in self.panels.items()])
        for panel in self.panels.values():
            self.assertIsNone(panel.get('hidden'))
            table = panel.find('table')
            self.assertEqual(table.get('aria-labelledby'), panel.find('h3').get('id'))
            self.assertEqual([el.text for el in table.findall('thead/tr/th[@scope="col"]')],
                             ['Year', 'Boil', 'Quality', 'Avoid', 'Total'])
        urls = [link.get('href') for link in self.section.iter('a')]
        self.assertTrue(all(url.startswith('https://www2.gov.bc.ca/') for url in urls))
        self.assertEqual([url.split('.pdf#page=')[-1] for url in urls], ['169', '108', '40', '52', '53'])

    def test_regional_totals_and_stacked_bars(self):
        # 2023/24 Figure 6.3, years ascending. Watch the changed 2023 column order.
        totals = {
            'all': [521, 529, 541, 603, 691, 647, 663, 725, 803, 864, 862],
            'island': [32, 17, 23, 34, 90, 44, 44, 43, 43, 38, 26],
            'northern': [44, 56, 53, 56, 48, 58, 78, 124, 160, 160, 151],
            'coastal': [39, 45, 49, 52, 52, 56, 59, 52, 57, 65, 71],
            'interior': [399, 405, 408, 454, 496, 483, 473, 495, 534, 591, 604],
            'fraser': [7, 6, 8, 7, 5, 6, 9, 11, 9, 10, 10],
        }
        self.assertEqual(self.panels.keys(), totals.keys())
        for key, values in totals.items():
            rows = self.panels[key].findall('table/tbody/tr')
            self.assertEqual(len(rows), 22)
            for year, (row, graph) in enumerate(reversed(list(zip(rows[::2], rows[1::2]))), 2014):
                self.assertEqual(row.findtext('th[@scope="row"]'), str(year))
                cells = row.findall('td')
                self.assertEqual(int(cells[3].text), values[year - 2014])
                if year == 2014:
                    self.assertEqual(cells[2].text, '—')
                    self.assertEqual(cells[2].get('aria-label'), 'Not collected')
                counts = [int(c.text) if c.text != '—' else 0 for c in cells[:3]]
                self.assertEqual(sum(counts), values[year - 2014])
                bars = graph.findall('td[@colspan="5"]/span[@class="bc-bar"][@aria-hidden="true"]/i')
                self.assertEqual([b.get('style') for b in bars],
                                 [f'width:{100 * n / max(values):.4f}%' for n in counts])

    def test_counts_by_type(self):
        rows = self.panels['all'].findall('table/tbody/tr[th]')
        self.assertEqual([tuple(c.text for c in row.findall('td')[:3]) for row in reversed(rows)], [
            ('471', '50', '—'), ('476', '50', '3'), ('491', '48', '2'), ('541', '58', '4'),
            ('601', '82', '8'), ('568', '68', '11'), ('576', '69', '18'), ('602', '104', '19'),
            ('654', '122', '27'), ('700', '131', '33'), ('686', '137', '39'),
        ])

    def test_reject_transcription_errors(self):
        for year, first in [(2014, (30, 2, 0)), (2015, (14, 2, None)), (2024, (26, 1, 0)),
                            (2024, (27, -1, 0)), (2024, (25, 1))]:
            with self.subTest(year=year, first=first), patch.dict(bc_snapshot.SNAPSHOTS):
                bc_snapshot.SNAPSHOTS[year] = (first,) + bc_snapshot.SNAPSHOTS[year][1:]
                with self.assertRaises(ValueError):
                    bc_snapshot.render()
