import json
import tempfile
import unittest
from pathlib import Path
from app import create_app, set_password
from exam import install_bank
from tests.real_bank import real_bank

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.private=Path(self.tmp.name)
        self.app=create_app(self.private); self.client=self.app.test_client()
        install_bank(self.private/'skd.sqlite3','original',real_bank(),{})
        self.csrf=self.client.get('/api/auth').json['csrf']
        self.headers={'X-CSRF-Token':self.csrf,'Origin':'http://localhost'}

        self.assertEqual(self.client.post('/api/sessions',headers=self.headers,
            json={'mode':'short','timer_enabled':False}).status_code,400)
        self.register(self.client,self.headers,'Ayu')

    def register(self,client,headers,name):
        response=client.post('/api/participant',headers=headers,json={'name':name})
        self.assertEqual(response.status_code,200)
        return response.json['name']

    def test_leaderboard_uses_best_result_per_browser_and_package(self):
        other=self.app.test_client()
        headers={'X-CSRF-Token':other.get('/api/auth').json['csrf']}
        self.assertIsNone(other.get('/api/participant').json['name'])
        self.assertEqual(other.post('/api/participant',headers=headers,json={'name':'  '}).status_code,400)
        self.assertEqual(self.register(other,headers,'  Bima  '),'Bima')

        def finish(client,auth,mode,chosen):
            session=client.post('/api/sessions',headers=auth,json={'mode':mode,'timer_enabled':False}).json
            url='/api/sessions/'+session['id']
            if chosen:
                question=session['questions'][0]
                key=self.keys[question['id']]
                response=client.patch(url+'/answers/0',headers=auth,json={
                    'selected_option_id':key,'flagged':False,'expected_revision':0,'mutation_id':'leaderboard-answer'})
                self.assertEqual(response.status_code,200)
            response=client.post(url+'/submit',headers=auth,json={'allow_blank':True})
            self.assertEqual(response.status_code,200)

        self.keys={q['id']:max(q['options'],key=lambda opt:opt['points'])['id'] for q in real_bank()}
        self.assertEqual(self.client.get('/api/leaderboard?mode=short').json,[])
        finish(other,headers,'short',True)
        finish(other,headers,'short',False)
        finish(self.client,self.headers,'short',False)
        finish(self.client,self.headers,'standard',True)
        self.assertEqual(self.client.get('/api/leaderboard?mode=short').json,[
            {'name':'Bima','score':5,'rank':1},{'name':'Ayu','score':0,'rank':2}])
        self.assertEqual(other.get('/api/leaderboard').json,[{'name':'Ayu','score':5,'rank':1}])
        self.assertEqual(other.get('/api/participant').json['name'],'Bima')

    def test_browser_history_and_atomic_reset(self):
        def start(client, headers, **fields):
            return client.post('/api/sessions',headers=headers,
                json={'mode':'short','timer_enabled':False,**fields})

        first=start(self.client,self.headers).json
        sid=first['id']
        self.client.post(f'/api/sessions/{sid}/submit',headers=self.headers,json={'allow_blank':True})
        active=start(self.client,self.headers).json
        other=self.app.test_client()
        other_headers={'X-CSRF-Token':other.get('/api/auth').json['csrf']}
        self.assertEqual(other.get('/api/sessions').json,[])
        self.assertEqual(other.get(f'/api/sessions/{sid}/review').status_code,404)
        self.assertEqual(other.get(f'/api/sessions/{active["id"]}').status_code,404)
        self.register(other,other_headers,'Bima')
        self.assertEqual(start(other,other_headers).status_code,201)

        restored=self.app.test_client()
        cookie=self.client.get_cookie('skd_browser')
        self.assertTrue(cookie.http_only)
        self.assertEqual(cookie.max_age,365*24*60*60)
        restored.set_cookie('skd_browser',cookie.value)
        self.assertEqual(restored.get('/api/sessions').json[0]['id'],active['id'])

        self.assertEqual(start(self.client,self.headers,replace_id='older').status_code,409)
        replacement=start(self.client,self.headers,replace_id=active['id'])
        self.assertEqual(replacement.status_code,201)
        self.assertEqual(start(self.client,self.headers,replace_id=active['id']).status_code,409)
        self.assertEqual(self.client.get(f'/api/sessions/{active["id"]}').status_code,410)
        self.assertEqual({row['id'] for row in self.client.get('/api/sessions').json},
            {sid,replacement.json['id']})
        self.assertEqual(len(other.get('/api/sessions').json),1)

    def test_requires_csrf_and_rejects_cross_origin(self):
        self.assertEqual(self.client.post('/api/sessions',json={'mode':'short','timer_enabled':False}).status_code,403)
        self.assertEqual(self.client.post('/api/sessions',json={'mode':'short','timer_enabled':False},
            headers={'X-CSRF-Token':self.csrf,'Origin':'http://evil.test'}).status_code,403)
        self.assertEqual(self.client.get('/api/auth',headers={'Sec-Fetch-Site':'cross-site'}).status_code,403)

    def test_keys_not_exposed_active_and_private_paths_blocked(self):
        response=self.client.post('/api/sessions',json={'mode':'short','timer_enabled':False},headers=self.headers)
        self.assertEqual(response.status_code,201)
        sid=response.json['id']
        for key in ('points','explanation','source','topic','family_id'): self.assertNotIn('"'+key+'"',response.text)
        self.assertEqual(self.client.get(f'/api/sessions/{sid}/review').status_code,409)
        for path in ('/private/skd.sqlite3','/static/../private/skd.sqlite3','/bank.py','/static/Bank_Latihan_SKD_450.json'):
            self.assertEqual(self.client.get(path).status_code,404)
        self.assertEqual(self.client.get('/api/config',headers={'Host':'evil.test'}).status_code,400)

    def test_invalid_types_are_client_errors(self):
        for data in (None,[],{'mode':'short','timer_enabled':'false'},{'mode':[], 'timer_enabled':True}):
            response=self.client.post('/api/sessions',data=json.dumps(data),content_type='application/json',headers=self.headers)
            self.assertEqual(response.status_code,400)

    def test_pages_browser_profile_and_preflight(self):
        origin='https://aluvnuno.github.io'
        base='https://aluvnuno.pythonanywhere.com'
        cloud=create_app(self.private,public_host='aluvnuno.pythonanywhere.com',pages_origin=origin)
        client=cloud.test_client(use_cookies=False)
        headers={'Origin':origin,'Sec-Fetch-Site':'cross-site'}
        preflight=client.options('/api/participant',base_url=base,headers=headers)
        self.assertEqual(preflight.status_code,204)
        self.assertEqual(preflight.headers['Access-Control-Allow-Origin'],origin)
        self.assertEqual(client.get('/api/participant',base_url=base,headers=headers).status_code,401)
        auth=client.get('/api/auth',base_url=base,headers=headers)
        self.assertEqual(auth.status_code,200)
        headers['Authorization']='Bearer '+auth.json['browser_token']
        self.assertEqual(client.post('/api/participant',base_url=base,headers=headers,json={'name':'Sita'}).status_code,200)
        self.assertEqual(client.get('/api/participant',base_url=base,headers=headers).json,{'name':'Sita'})
        headers['Origin']='https://other.example'
        self.assertEqual(client.get('/api/participant',base_url=base,headers=headers).status_code,403)

    def test_cloud_requires_configured_host_and_allows_https_origin(self):
        host='tryout.pythonanywhere.com'
        cloud=create_app(self.private,public_host=host,sqlite_wal=False)
        client=cloud.test_client()
        base='http://'+host
        auth=client.get('/api/auth',base_url=base)
        self.assertEqual(auth.status_code,200)
        self.assertTrue(auth.json['authenticated'])
        self.assertTrue(client.get_cookie('session',domain=host).secure)
        self.assertTrue(client.get_cookie('skd_browser',domain=host).secure)
        self.assertEqual(client.get('/api/auth',base_url='http://other.example').status_code,400)
        headers={'Origin':'https://'+host,'X-CSRF-Token':auth.json['csrf']}
        result=client.post('/api/participant',base_url=base,headers=headers,json={'name':'Nisa'})
        self.assertEqual(result.json,{'name':'Nisa'})
        headers['Origin']=base
        result=client.post('/api/participant',base_url=base,headers=headers,json={'name':'Nisa'})
        self.assertEqual(result.status_code,403)

    def test_lan_open_by_default_even_with_old_password_file(self):
        base='http://192.168.1.10:8767'
        set_password(self.private,'a-long-local-password')
        lan=create_app(self.private,lan=True)
        client=lan.test_client()
        auth=client.get('/api/auth',base_url=base).json
        self.assertTrue(auth['authenticated'])
        self.assertFalse(auth['password_required'])
        headers={'X-CSRF-Token':auth['csrf'],'Origin':base}
        request={'mode':'short','timer_enabled':False}
        self.assertEqual(client.post('/api/sessions',base_url=base,headers=headers,json=request).status_code,400)
        self.assertEqual(client.post('/api/participant',base_url=base,headers=headers,json={'name':'Dewi'}).status_code,200)
        self.assertEqual(client.post('/api/sessions',base_url=base,headers=headers,json=request).status_code,201)

    def test_lan_password_login_logout_and_rate_limit(self):
        with self.assertRaises(ValueError): create_app(self.private/'unconfigured',lan=True,require_password=True)
        set_password(self.private,'a-long-local-password')
        lan=create_app(self.private,lan=True,require_password=True); client=lan.test_client()
        auth=client.get('/api/auth').json
        headers={'X-CSRF-Token':auth['csrf'],'Origin':'http://localhost'}
        self.assertFalse(auth['authenticated'])
        self.assertEqual(client.get('/api/config').status_code,401)
        self.assertEqual(client.post('/api/login',json={'password':'a-long-local-password'},headers=headers).status_code,200)
        auth=client.get('/api/auth').json; headers['X-CSRF-Token']=auth['csrf']
        self.assertEqual(client.get('/api/config').status_code,200)
        self.assertEqual(client.post('/api/logout',json={},headers=headers).status_code,200)
        auth=client.get('/api/auth').json; headers['X-CSRF-Token']=auth['csrf']
        for _ in range(5): self.assertEqual(client.post('/api/login',json={'password':'wrong'},headers=headers).status_code,401)
        self.assertEqual(client.post('/api/login',json={'password':'a-long-local-password'},headers=headers).status_code,429)

    def test_actual_bank_http_save_submit_review(self):
        response=self.client.post('/api/sessions',json={'mode':'short','timer_enabled':False},headers=self.headers)
        s=response.json; q=s['questions'][0]
        data=dict(selected_option_id=q['options'][0]['id'],flagged=True,expected_revision=0,mutation_id='http-1',current_index=2)
        saved=self.client.patch(f'/api/sessions/{s["id"]}/answers/0',json=data,headers=self.headers)
        self.assertEqual(saved.status_code,200)
        final=self.client.post(f'/api/sessions/{s["id"]}/submit',json={'allow_blank':True},headers=self.headers)
        self.assertEqual(final.status_code,200)
        self.assertEqual(len(self.client.get(f'/api/sessions/{s["id"]}/review').json),60)
        self.assertEqual(self.client.get(f'/api/sessions/{s["id"]}').json['current_index'],2)
