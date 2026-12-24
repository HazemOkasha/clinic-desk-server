import requests,json,uuid,time,os,sys,subprocess,threading
B='http://localhost:8090';OUT=[]
def ck(n,v,x=''): OUT.append(bool(v));print(('ok   ' if v else 'FAIL ')+n,'' if v else str(x)[:300],flush=True)
class U:
    def __init__(s,u,p):
        s.s=requests.Session();r=s.s.post(B+'/api/login',json={'u':u,'p':p});s.r=r;j=r.json();s.id=j.get('me');s.h={'x-csrf':j.get('csrf','')}
    def get(s,p,**k): return s.s.get(B+'/api/'+p,**k)
    def state(s):
        a=s.get('state').json();d={(r['c'],r['id']):r for r in a['recs']+s.get('people').json()['recs']}
        for r in s.get('changes?since=%d'%a['rev']).json()['recs']: d[(r['c'],r['id'])]=r
        return [r for r in d.values() if r['v'] is not None]
    def save(s,ops,tx=None,since=9e9,**k): return s.s.post(B+'/api/commit',json={'tx':tx or uuid.uuid4().hex,'since':since,'ops':ops},headers=s.h,**k)
def sql(q): return subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','owner','clinic','-Atc',q],env=dict(os.environ,PGPASSWORD='ownerpw'),capture_output=True,text=True).stdout.strip()
P=dict(anna='Blue-Kettle-91',bella='First-Login-77',mai='Olive-ma-Tree-26',nour='Olive-no-Tree-26',salma='Olive-sa-Tree-26',omar='Olive-om-Tree-26',adel='Olive-ad-Tree-26')
A,BB,M,N,S,O,Z=[U(k,v) for k,v in P.items()]
def rec(u,c): return [r for r in u.state() if r['c']==c]
def np(i,**k): v=dict(id=i,name='Test '+i,phone='0190 '+i,bal=0,dob='1990-01-01',addr='',alerts='',notes='',ss=[],adj=[],fam=[],wallet=0,wt=[],files=[],photo='');v.update(k);return v
pat=rec(A,'pats')[0]['v'];fid=pat['files'][0]['id'];pid=pat['id']
print('-- without signing in')
for p in ('state','people','changes?since=0','patients?q=a','events','files/'+fid): ck('refused: '+p,requests.get(B+'/api/'+p).status_code==401)
ck('save refused',requests.post(B+'/api/commit',json={'tx':'x'*20,'ops':[]}).status_code==401)
for p in ('/server/app.js','/../app.js','/..%2fapp.js','/%2e%2e/schema.sql','/template.json','/.env','/api/../../etc/passwd'):
    r=requests.Request('GET',B).prepare();r.url=B+p;x=requests.Session().send(r);ck('no source or system file: '+p,x.status_code in(404,401,400),x.status_code)
print('-- one clinic can never reach another')
ck("clinic B sees none of clinic A's records",not any(r['c'] in('pats','appts') for r in BB.state()));ck("clinic B can't open clinic A's file",BB.get('files/'+fid).status_code==404)
r=BB.save([{'c':'pats','id':pid,'b':pat,'v':dict(pat,name='STOLEN')}]);ck("clinic B writing to clinic A's patient id changes nothing there",sql(f"select count(*) from patients where name='STOLEN' and clinic_id=(select clinic_id from users where username='anna')")=='0')
r=BB.save([{'c':'appts','id':'Ax1','v':dict(id='Ax1',pid=rec(A,'appts')[0]['v']['pid']+'x',doc='D',date='2027-01-05',time='10:00',st='Confirmed',reason='x',len=30)}]);ck('booking for an unknown patient refused',r.status_code==409 and 'reject' in r.json(),r.text)
q="select set_config('app.clinic',(select clinic_id::text from find_login('bella')),false); select count(*) from patients where clinic_id=(select clinic_id from find_login('anna'));"
r=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','clinic_app','clinic','-Atc',q],env=dict(os.environ,PGPASSWORD='apppw'),capture_output=True,text=True);ck('database itself blocks other clinics (row-level security)',r.stdout.strip().split('\n')[-1]=='0',r.stdout+r.stderr)
r=subprocess.run(['psql','-h','127.0.0.1','-p','5544','-U','clinic_app','clinic','-Atc',"select set_config('app.clinic',(select clinic_id::text from find_login('anna')),false);delete from audit_log"],env=dict(os.environ,PGPASSWORD='apppw'),capture_output=True,text=True);ck('the app cannot erase the audit log','permission denied' in r.stderr,r.stderr)
print('-- roles')
me=lambda u:[r['v'] for r in u.state() if r['c']=='users' and r['v']['id']==u.id][0]
for u,n in((M,'receptionist'),(N,'doctor'),(O,'owner')):
    v=me(u);
    for f in({'adm':True},{'role':'Administrator'},{'perms':(v.get('perms')or[])+['usr','payedit','sal','mine']},{'dis':False,'must':False,'doc':'Dr. Salma Ibrahim'}):
        r=u.save([{'c':'users','id':u.id,'b':v,'v':dict(v,**f)}]);ck(f"{n} can't change own {'/'.join(f)}",r.status_code==403,r.text)
