import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import quebec
from regions import duration

HEADER="""<tr><th>Municipalité</th><th>Nom de l’installation de distribution</th><th>Numéro</th>
<th>Type d'avis</th><th>Avis en vigueur depuis</th></tr><tr><th>Ébullition</th><th>Non-consommation</th></tr>"""
EMPTY="<tr><td>Aucun avis n&#39;est en vigueur dans cette région.</td></tr>"
ROW="""<tr><td>Test</td><td>Example</td><td>123</td><td><img src="/case.gif"></td>
<td><img src="/casepleine.gif"></td><td>2026/11/10</td></tr>"""


def page(row):
    tables=''.join(f'<span class="TitreInter">Installations {kind}municipales</span><table>{HEADER}{body}</table>'
                   for kind,body in [('',row),('non ',EMPTY)])
    return ('<h3>Région administrative de Montréal</h3>'+tables+'Dernière mise à jour : 5 décembre 2026').encode()


class RegionalTests(unittest.TestCase):
    def test_types_empty_and_dates(self):
        self.assertEqual(quebec.parse(6,page(ROW))['places'],{'Test':[0,1]})
        self.assertEqual(quebec.parse(6,page(ROW.replace('case.gif','temp').replace('casepleine.gif','case.gif').replace('temp','casepleine.gif')))['places'],{'Test':[1,0]})
        self.assertEqual(quebec.parse(6,page(EMPTY))['places'],{})
        self.assertEqual(duration('2026-05-24','2026-06-16'),23)
        with self.assertRaises(ValueError):
            duration('2026-06-16','2026-05-24')

    def test_reject_ambiguous_incomplete_or_misdirected_reports(self):
        for row in [ROW+ROW,ROW.replace('case.gif','casepleine.gif'),ROW.replace('case.gif','unknown.gif'),'',ROW.replace('2026/','2027/')]:
            with self.assertRaises(ValueError):
                quebec.parse(6,page(row))
        with self.assertRaises(ValueError):
            quebec.parse(5,page(ROW))
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'qc.json'
            path.write_text('{}')
            with self.assertRaises(ValueError):
                quebec.update(path,lambda tag:dict(edition=str(tag)))
            self.assertEqual(json.loads(path.read_text()),{})
