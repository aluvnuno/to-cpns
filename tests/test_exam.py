import json
import random
import tempfile
import unittest
from pathlib import Path
from exam import Engine, DomainError, install_bank
from tests.real_bank import real_bank

class ExamTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.sqlite3'; self.now=1000000
        self.bank=real_bank()
        self.keys={q['id']:max(q['options'],key=lambda o:o['points'])['id'] for q in self.bank}
        self.engine=Engine(self.path,clock=lambda:self.now,rng=random.Random(7))
        install_bank(self.path,'original-v1',self.bank,{'test_copy_of_original':True})

    def test_standard_three_sessions_unseen_then_remaining_tkp(self):
        seen=set()
        for _ in range(3):
            s=self.engine.create('standard',True)
            ids={q['id'] for q in s['questions']}
            self.assertEqual(len(ids),110); self.assertFalse(ids & seen); seen |= ids
            self.assertEqual([sum(q['category']==c for q in s['questions']) for c in ('TWK','TIU','TKP')],[30,35,45])
            with self.assertRaises(DomainError): self.engine.create('short',True)
            self.engine.submit(s['id'],allow_blank=True)
        s=self.engine.create('standard',False)
        self.assertEqual(sum(q['id'] not in seen for q in s['questions'] if q['category']=='TKP'),15)

    def test_short_seven_sessions_no_repeat(self):
        seen=set()
        for _ in range(7):
            s=self.engine.create('short',False); ids={q['id'] for q in s['questions']}
            self.assertEqual(len(ids),60); self.assertFalse(ids & seen); seen |= ids
            self.engine.submit(s['id'],allow_blank=True)

    def test_ack_retry_revision_and_restart(self):
        s=self.engine.create('short',True); oid=s['questions'][0]['options'][0]['id']
        saved=self.engine.save(s['id'],0,oid,True,0,'edit-1')
        self.assertEqual(saved['revision'],1)
        self.assertEqual(self.engine.save(s['id'],0,oid,True,0,'edit-1')['revision'],1)
        with self.assertRaises(DomainError) as err: self.engine.save(s['id'],0,None,False,0,'edit-2')
        self.assertEqual(err.exception.status,409)
        resumed=Engine(self.path,clock=lambda:self.now).get(s['id'])
        self.assertEqual(resumed['questions'][0]['options'],s['questions'][0]['options'])
        self.assertEqual(resumed['questions'][0]['selected_option_id'],oid)
        self.assertTrue(resumed['questions'][0]['flagged']); self.assertEqual(resumed['deadline_at'],1003300)

    def test_deadline_locks_before_save_and_keeps_earlier_answer(self):
        s=self.engine.create('standard',True)
        self.engine.save(s['id'],0,self.keys[s['questions'][0]['id']],False,0,'ontime')
        self.now += 6000
        with self.assertRaises(DomainError): self.engine.save(s['id'],1,self.keys[s['questions'][1]['id']],False,0,'late')
        final=self.engine.get(s['id'])
        self.assertEqual(final['status'],'expired'); self.assertEqual(final['result']['total'],5)
        self.assertIsNone(final['questions'][1]['selected_option_id'])

    def test_timer_off_blank_policy_idempotent_finalization(self):
        s=self.engine.create('short',False); self.now+=999999
        self.assertIsNone(self.engine.get(s['id'])['deadline_at'])
        with self.assertRaises(DomainError): self.engine.submit(s['id'])
        final=self.engine.submit(s['id'],allow_blank=True)
        self.assertEqual(final['result']['total'],0)
        self.assertEqual(self.engine.submit(s['id'])['result'],final['result'])
        with self.assertRaises(DomainError): self.engine.save(s['id'],0,None,False,0,'late')

    def test_real_keys_maximum_no_leak_immutable_history(self):
        s=self.engine.create('standard',False)
        payload=json.dumps(s)
        for key in ('points','explanation','source','family_id','topic'):
            self.assertNotIn('"'+key+'"',payload)
        with self.assertRaises(DomainError): self.engine.review(s['id'])
        for i,q in enumerate(s['questions']): self.engine.save(s['id'],i,self.keys[q['id']],False,0,f'e-{i}')
        final=self.engine.submit(s['id'])
        self.assertEqual(final['result']['total'],550); self.assertTrue(final['result']['meets_target'])
        self.assertEqual([final['result']['categories'][c]['score'] for c in ('TWK','TIU','TKP')],[150,175,225])
        with self.assertRaises(ValueError): install_bank(self.path,'original-v1',self.bank,{})
        install_bank(self.path,'original-v2',self.bank,{})
        self.assertEqual(self.engine.get(s['id'])['result'],final['result'])
        self.assertEqual(len(self.engine.review(s['id'])),110)

    def test_tkp_all_weights_and_invalid_option(self):
        s=self.engine.create('short',False)
        source={q['id']:q for q in self.bank}
        indices=[i for i,q in enumerate(s['questions']) if q['category']=='TKP'][:5]
        for weight,i in enumerate(indices,1):
            q=source[s['questions'][i]['id']]; oid=next(o['id'] for o in q['options'] if o['points']==weight)
            self.engine.save(s['id'],i,oid,False,0,f'weight-{weight}')
        with self.assertRaises(DomainError): self.engine.save(s['id'],0,'unknown',False,0,'bad')
        result=self.engine.submit(s['id'],allow_blank=True)['result']
        self.assertEqual(result['categories']['TKP']['score'],15)
        self.assertEqual(result['categories']['TKP']['optimal'],1)
        self.assertEqual(result['categories']['TKP']['suboptimal'],4)

    def test_total_above_311_does_not_replace_subtest_threshold(self):
        s=self.engine.create('standard',False)
        for i,q in enumerate(s['questions']):
            if q['category']!='TWK':self.engine.save(s['id'],i,self.keys[q['id']],False,0,f'key-{i}')
        result=self.engine.submit(s['id'],allow_blank=True)['result']
        self.assertEqual(result['total'],400);self.assertFalse(result['meets_target'])

    def test_backup_restore(self):
        s=self.engine.create('short',False); oid=s['questions'][0]['options'][0]['id']
        self.engine.save(s['id'],0,oid,True,0,'x')
        dest=Path(self.tmp.name)/'backup.sqlite3'; self.engine.backup(dest)
        self.assertEqual(Engine(dest,clock=lambda:self.now).get(s['id']),self.engine.get(s['id']))

    def test_empty_bank_blocks_session(self):
        e=Engine(Path(self.tmp.name)/'empty.sqlite3')
        with self.assertRaises(DomainError) as err: e.create('standard',True)
        self.assertIn('bank',str(err.exception).lower())