mv=[r['v'] for r in O.state() if r['c']=='users' and r['v']['u']=='mai'][0];r=O.save([{'c':'users','id':mv['id'],'b':mv,'v':dict(mv,role='Clinic Owner')}]);ck("owner can't raise someone to owner",r.status_code==403,r.text)
r=O.save([{'c':'users','id':A.id,'b':{'id':A.id},'v':{'id':A.id,'u':'anna','n':'x','role':'Doctor','h':'p:Hacked-Pass-99'}}]);ck("owner can't change the administrator's account or password",r.status_code==403 and U('anna',P['anna']).id==A.id,r.text)
r=M.save([{'c':'users','id':'unew1','v':dict(id='unew1',u='evil',n='Evil',role='Receptionist',perms=[],h='p:Hacked-Pass-99')}]);ck("receptionist can't create accounts",r.status_code==403)
r=A.save([{'c':'users','id':'unew2','v':dict(id='unew2',u='evil2',n='Evil',role='Administrator',adm=True,perms=[],h='p:Hacked-Pass-99')}]);ck('nobody can create a second administrator',r.status_code==403,r.text)
have=lambda u:{r['c'] for r in u.state() if r['c']!='kv'}
ck('doctor receives no expenses, staff pay or other doctors\' payments',not have(N)&{'costs','staff','conf','log'} and all(x['v']['doc']=='Dr. Nour Khaled' for x in rec(N,'pays')),have(N))
ck("the other doctor doesn't get this patient",not rec(S,'pats') and not rec(S,'appts') and S.get('files/'+fid).status_code==404,rec(S,'pats'))
ck('doctor gets no balance or wallet figures',all(p['v']['bal']==0 and p['v']['wt']==[] for p in rec(N,'pats')));ck("doctors' shares are hidden from staff",all(d['v']['share']==0 for d in rec(M,'docs') ) or 'fin' in me(M)['perms'],rec(M,'docs'))
kv={r['id']:r['v']['v'] for r in M.state() if r['c']=='kv'};
r=M.save([{'c':'kv','id':'set','b':{'v':kv['set']},'v':{'v':dict(kv['set'],prices=dict(kv['set']['prices'],Scaling=1))}}]);ck("receptionist can't change prices",r.status_code==403,r.text)
s=pat['ss'][0]
for n,u in(('receptionist',M),('doctor',N)):
    p=[x['v'] for x in rec(u,'pats') if x['v']['id']==pid][0]
    r=u.save([{'c':'pats','id':pid,'b':p,'v':dict(p,ss=[dict(p['ss'][0],cost=1,paid=1)])}]);ck(f"{n} can't change an invoice total",r.status_code==403,r.text)
    r=u.save([{'c':'pats','id':pid,'b':p,'v':dict(p,ss=[])}]);ck(f"{n} can't remove an invoice",r.status_code==403,r.text)
    f=dict(p,ss=[dict(p['ss'][0],cost=1,paid=1)]);r=u.save([{'c':'pats','id':pid,'b':f,'v':f}]);ck(f"{n}: a forged 'before' copy changes nothing",sql(f"select total from invoices where patient_id='{pid}'")=='6750.00',r.text)
