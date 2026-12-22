"""Authentication, account isolation, migration and regression smoke tests."""
import os, pathlib, subprocess, tempfile, shutil, time, json, urllib.request, urllib.error, http.cookiejar, sys, socket, sqlite3, base64, importlib.util, unittest.mock
ROOT=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    target=pathlib.Path(tmp)
    shutil.copy(ROOT/'server.py',target)
    shutil.copy(ROOT/'receipt_tools.py',target)
    shutil.copytree(ROOT/'static',target/'static')
    spec=importlib.util.spec_from_file_location('test_wallet_server',target/'server.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    (target/'data').mkdir(exist_ok=True)
    legacy={'mode':'real','real':{'transactions':[{'total':1234}]},'demo':{}}
    with sqlite3.connect(target/'data'/'wallet.sqlite3') as c:
        c.execute('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), value TEXT NOT NULL)')
        c.execute('INSERT INTO state VALUES (1,?)',(json.dumps(legacy),))
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    env={**os.environ,'PORT':str(port),'NROUTER_API_KEY':'','NROUTER_CHAT_ENDPOINT':'','NROUTER_VISION_MODEL':'','NROUTER_CHAT_MODEL':'','NROUTER_RECEIPT_MODEL':''}
    p=subprocess.Popen([sys.executable,str(target/'server.py')],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    base=f'http://127.0.0.1:{port}'
    def client():
        jar=http.cookiejar.CookieJar()
        return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar)),jar
    a,jar_a=client(); b,jar_b=client(); anon,_=client()
    def request(path,payload=None,opener=anon,csrf=None,expected=200,origin=None,raw=False):
        headers={'Content-Type':'application/json'}
        if csrf: headers['X-Wallet-CSRF']=csrf
        if origin: headers['Origin']=origin
        req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers=headers)
        try:
            with opener.open(req,timeout=5) as r: status=r.status; body=r.read()
        except urllib.error.HTTPError as ex: status=ex.code; body=ex.read()
        assert status==expected,(path,status,expected,body)
        return body if raw else json.loads(body)
    try:
        for i in range(50):
            try: request('/api/me',expected=401);break
            except OSError: time.sleep(.1)
        assert request('/api/health')=={'status':'ok'}
        schema=request('/openapi.json')
        assert schema['info']['title']=='AI Wallet API'
        assert all(path in schema['paths'] for path in ['/api/auth/login','/api/ocr','/api/receipt','/api/state','/api/health'])
        assert b'Swagger UI' in request('/docs',raw=True)
        request('/.env',expected=404)
        request('/server.py',expected=404)
        request('/data/wallet.sqlite3',expected=404)
        request('/api/health',origin='https://example.com',expected=403)
        def check_bad_request(data, content_type, expected):
            req=urllib.request.Request(base+'/api/auth/login',data=data,headers={'Content-Type':content_type})
            try:
                anon.open(req,timeout=5)
                raise AssertionError('Malformed request unexpectedly accepted')
            except urllib.error.HTTPError as ex:
                assert ex.code==expected,(ex.code,ex.read())
                assert ex.headers['Cache-Control']=='no-store'
                assert 'error' in json.loads(ex.read())
        check_bad_request(b'{','application/json',400)
        check_bad_request(b'[]','application/json',400)
        check_bad_request(b'{}','text/plain',400)
        print('PASS: FastAPI health endpoint, OpenAPI docs, local origin checks, private file protection, and invalid request handling.')
        assert b'Welcome back' in request('/',raw=True)
        assert b'function dashboard' in request('/app.js',raw=True)
        assert b':root' in request('/style.css',raw=True)
        request('/api/state',expected=401)
        request('/api/status',expected=401)
        request('/api/receipt',{'image':'data:image/png;base64,AAAA'},expected=401)
        request('/api/ocr',{'image':'data:image/png;base64,AAAA'},expected=401)
        request('/api/redact',{'text':'test'},expected=401)
        request('/api/local-receipt',{'text':'test'},expected=401)
        request('/api/chat',{'question':'Hi'},expected=401)
        password='LocalTestPassword!123'
        request('/api/auth/register',{'name':'Demo One','email':'one@example.test','password':password,'import_legacy':True},a)
        me=request('/api/me',opener=a); ca=me['csrf']; assert me['name']=='Demo One'
        assert any(c.name=='wallet_session' and c.has_nonstandard_attr('HttpOnly') for c in jar_a)
        assert b'Opening your wallet' in request('/',opener=a,raw=True)
        assert request('/api/state',opener=a,csrf=ca)==legacy
        request('/api/state',opener=a,expected=403)
        request('/api/state',legacy,a,csrf='invalid',expected=403)
        request('/api/state',legacy,a,csrf=ca,origin='https://example.com',expected=403)
        status=request('/api/status',opener=a,csrf=ca)
        assert status['vision'] is False and status['chat'] is False and status['receipt_ai'] is False and isinstance(status['ocr'],bool)
        state={'mode':'real','real':{'transactions':[{'total':6789}]},'demo':{}}
        assert request('/api/state',state,a,ca)['saved']
        assert request('/api/state',opener=a,csrf=ca)==state
        request('/api/auth/register',{'name':'Demo Two','email':'two@example.test','password':password,'import_legacy':True},b)
        cb=request('/api/me',opener=b)['csrf']
        assert request('/api/state',opener=b,csrf=cb) is None
        request('/api/state',state,b,ca,expected=403)
        request('/api/state',{'real':{'transactions':[]},'demo':{}},b,cb)
        assert request('/api/state',opener=a,csrf=ca)==state
        assert 'locally' in request('/api/receipt',{'image':'data:image/png;base64,AAAA'},a,ca,400)['error']
        assert 'Review' in request('/api/receipt',{'text':'test'},a,ca,400)['error']
        assert 'not configured' in request('/api/receipt',{'text':'sample text','reviewed':True},a,ca,400)['error']
        sample='SAMPLE MARKET\n2026-12-21\nUSD\nRice 12.99\nMilk 4.29\nSubtotal 17.28\nTax 0.00\nTOTAL 17.28\nAUTH CODE: 123456\nCard number: 4111 1111 1111 1111\nemail test@example.com'
        redacted=request('/api/redact',{'text':sample},a,ca)
        assert redacted['redactions']==3,redacted
        assert '4111' not in redacted['text'] and '123456' not in redacted['text'] and 'test@example.com' not in redacted['text']
        assert 'TOTAL 17.28' in redacted['text'] and 'Rice 12.99' in redacted['text']
        parsed=request('/api/local-receipt',{'text':sample},a,ca)['receipt']
        assert parsed['merchant']=='SAMPLE MARKET' and parsed['date']=='2026-12-21' and parsed['currency']=='USD' and parsed['total']==17.28 and parsed['tax']==0
        assert parsed['items']==[{'name':'Rice','price':12.99},{'name':'Milk','price':4.29}]
        ambiguous=request('/api/local-receipt',{'text':'MARKET\n01/02/2026\nTOTAL 5.00\nTOTAL 6.00'},a,ca)['receipt']
        assert ambiguous['date'] is None and ambiguous['total'] is None
        assert 'Potential sensitive' in request('/api/receipt',{'text':sample,'reviewed':True},a,ca,400)['error']
        request('/api/redact',{'text':sample},a,'invalid',403)
        print('PASS: local masking, offline parsing, uncertain field handling, and outbound sensitive text protection.')
        assert 'format' in request('/api/ocr',{'image':'data:image/png;base64,AAAA'},a,ca,400)['error']
        image='data:image/png;base64,'+base64.b64encode((ROOT/'fixtures'/'ocr-sample.png').read_bytes()).decode('ascii')
        request('/api/ocr',{'image':image},a,'invalid',expected=403)
        if status['ocr']:
            ocr=request('/api/ocr',{'image':image},a,ca)
            assert '17.28' in ocr['text'] and 'Rice' in ocr['text'],ocr
            print('PASS: actual Tesseract local OCR extracted test receipt text.')
        else:
            print('SKIP: live local OCR test because Tesseract is unavailable.')
        with unittest.mock.patch.object(module,'completion',return_value='{"merchant":"SAMPLE MARKET","total":17.28,"items":[]}') as mocked:
            result=module.extract_reviewed_text('SAMPLE MARKET\nTOTAL 17.28')
            assert result['total']==17.28
            messages=mocked.call_args.args[1]
            assert all(isinstance(m['content'],str) for m in messages)
            assert messages[1]['content'].endswith('TOTAL 17.28')
            assert 'data:image' not in str(messages)
        print('PASS: text-only receipt analysis contract with simulated AI response.')
        assert 'not configured' in request('/api/chat',{'question':'How much did I spend?','context':{}},a,ca,400)['error']
        request('/api/auth/logout',{},a,ca)
        request('/api/me',opener=a,expected=401)
        request('/api/auth/login',{'email':'one@example.test','password':'bad password'},a,expected=401)
        request('/api/auth/login',{'email':'one@example.test','password':password},a)
        new_ca=request('/api/me',opener=a)['csrf']; assert new_ca!=ca
        assert request('/api/state',opener=a,csrf=new_ca)==state
        request('/api/state',opener=a,csrf=ca,expected=403)
        with sqlite3.connect(target/'data'/'wallet.sqlite3') as c:
            rows=c.execute('SELECT salt,password_hash FROM users').fetchall()
            assert len(rows)==2 and rows[0][0]!=rows[1][0] and rows[0][1]!=rows[1][1]
            assert all(password.encode()!=row[1] for row in rows)
            assert json.loads(c.execute('SELECT value FROM state WHERE id=1').fetchone()[0])==legacy
            c.execute('UPDATE sessions SET expires=0')
        request('/api/me',opener=a,expected=401)
        print('PASS: authenticated page, registration, login, logout, expiration, CSRF, account isolation, legacy migration, password hashing, SQLite persistence, and safe unconfigured AI.')
    finally:
        p.terminate();p.wait(timeout=5)
