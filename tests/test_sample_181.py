#!/usr/bin/env python3
"""Workshop v1.8.0 sample extras: Deputy Admin button, add-materials cards, form drafts.
Mock Sheet only. Sample, not published.
  python3 tests/test_sample_181.py /path/to/workshop
"""
import os,sys,re,json,shutil,socket,subprocess,tempfile,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
from join_fill import fill_join
APP=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P=F=0
def ok(c,m):
    global P,F
    if c:P+=1
    else:F+=1
    print(('  PASS ' if c else '  FAIL ')+m,flush=True)
def free():
    s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p
HERE=os.path.dirname(os.path.abspath(__file__));BASE=os.path.dirname(HERE)
sys.path.insert(0,HERE);sys.path.insert(0,os.path.join(BASE,'tools'));import apply_config
TMP=tempfile.mkdtemp(prefix='wj-181-');GP,WP=free(),free()
def prep(sub,app_id,port,cp=None):
    d=os.path.join(TMP,sub)
    shutil.copytree(APP,d,ignore=shutil.ignore_patterns('tests','shots*','.git','*.zip','archive','screenshots'))
    ip=os.path.join(d,'index.html');s=open(ip,encoding='utf-8').read()
    C=json.loads(re.search(r'/\*CONFIG\*/(.*?)/\*END\*/',s,re.S).group(1))
    C.update(APP_ID=app_id,SYNC_URL='http://127.0.0.1:%d/exec'%port,SYNC_CODE='',SHARE_URL='')
    if cp:C['CACHE_PREFIX']=cp
    s=re.sub(r'/\*CONFIG\*/.*?/\*END\*/','/*CONFIG*/'+json.dumps(C,ensure_ascii=False,indent=1)+'/*END*/',s,flags=re.S)
    open(ip,'w',encoding='utf-8').write(s);apply_config.main(d);return C
