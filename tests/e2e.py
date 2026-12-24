import sys,re,json,time,os;sys.path.insert(0,'/home/claude/work')
from shot import fonts
from playwright.sync_api import sync_playwright
URL='http://localhost:8090/';OUT=[]
def ck(n,v,x=''):
    OUT.append(bool(v));print(('ok   ' if v else 'FAIL ')+n,x if not v else '',flush=True)
def dev(b,**k):
    c=b.new_context(viewport={'width':1360,'height':860},timezone_id='Africa/Cairo',**k);c.route(re.compile('fonts\\.(googleapis|gstatic)'),fonts);a=c.new_page();a.errs=[];a.on('pageerror',lambda e:a.errs.append(str(e)));a.on('console',lambda m:m.type=='error' and a.errs.append(m.text));a.goto(URL);a.wait_for_timeout(400);return c,a
def li(a,u,p):
    a.fill('#em',u);a.fill('#pw',p);a.click('#lf button[type=submit]');a.wait_for_selector('body.in',timeout=20000);a.wait_for_timeout(300)
def idle(a): a.evaluate("flush().then(()=>1)");a.wait_for_timeout(100)
if __name__=='__main__':
  with sync_playwright() as p:
    b=p.chromium.launch();c1,a=dev(b)
    ck('before sign-in the page holds no clinic data',a.evaluate("DB.pats.length+DB.users.length+DB.appts.length+DB.docs.length")==0)
    a.fill('#em','anna');a.fill('#pw','wrong-password');a.click('#lf button[type=submit]');a.wait_for_timeout(900);ck('wrong password refused','not correct' in a.inner_text('#err'),a.inner_text('#err'))
    li(a,'anna','First-Login-77');ck('administrator signs in',a.evaluate("CUR.adm"));ck('no password hash in the page',not a.evaluate("JSON.stringify(DB).includes('argon2')||DB.users.some(u=>u.h)"))
    a.evaluate("go('me')");a.fill('#pw_a','First-Login-77');a.fill('#pw_b','short');a.fill('#pw_c','short');a.click('[data-do=upw2]');a.wait_for_timeout(200);ck('weak password refused','at least 10' in a.inner_text('#pw_err'))
    a.fill('#pw_b','Blue-Kettle-91');a.fill('#pw_c','Blue-Kettle-91');a.click('[data-do=upw2]');a.wait_for_timeout(900);ck('password changed',a.evaluate("CUR.must")==False,a.inner_text('#toast'))
    a.evaluate("go('doc')");
    for d in ('Dr. Nour Khaled','Dr. Salma Ibrahim'):
        a.click('.head [data-do=nd]');a.fill('#m_n',d);a.fill('#m_share','40');a.click('#modal .btn.p');a.wait_for_timeout(250)
    ck('doctors saved',a.evaluate("DB.docs.length")==2);a.click('.head [data-do=nd]');a.fill('#m_n','dr. nour khaled');a.click('#modal .btn.p');ck('same doctor twice refused','already a doctor' in a.inner_text('#merr'));a.click('#modal [data-x]')
    for n,u,r,d in (('Nour Khaled','nour','Doctor','Dr. Nour Khaled'),('Mai Said','mai','Receptionist',''),('Omar Fawzy','omar','Clinic Owner',''),('Adel Zaki','adel','Accountant',''),('Salma Ibrahim','salma','Doctor','Dr. Salma Ibrahim')):
        a.evaluate("go('usr')");a.evaluate("doit('unew')");a.fill('#uf_n',n);a.fill('#uf_u',u);a.select_option('#uf_role',r)
        if d:a.select_option('#uf_doc',d)
        a.fill('#uf_pw','Olive-'+u[:2]+'-Tree-26');a.click('#modal .btn.p');a.wait_for_timeout(500)
    idle(a);ck('5 staff accounts saved',a.evaluate("DB.users.length")==6,a.inner_text('#toast'))
    c2,m=dev(b);li(m,'mai','Olive-ma-Tree-26');c3,n=dev(b);li(n,'nour','Olive-no-Tree-26')
    m.evaluate("go('pat')");m.click('.head [data-do=np]');m.fill('#m_name','Karim Mansour');m.fill('#m_phone','0190 555 0001');m.fill('#m_dob','1990-01-25');m.fill('#m_addr','Maadi');m.click('#modal .btn.p');m.wait_for_timeout(900)
    ck('patient added on device 2 shows on device 1',a.evaluate("DB.pats.length")==1);ck('doctor does not see a patient who is not his',n.evaluate("DB.pats.length")==0)
    m.click('.head [data-do=np]');m.fill('#m_name','karim  mansour');m.fill('#m_phone','01905550001');m.fill('#m_dob','1990-01-25');m.fill('#m_addr','x');m.click('#modal .btn.p');ck('duplicate patient refused','already registered' in m.inner_text('#merr'));m.click('#modal [data-x]')
    m.evaluate("DB.appts.push({id:'A'+uid(),date:TD,time:'16:00',pid:DB.pats[0].id,doc:'Dr. Nour Khaled',reason:'Crown',st:'In Treatment',due:0,nc:1,len:30,chair:1});sv()");m.wait_for_timeout(1300)
    ck('booking reaches the doctor with the patient',n.evaluate("DB.appts.length+'|'+DB.pats.map(p=>p.name).join()")=='1|Karim Mansour',n.evaluate("DB.appts.length+'|'+DB.pats.map(p=>p.name).join()"))
    n.evaluate("appt('cp',DB.appts[0].id)");n.wait_for_timeout(200);n.select_option('#ils0','Crown - Zircon');n.fill('#ilt0','16');n.fill('#lbs0','A2');n.select_option('#sf_dt','pct');n.fill('#sf_dv','10');n.fill('#sf_dw','Family');n.click('#sff .btn.p');n.wait_for_timeout(1500)
    ck('front desk sees the checkout live',m.evaluate("coWait().length")==1);m.evaluate("go('dash')");m.click('[data-do=coopen]');m.wait_for_timeout(200);m.click('[data-do=sfall]');m.click('#sff .btn.p');m.wait_for_timeout(1500)
    ck('paid invoice on all devices',a.evaluate("DB.pats[0].ss.length==1&&DB.pats[0].ss[0].paid==6750&&DB.appts[0].st=='Completed'"),a.evaluate("JSON.stringify(DB.pats[0].ss)"))
    ck('lab cost filled by the server for staff who cannot see it',a.evaluate("DB.lab[0].cost==1200&&DB.lab[0].inv==DB.pats[0].ss[0].no"));ck('receptionist gets no accounts list',m.evaluate("DB.users.length")==1)
    # file
    m.evaluate("openId=DB.pats[0].id;go('pat')");open('/tmp/x.pdf','wb').write(b'%PDF-1.4\n'+os.urandom(300000));open('/tmp/bad.pdf','wb').write(b'MZ'+os.urandom(3000));ip=m.locator('#view input[type=file][multiple], #view #pf, #view input[type=file]').last;ip.set_input_files('/tmp/x.pdf');m.wait_for_timeout(1200);ck('file uploaded',m.evaluate("DB.pats[0].files.length")==1,m.inner_text('#toast'))
    ip=m.locator('#view input[type=file]').last;ip.set_input_files('/tmp/bad.pdf');m.wait_for_timeout(500);ck('program named .pdf refused',m.evaluate("DB.pats[0].files.length")==1 and 'not a PDF' in m.inner_text('#toast'),m.inner_text('#toast'))
    ck('file opens the same on another device',a.evaluate("(async()=>{const f=DB.pats[0].files[0],b=await fget(f.id);return b.size})()")==300009)
    # offline
    c2.set_offline(True);m.evaluate("DB.pats[0].notes='written offline';sv()");m.wait_for_timeout(1500);ck('offline: clear notice',m.is_visible('#savep'),'');ck('offline: not on the other device yet',a.evaluate("DB.pats[0].notes")!='written offline');c2.set_offline(False);m.wait_for_timeout(6000);ck('back online: saved by itself',a.evaluate("DB.pats[0].notes")=='written offline' and not m.is_visible('#savep'))
    # reload keeps session, arabic
    m.reload();m.wait_for_selector('body.in',timeout=9000);ck('reload keeps the session',True);m.evaluate("setLang(true);go('dash')");ck('Arabic, right to left',m.evaluate("document.dir")=='rtl');m.evaluate("setLang(false)")
    m.evaluate("signOut()");m.wait_for_timeout(700);ck('after sign-out no patient data is left in the page',m.evaluate("DB.pats.length+DB.appts.length+DB.users.length")==0 and '0190 555 0001' not in m.content());m.reload();m.wait_for_timeout(600);ck('and the session is gone',not m.evaluate("document.body.classList.contains('in')"))
    # disable account ends the session
    a.evaluate("DB.users.find(u=>u.u=='nour').dis=true;sv()");n.wait_for_timeout(2500);ck('disabled account is thrown out at once',not n.evaluate("document.body.classList.contains('in')"));a.evaluate("DB.users.find(u=>u.u=='nour').dis=false;sv()");idle(a)
    print([x for x in a.errs+m.errs+n.errs if 'ERR_INTERNET' not in x and '401' not in x][:6]);print(sum(OUT),'of',len(OUT));b.close()
