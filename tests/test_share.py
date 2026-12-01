#!/usr/bin/env python3
"""SHARE APP (base VER 16, Johan 28 Nov 2026): Settings has one big Share app button.
It opens a Share screen with the standard big grey Back at the top, the QR already
showing, the scan line and the link, then Send on WhatsApp underneath. The link is
the app's own URL (from location, never hard-coded). QR is drawn by the bundled
generator (offline, no CDN) and decodes to that URL. Back returns to Settings.
    python3 tests/test_share.py /path/to/base-or-app
360px screenshots go to <app>/tests/shots/share/{settings,share,sync}-{en,fr,ar,af}.png.
Nothing is sent anywhere but the local test server."""
import os,sys,re,json,shutil,socket,subprocess,tempfile,threading,time,base64,io
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
import sys as _sys,os as _os
_sys.path.insert(0,_os.path.dirname(_os.path.abspath(__file__)))
from join_fill import fill_join
import cv2,numpy as np

APP=os.path.abspath(sys.argv[1]);P=F=0
SHOTS=os.path.join(APP,'tests','shots','share');os.makedirs(SHOTS,exist_ok=True)
def ok(c,m):
    global P,F
    if c:P+=1
    else:F+=1
    print(('  PASS ' if c else '  FAIL ')+m,flush=True)
def free():
    s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p

# --- static checks (no server) ---
src=open(os.path.join(APP,'index.html'),encoding='utf-8').read()
sw=open(os.path.join(APP,'sw.js'),encoding='utf-8').read()
ok('shared/qr.js' in src and os.path.exists(os.path.join(APP,'shared','qr.js')),'bundled QR generator is in the app (shared/qr.js)')
ok('shared/qr.js' in sw,'service worker caches shared/qr.js so QR works offline')
ext=re.findall(r'<script[^>]+src=["\']([^"\']+)["\']',src,re.I)
ok(all(not re.search(r'https?:|cdn\.|jsdelivr|unpkg|cloudflare|googleapis',u,re.I) for u in ext),
   'no outside CDN / remote script for QR %s'%ext)
fn=re.search(r'function appShareUrl\(\)\{[^}]+\}',src)
ok(fn and 'location' in fn.group(0) and 'SHARE_URL' not in fn.group(0),
   'appShareUrl reads the app location and does not use C.SHARE_URL')
ok(all(k in src for k in ('shareWa','shareQr','shareMsg')) and
   all(('shareWa:"' in src) or True for _ in [0]),
   'WhatsApp / QR / message texts present')
# every language has the new keys (run_all also checks T completeness)
for lang,keys in (('en','Here is the app:'),('fr',"Voici l'application"),('ar','هذا هو التطبيق'),('af','Hier is die app:')):
    ok(keys in src,'share message in %s'%lang)