r=A.save([{'c':'pats','id':pid,'b':pat,'v':None}]);ck('patient with invoices can\'t be deleted, even by the administrator',r.status_code==403,r.text)
ap=[x['v'] for x in rec(N,'appts')][0];pay=rec(A,'pays')[0]['v'];r=A.save([{'c':'pays','id':pay['_k'],'b':pay,'v':None}]);ck("a payment can't be deleted",r.status_code==403)
r=S.save([{'c':'appts','id':ap['id'],'b':ap,'v':dict(ap,reason='hacked')}]);ck("a doctor can't change another doctor's visit",r.status_code==403)
r=N.save([{'c':'appts','id':'Adoc1','v':dict(id='Adoc1',pid=pid,doc='Dr. Nour Khaled',date='2027-02-01',time='10:00',st='Completed',reason='x',len=30)}]);ck("a doctor can't skip the checkout",r.status_code==403)
print('-- requests from other websites, tokens, sessions')
r=M.s.post(B+'/api/commit',json={'tx':uuid.uuid4().hex,'ops':[]});ck('save without the CSRF token refused',r.status_code==403);r=M.s.post(B+'/api/commit',json={'tx':uuid.uuid4().hex,'ops':[]},headers=dict(M.h,Origin='https://evil.example'));ck('save from another website refused',r.status_code==403)
c=[x for x in requests.post(B+'/api/login',json={'u':'mai','p':P['mai']}).headers['set-cookie'].split('; ')];ck('cookie is HttpOnly and SameSite=Strict',{'HttpOnly','SameSite=Strict'}<=set(c),c)
X=U('mai',P['mai']);old=dict(X.s.cookies);X.s.post(B+'/api/logout',json={},headers=X.h);ck('old cookie is useless after sign-out',requests.get(B+'/api/state',cookies=old).status_code==401)
X=U('adel',P['adel']);Y=U('adel',P['adel']);t0=dict(X.s.cookies);r=X.s.post(B+'/api/password',json={'old':P['adel'],'p':'Green-Lamp-404'},headers=X.h);ck('password change gives a new session id',r.ok and dict(X.s.cookies)!=t0);ck('and ends the other sessions',Y.get('state').status_code==401 and X.get('people').status_code==200 and requests.get(B+'/api/state',cookies=t0).status_code==401)
ck('made-up session ids refused',requests.get(B+'/api/state',cookies={'cd':'A'*43}).status_code==401)
ck('tokens are stored only as hashes',sql("select bool_and(length(token_hash)=32) from sessions")=='t');ck('passwords are Argon2id with separate salts',sql("select count(*)=count(distinct split_part(pw_hash,'$',5)) and bool_and(pw_hash like '$argon2id$v=19$m=19456,t=2,p=1$%') from users")=='t')
def T(u): t=time.time();requests.post(B+'/api/login',json={'u':u,'p':'nope-nope-nope'});return time.time()-t
a=sorted(T('nobody%d'%i) for i in range(7))[3];b=sorted([T('omar') for i in range(4)])[1];ck(f'unknown and real usernames take about the same time ({a*1000:.0f} / {b*1000:.0f} ms)',abs(a-b)<.05);ck('same message for both',requests.post(B+'/api/login',json={'u':'nobodyx','p':'z'}).text==requests.post(B+'/api/login',json={'u':'salma','p':'z'}).text)
r=[requests.post(B+'/api/login',json={'u':'omar','p':'bad%d'%i}).status_code for i in range(5)];ck('account locks after 5 wrong passwords',r[-1]==429 or requests.post(B+'/api/login',json={'u':'omar','p':P['omar']}).status_code==429,r);sql("update users set fails=0,locked_until=null")
r=requests.post(B+'/api/recover',json={'u':'anna','code':'A'*20,'p':'New-Secret-505'});ck('guessed recovery code refused',r.status_code==401,r.text)
r=A.s.post(B+'/api/recovery',json={'code':'ABCDEFGHJKLMNPQRSTUV'},headers=A.h);r=requests.post(B+'/api/recover',json={'u':'anna','code':'ABCDEFGHJKLMNPQRSTUV','p':'New-Secret-505'});ck('real recovery code works once',r.ok and requests.post(B+'/api/recover',json={'u':'anna','code':'ABCDEFGHJKLMNPQRSTUV','p':'New-Secret-506'}).status_code==401 and A.get('state').status_code==401,r.text);A=U('anna','New-Secret-505');A.s.post(B+'/api/password',json={'old':'New-Secret-505','p':P['anna']},headers=A.h);A=U('anna',P['anna'])
print('-- hostile input')
for t in("' OR 1=1 --","'; DROP TABLE patients; --","%","\\","{\"$gt\":\"\"}","\u0000"):
    r=A.get('patients',params={'q':t});ck('search is not SQL: '+repr(t),r.status_code in(200,400,409,500) and (r.status_code!=500) and sql('select count(*)>0 from patients')=='t',r.text)
