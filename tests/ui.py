import sys,re,json;sys.path.insert(0,'/home/claude/work')
from shot import *
AXE=open('/home/claude/work/audit/node/node_modules/axe-core/axe.min.js').read();bad={};n=0;unt=set();fails=[]
PG=['dash','cal','app','pat','doc','rx','msg','lab','fin','inv','staff','usr','set','me','eod','mine']
with sync_playwright() as p:
    b=p.chromium.launch()
    for w,h,touch in((360,740,1),(390,844,1),(768,1024,1),(1024,768,0),(1440,900,0)):
        c=b.new_context(viewport={'width':w,'height':h},has_touch=bool(touch),is_mobile=w<700,timezone_id='Africa/Cairo');c.route(re.compile('fonts\\.(googleapis|gstatic)'),fonts);a=c.new_page();a.errs=[];a.on('pageerror',lambda e:a.errs.append(str(e)));a.goto('file:///home/claude/work/live/index.html');a.wait_for_timeout(1800);login(a);a.evaluate(AXE+';0')
        for ar in(0,1):
            a.evaluate('setLang(%s)'%('true' if ar else 'false'))
            for look,mode in((('night','dark'),('porcelain','light')) if w in(390,1440) else (('night','dark'),)):
                a.evaluate(f"setLook('{look}');setMode('{mode}')");a.wait_for_timeout(350)
                for g in PG+['prof','book','sess','fininv','labp']:
                    a.evaluate({'prof':"openId=DB.pats.find(p=>p.ss.length>1).id;page='pat';R()",'book':"go('cal');book({})",'sess':"openId=null;go('app');sessForm({aid:DB.appts.find(a=>a.st=='Confirmed').id})",'fininv':"go('fin');FT='inv';R()",'labp':"go('fin');FT='labp';R()"}.get(g,f"closeM();openId=null;FT='day';go('{g}')"));a.wait_for_timeout(280 if g in('book','sess') else 60);n+=1
                    o=a.evaluate("[document.documentElement.scrollWidth-innerWidth,[...document.querySelectorAll('#modal.on .md')].some(m=>m.scrollWidth>m.clientWidth+1),document.dir]")
                    if o[0]>1 or o[1]:fails.append((w,g,ar,o))
                    if (o[2]=='rtl')!=bool(ar):fails.append((w,g,'dir'))
                    if touch:
                        s=a.evaluate("[...document.querySelectorAll('#view button,#modal.on button,#view a[href],#bn button')].filter(e=>{const r=e.getBoundingClientRect();return e.offsetParent&&r.width&&(r.height<36||r.width<30)}).map(e=>(e.dataset.do||e.className||e.textContent).slice(0,30))")
                        if s:bad.setdefault('small touch target',{}).setdefault(','.join(sorted(set(s)))[:120],set()).add(f'{w} {g}')
                    if w in(390,1440):
                        r=a.evaluate("axe.run(document.querySelector('#modal.on')||document,{runOnly:['wcag2a','wcag2aa'],resultTypes:['violations']}).then(r=>r.violations.map(v=>[v.id,v.impact,v.nodes.length,v.nodes[0].html.slice(0,140),(v.nodes[0].any[0]||{}).message||'']))")
                        for v in r:bad.setdefault(f'{v[0]} ({v[1]})',{}).setdefault(v[3]+' | '+v[4][:120],set()).add(f'{look} {w} {g} {ar}')
                    if ar and w==1440 and look=='night':
                        for t in a.evaluate("(()=>{const o=[],w=document.createTreeWalker(document.querySelector('#modal.on')||document.querySelector('#app'),4);while(w.nextNode()){const t=w.currentNode.textContent.trim(),e=w.currentNode.parentElement;if(/[A-Za-z]{3}/.test(t)&&!/[\\u0600-\\u06ff]/.test(t)&&!e.closest('[data-nt],option,textarea')&&e.offsetParent)o.push(t.slice(0,70))}return o})()"):unt.add(t)
                a.evaluate("closeM()")
        if a.errs:fails.append((w,'errors',a.errs[:2]))
        c.close()
    names=set()
    print(n,'screens checked | layout problems:',fails[:12]);
    for k,v in bad.items():
        print('\n#',k,sum(len(x) for x in v.values()));[print('   ',kk[:260],'->',sorted(vv)[:3],len(vv)) for kk,vv in list(v.items())[:6]]
    json.dump(sorted(unt),open('/tmp/unt.json','w'),ensure_ascii=False);b.close()
