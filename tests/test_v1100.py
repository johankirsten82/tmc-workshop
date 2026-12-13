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
OUT='/tmp/wk110-shots'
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

import time
R=[]
def ck(c,m):
    R.append((bool(c),m));print(('PASS ' if c else 'FAIL ')+m,flush=True)
errs=[]
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    c=b.new_context(viewport={'width':360,'height':780},device_scale_factor=2,is_mobile=True,has_touch=True)
    c.on('dialog',lambda d:d.accept())
    pg=c.new_page()
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('console',lambda m:errs.append(m.text) if m.type=='error' and 'Failed to load resource' not in m.text and 'ERR_' not in m.text else None)
    pg.goto(URL);pg.wait_for_selector('#fName,#langSel')
    fill_join(pg,'Johan Kirsten')
    pg.wait_for_selector('#fPin2',timeout=15000)
    pg.fill('#fPin','2468');pg.fill('#fPin2','2468');pg.click('#fSet')
    pg.wait_for_selector('header',timeout=10000);pg.wait_for_timeout(500)
    ck(pg.locator('#hHero').count()==1,'opens on Home')
    ck(pg.inner_text('#hVer').strip()=='v1.10.0','top band shows v1.10.0: '+pg.inner_text('#hVer'))
    ck(pg.evaluate("getComputedStyle(document.getElementById('hVer')).color")=='rgb(51, 51, 51)','version is grey #333333')
    ck(pg.locator('nav [data-tab]').count()==5,'5 bottom tabs: '+str(pg.locator('nav [data-tab]').count()))
    ck(pg.locator('nav [data-tab=home]').inner_text().count('🏠')>=2,'Home tab has the small house')
    pg.click('nav [data-tab=settings]');pg.wait_for_timeout(300)
    ck(pg.locator('.langBig[data-lang]').count()==4,'Settings has 4 language buttons')
    ck(pg.locator('#view select#langSel, #view select').count()==0,'no language dropdown in Settings')
    ck(pg.locator('#hOut,#sOut').count()==0 and 'Log out' not in pg.inner_text('#view'),'no Log out in Settings')
    ck(pg.locator('#hCan').count()==1,'What I can do kept')
    ck('v1.10.0' in pg.inner_text('#view'),'Version visible in Settings')
    ck(pg.locator('#uChk').count()==1 and pg.locator('#sWipe').count()==1,'Check update + Clear kept')
    ck(pg.locator('.langBig.on').get_attribute('data-lang')=='en','English highlighted')
    shot(pg,'01-settings.png')
    pg.click('.langBig[data-lang=ar]');pg.wait_for_timeout(300)
    ck(pg.evaluate("document.documentElement.dir")=='rtl' and pg.locator('.langBig.on').get_attribute('data-lang')=='ar','Arabic: RTL + highlighted')
    shot(pg,'02-settings-ar.png')
    pg.click('.langBig[data-lang=af]');pg.wait_for_timeout(300)
    ck(pg.evaluate("document.documentElement.dir")=='ltr' and pg.locator('.langBig.on').get_attribute('data-lang')=='af','Afrikaans works')
    pg.click('.langBig[data-lang=fr]');pg.wait_for_timeout(300)
    ck(pg.locator('.langBig.on').get_attribute('data-lang')=='fr','French works')
    pg.click('.langBig[data-lang=en]');pg.wait_for_timeout(300)
    pg.click('#hOpenSync');pg.wait_for_timeout(300)
    ck(pg.locator('#syncScrBox').count()==1,'Sync screen opens')
    first=pg.evaluate("document.getElementById('view').firstElementChild.className")
    ck('navBack' in first,'Back is at the top of Sync')
    shot(pg,'03-sync-back.png')
    pg.click('.navBack');pg.wait_for_timeout(300)
    ck(pg.locator('.langBig').count()==4 and pg.locator('#syncScrBox').count()==0,'Back returns to Settings')
    ck(pg.locator('.navBack').count()==0,'Settings itself has no Back')
    # add materials
    pg.evaluate("()=>TMC.put('j','j-demo',{id:'j-demo',name:'Demo Table',type:'build',by:'Johan Kirsten',at:new Date().toISOString()})")
    pg.click('nav [data-tab=home]');pg.click('.tile[data-tab=work]');pg.wait_for_timeout(200)
    pg.evaluate("()=>{const w=TMC.ws();w.screen='mat';w.jobId='j-demo';w.mat='steel';w.matRows=[];TMC.render()}")
    pg.wait_for_timeout(400)
    ck(pg.locator('.wjBuy').count()==1,'add-materials card renders')
    ck(pg.locator('.wjBuy .pick input').first.get_attribute('spellcheck')=='true','item box has spellcheck')
    hs=pg.evaluate("[...document.querySelectorAll('#wjMat input,#wjMat button')].filter(e=>e.offsetParent&&!e.disabled).map(e=>[e.id||e.className,Math.round(e.getBoundingClientRect().height)])")
    ck(all(h>=48 for _,h in hs),'inputs/buttons tall enough: '+str(hs))
    shot(pg,'04-add-materials.png')
    pg.click('#wjSaveM');pg.wait_for_timeout(300)
    ck(pg.locator('#wjErr').is_visible() or pg.locator('.wjBuy').count()==1,'empty save is refused (stays on screen)')
    # save a stock-seeded item via local state
    pg.evaluate("()=>{const w=TMC.ws();w.screen='mat';w.jobId='j-demo';w.mat='steel';w.matRows=[{type:'Square tubing 40x40',qty:'2',used:'3000',h:'40',w:'40',l:'6000',isNew:true}];TMC.render()}")
    pg.wait_for_timeout(300)
    n0=pg.evaluate("Object.keys(localStorage).length")
    pg.click('#wjSaveM');pg.wait_for_timeout(500)
    saved=pg.evaluate("JSON.stringify(Object.keys(localStorage).filter(k=>/tmcworkshop/.test(k)))")
    ck(pg.locator('.wjBuy').count()==0,'saved and closed (back to job)')
    ck(pg.evaluate("(()=>{try{return JSON.stringify(Object.values(localStorage)).indexOf('Square tubing 40x40')>=0}catch(e){return false}})()"),'material saved in local state')
    # arabic add materials
    pg.click('nav [data-tab=settings]');pg.click('.langBig[data-lang=ar]');pg.wait_for_timeout(300);pg.click('nav [data-tab=home]');pg.click('.tile[data-tab=work]');pg.evaluate("()=>{const w=TMC.ws();w.screen='mat';w.jobId='j-demo';w.mat='steel';w.matRows=[];TMC.render()}");pg.wait_for_timeout(400)
    ck(pg.evaluate("document.documentElement.dir")=='rtl' and pg.locator('.wjBuy').count()==1,'add-materials in Arabic RTL')
    shot(pg,'05-add-materials-ar.png')
    pg.click('nav [data-tab=settings]');pg.click('.langBig[data-lang=en]');pg.wait_for_timeout(200)
    # isolation
    keys=pg.evaluate("Object.keys(localStorage)")
    ck(all(k.startswith('tmcworkshop') or k.startswith('tmcworkshop.') or 'tmcworkshop' in k for k in keys),'all storage keys Workshop-only: '+str([k for k in keys if 'tmcworkshop' not in k]))
    cn=pg.evaluate("caches.keys()")
    ck(all(k.startswith('tmcworkshop') for k in cn),'cache names Workshop-only: '+str(cn))
    ck(not errs,'no console/JS errors: '+str(errs[:3]))
    # reload -> Home
    pg.click('nav [data-tab=settings]');pg.reload();pg.wait_for_selector('header');pg.wait_for_timeout(500)
    ck(pg.locator('#hHero').count()==1,'reload opens on Home')
    b.close()
finally:
    gas.terminate();srv.shutdown();shutil.rmtree(TMP,ignore_errors=True)
f=[m for ok_,m in R if not ok_]
print('RESULT',len(R)-len(f),'pass',len(f),'fail');print('\n'.join(f))