r=A.save([{'c':'pats','id':"x' OR '1",'v':np('a')}]);ck('odd ids refused',r.status_code==403);r=A.save([{'c':'pats','id':'px','v':np('px',photo='x" onerror="alert(1)')}]);ck('script hidden in a photo refused',r.status_code==403,r.text);r=A.save([{'c':'pats','id':'px','v':np('px',photo='data:image/svg+xml;base64,AAAA')}]);ck('SVG photo refused',r.status_code==403)
st=[r['v'] for r in A.state() if r['c']=='kv' and r['id']=='set'][0];r=A.save([{'c':'kv','id':'set','b':st,'v':{'v':dict(st['v'],logo='x" onerror="alert(1)')}}]);ck('script hidden in the logo refused',r.status_code==403)
for k,v in(('nan',{'bal':'12'}),('huge',{'bal':1e300}),('neg',{'ss':[dict(s,id='sz',aid='',no='INV-777777',cost=-5,paid=0)]}),('over',{'ss':[dict(s,id='sz',aid='',no='INV-777777',cost=5,paid=50)]})): r=A.save([{'c':'pats','id':'pz','v':np('pz',**v)}]);ck('bad amount refused: '+k,r.status_code in(403,409),r.text)
r=requests.post(B+'/api/commit',data='{"__proto__":{"adm":true},"tx":"'+'a'*20+'","ops":[{"c":"pats","id":"pp","b":null,"v":{"__proto__":{"polluted":1},"id":"pp"}}]}',headers=dict(M.h,**{'content-type':'application/json'}),cookies=dict(M.s.cookies));ck('prototype pollution has no effect',r.status_code in(403,409) and not M.save([{'c':'users','id':M.id,'b':me(M),'v':dict(me(M),adm=True)}]).ok)
r=requests.post(B+'/api/login',data='x'*9000);ck('oversized sign-in refused',r.status_code==413);r=requests.post(B+'/api/login',data='not json');ck('broken request handled, no internals shown',r.status_code==400 and 'at ' not in r.text)
r=A.s.put(B+f'/api/files/{"f"*8}?pid={pid}&kind=X&name=a.exe',data=b'MZ'+os.urandom(900),headers=A.h);ck('program upload refused',r.status_code==415,r.text);r=A.s.put(B+f'/api/files/{"g"*8}?pid={pid}&kind=X&name=a.html',data=b'<html><script>alert(1)</script>'+b' '*300,headers=A.h);ck('web page upload refused',r.status_code==415)
r=A.s.put(B+f'/api/files/tra-versal?pid={pid}&kind=X&name=../../../../tmp/evil.pdf',data=b'%PDF-'+os.urandom(900),headers=A.h);st=sql("select stored,name from files where id='tra-versal'");ck('file name cannot choose where it is stored',r.ok and '..' not in st.split('|')[0] and '/' not in st.split('|')[1],st)
r=M.get('files/'+fid);ck('downloads are attachments, not cached, sandboxed',r.headers['content-disposition'].startswith('attachment') and r.headers['cache-control']=='no-store' and 'sandbox' in r.headers['content-security-policy']);
import hashlib;ck('file comes back byte for byte',hashlib.sha256(r.content).hexdigest()==r.headers['x-sha256']==hashlib.sha256(open('/tmp/x.pdf','rb').read()).hexdigest())
r=N.s.put(B+f'/api/files/{"h"*8}?pid={pid}&kind=X&name=a.pdf',data=b'%PDF-'+os.urandom(900),headers=N.h);ck("role without patient access can't upload",r.status_code==403)
print('-- headers and errors');h=requests.get(B+'/').headers
for k,v in(('content-security-policy',"frame-ancestors 'none'"),('x-frame-options','DENY'),('x-content-type-options','nosniff'),('referrer-policy','no-referrer'),('cache-control','no-store')): ck('header '+k,v in h.get(k,''),h.get(k))
ck('scripts only with a one-time key',"script-src 'nonce-" in h['content-security-policy'] and h['content-security-policy']!=requests.get(B+'/').headers['content-security-policy']);ck('server software not announced','server' not in {k.lower() for k in h} and 'x-powered-by' not in {k.lower() for k in h});ck('no CORS access for other sites','access-control-allow-origin' not in {k.lower() for k in h})
ck('log holds no passwords, tokens or patient names',not any(w in open('/var/tmp/cd.log').read() for w in list(P.values())+['Karim','argon2id$']));ck('audit log has no passwords',sql("select count(*) from audit_log where detail::text ~ 'Olive|Kettle|argon2|p:'")=='0')
print(sum(OUT),'of',len(OUT),'passed')
