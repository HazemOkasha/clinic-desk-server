import sys;sys.path.insert(0,'/home/claude/work')
from shot import *
with sync_playwright() as p:
    b,c,a=ctx(p,file='live/index.html',at=None);a.wait_for_timeout(2500);login(a);J=a.evaluate
    n=J("""()=>{window.__x=[];const X=`"><img src=x onerror="__x.push(1)"><svg onload=__x.push(2)>' onmouseover='__x.push(3)`;let n=0;const SK=new Set(['id','_k','pid','aid','st','date','d','time','k','sent','exp','at','role','t','u','h','sess','inv','no','perms','sy','type','gotOn','paidOn','from','cat','dob','tf','open','close','cur','plang','look','m','dt','ref','doc','ph0']);
    const w=(o,k0)=>{for(const k in o){const v=o[k];if(typeof v=='string'){if(!SK.has(k)){o[k]=(v||'z')+X;n++}}else if(v&&typeof v=='object'&&!SK.has(k))w(v,k)}};
    DB.pats=DB.pats.slice(0,60);const S=new Set(DB.pats.map(p=>p.id));for(const k of['appts','pays','rx','lab'])DB[k]=DB[k].filter(x=>S.has(x.pid)).slice(-150);
    DB.pats[0].photo='z'; DB.set.logo='z';DB.pats[0].files.push({id:'f1',name:'n',kind:'CBCT',size:1,d:TD,type:'x'});DB.pats[0].fam.push({pid:DB.pats[1].id,rel:'Spouse'});DB.pats[0].adj.push({_k:'q',d:TD,amt:5,note:'n'});DB.pats[0].wt.unshift({_k:'q',d:TD,amt:5,m:'Cash',note:'n',k:'Used'});DB.staff.push({id:'s9',n:'a',role:'Nurse',sal:5,from:TD.slice(0,7)});
    const names=DB.docs.map(d=>d.n);for(const k of['pats','appts','rx','lab','pays','costs','inv','log','msgs','staff','users'])for(const r of DB[k])w(r);w(DB.set);
    DB.docs.forEach(d=>{const o=d.n;d.n=o+X;d.em=X;d.ph=X;for(const k of['appts','rx','lab','pays'])DB[k].forEach(r=>{if(r.doc==o)r.doc=d.n});DB.pats.forEach(p=>p.ss.forEach(s=>{if(s.doc==o)s.doc=d.n}))});
    DB.set.prices[X]=5;DB.set.labCost[X]=5;DB.set.labPrice[X]=5;DB.set.lens[X]=5;DB.conf=[{_k:'c',k:'n',rec:X,mine:X,other:X,by:X,at:stamp()}];DB.msgs.unshift({_k:'mm',d:TD,pid:'doc:'+X,t:'rem',to:X});return n}""")
    a.evaluate("flush=async()=>{};PMAP.clear();setBrand();setMe()");bad=[]
    def chk(w):
        a.wait_for_timeout(60);x=J("__x.splice(0).length+qa('[onmouseover],img[src=x]').length")
        if x:bad.append(w);J("qa('[onmouseover],img[src=x]').forEach(e=>e.remove())")
    for ar in (0,1):
        J("setLang(%s)"%('true' if ar else 'false'))
        for g in ['dash','cal','app','pat','doc','rx','msg','lab','fin','inv','staff','usr','set','me','eod','mine']:J("g=>{try{go(g)}catch(e){__x.push(e.message)}}",g);chk(g)
        for t in ['day','month','exp','inv','labp','util','sal']:J("t=>{go('fin');FT=t;R()}",t);chk('fin '+t)
        for t in ['info','time','price','lab','pay','data','look']:J("t=>{go('set');try{setTab(t)}catch(e){}}",t);chk('set '+t)
        J("openId=DB.pats[0].id;go('pat')");chk('profile');J("DV.doc=DB.docs[0].n;go('doc');DV.doc=DB.docs[0].n;R()");chk('doctor')
        for f in ["book({})","ptForm(DB.pats[0])","payM(DB.pats[0].id)","sessForm({aid:DB.appts[0].id})","sessForm({pid:DB.pats[0].id})","rxModal(DB.pats[0].id)","itemF(DB.inv[0])","userForm()","labForm(DB.lab[0])","expForm(DB.costs[0])","doit('sa',DB.inv[0].n)","doit('ed',DB.docs[0].n)","delPat(DB.pats[0].id)","invView(DB.pats.find(p=>p.ss.length).ss[0].no)","doit('rxp',DB.rx[0].id)","doit('pmsg',DB.pats[0].id)","doit('fam',DB.pats[0].id)","chairForm(DB.appts[0])","dedForm(DB.staff[0].id)","doit('nl')","doit('sed',DB.staff[0].id)","doit('es',DB.pats.find(p=>p.ss.length).ss[0].no)","apMenu({dataset:{i:DB.appts[0].id},getBoundingClientRect:()=>({}),closest:()=>null})","bell()","toast(DB.pats[0].name)","M.sel=new Set([genMsgs(TD,TD)[0].id]);MSGS=genMsgs(TD,TD);wqStart()"]:
            e=J("f=>{try{(0,eval)(f);return ''}catch(e){return e.message}}",f);chk(f+(' ('+e+')' if e else ''));
            if e:print('note',f,e)
            J("closeM()")
    print('fields filled',n,'| places where a script ran or was placed:',bad);print(a.errs[:4]);b.close()
