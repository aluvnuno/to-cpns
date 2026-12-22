import argparse
import hashlib
import ipaddress
import json
import os
import secrets
import time
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit
from flask import Flask, g, jsonify, request, session, send_from_directory
from itsdangerous import BadSignature, URLSafeSerializer, URLSafeTimedSerializer
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash
from exam import DomainError, Engine, connect

ROOT=Path(__file__).resolve().parent

def set_password(private_dir,password):
    if not isinstance(password,str) or len(password)<12: raise ValueError('Gunakan kata sandi minimal 12 karakter.')
    private=Path(private_dir); private.mkdir(parents=True,exist_ok=True)
    target=private/'auth.json'; temporary=private/'auth.json.tmp'
    temporary.write_text(json.dumps({'password_hash':generate_password_hash(password),'generation':secrets.token_hex(16)}),encoding='utf-8')
    temporary.replace(target)

def create_app(private_dir=None,lan=False,*,require_password=False,public_host=None,sqlite_wal=True,pages_origin=None):
    if pages_origin and (not public_host or require_password):
        raise ValueError("GitHub Pages memerlukan mode HTTPS publik tanpa kata sandi.")
    private=Path(private_dir or ROOT/'private'); private.mkdir(parents=True,exist_ok=True)
    auth_path=private/'auth.json'
    if require_password and not auth_path.exists():
        raise ValueError('Atur kata sandi terlebih dahulu. Jalankan: python manage.py password')
    secret_path=private/'secret.key'
    try:
        with secret_path.open('xb') as stream: stream.write(secrets.token_bytes(32))
    except FileExistsError: pass
    app=Flask(__name__,static_folder=None)
    app.config.update(SECRET_KEY=secret_path.read_bytes(),MAX_CONTENT_LENGTH=16384,
        SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Strict',SESSION_COOKIE_SECURE=bool(public_host),
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12))
    engine=Engine(private/'skd.sqlite3',wal=sqlite_wal); app.extensions['engine']=engine

    profile_cookie='skd_browser'
    signer=URLSafeSerializer(app.secret_key,salt=profile_cookie)

    pages_signer=URLSafeTimedSerializer(app.secret_key,salt='skd-pages-browser')
    pages_lifetime=365*24*60*60

    def profile():
        if 'profile' not in g:
            try:
                g.profile=signer.loads(request.cookies.get(profile_cookie,''))
            except BadSignature:
                g.profile=secrets.token_urlsafe(24)
        g.remember_profile=True
        return g.profile

    def auth_settings():
        return json.loads(auth_path.read_text(encoding='utf-8')) if require_password else None

    def logged_in():
        auth=auth_settings()
        return auth is None or session.get('auth_generation')==auth['generation']

    def csrf():
        if 'csrf' not in session: session['csrf']=secrets.token_urlsafe(32)
        return session['csrf']

    def body():
        value=request.get_json(silent=True)
        if not isinstance(value,dict): raise DomainError('Body harus berupa objek JSON.')
        return value

    @app.before_request
    def guard():
        host=request.host.split(':')[0].strip('[]')
        if public_host and request.host!=public_host:
            raise DomainError('Host tidak diizinkan.',400)
        if not public_host and host not in ('localhost','127.0.0.1'):
            try: permitted=lan and ipaddress.ip_address(host).is_private
            except ValueError: permitted=False
            if not permitted: raise DomainError('Host tidak diizinkan.',400)
        if pages_origin and request.path.startswith('/api/') and request.headers.get('Origin')==pages_origin:
            g.pages=True
            if request.method=='OPTIONS': return '',204
            token=request.headers.get('Authorization','')
            if token.startswith('Bearer '):
                try:
                    g.profile=pages_signer.loads(token[7:],max_age=pages_lifetime)
                except BadSignature:
                    pass
            if request.path=='/api/auth' and request.method=='GET': return
            if 'profile' not in g:
                raise DomainError('Profil browser perlu dimuat ulang.',401)
            if request.path in ('/api/login','/api/logout'):
                raise DomainError('Akses ini tidak memerlukan login.',404)
            return
        if request.headers.get('Sec-Fetch-Site')=='cross-site': raise DomainError('Permintaan lintas situs ditolak.',403)
        if request.method not in ('GET','HEAD','OPTIONS'):
            origin=request.headers.get('Origin')
            if origin and (urlsplit(origin).netloc!=request.host or urlsplit(origin).scheme!=('https' if public_host else request.scheme)):
                raise DomainError('Origin tidak diizinkan.',403)
            token=request.headers.get('X-CSRF-Token','')
            if not session.get('csrf') or not secrets.compare_digest(session['csrf'],token): raise DomainError('Token keamanan tidak sesuai. Muat ulang halaman.',403)
        if request.path.startswith('/api/') and request.path not in ('/api/auth','/api/login') and not logged_in():
            raise DomainError('Silakan masuk.',401)

    @app.after_request
    def security_headers(response):
        response.headers.update({'Cache-Control':'no-store','X-Content-Type-Options':'nosniff',
            'Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
            'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"})
        if pages_origin:
            response.vary.add('Origin')
        if g.get('pages'):
            response.headers.update({
                'Access-Control-Allow-Origin':pages_origin,
                'Access-Control-Allow-Methods':'GET, POST, PATCH, OPTIONS',
                'Access-Control-Allow-Headers':'Authorization, Content-Type',
                'Access-Control-Max-Age':'600',
            })
        elif g.get('remember_profile'):
            response.set_cookie(profile_cookie,signer.dumps(g.profile),max_age=365*24*60*60,
                httponly=True,samesite='Strict',secure=bool(public_host) or request.is_secure)
        return response

    @app.errorhandler(DomainError)
    def domain_error(error): return jsonify(error=str(error)),error.status

    @app.errorhandler(HTTPException)
    def http_error(error): return jsonify(error='Permintaan tidak tersedia.'),error.code

    @app.get('/')
    def index(): return send_from_directory(ROOT/'static','index.html')

    @app.get('/static/<name>')
    def asset(name):
        if name not in ('app.js','style.css','queue.js'): raise DomainError('Tidak ditemukan.',404)
        return send_from_directory(ROOT/'static',name)

    @app.get('/api/auth')
    def auth_state():
        if g.get('pages'):
            browser=g.get('profile') or secrets.token_urlsafe(24)
            return jsonify(authenticated=True,password_required=False,browser_token=pages_signer.dumps(browser))
        if logged_in():
            browser=profile()
            if not lan and not public_host and not request.cookies.get(profile_cookie):
                engine.claim_legacy(browser)
        return jsonify(authenticated=logged_in(),password_required=auth_settings() is not None,csrf=csrf())

    @app.post('/api/login')
    def login():
        password=body().get('password')
        if not isinstance(password,str) or len(password)>512: raise DomainError('Kata sandi tidak valid.')
        auth=auth_settings()
        if auth is None: return jsonify(authenticated=True,csrf=csrf())
        now=time.time(); address=request.remote_addr or 'unknown'; limited=False; ok=False
        with connect(engine.path) as db:
            db.execute('BEGIN IMMEDIATE')
            attempt=db.execute('SELECT count,reset_at FROM login_attempts WHERE address=?',(address,)).fetchone()
            count=attempt['count'] if attempt and attempt['reset_at']>now else 0
            reset=attempt['reset_at'] if attempt and attempt['reset_at']>now else now+600
            if count>=5: limited=True
            else:
                ok=check_password_hash(auth['password_hash'],password)
                if ok: db.execute('DELETE FROM login_attempts WHERE address=?',(address,))
                else: db.execute('INSERT OR REPLACE INTO login_attempts VALUES(?,?,?)',(address,count+1,reset))
        if limited: raise DomainError('Terlalu banyak percobaan. Coba lagi setelah 10 menit.',429)
        if not ok: raise DomainError('Kata sandi tidak sesuai.',401)
        session.clear(); session['auth_generation']=auth['generation']; session.permanent=True
        browser=profile()
        if not lan and not public_host and not request.cookies.get(profile_cookie):
            engine.claim_legacy(browser)
        return jsonify(authenticated=True,csrf=csrf())

    @app.post('/api/logout')
    def logout():
        session.clear(); return jsonify(authenticated=False,csrf=csrf())

    @app.get('/api/config')
    def config():
        c=engine.config(); audit=c.pop('bank_audit') or {}
        c['audit_status']=audit.get('summary','Audit substansi belum lengkap.')
        return jsonify(c)

    @app.get('/api/participant')
    def participant(): return jsonify(name=engine.participant_name(profile()))

    @app.post('/api/participant')
    def register_participant(): return jsonify(name=engine.register_participant(profile(),body().get('name')))

    @app.get('/api/leaderboard')
    def leaderboard(): return jsonify(engine.leaderboard(request.args.get('mode','standard')))

    @app.get('/api/sessions')
    def sessions_list(): return jsonify(engine.history(profile=profile()))

    @app.post('/api/sessions')
    def new_session():
        data=body()
        browser=profile()
        if not engine.participant_name(browser):
            raise DomainError('Isi nama peserta sebelum memulai ujian.',400)
        return jsonify(engine.create(data.get('mode'),data.get('timer_enabled'),data.get('accessible',False),
            profile=browser,replace_id=data.get('replace_id'))),201

    @app.get('/api/sessions/<sid>')
    def get_session(sid): return jsonify(engine.get(sid,profile=profile()))

    @app.patch('/api/sessions/<sid>/answers/<int:ordinal>')
    def answer(sid,ordinal):
        d=body()
        if not {'selected_option_id','flagged','expected_revision','mutation_id'}<=d.keys(): raise DomainError('Data simpan tidak lengkap.')
        return jsonify(engine.save(sid,ordinal,d['selected_option_id'],d['flagged'],d['expected_revision'],d['mutation_id'],d.get('current_index'),profile=profile()))

    @app.post('/api/sessions/<sid>/submit')
    def submit(sid): return jsonify(engine.submit(sid,body().get('allow_blank',False),profile=profile()))

    @app.get('/api/sessions/<sid>/result')
    def result(sid):
        s=engine.get(sid,profile=profile())
        if s['status']=='active': raise DomainError('Hasil belum tersedia.',409)
        return jsonify(s['result'])

    @app.get('/api/sessions/<sid>/review')
    def review(sid): return jsonify(engine.review(sid,profile=profile()))
    return app

if __name__=='__main__':
    from waitress import serve
    parser=argparse.ArgumentParser(); parser.add_argument('--host',default='127.0.0.1'); parser.add_argument('--port',type=int,default=8767)
    parser.add_argument('--private-dir',type=Path,default=ROOT/'private')
    parser.add_argument('--require-password',action='store_true',help='Minta kata sandi akses server')
    args=parser.parse_args(); lan=args.host not in ('127.0.0.1','localhost','::1')
    application=create_app(args.private_dir,lan=lan,require_password=args.require_password)
    print(f'SKD Tryout: http://{args.host}:{args.port} (Ctrl+C untuk berhenti)',flush=True)
    serve(application,host=args.host,port=args.port,threads=4,max_request_body_size=16384)
