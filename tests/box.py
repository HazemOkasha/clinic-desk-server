import sys,html,time;sys.path.insert(0,'/home/claude/work')
from shot import *
S=open('/home/claude/work/live/index.html',encoding='utf8').read()
with sync_playwright() as p:
    for n,sb in(('viewer without storage','allow-scripts allow-forms'),('viewer without storage or forms','allow-scripts')):
        open('/home/claude/work/fr.html','w',encoding='utf8').write(f'<!doctype html><iframe sandbox="{sb}" style="width:1300px;height:850px" srcdoc="{html.escape(S,quote=True)}"></iframe>')
        b,c,a=ctx(p,file='fr.html',at=None);f=a.frames[1];f.wait_for_timeout(2500);f.fill('#em','hazem');f.fill('#pw','admin123');f.click('#lf button[type=submit]');f.wait_for_timeout(1500)
        r=f.evaluate("[DB.pats.length,document.body.classList.contains('in'),STORE.kind]");f.evaluate("DB.pats[0].notes='z';sv();go('pat')");f.wait_for_timeout(400);print(n,r,f.evaluate("[document.querySelectorAll('#view tr.rw').length,DB.pats[0].notes]"),[e for e in a.errs if 'Transition' not in e][:3]);b.close()
    b,c,a=ctx(p,file='live/index.html',at=None);t=a.evaluate("new Promise(r=>{const s=performance.now();READY.then(()=>r(Math.round(performance.now())))})");print('first ever start ready after',t,'ms');a.reload();print('next start',a.evaluate("READY.then(()=>Math.round(performance.now()))"),'ms');
    a.evaluate("(()=>{const o=indexedDB.open('hayah-clinic');return new Promise(r=>o.onsuccess=()=>{const t=o.result.transaction('rec','readwrite');t.objectStore('rec').put({k:'pats|bad',c:'pats',id:'bad',o:1,r:1,s:'{broken'});t.oncomplete=()=>{o.result.close();r()}})})()");a.reload();a.wait_for_timeout(1500);print('damaged record in storage:',a.evaluate("[DB.pats.length,STORE&&STORE.kind,document.querySelector('#err').textContent.slice(0,90),!document.querySelector('#err').hidden]"),a.errs[:2]);b.close()
