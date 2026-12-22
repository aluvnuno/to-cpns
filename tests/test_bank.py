import copy
import unittest
from bank import audit_bank
from tests.real_bank import real_bank, original_bank

class BankTests(unittest.TestCase):
    def test_original_counts_and_weights(self):
        raw=original_bank()
        self.assertEqual(len(raw),450)
        valid, findings = audit_bank(raw)
        self.assertEqual(len(valid),450)
        self.assertFalse([f for f in findings if f['severity']=='error'])

    def test_orthography_options_keep_meaningful_case(self):
        originals=original_bank()
        q=next(q for q in originals if q['id']=='TWK-148')
        self.assertIn('diPeriksa',[o['text'] for o in q['options']])
        self.assertIn('diperiksa',[o['text'] for o in q['options']])
        self.assertEqual(len(audit_bank([q])[0]),1)

    def test_atasan_and_terbatas_are_not_positional_option_references(self):
        valid,findings=audit_bank(original_bank())
        for q in valid:
            if q['id'] in ('TKP-041','TKP-087'):self.assertTrue(q['shuffle_options'])
        self.assertFalse([f for f in findings if f['type']=='referential_options'])

    def test_corrupted_copy_of_original_quarantined(self):
        for change in ('few_options','bool_points','duplicate_id','duplicate_text','two_keys','empty_explanation'):
            with self.subTest(change=change):
                raw=real_bank()
                if change=='few_options': raw[0]['options'].pop()
                if change=='bool_points': raw[0]['options'][0]['points']=True
                if change=='duplicate_id': raw.append(copy.deepcopy(raw[0]))
                if change=='duplicate_text': raw[0]['options'][1]['text']=raw[0]['options'][0]['text']
                if change=='two_keys':
                    for option in raw[0]['options']: option['points']=5
                if change=='empty_explanation': raw[0]['explanation']=''
                valid, findings=audit_bank(raw)
                self.assertNotIn('TIU-001',[q['id'] for q in valid])
                self.assertTrue(any(f['severity']=='error' for f in findings))
