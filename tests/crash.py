import sys,subprocess,time,os,signal,json;sys.path.insert(0,'/home/claude/work');sys.path.insert(0,'/home/claude/work/audit')
from e2e import dev,li,sync_playwright,re
OUT=[]
def ck(n,v,x=''): OUT.append(bool(v));print(('ok   ' if v else 'FAIL ')+n,'' if v else str(x)[:300],flush=True)
def sql(q,db='clinic'): return subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','owner',db,'-Atc',q],env=dict(os.environ,PGPASSWORD='ownerpw'),capture_output=True,text=True).stdout.strip()
def srv(on):
    if on: subprocess.run(['bash','/home/claude/work/audit/restart.sh'])
    else: subprocess.run(['pkill','-9','-x','-f','node app.js'])
PG='/usr/lib/postgresql/16/bin/pg_ctl';pg=lambda *a:subprocess.run(['runuser','-u','postgres','--',PG,'-D','/var/tmp/cdpg','-l','/var/tmp/cdpg/log','-w',*a],capture_output=True)
pw=lambda u:re.search(r'^\s+'+u+r' (\S+)',open('/tmp/imp8000.txt').read(),re.M).group(1)
MK="""(n)=>{const p=pat('t7'),q=mkInv({pid:'t7',doc:DB.docs[0].n,d:TD,items:[{proc:'Scaling',price:500,tooth:'',std:true}],paid:200,m:'Cash',note:n});sv();return q.s.id}"""
CL="(select clinic_id from users where username='ladmin8000')"
cnt=lambda n:sql(f"select count(*) from invoices where data->>'note'='{n}'")
with sync_playwright() as p:
    b=p.chromium.launch();c,a=dev(b);li(a,'ladmin8000',pw('ladmin8000'));print('   patients in the page:',a.evaluate("DB.pats.length"))
    # reply lost after the server saved
    hit=[0]
    def lose(r):
        hit[0]+=1
        if hit[0]==1: r.fetch();r.abort()
        else: r.continue_()
    c.route('**/api/commit',lose);a.evaluate(MK,'lost reply');a.wait_for_timeout(700);a.wait_for_timeout(4500);ck('sent again by itself, and only one invoice exists',cnt('lost reply')=='1' and hit[0]>=2 and not a.is_visible('#savep'),(cnt('lost reply'),hit));c.unroute('**/api/commit')
    # refresh while the save is on its way
    c.route('**/api/commit',lambda r:(r.fetch(),r.abort()));a.evaluate(MK,'refresh');a.wait_for_timeout(500);c.unroute('**/api/commit');a.on('dialog',lambda d:d.accept());a.reload();a.wait_for_selector('body.in',timeout=20000);a.wait_for_timeout(1500);ck('page refreshed during a save: exactly one invoice',cnt('refresh')=='1' and a.evaluate("pat('t7').ss.filter(s=>s.note=='refresh').length")==1,cnt('refresh'))
    c.route('**/api/commit',lambda r:r.abort());a.evaluate(MK,'refresh2');a.wait_for_timeout(500);c.unroute('**/api/commit');a.reload();a.wait_for_selector('body.in',timeout=20000);a.wait_for_timeout(2500);ck('refreshed before the server got it: still saved, once',cnt('refresh2')=='1',cnt('refresh2'))
    # server killed
    srv(0);a.evaluate(MK,'server down');a.wait_for_timeout(1500);ck('server killed: clear notice, page keeps working',a.is_visible('#savep') and a.evaluate("go('dash');go('pat');document.querySelectorAll('#view tr.rw').length")>5);srv(1);a.wait_for_timeout(15000);ck('server back: saved by itself, signed in still, one invoice',cnt('server down')=='1' and a.evaluate("document.body.classList.contains('in')"),cnt('server down'))
    # database stopped
    pg('stop','-m','immediate');a.evaluate(MK,'db down');a.wait_for_timeout(1500);r=subprocess.run(['curl','-s','-o','/dev/null','-w','%{http_code}','http://localhost:8090/healthz'],capture_output=True,text=True).stdout;ck('database crashed: server stays up and answers 503',r=='503',r);pg('start');a.wait_for_timeout(22000);ck('database back: saved by itself, one invoice',cnt('db down')=='1',cnt('db down'))
    # live updates come back
    c2,d=dev(b);li(d,'load10x8000',pw('load10x8000'));a.evaluate("pat('t8').notes='after crash';sv()");d.wait_for_timeout(2500);ck('live updates work again after the crash',d.evaluate("pat('t8').notes")=='after crash')
    # conflicting edits in two browsers
    a.evaluate("()=>{window._i=inbound;pat('t9').phone='0190 111';sv()}");d.evaluate("pat('t9').phone='0190 222';pat('t9').addr='Giza';sv()");a.wait_for_timeout(2500);ck('same detail changed twice: one value wins everywhere and the other is listed',a.evaluate("pat('t9').phone")==d.evaluate("pat('t9').phone") and a.evaluate("DB.conf.length")>0 and a.evaluate("pat('t9').addr")=='Giza',a.evaluate("JSON.stringify([pat('t9').phone,DB.conf])"))
    # slow internet
    cdp=c.new_cdp_session(a);cdp.send('Network.enable');cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':400,'downloadThroughput':187500,'uploadThroughput':93750});t=time.time();a.reload();a.wait_for_selector('body.in',timeout=90000);a.wait_for_function("DB.pats.length>7000",timeout=90000);print('   slow 3G-like connection (1.5 Mbit/s): open with 8,000 patients in %.1f s'%(time.time()-t));cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':0,'downloadThroughput':-1,'uploadThroughput':-1})
    # killed while 20 saves are running
    errs=[x for x in a.errs+d.errs if not re.search('ERR_|50[0-9]|Failed to load|401',x)];ck('no page errors in all of this',not errs,errs);b.close()
