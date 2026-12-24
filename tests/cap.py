import sys,json;sys.path.insert(0,'/home/claude/work')
from shot import *
gen=open('/home/claude/work/audit/gen.js').read()
SZ=[int(x) for x in sys.argv[1:]] or [100,500,1000,2000,4000,6000,8000,10000]
with sync_playwright() as p:
  for N in SZ:
    b,c,a=ctx(p,file='live/index.html',at=None);a.wait_for_timeout(1500)
    a.fill('#em','hazem');a.fill('#pw','admin123');a.click('#lf button[type=submit]');a.wait_for_selector('body.in');a.wait_for_timeout(300)
    a.evaluate(gen+";0")
    a.evaluate("N=>{CUR.must=false;synth(DB,N,{td:TD});PMAP.clear();const t=performance.now();sv();return flush().then(()=>window.__imp=performance.now()-t)}",N)
    imp=round(a.evaluate("window.__imp"))
    t=time.time() if 0 else None
    a.evaluate("sessionStorage.setItem(SK,CUR.id)");a.reload();a.wait_for_selector('body.in',timeout=60000);a.wait_for_timeout(400)
    r=a.evaluate("""async()=>{const o={N:DB.pats.length,appts:DB.appts.length,open_ms:Math.round(performance.getEntriesByName('cdopen').length?0:0)};const T=async(k,f)=>{const t=performance.now();await f();document.body.offsetHeight;o[k]=Math.round(performance.now()-t)};
    for(const g of ['dash','pat','app','cal','msg','lab','fin','inv','rx','doc'])await T(g,()=>go(g));await T('search',()=>{PQ='mona zaki';go('pat')});PQ='';await T('pick',()=>pmatch('01'));await T('profile',()=>{openId=DB.pats[5].id;go('pat')});openId=null;
    await T('edit',async()=>{DB.pats[9].notes='changed';sv();await flush()});await T('add',async()=>{DB.pats.push(newPat({name:'Added One',phone:'0190 1'}));sv();await flush()});await T('del',async()=>{DB.pats.pop();sv();await flush()});await T('diff',()=>diff());o.heapMB=Math.round(performance.memory?performance.memory.usedJSHeapSize/1048576:0);return o}""")
    r['import']=imp;nav=a.evaluate("Math.round(performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd)")
    a.reload();a.wait_for_selector('body.in',timeout=60000);r['reload_ms']=a.evaluate("Math.round(performance.now())");r['kept']=a.evaluate("DB.pats.filter(p=>p.notes=='changed').length+'/'+DB.pats.length")
    print(json.dumps(r),a.errs[:2],flush=True);b.close()
