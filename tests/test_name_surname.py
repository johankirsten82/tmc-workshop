#!/usr/bin/env python3
"""NAME + SURNAME (base VER 17, Johan 28 Nov 2026).
New join requests use two required boxes. Saved display name is "Name Surname"
(trimmed, single spaces). Existing users are left as they are. Re-sign-in after
reinstall still uses the GRV name-match rule (including Johan's aliases → jakirsten)
and a stored one-word name can still sign in. Admin approval shows the full name.
    python3 tests/test_name_surname.py /path/to/base-or-app
360px shots: /workspace/tmc-base-name-shots/ and <app>/tests/shots/name-*.png
Nothing is published or sent to Google."""
import os,sys,re,json,shutil,socket,subprocess,tempfile,threading,time,urllib.request
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from join_fill import fill_join
APP=os.path.abspath(sys.argv[1]);HERE=os.path.dirname(os.path.abspath(__file__));P=F=0
SHOTS=os.path.join(APP,'tests','shots');os.makedirs(SHOTS,exist_ok=True)
OUT=SHOTS  # Assets sample: do not overwrite the official /workspace/tmc-base-name-shots reference
def ok(c,m):
    global P,F
    if c:P+=1
    else:F+=1
    print(('  PASS ' if c else '  FAIL ')+m,flush=True)
def free():s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p
TMP=tempfile.mkdtemp(prefix='namesur-');GA,GB,WP=free(),free(),free()
def build(sub,app_id,port):
    d=os.path.join(TMP,sub)
    shutil.copytree(APP,d,ignore=shutil.ignore_patterns('tests','shots*','.git','*.zip','patches','*.bak*'))
    ip=os.path.join(d,'index.html');s=open(ip,encoding='utf-8').read()
    C=json.loads(re.search(r'/\*CONFIG\*/(.*?)/\*END\*/',s,re.S).group(1))
    C.update(APP_ID=app_id,SYNC_URL='http://127.0.0.1:%d/exec'%port,SYNC_CODE='',NAME='Test '+app_id,SHORT='T'+app_id)
    s=re.sub(r'/\*CONFIG\*/.*?/\*END\*/','/*CONFIG*/'+json.dumps(C,ensure_ascii=False,indent=1)+'/*END*/',s,flags=re.S)
    open(ip,'w',encoding='utf-8').write(s)
    return C