print('-- server killed in the middle of heavy saving');pr=subprocess.Popen(['node','audit/users.js','8000','30','12'],env=dict(os.environ),stdout=subprocess.PIPE,stderr=subprocess.STDOUT,cwd='/home/claude/work');time.sleep(12);srv(0);pr.kill();time.sleep(1);srv(1)
ck('no half-saved invoice: every simulated invoice has its payment',sql(f"select count(*) from invoices i where clinic_id={CL} and id like 'L%' and not exists(select 1 from payments p where p.clinic_id=i.clinic_id and p.id=i.id)")=='0')
ck('and every balance still equals its invoices',sql(f"select count(*) from patients p where clinic_id={CL} and balance<>(select coalesce(sum(total-paid),0) from invoices i where i.clinic_id=p.clinic_id and i.patient_id=p.id)")=='0',sql(f"select id,balance from patients p where clinic_id={CL} and balance<>(select coalesce(sum(total-paid),0) from invoices i where i.clinic_id=p.clinic_id and i.patient_id=p.id) limit 5"))
print('-- backup and restore');e=dict(os.environ);r=subprocess.run(['node','cli.js','backup','/tmp/cdbk'],cwd='/home/claude/work/server',env=e,capture_output=True,text=True);f=re.search(r'written: (\S+)',r.stdout);ck('backup made',f,r.stdout+r.stderr)
subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','owner','postgres','-qc','drop database if exists clinic_test'],env=dict(e,PGPASSWORD='ownerpw'));subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','owner','postgres','-qc','create database clinic_test'],env=dict(e,PGPASSWORD='ownerpw'))
t=time.time();r=subprocess.run(['node','cli.js','restore',f.group(1),'postgres://owner:ownerpw@127.0.0.1:5544/clinic_test'],cwd='/home/claude/work/server',env=e,capture_output=True,text=True)
q="select md5(string_agg(x,'' order by x)) from (select 'p'||clinic_id||id||md5(data::text) x from patients union all select 'i'||clinic_id||id||md5(data::text) from invoices union all select 'y'||clinic_id||id||md5(data::text) from payments union all select 'a'||clinic_id||id||md5(data::text) from appointments union all select 'f'||clinic_id||id||sha256 from files) z"
ck('restored into a separate test database, identical record for record (%.0f s)'%(time.time()-t),sql(q)==sql(q,'clinic_test')!='',r.stderr)
r=subprocess.run("mkdir -p /tmp/rf && tar -xf %s.files.tar -C /tmp/rf && diff -rq /tmp/rf $FILES_DIR | wc -l"%f.group(1)[:-5],shell=True,env=e,capture_output=True,text=True);ck('file archive identical',r.stdout.strip()=='0',r.stdout);subprocess.run('rm -rf /tmp/rf /tmp/cdbk',shell=True)
print(sum(OUT),'of',len(OUT),'passed')
