import sys,re,json;sys.path.insert(0,'/home/claude/work');sys.path.insert(0,'/home/claude/work/audit')
from e2e import dev,li,sync_playwright
T=open('/tmp/imp8000.txt').read();pw=lambda u:re.search(r'^\s+'+u+r' (\S+)',T,re.M).group(1);bad=[];tot=0
PRE="""window._rj=[];(()=>{const c=STORE.commit.bind(STORE);STORE.commit=async r=>{const x=await c(r);if(x.reject)_rj.push(x.reject+' '+r.ops.map(o=>o.c+(o.b?'~'+Object.keys(o.v||{}).filter(k=>!eq(o.v[k],o.b[k])):'+')).join(' '));return x}})();window.wa=()=>{};window._mine=()=>{const d=SD(),a=DB.appts.filter(x=>x.st=='Confirmed'&&x.date>TD&&(!d||x.doc==d));return a[Math.floor(Math.random()*a.length)]};window._f=(o)=>{const f=document.querySelector('#modal form');for(const k in o){const e=f.elements[k]||f.querySelector('#'+k);e.value=o[k];e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}sub(f);const m=$('#merr');const t=m&&$('#modal').classList.contains('on')?m.textContent:'';closeM();if(t)_rj.push('form: '+t)};0"""
# name, permission needed, action
A=[('book','app',"book({});_f({pid:_mine().pid,doc:vDocs()[0],reason:'Scaling',date:addD(TD,60+Math.floor(Math.random()*200)),time:'1'+Math.floor(Math.random()*7)+':15',em:'Yes'})"),
('book for new patient','app',"book({});_f({kind:'new',nm:'New '+uid(),ph:'0190 '+Date.now()%1e7,dob:'1990-01-01',addr:'x',doc:vDocs()[0],reason:'Scaling',date:addD(TD,60+Math.floor(Math.random()*200)),time:'11:45',em:'Yes'})"),
('arrive, treat, record, checkout','app',"const a=_mine();a.date=TD;a.time='08:00';a.em=1;appt('ci',a.id);await flush();a.st='In Treatment';a.chair=0;sv();await flush();sessForm({aid:a.id});SF.lines[0]=sfLine('Crown - Zircon');SF.lines[0].tooth='16';drawSF();$('#sf_dt').value='pct';$('#sf_dv').value=10;$('#sf_dw').value='Family';if(can('co')){$('#sf_paid').value=100}$('#sff').onsubmit(new Event('submit'));const e=$('#merr');if($('#modal').classList.contains('on')&&e&&e.textContent)_rj.push('form: '+e.textContent);closeM()"),
('cancel','app',"const a=_mine();a.st='Cancelled';sv()"),('reschedule','app',"const a=_mine();a.date=addD(TD,300+Math.floor(Math.random()*300));a.em=1;sv()"),
('take waiting checkout','co',"const a=DB.appts.find(x=>x.st=='Checkout'&&x.co);if(a){sessForm({aid:a.id});$('#sf_paid').value=50;$('#sff').onsubmit(new Event('submit'));closeM()}"),
('new patient','pat',"ptForm();_f({name:'Pat '+uid(),phone:'0190 '+Date.now()%1e7,dob:'1980-01-01',addr:'x'})"),('edit patient','pat',"const p=DB.pats[70];ptForm(p);_f({notes:'n'+uid(),addr:'Giza'})"),
('record payment','pat',"const p=DB.pats.find(p=>p.bal>200);payM(p.id);_f({amt:'10'})"),('wallet deposit','pat',"walletF(DB.pats[80].id,1);_f({amt:'50',note:'x'})"),('wallet refund','pat',"walletF(DB.pats[80].id,0);_f({amt:'5',note:'x'})"),('family link','pat',"const p=DB.pats[90+Math.floor(Math.random()*900)],q=DB.pats[1000+Math.floor(Math.random()*900)];doit('fam',p.id);_f({o:q.id})"),
('invoice without a visit','co',"sessForm({pid:DB.pats[60].id});$('#sf_paid').value=100;$('#sff').onsubmit(new Event('submit'));closeM()"),
('edit invoice','payedit',"const s=DB.pats.find(p=>p.ss.length).ss[0];doit('es',s.no);_f({cost:'600',paid:'600'})"),('add amount owed','payedit',"doit('ad',DB.pats[61].id);_f({amt:'25',note:'x'})"),
('archive patient','pdel',"doit('parch',DB.pats[62].id);await flush();doit('parch',DB.pats[62].id)"),
('prescription','rx',"const a=_mine();saveRx([{items:[{n:'Paracetamol',dose:'1',freq:'2',dur:'3',ins:''}],meds:[blankMed()],note:''}],a.pid,a.doc,TD);sv()"),
('new lab case','lab',"doit('nl');_f({pid:_mine().pid,tooth:'16'})"),('lab received','lab',"const l=vLab().find(l=>!l.got);if(l)doit('lg',l.id)"),('edit lab case','labedit',"const l=vLab()[0];labForm(l);_f({shade:'B1',units:'1'})"),
('lab paid','fin',"const l=DB.lab[0];doit('lpt',l.id)"),('expense','exp',"expForm();_f({w:'Test',a:'20'})"),('edit expense','exp',"expForm(DB.costs.find(c=>c.k=='other'));_f({a:'33'})"),('delete expense','exp',"const c=DB.costs.find(c=>c.w=='Test');if(c){DB.costs.splice(DB.costs.indexOf(c),1);sv()}"),
('cash count','eod',"go('eod');$('#eo_f').value=100;$('#eo_c').value=200;doit('eodsave')"),('staff member','sal',"go('fin');doit('sadd');_f({n:'S '+uid(),sal:'5000'})"),('staff deduction','sal',"DB.ded[TD.slice(0,7)]={...(DB.ded[TD.slice(0,7)]||{}),[DB.staff[0].id]:[{id:uid(),a:5,why:'x',d:TD}]};sv()"),('doctor deduction','dded',"DB.dded[TD.slice(0,7)]={[DB.docs[0].n]:[{id:uid(),a:5,why:'x',d:TD}]};sv()"),
('stock +1','inv',"adj(DB.inv[5].n,1)"),('restock','inv',"doit('sa',DB.inv[6].n);_f({q:'5'})"),('new material','inv',"itemF();_f({n:'Mat '+uid(),q:'5'})"),
('send message','msg',"MSGS=genMsgs(TD,TD);const m=MSGS.find(x=>x.ph&&!sent(x.id));if(m){sendMsg(m.id);sv()}"),('message template','msg',"DB.tpl={...DB.tpl,rem:'Hi {name} '+uid()};sv()"),
('doctor details','doc',"doit('ed',DB.docs[7].n);_f({ph:'0190 '+Date.now()%1e6})"),('rename doctor','doc',"const o=DB.docs[6].n;doit('ed',o);_f({n:o+'x'});await flush();doit('ed',o+'x');_f({n:o})"),
('price','sprice',"DB.set.prices.Scaling=500+Math.floor(Math.random()*9);sv()"),('lab price','slab',"DB.set.labCost['Single crown Emax']=901;sv()"),('hours','stime',"DB.set.recall=5+Math.floor(Math.random()*5);sv()"),('clinic phone','sinfo',"DB.set.addr='Cairo '+uid();sv()"),('methods','spay',"DB.set.methods=[...new Set([...DB.set.methods,'Cheque'])];sv()"),
('new user','usr',"userForm();const u='u'+uid().slice(0,8);$('#uf_role').value='Nurse';_f({uf_n:'N '+u,uf_u:u,uf_pw:'Quiet-River-88'})"),('user access','usr',"const u=DB.users.find(x=>canManage(x)&&x.role=='Nurse');if(u){u.perms=['dash','app'];sv();await flush();u.dis=true;sv()}"),
('own profile','',"CUR.ph='0190 1';CUR.r='Job';sv()"),('own theme','',"setLook('nile');setMode('light')"),('language','',"setLang(true);setLang(false)")]
with sync_playwright() as p:
    b=p.chromium.launch()
    for u,r in(('ladmin8000','Administrator'),('load10x8000','Clinic Owner'),('load8x8000','Manager'),('load1x8000','Receptionist'),('load5x8000','Doctor'),('load9x8000','Accountant')):
        c,a=dev(b);li(a,u,pw(u));a.wait_for_timeout(800);a.evaluate(PRE);did=0
        for g in a.evaluate("[...NAV.flatMap(g=>g[2].map(n=>n[0])),'me','eod'].filter(okP)"):
            a.evaluate(f"go('{g}')");
            if 'could not be shown' in a.inner_text('#view'): bad.append((r,'page '+g))
        for n,k,js in A:
            if k and not a.evaluate(f"can('{k}')"): continue
            did+=1;tot+=1
            try:a.evaluate("async()=>{%s;await flush()}"%js)
            except Exception as e: bad.append((r,n,str(e).split('\n')[0][:160]))
            a.wait_for_timeout(120);x=a.evaluate("_rj.splice(0)")
            if x:bad.append((r,n,x))
        e=[x for x in a.errs if 'Transition' not in x and '40' not in x];print(f'{r}: {did} jobs done',e[:2]);
        if e:bad.append((r,e[:2]))
        c.close()
    print(tot,'jobs, problems:',len(bad));[print('  ',x) for x in bad];b.close()