CA=build('appa','nsa',GA);CB=build('appb','nsb',GB)
GAS=os.path.join(APP,'sync','Code.gs')
gas=[subprocess.Popen(['node',os.path.join(HERE,'gas_server.js'),str(p),'-'],stdout=subprocess.PIPE,env=dict(os.environ,GAS_FILE=GAS)) for p in (GA,GB)]
for g in gas:g.stdout.readline()
class Q(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',WP),partial(Q,directory=TMP));threading.Thread(target=srv.serve_forever,daemon=True).start()
UA='http://127.0.0.1:%d/appa/'%WP;UB='http://127.0.0.1:%d/appb/'%WP
def dump(port):return json.load(urllib.request.urlopen('http://127.0.0.1:%d/_dump'%port))
def U(port):return [dict({'id':r.get('id')},**(r['data'] if isinstance(r['data'],dict) else json.loads(r['data'] or '{}'))) for r in dump(port)['recs'] if r['kind'] in ('u','user') and not r['del']]
def raw(port,body):
    req=urllib.request.Request('http://127.0.0.1:%d/exec'%port,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(req))
def post(port,changes,tok=None):
    b={'action':'sync','device':'test','since':0,'changes':changes}
    if tok:b['token']=tok
    return raw(port,b)
def synced(pg):pg.evaluate("TMC.syncNow()");pg.wait_for_timeout(800)
def shot(pg,name):
    path=os.path.join(OUT,name+'.png');pg.screenshot(path=path)
    shutil.copy(path,os.path.join(SHOTS,'name-'+name+'.png'))
    return path
def ctx(br,tag):
    x=br.new_context(viewport={'width':360,'height':780},device_scale_factor=2,is_mobile=True,has_touch=True,service_workers='allow',
                     locale='en-US',user_agent='Mozilla/5.0 (Linux; Android 13; Pixel 5) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36')
    pg=x.new_page();pg.goto(UA if tag!='b' else UB);pg.wait_for_selector('#fName',timeout=15000)
    return x,pg
def err_txt(pg):
    if pg.locator('#fErr').count()==0:return ''
    return (pg.inner_text('#fErr') or '').strip()
CHROME='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox']) if CHROME else pw.chromium.launch(args=['--no-sandbox'])

    # ---- join screen: two big boxes, every language, 360px shots ----
    x,pg=ctx(b,'join')
    ok(pg.locator('#fName').count()==1 and pg.locator('#fSur').count()==1,'join screen has Name and Surname boxes')
    ok(pg.evaluate("TMC.joinName('  Fatime  ','  Ali  ')")=='Fatime Ali','joinName trims and uses a single space')
    ok(pg.evaluate("TMC.joinName(' Mary  Jane ',' Van  Der  Merwe ')")=='Mary Jane Van Der Merwe','joinName keeps inner words, collapses spaces')
    ok(pg.evaluate("TMC.splitLast('Fatime Ali')").get('g')=='Fatime' and pg.evaluate("TMC.splitLast('Fatime Ali')").get('s')=='Ali','splitLast uses the last word as surname')
    labs={}
    for lang,labN,labS in (('en','Name','Surname'),('fr','Prénom','Nom'),('ar','الاسم','اسم العائلة'),('af','Naam','Van')):
        pg.select_option('#langSel',lang);pg.wait_for_timeout(300)
        ln=(pg.inner_text('label[for=fName]') or '').strip();ls=(pg.inner_text('label[for=fSur]') or '').strip()
        labs[lang]=(ln,ls)
        ok(ln==labN and ls==labS,'%s labels: %s / %s'%(lang.upper(),ln,ls))
        ok(pg.evaluate("document.documentElement.dir")==('rtl' if lang=='ar' else 'ltr'),'%s dir is %s'%(lang.upper(),'rtl' if lang=='ar' else 'ltr'))
        bb=pg.evaluate("""()=>{const a=id=>{const e=document.getElementById(id),r=e.getBoundingClientRect();return {h:r.height,w:r.width,x:r.x,y:r.y}};
          return {n:a('fName'),s:a('fSur'),go:a('fName2'),sw:document.documentElement.scrollWidth}}""")
        ok(bb['n']['h']>=56 and bb['s']['h']>=56 and bb['go']['h']>=56 and bb['n']['x']>=0 and bb['s']['x']+bb['s']['w']<=360.5 and bb['sw']<=360,
           '%s 360px: both boxes and Continue are big and fit (%s)'%(lang.upper(),bb))
        shot(pg,'join-'+lang)
    ok(True,'360px join shots written to %s (en/fr/ar/af)'%OUT)

    # ---- both required ----
    pg.select_option('#langSel','en');pg.wait_for_timeout(200)
    pg.fill('#fName','');pg.fill('#fSur','');pg.click('#fName2');pg.wait_for_timeout(400)
    ok(pg.locator('#fName').count()==1 and 'name' in err_txt(pg).lower(),'empty Name → please type your name: '+err_txt(pg))
    pg.fill('#fName','Amina');pg.fill('#fSur','');pg.click('#fName2');pg.wait_for_timeout(1200)
    still=pg.locator('#fName').count()==1
    ok(still and 'surn' in err_txt(pg).lower(),'Name only (new person) → please type your surname, no request sent: '+err_txt(pg))
    ok(not any((u.get('name') or '').lower().startswith('amina') for u in U(GA)),'no pending row stored for a one-word new name')

    # ---- saved full name (trimmed, single spaces) ----
    fill_join(pg,'  Amina    Yusuf  ')
    pg.wait_for_function("!!document.querySelector('#fCheck') || ((document.querySelector('.card h2')||{}).textContent||'').toLowerCase().indexOf('approv')>=0",timeout=15000)
    pg.wait_for_timeout(400)
    names=[u.get('name') for u in U(GA)]
    ok(any(n=='Amina Yusuf' for n in names) and not any(n and '  ' in n for n in names if n and 'Amina' in n),
       'saved display name is exactly "Amina Yusuf" (trimmed, single spaces): %s'%names)
    h=pg.inner_text('.card')
    ok('Amina Yusuf' in h,'waiting screen shows the full name')

    # ---- first Admin via two boxes (Johan + Kirsten alias) ----
    xa,ad=ctx(b,'admin')
    fill_join(ad,'Johan Kirsten')
    ad.wait_for_selector('#fPin2',timeout=15000)
    ok('Admin' in (ad.inner_text('.card h2') or ''),'Johan + Kirsten → First Admin setup (alias)')
    ad.fill('#fPin','2468');ad.fill('#fPin2','2468');ad.click('#fSet');ad.wait_for_selector('header',timeout=10000);synced(ad)
    adm=[u for u in U(GA) if u.get('admin')]
    ok(len(adm)==1 and adm[0]['name']==CA['ADMIN_NAME'],'Sheet stores the Admin as "%s", not the typed alias'%CA['ADMIN_NAME'])
    ok(ad.evaluate("TMC.isMain(TMC.me())") and ad.evaluate("TMC.NK('Johan Kirsten')")=='jakirsten'
       and ad.evaluate("['jakirsten','johankirsten','johanakirsten','jkirsten'].every(a=>TMC.NK(a)=='jakirsten')"),
       "Johan's aliases still map to jakirsten; main Admin protection is on")

    # ---- Admin approval shows the full name; 360px shot ----
    ad.click('nav [data-tab=users]');ad.wait_for_timeout(400)
    row=ad.locator('.ulr',has_text='Amina Yusuf')
    ok(row.count()==1 and row.locator('.n',has_text='Amina Yusuf').count()>=1,'Admin Users list shows the full name "Amina Yusuf"')
    if row.locator('.uopen').count()==0:
        row.locator('.uli').click();ad.wait_for_timeout(200)
    ok(row.locator('[data-ua=approve]').count()==1,'Admin can approve the waiting person')
    ok(ad.evaluate("document.documentElement.scrollWidth")<=360,'approval screen fits 360px')
    shot(ad,'approval-en')

    # ---- aliases on a fresh phone (two boxes + one-word JAKIRSTEN) ----
    for v in ('J. A. Kirsten','ja kirsten','J Kirsten','JOHAN  KIRSTEN','Johan A Kirsten'):
        xv,g=ctx(b,'alias')
        fill_join(g,v)
        g.wait_for_selector('#fPin',timeout=15000)
        ok(g.locator('#fPin2').count()==0 and CA['ADMIN_NAME'] in g.inner_text('.card'),'"%s" → %s PIN (alias still works)'%(v,CA['ADMIN_NAME']))
        xv.close()
    xv,g=ctx(b,'alias1')
    g.fill('#fName','JAKIRSTEN');g.fill('#fSur','');g.click('#fName2')
    g.wait_for_selector('#fPin',timeout=15000)
    ok(g.locator('#fPin2').count()==0 and CA['ADMIN_NAME'] in g.inner_text('.card'),'one-word alias JAKIRSTEN (surname empty) → Admin PIN')
    xv.close()

    # ---- re-sign-in with an old one-word name (left as-is, no migration) ----
    tok=ad.evaluate("TMC.L.get('tok')")
    post(GA,[{'kind':'u','id':'musa1','u':int(time.time()*1000),'del':0,'data':{'id':'musa1','name':'Musa','status':'active','at':'2026-01-15T08:00:00Z'}}],tok)
    synced(ad)
    ok(any(u['name']=='Musa' and u['status']=='active' for u in U(GA)),'old one-word user "Musa" is on the Sheet (unchanged)')
    xm,m=ctx(b,'musa1')
    m.fill('#fName','Musa');m.fill('#fSur','');m.click('#fName2')
    m.wait_for_selector('#fPin, #fPin2',timeout=15000)
    if m.locator('#fPin2').count():
        m.fill('#fPin','1357');m.fill('#fPin2','1357');m.click('#fSet')
    else:
        # should not happen on first visit without pin, but keep a path
        ok(False,'unexpected PIN-only screen for a new one-word user with no PIN yet')
    m.wait_for_selector('header',timeout=10000);synced(m)
    ok(m.evaluate("TMC.me()&&TMC.me().name")=='Musa','first visit: one-word name signs in, stored name stays "Musa"')
    xm.close()
    # wipe / reinstall
    xm,m=ctx(b,'musa2')
    m.fill('#fName','Musa');m.fill('#fSur','');m.click('#fName2')
    m.wait_for_selector('#fPin',timeout=15000)
    ok(m.locator('#fPin2').count()==0 and 'Musa' in m.inner_text('.card'),'reinstall: one-word "Musa" (surname empty) → PIN, no new request')
    m.fill('#fPin','1357');m.click('#fGo');m.wait_for_selector('header',timeout=10000)
    ok(m.evaluate("TMC.me()&&TMC.me().name")=='Musa','re-sign-in after reinstall keeps the old one-word name "Musa"')
    ok(len([u for u in U(GA) if u.get('name')=='Musa'])==1,'still exactly one Musa on the Sheet (no second request)')
    xm.close()

    # ---- no data mixing: same person in app B is a separate request ----
    xb,bb=ctx(b,'b')
    fill_join(bb,'Amina Yusuf')
    bb.wait_for_function("!!document.querySelector('#fCheck') || ((document.querySelector('.card h2')||{}).textContent||'').toLowerCase().indexOf('approv')>=0",timeout=15000)
    bb.wait_for_timeout(400)
    aA=[u['name'] for u in U(GA)];aB=[u['name'] for u in U(GB)]
    ok(any(n=='Amina Yusuf' for n in aB),'app B accepted its own "Amina Yusuf" request')
    ok(any(u.get('name')=='Amina Yusuf' and u.get('status')=='pending' for u in U(GB)),'app B request is pending in B\'s Sheet')
    ok(not any(u.get('name')=='Musa' for u in U(GB)) and not any(u.get('admin') for u in U(GB)),
       "no mixing: app B's Sheet does not have app A's Musa or Admin %s"%aB)
    ok(any(u.get('name')=='Musa' for u in U(GA)) and any(u.get('name')==CA['ADMIN_NAME'] and u.get('admin') for u in U(GA)),
       "app A's Sheet still has its own Admin and Musa")
    xb.close();xa.close();x.close()
    b.close()
finally:
  for g in gas:
    try:g.terminate()
    except Exception:pass
  try:srv.shutdown()
  except Exception:pass
  shutil.rmtree(TMP,ignore_errors=True)
print('\nNAME-SURNAME: %d passed, %d failed'%(P,F))
print('SHOTS:',OUT)
sys.exit(1 if F else 0)
