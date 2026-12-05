#!/usr/bin/env python3
"""probe.py <app_dir> <Code.gs> <label> [shotdir] — sign in as Admin in a phone viewport, measure the bottom bar and every tappable button on the
Home, 5 tab screens and the inner screens reachable by tapping (depth 2). Prints JSON. Never touches Google (fake in-memory server)."""
import os,sys,re,json,time
sys.path.insert(0,'/workspace/tmc-base/tests')
import app_mode as M
from playwright.sync_api import sync_playwright
BAD=re.compile(r'log ?out|sign ?out|delete|remove|clear|reset|wipe|reject|block|erase|uninstall|déconnex|supprim|مسح|حذف|خروج|undo|restore|discard|paid|submit|save|send|approve|import',re.I)
JS_SMALL="""()=>{const out=[];const seen=new Set();
const sel='button,[role=button],input[type=button],input[type=submit],summary,a.btn,a[class*=btn],a.tile,.tile,.htile,label.btn,select,input[type=checkbox],input[type=radio]';
document.querySelectorAll(sel).forEach(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);
 if(r.width<=0||r.height<=0||s.visibility==='hidden'||s.display==='none'||e.disabled&&false)return;
 if(e.type==='checkbox'||e.type==='radio'){ if(e.closest('label')&&e.closest('label').getBoundingClientRect().height>=56)return; }
 const inNav=!!e.closest('nav.tabs,nav');
 const t=(e.innerText||e.value||e.getAttribute('aria-label')||e.title||'').trim().replace(/\\s+/g,' ').slice(0,40);
 const k=e.tagName+'|'+e.className+'|'+t;if(seen.has(k))return;seen.add(k);
 out.push({tag:e.tagName.toLowerCase(),cls:String(e.className).slice(0,50),id:e.id,text:t,h:Math.round(r.height*10)/10,w:Math.round(r.width),nav:inNav,fixed:s.position==='fixed'})});
return out}"""
JS_NAV="""()=>{const n=document.querySelector('nav.tabs');if(!n)return null;const r=n.getBoundingClientRect();const bs=[...n.querySelectorAll('button,a')].map(b=>{const x=b.getBoundingClientRect(),i=b.querySelector('.ticon'),l=b.querySelector('.tlab');
 const lh=l?parseFloat(getComputedStyle(l).lineHeight)||parseFloat(getComputedStyle(l).fontSize)*1.2:0;
 return {t:(l?l.textContent:b.textContent).trim(),h:Math.round(x.height*10)/10,ic:i?parseFloat(getComputedStyle(i).fontSize):null,lf:l?parseFloat(getComputedStyle(l).fontSize):null,lines:l?Math.round(l.getBoundingClientRect().height/lh*10)/10:null,minh:parseFloat(getComputedStyle(b).minHeight)}});
 const m=document.querySelector('main,#view');const mp=m?parseFloat(getComputedStyle(m).paddingBottom):null;
 const cs=getComputedStyle(n);
 return {navH:Math.round(r.height*10)/10,navTop:Math.round(r.top),vh:innerHeight,pos:cs.position,height:cs.height,mainPadBottom:mp,docH:document.documentElement.scrollHeight,btns:bs}}"""
