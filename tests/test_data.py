import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from refresh import parse_mb,parse_sk
class SourceTests(unittest.TestCase):
 def test_manitoba_pagination_and_missing_fields_fail_closed(self):
  with self.assertRaises(ValueError):parse_mb({'exceededTransferLimit':True,'features':[]})
  with self.assertRaises(ValueError):parse_mb({'features':[]})
 def test_missing_advisory_is_not_inferred_from_empty_capture(self):
  with self.assertRaises(ValueError):parse_sk('Some unrelated PDF')
 def test_dates_and_source_labels_survive(self):
  rows=parse_mb({'features':[{'attributes':{'System_Name':'Example','Issue_Date':1704153600000,'Advisory_Category':'Public','Regional_Health_Authority':'R','Operating_Period':'Year Round','Timeframe_to_Resolve':'Long-term'}}]})
  self.assertEqual(rows[0]['issued'],'2024-01-02');self.assertEqual(rows[0]['kind'],'BWA');self.assertNotIn('lifted',rows[0]);self.assertIn('not supplied',rows[0]['reason'])
