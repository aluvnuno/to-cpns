import unittest
from pathlib import Path
from import_bank import compare_pdf,import_original
from tests.real_bank import original_bank

class ImportTests(unittest.TestCase):
    def test_original_pdf_all_fields_match_json(self):
        pdf=Path(__file__).resolve().parents[1]/'private/sources/Bank_Latihan_SKD_450.pdf'
        results,pages=compare_pdf(pdf,original_bank())
        self.assertEqual(len(pages),450)
        self.assertEqual(len(results),0,results[:5])

    def test_broken_option_in_copy_is_quarantined_before_pdf_comparison(self):
        import tempfile,json
        source=Path(__file__).resolve().parents[1]/'private/sources'
        raw=json.loads((source/'Bank_Latihan_SKD_450.json').read_text(encoding='utf8'))
        raw[0]['options'].pop();raw[0]['weights'].pop()
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder);edited=folder/'edited-copy.json';edited.write_text(json.dumps(raw),encoding='utf8')
            report=import_original(folder/'private',edited,source/'Bank_Latihan_SKD_450.pdf','broken-copy-test')
            self.assertEqual(report['active_count'],449)
            self.assertTrue(any(f['id']=='TIU-001' and f['severity']=='error' for f in report['findings']))
