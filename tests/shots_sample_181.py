#!/usr/bin/env python3
"""Phone-size (360px) screenshots for the Workshop v1.8.0 staged sample.
Uses a local copy + local gas stub only. Never hits the live Sheet or /exec.
  python3 tests/shots_sample_181.py /path/to/workshop
"""
import os,sys,re,json,shutil,socket,subprocess,tempfile,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
from join_fill import fill_join
APP=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT=os.path.join(APP,'screenshots')
os.makedirs(OUT,exist_ok=True)
def free():
    s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p
HERE=os.path.dirname(os.path.abspath(__file__));BASE=os.path.dirname(HERE)
sys.path.insert(0,HERE);sys.path.insert(0,os.path.join(BASE,'tools'));import apply_config
TMP=tempfile.mkdtemp(prefix='wj-shots-');GP,WP=free(),free()
d=os.path.join(TMP,'shop')
shutil.copytree(APP,d,ignore=shutil.ignore_patterns('tests','shots*','.git','*.zip','archive','screenshots'))
ip=os.path.join(d,'index.html');s=open(ip,encoding='utf-8').read()
C=json.loads(re.search(r'/\*CONFIG\*/(.*?)/\*END\*/',s,re.S).group(1))
# Local stub only — do not use the live SYNC_URL
C.update(APP_ID='tmcworkshop',SYNC_URL='http://127.0.0.1:%d/exec'%GP,SYNC_CODE='',SHARE_URL='')
s=re.sub(r'/\*CONFIG\*/.*?/\*END\*/','/*CONFIG*/'+json.dumps(C,ensure_ascii=False,indent=1)+'/*END*/',s,flags=re.S)
open(ip,'w',encoding='utf-8').write(s);apply_config.main(d)
gas=subprocess.Popen(['node',os.path.join(APP,'tests','gas_server.js'),str(GP),'-'],stdout=subprocess.PIPE,env=dict(os.environ,GAS_FILE=os.path.join(APP,'sync','Code.gs')))
gas.stdout.readline()
class Q(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',WP),partial(Q,directory=TMP));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/shop/'%WP
CHROME='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
def shot(pg,name):
    path=os.path.join(OUT,name)
    pg.screenshot(path=path,full_page=False)
    print('wrote',path,flush=True)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    c=b.new_context(viewport={'width':360,'height':780},device_scale_factor=2,is_mobile=True,has_touch=True)
    c.on('dialog',lambda d:d.accept())
    pg=c.new_page();pg.goto(URL);pg.wait_for_selector('#fName,#langSel')
    # Join EN
    pg.evaluate("()=>{lang='en';TMC.L.set('lang','en');TMC.render()}")
    pg.wait_for_timeout(300)
    shot(pg,'01-join-en.png')
    # Join AR
    pg.evaluate("()=>{lang='ar';TMC.L.set('lang','ar');TMC.render()}")
    pg.wait_for_timeout(400)
    shot(pg,'02-join-ar.png')
    pg.evaluate("()=>{lang='en';TMC.L.set('lang','en');TMC.render()}")
    pg.wait_for_timeout(200)
    fill_join(pg,'Johan Kirsten')
    pg.wait_for_selector('#fPin2',timeout=15000)
    pg.fill('#fPin','2468');pg.fill('#fPin2','2468');pg.click('#fSet')
    pg.wait_for_selector('header',timeout=10000)
    pg.wait_for_timeout(400)
    # Settings
    pg.click('nav [data-tab=settings]');pg.wait_for_timeout(400)
    shot(pg,'03-settings.png')
    # Share screen
    if pg.locator('#hShare').count():
        pg.click('#hShare');pg.wait_for_timeout(800)
        # wait for canvas
        pg.wait_for_timeout(400)
        shot(pg,'04-share.png')
        if pg.locator('.navBack').count():
            pg.click('.navBack');pg.wait_for_timeout(250)
    # Users + Deputy Admin
    pg.evaluate("""()=>{TMC.put('u','u-staff',{id:'u-staff',name:'Pieter Staff',status:'active',admin:0,perms:TMC.permsOf({})});TMC.render()}""")
    pg.click('nav [data-tab=users]');pg.wait_for_timeout(400)
    row=pg.locator('.ulr',has_text='Pieter Staff')
    if row.count() and row.locator('.uopen').count()==0:
        row.locator('.uli').click();pg.wait_for_timeout(300)
    shot(pg,'05-users-deputy.png')
    # Add materials stacked cards
    pg.evaluate("()=>TMC.put('j','j-demo',{id:'j-demo',name:'Demo Table',type:'build',by:'Johan Kirsten',at:new Date().toISOString()})")
    pg.click('nav [data-tab=work]');pg.wait_for_timeout(200)
    pg.evaluate("()=>{const w=TMC.ws();w.screen='mat';w.jobId='j-demo';w.mat='steel';w.matRows=[{type:'Square tubing 40×40',qty:'2',used:'3000',h:'40',w:'40',l:'3000'}];TMC.render()}")
    pg.wait_for_timeout(500)
    if pg.locator('.wjBuy').count()==0:
        pg.evaluate("()=>{const w=TMC.ws();w.screen='job';w.jobId='j-demo';TMC.render()}");pg.wait_for_timeout(200)
        if pg.locator('#wjAddSteel').count():pg.click('#wjAddSteel');pg.wait_for_timeout(300)
    shot(pg,'06-add-materials.png')
    # Already built + Flat Rope
    pg.evaluate("""()=>{
      TMC.put('j','j-flat',{id:'j-flat',name:'Alex Bed',type:'build',by:'Johan Kirsten',at:new Date().toISOString()});
      TMC.L.set('assetsLoc',JSON.stringify({at:Date.now(),locations:[{id:'c-alfa',name:'10 Alfa',camp:'10 Alfa',places:[]}]}));
    }""")
    pg.click('nav [data-tab=work]');pg.wait_for_timeout(200)
    pg.evaluate("()=>{const w=TMC.ws();w.screen='inuse';w.jobId='j-flat';w.iu={mode:'old',item:'Bed',person:'Alex',qty:'1',size:'1 m',rows:[{type:'Flat Rope',qty:'1',used:'2000',h:'',w:'',l:''}]};TMC.render()}")
    pg.wait_for_timeout(500)
    shot(pg,'07-already-built-flat-rope.png')
    # Form draft reopen: half-done new job, leave, come back
    pg.click('nav [data-tab=work]');pg.wait_for_timeout(150)
    pg.evaluate("()=>{const w=TMC.ws();w.screen='jobform';w.jobId=null;TMC.render()}")
    pg.wait_for_timeout(300)
    if pg.locator('#wjName').count():
        pg.fill('#wjName','Half done chair')
        pg.wait_for_timeout(200)
        pg.click('nav [data-tab=settings]');pg.wait_for_timeout(300)
        pg.click('nav [data-tab=work]');pg.wait_for_timeout(400)
        if pg.locator('#wjName').count()==0:
            pg.evaluate("()=>{const d=TMC.formDraftGet('work');if(d&&d.ws){Object.assign(TMC.ws(),d.ws);TMC.ws()._draftFields=d.fields||null;tab='work';TMC.render()}}")
            pg.wait_for_timeout(300)
        shot(pg,'08-form-draft-reopen.png')
    b.close()
finally:
    gas.terminate();srv.shutdown();shutil.rmtree(TMP,ignore_errors=True)
print('SHOTS done in',OUT)
