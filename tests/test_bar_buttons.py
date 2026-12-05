#!/usr/bin/env python3
"""BOTTOM BAR + BIG BUTTONS (Johan 5 Dec 2026): every TMC app has Fuel's bottom bar size and every tappable button is >=56px high.
    python3 tests/test_bar_buttons.py <app_dir> <Code.gs> [label]
Phone viewport, Admin signed in, fake in-memory server (nothing reaches Google). Checks:
 - bar is 74px (72px tab buttons + 2px line), tab icons 28px, labels at most 13px and on ONE line (shrunk to fit only when many tabs), no clipped label
 - content is never hidden behind the bar (last item on every tab screen ends above the bar)
 - every button / link-button / summary on every tab screen and every inner screen reached by tapping (depth 2) is >=56px high
 - in all 4 languages (if the app has a language picker) the labels still fit on one line at 360px
Form fields (select / checkbox / text boxes) are not buttons and are listed only as information."""
import os,sys,re,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import probe_ui
P=F=0
def ok(c,m):
    global P,F
    if c:P+=1
    else:F+=1
    print(('  PASS ' if c else '  FAIL ')+m,flush=True)
src=sys.argv[1];gs=sys.argv[2];label=(sys.argv[3] if len(sys.argv)>3 else os.path.basename(os.path.abspath(src)).replace('-',''))
res=probe_ui.main(src,gs,label)
ok(res.get('signin') in ('home','wait') and res.get('nav'),'Admin reached the Home screen with a bottom bar (%s)'%res.get('signin'))
n=res.get('nav') or {}
bs=[b for b in n.get('btns',[]) if b['h']>0]
ok(n.get('navH')==74 and n.get('pos')=='fixed','bottom bar is 74px high (72px tabs + 2px line), fixed at the bottom (%s)'%n.get('navH'))
ok(bs and all(b['h']>=72 and b['minh']>=72 for b in bs),'every tab button is at least 72px high %s'%[b['h'] for b in bs])
ok(bs and all(b['ic']==28 for b in bs),'tab icons are 28px %s'%[b['ic'] for b in bs])
ok(bs and all(b['lf']<=13 and b['lines']<=1.2 for b in bs),'tab labels are 13px or smaller-to-fit, one line %s'%[(b['t'],b['lf'],b['lines']) for b in bs])
ok(res.get('ver') and res['ver']['c']=='rgb(51, 51, 51)','grey version under the app name kept (%s)'%res.get('ver'))
cl=res.get('clear',{})
bad=[(k,v) for k,v in cl.items() if v['gap']<0]
ok(not bad,'content never hides behind the bar on any tab screen (%d screens) %s'%(len(cl),bad[:3]))
sc=res['screens'];small=[]
for k,v in sc.items():
    if k.endswith('#nav'):continue
    for x in v:
        if x.get('err') or x.get('nav'):continue
        if x['tag'] in ('select','input','textarea'):continue
        if x['h']<56:small.append((k[:60],x['tag'],x['cls'],x['text'][:25],x['h']))
nscreens=len([k for k in sc if not k.endswith('#nav')])
ok(nscreens>=3,'walked %d screens (tabs and inner screens)'%nscreens)
ok(not small,'every button on every screen is at least 56px high (%d found smaller) %s'%(len(small),small[:6]))
fields=[(k[:40],x['text'][:20],x['h']) for k,v in sc.items() if not k.endswith('#nav') for x in v if not x.get('nav') and x['tag'] in('select','input') and x['h']<56]
print('  INFO form fields under 56px (not buttons):',len(fields),fields[:4])
print('\nBAR+BUTTONS: %d passed, %d failed'%(P,F));sys.exit(1 if F else 0)