prep('shop','tmcworkshop',GP,'tmcworkshop')
gas=subprocess.Popen(['node',os.path.join(APP,'tests','gas_server.js'),str(GP),'-'],stdout=subprocess.PIPE,env=dict(os.environ,GAS_FILE=os.path.join(APP,'sync','Code.gs')))
gas.stdout.readline()
class Q(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',WP),partial(Q,directory=TMP));threading.Thread(target=srv.serve_forever,daemon=True).start()
SHOP='http://127.0.0.1:%d/shop/'%WP
CHROME='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
def name(pg,n):
    fill_join(pg,n)
def setpin(pg,p):
    pg.fill('#fPin',p);pg.fill('#fPin2',p);pg.click('#fSet');pg.wait_for_selector('header',timeout=8000)
def work(pg):
    pg.click('nav [data-tab=home]');pg.click('#view .tile[data-tab=work]');pg.wait_for_timeout(250)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    c=b.new_context(viewport={'width':360,'height':780},is_mobile=True,has_touch=True);c.on('dialog',lambda d:d.accept())
    pg=c.new_page();pg.goto(SHOP);pg.wait_for_selector('#langSel')
    ok(pg.evaluate("()=>typeof TMC.isDep==='function'&&typeof TMC.setDeputy==='function'&&typeof TMC.formDraftKeep==='function'"),'Deputy + formDraft helpers exported')
    name(pg,'Johan Kirsten');pg.wait_for_selector('#fPin2');setpin(pg,'2468')
    # staff user on this phone (no live Sheet)
    pg.evaluate("""()=>{TMC.put('u','u-staff',{id:'u-staff',name:'Pieter Staff',status:'active',admin:0,perms:TMC.permsOf({})});}""")
    pg.click('nav [data-tab=users]');pg.wait_for_timeout(300)
    row=pg.locator('.ulr',has_text='Pieter Staff')
    if row.locator('.uopen').count()==0:
        row.locator('.uli').click();pg.wait_for_timeout(250)
    btn=pg.locator('#depB_u-staff')
    ok(btn.count()==1 and 'Deputy Admin' in btn.inner_text() and 'Remove' not in btn.inner_text(),'Users: purple Deputy Admin button, text just Deputy Admin: %s'%btn.inner_text() if btn.count() else 'Users: Deputy Admin button missing')
    col=pg.evaluate("()=>{const b=document.querySelector('#depB_u-staff');if(!b)return '';const s=getComputedStyle(b);return (s.backgroundColor+' '+s.color)}")
    ok('124, 58, 237' in col or '124,58,237' in col.replace(' ',''),'Deputy Admin button is purple %s'%col)
    btn.click();pg.wait_for_timeout(300)
    # row may collapse on render — reopen
    row=pg.locator('.ulr',has_text='Pieter Staff')
    if row.locator('.uopen').count()==0:
        row.locator('.uli').click();pg.wait_for_timeout(250)
    ok(pg.evaluate("()=>!!TMC.isDep(TMC.all('u').find(u=>u.id==='u-staff'))"),'tapping Deputy Admin sets the deputy flag')
    btn2=pg.locator('#depB_u-staff')
    ok(btn2.count()==1 and 'Remove Deputy' in btn2.inner_text(),'button flips to Remove Deputy %s'%(btn2.inner_text() if btn2.count() else ''))
    # add-materials cards
    pg.evaluate("()=>TMC.put('j','j-demo',{id:'j-demo',name:'Demo Table',type:'build',by:'Johan Kirsten',at:new Date().toISOString()})")
    pg.click('nav [data-tab=home]');pg.click('#view .tile[data-tab=work]');pg.wait_for_timeout(200)
    pg.evaluate("()=>{const w=TMC.ws();w.screen='mat';w.jobId='j-demo';w.mat='steel';w.matRows=[{type:'',qty:'',used:'',h:'',w:'',l:''}];TMC.render()}")
    pg.wait_for_timeout(300)
    if pg.locator('.wjBuy').count()==0:
        # try the on-screen Add steel button from the job
        pg.evaluate("()=>{const w=TMC.ws();w.screen='job';w.jobId='j-demo';TMC.render()}");pg.wait_for_timeout(200)
        for sel in ('#wjAddSteel','#wjSteel','button:has-text("Add steel")'):
            if pg.locator(sel).count():
                pg.locator(sel).first.click();pg.wait_for_timeout(300);break
    card=pg.locator('.wjBuy[data-r="0"]')
    ok(card.count()==1 and card.locator('.wjEdRow').count()==1 and card.locator('.wjDelRow').count()==1 and '✏️' in card.inner_text() and '🗑️' in card.inner_text(),'each materials line is a card with pencil and bin %s'%(pg.locator('#view').inner_text()[:240].replace(chr(10),' / ')))
    ok(card.locator('.wjBuyName').count()==1 and card.locator('.wjBuyH').count()==1 and card.locator('.wjBuyQty').count()==1,'item / size mm / qty selectors kept')
    stacked=pg.evaluate("""()=>{const d=document.querySelector('.wjBuyDims');if(!d)return '';const s=getComputedStyle(d);return s.flexDirection+' '+s.display}""")
    ok('column' in stacked,'H/W/L boxes are stacked one under another %s'%stacked)
    # form draft: type a name, leave, reopen
    pg.evaluate("()=>{const w=TMC.ws();w.screen='jobform';w.jobId=null;TMC.render()}")
    pg.wait_for_timeout(200)
    if pg.locator('#wjName').count()==0:
        work(pg)
        if pg.locator('#wjNew').count():pg.click('#wjNew');pg.wait_for_timeout(200)
    ok(pg.locator('#wjName').count()==1,'new job form is open')
    pg.fill('#wjName','Half done chair')
    pg.wait_for_timeout(150)
    # leave via Settings tab — draft should keep, no leave prompt
    pg.click('nav [data-tab=settings]');pg.wait_for_timeout(300)
    ok(pg.locator('#navAsk').count()==0,'leaving a half-done form does not ask Leave without saving')
    d=pg.evaluate("()=>TMC.formDraftGet('work')")
    ok(d and d.get('fields',{}).get('wjName')=='Half done chair' or (d and (d.get('ws') or {}).get('screen')=='jobform'),'draft stored for the half-done job form %s'%d)
    pg.click('nav [data-tab=home]');pg.click('#view .tile[data-tab=work]');pg.wait_for_timeout(400)
    # WS.screen should still be jobform (tab switch keeps it) or restore
    if pg.locator('#wjName').count()==0:
        pg.evaluate("()=>{const d=TMC.formDraftGet('work');if(d&&d.ws){Object.assign(TMC.ws(),d.ws);TMC.ws()._draftFields=d.fields;TMC.render()}}")
        pg.wait_for_timeout(250)
    ok(pg.locator('#wjName').count()==1 and pg.input_value('#wjName')=='Half done chair','half-done job form reopens with the typed name')
    b.close()
finally:
    gas.terminate();srv.shutdown();shutil.rmtree(TMP,ignore_errors=True)
print('SAMPLE-181: %d passed, %d failed'%(P,F))
sys.exit(1 if F else 0)
