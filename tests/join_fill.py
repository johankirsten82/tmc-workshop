"""Fill the VER 17 Name + Surname join boxes (falls back to a single #fName box on older apps)."""
import re
def split_join(n):
    n=re.sub(r'\s+',' ',(n or '').strip())
    if ' ' in n:
        g,s=n.rsplit(' ',1)
        return g,s
    return n,''
def fill_join(pg,n):
    g,s=split_join(n)
    pg.wait_for_selector('#fName')
    if pg.locator('#fSur').count():
        pg.fill('#fName',g)
        pg.fill('#fSur',s)
    else:
        pg.fill('#fName',n)
    pg.click('#fName2')