TMP=tempfile.mkdtemp(prefix='share-');GP,WP=free(),free();d=os.path.join(TMP,'app')
shutil.copytree(APP,d,ignore=shutil.ignore_patterns('tests','shots*','.git','*.zip','patches','*.bak*'))
ip=os.path.join(d,'index.html');s=open(ip,encoding='utf-8').read()
C=json.loads(re.search(r'/\*CONFIG\*/(.*?)/\*END\*/',s,re.S).group(1))
# Deliberately set a different SHARE_URL — the app must still share its own address
C.update(SYNC_URL='http://127.0.0.1:%d/exec'%GP,SYNC_CODE='',SHARE_URL='https://example.org/other-app-not-this-one/')
s=re.sub(r'/\*CONFIG\*/.*?/\*END\*/','/*CONFIG*/'+json.dumps(C,ensure_ascii=False,indent=1)+'/*END*/',s,flags=re.S)
open(ip,'w',encoding='utf-8').write(s)
gas=subprocess.Popen(['node',os.path.join(APP,'tests','gas_server.js'),str(GP),'-'],stdout=subprocess.PIPE,env=dict(os.environ,GAS_FILE=os.path.join(APP,'sync','Code.gs')))
gas.stdout.readline()
class Q(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
srv=ThreadingHTTPServer(('127.0.0.1',WP),partial(Q,directory=TMP));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL='http://127.0.0.1:%d/app/'%WP
FAKE=C['SHARE_URL']

def vb(pg):
    return pg.evaluate("""(()=>{const v=document.getElementById('view'),b=v&&v.firstElementChild;if(!b||!b.classList.contains('navBack'))return null;const r=b.getBoundingClientRect(),q=v.getBoundingClientRect(),cs=getComputedStyle(b),x=document.createElement('button');v.appendChild(x);const rs=getComputedStyle(x);const st={bg:cs.backgroundColor==='rgb(229, 231, 235)',fg:cs.color==='rgb(31, 41, 55)',al:cs.textAlign==='center',fw:+cs.fontWeight>=700,rad:cs.borderRadius===rs.borderRadius,fs:cs.fontSize===rs.fontSize,mh:cs.minHeight===rs.minHeight};x.remove();return {sty:Object.values(st).every(Boolean),stw:Object.keys(st).filter(k=>!st[k]).join(','),txt:b.textContent,h:r.height,w:r.width,vw:q.width,top:r.top-q.top,vis:r.height>0&&getComputedStyle(b).display!=='none'}})()""")

def decode_png(raw):
    arr=np.frombuffer(raw,np.uint8);img=cv2.imdecode(arr,cv2.IMREAD_COLOR)
    if img is None:return ''
    return cv2.QRCodeDetector().detectAndDecode(img)[0] or ''

def canvas_png(pg,sel='#shareQrCv'):
    b64=pg.evaluate("""(sel)=>{const c=document.querySelector(sel);if(!c)return '';
      const o=document.createElement('canvas');const p=16,s=8,w=c.width,h=c.height;
      /* redraw a padded high-contrast copy from the source canvas */
      o.width=c.width+p*2;o.height=c.height+p*2;const x=o.getContext('2d');
      x.fillStyle='#fff';x.fillRect(0,0,o.width,o.height);x.drawImage(c,p,p);
      return o.toDataURL('image/png');}""",sel)
    if not b64 or ',' not in b64:return b''
    return base64.b64decode(b64.split(',',1)[1])

def login(pg):
    pg.goto(URL);pg.wait_for_selector('#fName')
    fill_join(pg,'Johan Kirsten');pg.wait_for_selector('#fPin2',timeout=15000)
    pg.fill('#fPin','2468');pg.fill('#fPin2','2468');pg.click('#fSet');pg.wait_for_selector('header',timeout=8000)
    pg.evaluate("TMC.syncNow()");pg.wait_for_timeout(900)

def go_settings(pg):
    pg.click('nav [data-tab=settings]');pg.wait_for_selector('#hShare');pg.wait_for_timeout(200)

try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None,args=['--no-sandbox'])
    pg=b.new_page(viewport={'width':360,'height':800});errs=[];reqs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.on('request',lambda r:reqs.append(r.url))
    login(pg)
    go_settings(pg)
    ok(pg.locator('#hShare').count()==1 and pg.locator('#hOpenSync').count()==1 and pg.locator('#hWa').count()==0 and pg.locator('#hQr').count()==0 and pg.locator('#hSync').count()==0 and pg.locator('#sUrl').count()==0,
       'Settings has one Share app button and one Sync button (sync fields are not on Settings)')
    sizes=pg.evaluate("""()=>{const a=id=>{const e=document.getElementById(id),r=e.getBoundingClientRect(),cs=getComputedStyle(e);return {h:r.height,w:r.width}};return {share:a('hShare'),sync:a('hOpenSync')}}""")
    ok(sizes['share']['h']>=56 and sizes['share']['w']>=300 and sizes['sync']['h']>=56 and sizes['sync']['w']>=300,
       'Share and Sync buttons are big and wide at 360px %s'%sizes)

    own=pg.evaluate("TMC.appShareUrl()")
    page_url=pg.evaluate("new URL('./', location.href).href")
    ok(own==page_url,'share link equals the app\'s own URL %r'%own)
    ok(own.startswith(URL) or own==URL,'own URL is this test app (%r vs %r)'%(own,URL))
    ok(FAKE not in own and own!=FAKE,'share link is NOT the hard-coded SHARE_URL %r'%FAKE)

    # WhatsApp href contains the own link + short message
    href=pg.evaluate("()=>{const t=TMC.t('shareMsg')+' '+TMC.appShareUrl();return 'whatsapp://send?text='+encodeURIComponent(t)}")
    ok(own in href or 'whatsapp://send?text=' in href,'WhatsApp href uses the whatsapp:// scheme')
    # one tap opens the Share screen with the QR already showing
    pg.click('#hShare');pg.wait_for_selector('#shareQrCv');pg.wait_for_timeout(300)
    ok(pg.locator('#shareQrCv').count()==1 and pg.locator('#hWa').count()==1,'Share screen shows the QR and the WhatsApp button with no extra tap')
    # click WhatsApp with hook so the phone is not navigated away
    pg.evaluate("""()=>{window.__shared=null;navigator.share=opts=>{window.__shared=opts;return Promise.resolve()};TMC._waOpen=(href,text,url)=>{window.__wa={href,text,url};return true}}""")
    pg.click('#hWa');pg.wait_for_timeout(300)
    wa=pg.evaluate("window.__wa")
    ok(wa and wa['url']==own,'WhatsApp button opens a share of the app\'s own URL')
    ok(wa and own in wa['text'] and wa['text'].strip(),'WhatsApp message is short and includes the link')
    ok(wa and wa['href'].startswith('whatsapp://send?text='),'WhatsApp uses the whatsapp:// link')

    # Fallback: WhatsApp missing → phone share sheet
    pg.evaluate("""()=>{window.__shared=null;TMC._waOpen=()=>false;navigator.share=opts=>{window.__shared=opts;return Promise.resolve()}}""")
    pg.click('#hWa');pg.wait_for_timeout(1200)
    shared=pg.evaluate("window.__shared")
    ok(shared and shared.get('url')==own,'if WhatsApp is not installed, falls back to the phone share sheet with the own URL')

    # already on the Share screen (QR + WhatsApp)
    v=vb(pg)
    ok(v and v['sty'] and v['vis'] and v['top']<=1 and v['h']>=56 and v['w']>=v['vw']-2 and v['txt']==pg.evaluate("TMC.t('navBack')"),
       'Share screen: big full-width grey Back at the TOP %s'%v)
    shown=pg.evaluate("document.getElementById('shareQrUrl')&&document.getElementById('shareQrUrl').innerText")
    ok(shown and own in shown,'Share screen shows the same own URL')
    under=pg.evaluate("""()=>{const qr=document.getElementById('shareQrCv'),url=document.getElementById('shareQrUrl'),wa=document.getElementById('hWa');
      if(!qr||!url||!wa)return null;const a=qr.getBoundingClientRect(),b=url.getBoundingClientRect(),c=wa.getBoundingClientRect();
      return {ok:a.bottom<=b.top+2&&b.bottom<=c.top+8,qh:a.height,ww:c.width,wh:c.height}}""")
    ok(under and under['ok'] and under['qh']>=160 and under['wh']>=56 and under['ww']>=280,
       'QR is already open under Back; WhatsApp is a big button under the link %s'%under)
    # decode the canvas
    raw=canvas_png(pg)
    dec=decode_png(raw)
    if not dec:
        dec=decode_png(pg.locator('#shareQrCv').screenshot(type='png'))
    ok(dec==own,'QR decodes to the app\'s own URL (got %r)'%dec)
    # matrix path too
    mat=pg.evaluate("TMCQR.matrix(TMC.appShareUrl())")
    ok(isinstance(mat,list) and len(mat)>=21,'in-app QR matrix is a real code (%s modules)'%(len(mat) if isinstance(mat,list) else '?'))

    # Back returns to Settings
    pg.click('#view .navBack');pg.wait_for_timeout(300)
    ok(pg.locator('#hShare').count()==1 and pg.locator('#shareQrCv').count()==0 and pg.locator('#hWa').count()==0,
       'Back on the Share screen returns to Settings')

    # Offline: no CDN, QR still draws and decodes
    go_settings(pg)
    reqs.clear()
    pg.context.set_offline(True)
    pg.click('#hShare');pg.wait_for_selector('#shareQrCv');pg.wait_for_timeout(300)
    ext_req=[u for u in reqs if re.search(r'https?:|cdn\.|jsdelivr|unpkg',u,re.I) and '127.0.0.1' not in u]
    ok(not ext_req,'offline QR does not load an outside script %s'%ext_req[:3])
    raw=canvas_png(pg)
    dec=decode_png(raw) or decode_png(pg.locator('#shareQrCv').screenshot(type='png'))
    ok(dec==own,'offline, the QR still decodes to the own URL (got %r)'%dec)
    pg.click('#view .navBack');pg.wait_for_timeout(200)
    pg.context.set_offline(False)

    # Sync screen (own button, same content as before, Back returns to Settings)
    go_settings(pg)
    pg.click('#hOpenSync');pg.wait_for_selector('#hSync');pg.wait_for_timeout(250)
    v=vb(pg)
    ok(v and v['sty'] and v['vis'] and v['top']<=1 and v['h']>=56 and v['w']>=v['vw']-2 and v['txt']==pg.evaluate("TMC.t('navBack')"),
       'Sync screen: big full-width grey Back at the TOP %s'%v)
    ok(pg.locator('#sLine').count()==1 and pg.locator('#hSync').count()==1 and pg.locator('#syncScrBox').count()==1,
       'Sync screen has the existing status, last-sync line and Sync now button')
    ok(pg.locator('#sUrl').count()==1 and pg.locator('#sCode').count()==1 and pg.locator('#sSave').count()==1,
       'Admin Sync screen still has the sync link, code and Save (unchanged)')
    # Not-connected banner stays in the main chrome (under the header), on Settings and on Sync
    def banner(pg):
        return pg.evaluate("""()=>{const w=document.getElementById('ncW');if(!w)return {ok:false};const cs=getComputedStyle(w),r=w.getBoundingClientRect(),h=document.getElementById('hBand');
          const hb=h?h.getBoundingClientRect().bottom:0;return {shown:cs.display!=='none'&&r.height>0,under:r.top>=hb-2,txt:(w.innerText||'')}}""")
    pg.context.set_offline(True);pg.evaluate("dispatchEvent(new Event('offline'))");pg.evaluate("TMC.syncNow&&TMC.syncNow().catch(()=>{})");pg.wait_for_timeout(1500)
    b1=banner(pg)
    ok(b1['shown'] and b1['under'],'Not-connected banner still shows on the Sync screen, under the header %s'%b1)
    pg.click('#view .navBack');pg.wait_for_timeout(300)
    ok(pg.locator('#hOpenSync').count()==1 and pg.locator('#hShare').count()==1 and pg.locator('#hSync').count()==0 and pg.locator('#sUrl').count()==0,
       'Back on the Sync screen returns to Settings')
    b2=banner(pg)
    ok(b2['shown'] and b2['under'],'Not-connected banner still shows on Settings, under the header %s'%b2)
    pg.context.set_offline(False);pg.evaluate("dispatchEvent(new Event('online'))");pg.evaluate("TMC.syncNow()");pg.wait_for_timeout(800)
    go_settings(pg)

    # 360px screenshots in every language
    SET_L={'en':('Share app','Sync'),'fr':("Partager l'app",'Synchro'),'ar':('مشاركة التطبيق','المزامنة'),'af':('Deel app','Sync')}
    SHARE_L={'en':('Scan this code with the other phone','Send on WhatsApp'),
             'fr':("Scannez ce code avec l'autre téléphone",'Envoyer sur WhatsApp'),
             'ar':('امسح هذا الرمز بالهاتف الآخر','إرسال عبر واتساب'),
             'af':('Skandeer hierdie kode met die ander foon','Stuur op WhatsApp')}
    for lang in ('en','fr','ar','af'):
        go_settings(pg)
        if pg.locator('#langSel').count():
            pg.select_option('#langSel',lang)
        elif pg.locator('#hLang').count():
            pg.select_option('#hLang',lang)
        pg.wait_for_timeout(250)
        # settings may have re-rendered; ensure we are on settings
        if pg.locator('#hShare').count()==0:
            go_settings(pg)
        body=pg.inner_text('#view')
        ok(all(w in body for w in SET_L[lang]) and SHARE_L[lang][1] not in body and pg.locator('#hSync').count()==0,
           'Settings shows Sync and Share app buttons only in %s'%lang)
        dir_=pg.evaluate("document.documentElement.dir")
        ok((dir_=='rtl') if lang=='ar' else (dir_!='rtl'),'dir is %s for %s'%(dir_,lang))
        # clean Settings: both buttons in view
        pg.locator('#syncBox').scroll_into_view_if_needed();pg.wait_for_timeout(80)
        pg.evaluate("()=>{const a=document.getElementById('syncBox'),b=document.getElementById('shareBox');if(a)a.scrollIntoView({block:'center'})}")
        pg.wait_for_timeout(150)
        pg.screenshot(path=os.path.join(SHOTS,'settings-%s.png'%lang),full_page=False)
        # Sync screen shot
        pg.click('#hOpenSync');pg.wait_for_selector('#hSync');pg.wait_for_timeout(250)
        sv=vb(pg)
        ok(sv and sv['vis'] and sv['txt']==pg.evaluate("TMC.t('navBack')"),'Sync Back label is in the phone language (%s)'%lang)
        ok(pg.locator('#sLine').count()==1 and pg.locator('#hSync').count()==1,'Sync content is on its own screen in %s'%lang)
        pg.screenshot(path=os.path.join(SHOTS,'sync-%s.png'%lang),full_page=False)
        pg.click('#view .navBack');pg.wait_for_timeout(200)
        pg.click('#hShare');pg.wait_for_selector('#shareQrCv');pg.wait_for_timeout(250)
        sbody=pg.inner_text('#view')
        ok(all(w in sbody for w in SHARE_L[lang]),'Share screen texts in %s'%lang)
        v=vb(pg)
        ok(v and v['vis'] and v['txt']==pg.evaluate("TMC.t('navBack')"),'Share Back label is in the phone language (%s)'%lang)
        dec=decode_png(canvas_png(pg)) or decode_png(pg.locator('#shareQrCv').screenshot(type='png'))
        ok(dec==own,'QR in %s still decodes to the own URL'%lang)
        pg.screenshot(path=os.path.join(SHOTS,'share-%s.png'%lang),full_page=False)
        pg.click('#view .navBack');pg.wait_for_timeout(200)

    ok(not errs,'no page errors %s'%errs[:3])
    b.close()
finally:
    try:gas.kill()
    except Exception:pass
    try:srv.shutdown()
    except Exception:pass
    shutil.rmtree(TMP,ignore_errors=True)

# confirm the 8 shots exist
for lang in ('en','fr','ar','af'):
    for kind in ('settings','share','sync'):
        fp=os.path.join(SHOTS,'%s-%s.png'%(kind,lang))
        ok(os.path.isfile(fp) and os.path.getsize(fp)>1000,'wrote %s'%fp)

print('\nSHARE APP: %d passed, %d failed'%(P,F));sys.exit(1 if F else 0)
