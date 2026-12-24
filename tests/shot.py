import sys,asyncio,glob,re
from playwright.sync_api import sync_playwright
FD='/home/claude/work/f/node_modules/@fontsource/ibm-plex-sans-arabic/files/'
def fonts(route):
    u=route.request.url
    if 'googleapis' in u:
        css=''
        for fam,pk in (('IBM Plex Sans Arabic','ibm-plex-sans-arabic'),('Readex Pro','readex-pro'),('Cairo','cairo'),('Rubik','rubik')):
            for w in (400,500,600,700):
                for sub,r in (('arabic','U+0600-06FF,U+200C-200E,U+FB50-FDFF,U+FE70-FEFC'),('latin-ext','U+0100-02BA'),('latin','U+0000-00FF,U+0131,U+2000-206F,U+20AC,U+2122,U+2190-2193,U+2212')):
                    css+="@font-face{font-family:'%s';font-weight:%d;src:url(https://fonts.gstatic.com/%s-%s-%d-normal.woff2) format('woff2');unicode-range:%s}\n"%(fam,w,pk,sub,w,r)
        return route.fulfill(content_type='text/css',body=css,headers={'access-control-allow-origin':'*'})
    try: return route.fulfill(content_type='font/woff2',body=open(glob.glob('/home/claude/work/f/node_modules/@fontsource/*/files/'+u.split('/')[-1])[0],'rb').read(),headers={'access-control-allow-origin':'*'})
    except Exception: return route.abort()
def ctx(p,w=1440,h=900,file='orig.html',at='2026-12-23T11:20:00',**k):
    b=p.chromium.launch(); c=b.new_context(viewport={'width':w,'height':h},timezone_id='Africa/Cairo',**k)
    c.route(re.compile('fonts\\.(googleapis|gstatic)'),fonts)
    pg=c.new_page(); pg.errs=[]
    pg.on('pageerror',lambda e:pg.errs.append(str(e))); pg.on('console',lambda m:m.type=='error' and pg.errs.append(m.text))
    if at: pg.clock.install(time=at)
    pg.goto('file:///home/claude/work/'+file); pg.wait_for_timeout(300)
    return b,c,pg
def login(pg):
    pg.fill('#em','hazem');pg.fill('#pw','admin123');pg.click('#lf button[type=submit]');pg.wait_for_selector('body.in');
    pg.evaluate("CUR.must=false;CUR.em='a@b.co';sv();go('dash')"); pg.wait_for_timeout(900)