JS_CLEAR="""()=>{window.scrollTo(0,document.documentElement.scrollHeight);const n=document.querySelector('nav.tabs');const nt=n?n.getBoundingClientRect().top:innerHeight;let mb=0;
document.querySelectorAll('body *').forEach(e=>{if(e.closest('nav.tabs,header')||e.closest('[style*="position:fixed"]'))return;const s=getComputedStyle(e);if(s.position==='fixed'||s.display==='none'||s.visibility==='hidden')return;const r=e.getBoundingClientRect();if(r.width<=0||r.height<=0)return;if(r.bottom>mb&&!e.querySelector('*'))mb=r.bottom});
const out={lastBottom:Math.round(mb),navTop:Math.round(nt),gap:Math.round(nt-mb)};window.scrollTo(0,0);return out}"""
JS_VER="""()=>{const v=document.querySelector('#hVer,header .hVer,.hVer');return v?{t:v.textContent.trim(),c:getComputedStyle(v).color}:null}"""
def main(src,gs,label,shot=None,W=None,H=None):
    src=os.path.abspath(src);W=W or int(os.environ.get('VW','390'));H=H or int(os.environ.get('VH','844'))
    res={'app':label,'screens':{}}
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=M.CHROME,args=['--no-sandbox'])
        try:
            if os.environ.get('GRV'):
                import subprocess,urllib.request
                HP=M.free();MP=M.free()
                subprocess.Popen(['python3','-m','http.server',str(HP)],cwd=src,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                mk=subprocess.Popen(['node','/workspace/grv-v131-test/mock-daily.js'],env=dict(os.environ,MPORT=str(MP)),stdout=subprocess.PIPE);time.sleep(1)
                url='http://127.0.0.1:%d/index.html'%HP
                x=b.new_context(viewport={'width':W,'height':H},is_mobile=True,has_touch=True,service_workers='block')
                def rm(r):
                    d=r.request.post_data or '{}'
                    bb=urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/'%MP,data=d.encode())).read()
                    r.fulfill(status=200,body=bb,headers={'Content-Type':'application/json','Access-Control-Allow-Origin':'*'})
                x.route('https://script.google.com/**',rm)
                x.add_init_script("localStorage.setItem('grv_lang','en')")
            else:
                M.start_gas(label,gs);url=M.copy_app(label,src)
                import shutil
                for _d in ('icons',):
                    if os.path.isdir(os.path.join(src,_d)):shutil.copytree(os.path.join(src,_d),os.path.join(M.TMP,label,_d),dirs_exist_ok=True)
                x=b.new_context(viewport={'width':W,'height':H},is_mobile=True,has_touch=True,service_workers='block');M.route_gas(x,label)
            pg=x.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.goto(url);pg.wait_for_timeout(2500)
            
            if os.environ.get('GRV'):
                pg.wait_for_selector('#lgName',timeout=15000);pg.fill('#lgName','Mary Ndiaye');pg.click('#lgGo');pg.wait_for_selector('#gF1',timeout=10000);pg.fill('#gF1','5555');pg.click('#gGo');pg.wait_for_timeout(2500);st='home'
            elif pg.locator('#fSur').count():
                pg.fill('#fName','Johan');pg.fill('#fSur','Kirsten')
            if os.environ.get('GRV'):pass
            elif pg.locator('#fName2').count():
                if not pg.locator('#fSur').count():pg.fill('#fName','JA Kirsten')
                try:
                    pg.click('#fName2');pg.wait_for_selector('#fPin2',timeout=8000)
                    pg.fill('#fPin','2468');pg.fill('#fPin2','2468');pg.click('#fSet');pg.wait_for_selector('header',timeout=8000);st='home'
                except Exception:
                    st=M.sign_in(pg,M.ADMIN,M.APIN)
            else:st=M.sign_in(pg,M.ADMIN,M.APIN)
            res['signin']=st
            pg.wait_for_timeout(1500)
            res['nav']=pg.evaluate(JS_NAV);res['ver']=pg.evaluate(JS_VER)
            tabs=pg.evaluate("[...document.querySelectorAll('nav.tabs button,nav.tabs a')].filter(b=>b.getBoundingClientRect().height>0).map(b=>(b.querySelector('.tlab')||b).textContent.trim())")
            res['tabs']=tabs;res['tabcount']=len(tabs)
            if shot:
                os.makedirs(shot,exist_ok=True);pg.screenshot(path=os.path.join(shot,'home-en-%s.png'%label))
            if os.environ.get('SHOT_ONLY'):return res
            def navto(path):
              try:return navto0(path)
              except Exception as e:return False
            def navto0(path):
                pg.goto(url);pg.wait_for_timeout(1200)
                for kind,i,t in path:
                    if kind=='tab':pg.locator('nav.tabs button:visible,nav.tabs a:visible').nth(i).click(timeout=2500)
                    else:
                        bs=pg.locator('main button:visible,#view button:visible,main a.tile:visible,main .tile:visible,main .htile:visible')
                        cand=[bs.nth(j) for j in range(bs.count())]
                        hit=None
                        for c in cand:
                            try:
                                if (c.inner_text(timeout=300) or '').strip().replace('\n',' ')[:40]==t:hit=c;break
                            except Exception:pass
                        if hit is None:return False
                        hit.click(timeout=3000)
                    pg.wait_for_timeout(500)
                return True
            def scan(key):
                try:
                    if key.count('>')==0:
                        res.setdefault('clear',{})[key]=pg.evaluate(JS_CLEAR)
                except Exception as e:pass
                try:res['screens'][key]=pg.evaluate(JS_SMALL);res['screens'][key+'#nav']=pg.evaluate(JS_NAV)
                except Exception as e:res['screens'][key]=[{'err':str(e)}]
            def tappables():
                out=[]
                bs=pg.locator('main button:visible,#view button:visible,main .tile:visible,main .htile:visible,main a.tile:visible')
                n=min(bs.count(),40);seen=set()
                for j in range(n):
                    try:t=(bs.nth(j).inner_text(timeout=300) or '').strip().replace('\n',' ')[:40]
                    except Exception:continue
                    if not t or t in seen or BAD.search(t):continue
                    seen.add(t);out.append(t)
                return out
            for i,tn in enumerate(tabs):
                if not navto([('tab',i,tn)]):continue
                scan('tab:'+tn)
                for t in tappables()[:14]:
                    if not navto([('tab',i,tn),('btn',0,t)]):continue
                    scan('tab:%s > %s'%(tn,t))
                    for t2 in tappables()[:8]:
                        if not navto([('tab',i,tn),('btn',0,t),('btn',0,t2)]):continue
                        scan('tab:%s > %s > %s'%(tn,t,t2))
            res['errs']=errs[:5]
        finally:
            b.close()
            for q in M.PROCS:q.kill()
    return res
if __name__=='__main__':
    a=sys.argv;print(json.dumps(main(a[1],a[2],a[3],a[4] if len(a)>4 else None),ensure_ascii=False))
