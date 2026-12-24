/* Who may read and change what. Every rule here is enforced on the server, whatever the page sends. */
const{eq,isO}=require("./core.js");
const LV={"Administrator":4,"Clinic Owner":3,"Manager":2,"Doctor":1,"Receptionist":1,"Assistant":1,"Nurse":1,"Accountant":1};
const PERMS=["dash","mine","eod","cal","app","co","pat","payedit","fdel","pdel","doc","rx","msg","lab","labcost","labprice","labedit","fin","exp","sal","dded","inv","stheme","sinfo","stime","sprice","slab","spay","usr"];
const lvl=u=>u.adm?4:LV[u.role]||1,can=(u,...k)=>u.adm||k.some(x=>(u.perms||[]).includes(x)),only=u=>!u.adm&&u.role=="Doctor"&&u.doc?u.doc:"";
/* what one user may see of one record; null = nothing. ctx.pids: the doctor's own patients */
function view(u,c,v,ctx){const me=only(u);if(c=="users"){const o=Object.assign({},v);delete o.h;if(v.id==u.id)return o;if(!can(u,"usr"))return null;delete o.rc;delete o.th;return o}
switch(c){
case"pats":{if(me){if(!ctx.pids.has(v.id))return null;const o=Object.assign({},v,{ss:(v.ss||[]).filter(s=>s.doc==me)});if(!can(u,"pat","co","fin")){Object.assign(o,{bal:0,wallet:0,adj:[],wt:[]})}return o}if(can(u,"pat","app","co"))return can(u,"pat","co","fin","payedit")?v:Object.assign({},v,{bal:0,wallet:0,adj:[],wt:[],ss:[]});if(can(u,"fin","eod","sal","lab","rx","msg")){const o={};for(const k of["id","name","phone","bal","wallet","ss","adj","wt","fam","files"])o[k]=v[k];if(!can(u,"fin","eod"))Object.assign(o,{bal:0,wallet:0,ss:[],adj:[],wt:[]});if(!can(u,"msg"))o.phone="";return Object.assign(o,{fam:[],files:[],notes:"",alerts:"",dob:"",addr:"",photo:""})}return null}
case"appts":{if(me&&v.doc!=me)return null;return can(u,"app","cal","dash","mine","msg","rx","co","fin","eod")?v:null}
case"pays":return me?(v.doc==me?v:null):can(u,"fin","eod","co","pat","payedit")?v:null;
case"costs":return can(u,"fin","exp","eod")?v:null;
case"rx":return me&&v.doc!=me?null:can(u,"rx","pat","app")?v:null;
case"lab":{if(me&&v.doc!=me&&!(!v.doc&&ctx.pids.has(v.pid)))return null;if(!can(u,"lab","app","co","fin"))return null;if(can(u,"labcost","fin")&&can(u,"labprice","fin"))return v;const o=Object.assign({},v);if(!can(u,"labcost","fin"))o.cost=0;if(!can(u,"labprice","fin"))o.price=0;return o}
case"inv":{if(can(u,"inv","fin"))return v;if(can(u,"dash","app","co"))return Object.assign({},v,{p:0});return null}
case"log":return can(u,"inv")?v:null;
case"msgs":return can(u,"msg","pat","rx","app")?v:null;
case"docs":return can(u,"doc","fin")?v:Object.assign({},v,me==v.n?{}:{share:0,ph:"",em:""});
case"staff":return can(u,"sal")||u.staff==v.id?v:null;
case"conf":return u.adm?v:null;
case"kv":{const k=ctx.key;if(k=="set"&&!can(u,"labcost","slab","fin")||k=="set"&&!can(u,"labprice","slab","fin")){const s=Object.assign({},v.v);if(!can(u,"labcost","slab","fin"))s.labCost=zero(s.labCost);if(!can(u,"labprice","slab","fin"))s.labPrice=zero(s.labPrice);return{v:s}}
if(k=="pay"||k=="ded")return can(u,"sal")?v:{v:mapO(v.v,m=>k=="ded"&&u.staff&&m[u.staff]?{[u.staff]:m[u.staff]}:{})};if(k=="dded")return can(u,"dded")?v:{v:mapO(v.v,m=>u.doc&&m[u.doc]?{[u.doc]:m[u.doc]}:{})};if(k=="eod")return can(u,"eod")?v:{v:{}};return v}}
return null}
const zero=o=>Object.fromEntries(Object.keys(o||{}).map(k=>[k,0])),mapO=(o,f)=>Object.fromEntries(Object.entries(o||{}).map(([k,x])=>[k,f(x||{})]));
/* ---- writing ---- */
const NUM={appts:["due","len","chair"],pays:["amt"],costs:["a"],lab:["cost","price","units","got","paid"],inv:["q","min","p"],staff:["sal"],docs:["share"],pats:["bal","wallet"],log:["prev","next","q"]},DAY={appts:"date",pays:"d",costs:"d"},ISO=/^\d{4}-\d{2}-\d{2}$/,IMG=/^(|data:image\/(jpeg|png|webp|gif);base64,[A-Za-z0-9+/=]+)$/,ST=["Confirmed","Arrived","In Treatment","Checkout","Completed","Cancelled","Follow-up needed"];
const fin=x=>typeof x=="number"&&isFinite(x)&&Math.abs(x)<1e11;
function shape(c,id,v){if(!isO(v))return"a record is not valid";if(!/^[A-Za-z0-9_.\-]{1,64}$/.test(id))return"an id is not valid";
const big=JSON.stringify(v).length;if(big>(c=="kv"||c=="pats"?2e6:2e5))return"a record is too large";
if(c!="kv"){const own=v.id??v._k;if(String(own)!=id)return"an id does not match"}
for(const k of NUM[c]||[])if(v[k]!=null&&!fin(v[k]))return k+" is not a number";
if(DAY[c]&&!ISO.test(v[DAY[c]]||""))return"a date is not valid";
if(c=="appts"&&(!ST.includes(v.st)||!/^\d{2}:\d{2}$/.test(v.time||"")))return"an appointment is not valid";
if(["appts","pays","rx","lab"].includes(c)&&!/^[A-Za-z0-9_.\-]{1,64}$/.test(v.pid||""))return"the patient is missing";
if(c=="pats"){if(typeof v.name!="string"||!v.name.trim()||v.name.length>200)return"the patient's name is missing";if(!IMG.test(v.photo||""))return"the photo is not valid";if(!Array.isArray(v.ss)||!Array.isArray(v.files))return"a patient record is not valid";for(const s of v.ss){if(!/^[A-Za-z0-9_.\-]{1,64}$/.test(s.id||"")||!/^INV-\d{1,12}$/.test(s.no||"")||!ISO.test(s.d||"")||!fin(s.cost)||!fin(s.paid)||s.cost<0||s.paid<0||s.paid>s.cost+.01||!Array.isArray(s.items))return"an invoice is not valid";for(const i of s.items)if(!fin(i.price)||i.price<0)return"a price is not valid"}for(const f of v.files)if(!/^[A-Za-z0-9_.\-]{1,64}$/.test(f.id||""))return"a file is not valid"}
if(c=="kv"&&id=="set"&&!IMG.test((v.v||{}).logo||""))return"the logo is not valid";
if(c=="users"&&(!IMG.test(v.photo||"")||typeof v.n!="string"||!/^[^\s<>"']{2,60}$/.test(v.u||"")))return"the account is not valid";
return""}
const SETF={sinfo:["name","doctor","email","addr","phones","labPhone","logo"],stime:["tf","open","close","slot","chairs","off","recall","lens"],sprice:["prices","procLab"],slab:["labCost","labPrice","procLab"],spay:["cur","methods","plang"],stheme:["look"]};
const keys=(b,v)=>[...new Set([...Object.keys(b||{}),...Object.keys(v||{})])].filter(k=>!eq((b||{})[k],(v||{})[k]));
/* returns "" when allowed, otherwise why not */
function mayWrite(u,o,all,cur){const{c,id}=o,t=o.t,b=t?(o.b||{}):{},v=o.v,me=only(u),no="You do not have permission to do this.";
if(v){const e=shape(c,id,v);if(e)return"This could not be saved: "+e+"."}else if(!t)return"";
const f=v?keys(b,v):[],nw=!t,adm=u.adm,has=(...k)=>can(u,...k),sub=(a)=>f.every(k=>a.includes(k)),pays=all.some(x=>x.c=="pays"&&x.v&&!x.t);
switch(c){
case"pats":{if(!v)return adm&&t.smp?"":has("pdel")?((t.ss||[]).length||(t.files||[]).length?"This patient has records, so it can't be deleted.":""):no;
if(nw)return!has("pat","app","co")?no:v.ss.length&&!has("co")?no:v.files.length?"Upload files after the patient is saved.":"";
if(me&&!has("pat")&&f.length)return no;
for(const k of f){if(k=="ss"){const B=new Map((b.ss||[]).map(s=>[s.id,s])),V=new Map(v.ss.map(s=>[s.id,s]));for(const x of B.keys())if(!V.has(x))return"An invoice can't be removed.";for(const[i,s]of V){const p=B.get(i);if(!p){if(!has("co"))return no}else if(!eq(p,s)){const g=keys(p,s);if(g.length==1&&g[0]=="paid"&&s.paid>=p.paid&&pays){if(!has("app","pat","co","payedit"))return no}else if(!(g.length==1&&g[0]=="doc"&&has("doc"))&&!has("payedit"))return"You do not have permission to edit payments."}}}
else if(["bal","wallet","wt"].includes(k)){if(!has("app","pat","co","payedit"))return no}else if(k=="adj"){if(!has("payedit"))return no}
else if(k=="files"){const V=new Set(v.files.map(x=>x.id));if((b.files||[]).some(x=>!V.has(x.id))&&!has("fdel"))return"You do not have permission to delete files.";if(!has("pat"))return no}
else if(k=="arch"){if(!has("pdel"))return no}else if(k=="smp"||k=="id"){if(!adm)return no}else if(!has("pat"))return no}return""}
case"appts":{if(!v)return adm&&t.smp?"":"An appointment can't be deleted. Cancel it instead.";if(!has("app","co"))return no;if(me&&(v.doc!=me||(t&&t.doc!=me)))return"You can only change your own appointments.";if(!has("co")&&v.st=="Completed"&&(!t||t.st!="Completed"))return"The front desk completes the checkout.";if(t&&t.st=="Completed"&&v.st!="Completed"&&!has("payedit"))return"A completed visit can't be reopened.";return""}
case"pays":if(!v)return adm&&t.smp?"":"A payment can't be deleted.";if(nw)return me&&!has("co","payedit")?no:has("app","pat","co","payedit")?"":no;return f.length==1&&f[0]=="doc"&&has("doc")||has("payedit")?"":no;
case"costs":if(!v)return has("exp")||adm?"":no;if(nw)return v.k=="lab"?(has("lab")?"":no):v.k=="material"?(has("inv","exp","fin")?"":no):has("exp","fin")?"":no;return has("exp")||(f.every(k=>k=="a")&&t.k=="lab"&&has("labedit","slab"))?"":no;
case"rx":if(!v)return adm&&t.smp?"":"A prescription can't be deleted.";if(me&&v.doc!=me)return no;return has("rx","app")?"":no;
case"lab":if(!v)return has("labedit")||adm?"":no;if(me&&(t?t.doc&&t.doc!=me:v.doc&&v.doc!=me))return no;if(nw)return has("lab","app","co")?"":no;if(sub(["paid","paidOn"]))return has("fin","labedit")?"":no;if(sub(["got","gotOn"]))return has("lab","labedit")?"":no;if(sub(["inv"]))return has("co")?"":no;if(sub(["doc"])&&has("doc"))return"";if(sub(["cost","price"]))return has("labedit","slab","sprice")?"":no;return has("labedit")?"":no;
case"inv":if(has("inv"))return"";if(!v||nw)return no;return has("co")&&sub(["q"])&&v.q<=b.q?"":no;
case"log":return v&&nw&&has("inv","co")?"":adm?"":no;
case"msgs":return has("msg","app","pat","rx")?"":no;
case"docs":return has("doc")?"":no;
case"staff":return has("sal")?"":no;
case"conf":return v&&nw||adm?"":no;
case"kv":{if(id=="set"){const B=(b||{}).v||{},V=v?v.v:null;if(!V)return no;for(const k of keys(B,V)){if(k=="maxUsers"||k=="name"){if(!adm)return"Only the Administrator can change this.";continue}if(!Object.entries(SETF).some(([p,l])=>l.includes(k)&&has(p)))return"You do not have permission to change this setting."}return""}
if(id=="invN")return has("co")?"":no;if(id=="tpl"||id=="tplA")return has("msg")?"":no;if(id=="eod")return has("eod")?"":no;if(id=="pay"||id=="ded")return has("sal")?"":no;if(id=="dded")return has("dded")?"":no;return adm?"":no}
case"users":{const self=t&&t.id==u.id;if(v&&v.adm&&!(t&&t.adm))return"The Administrator role can't be given to anyone.";if(self&&v&&sub(["n","r","ph","em","photo","th"]))return"";if(!has("usr")||self)return no;if(t&&(t.adm||lvl(t)>=lvl(u)))return"You can't change this account.";if(!v)return"";
if(!LV[v.role]||lvl(v)>=lvl(u))return"You can't give this role.";if(f.includes("perms")){const old=new Set((t&&t.perms)||[]);for(const k of v.perms||[])if(!PERMS.includes(k)||(!old.has(k)&&!adm&&!(u.perms||[]).includes(k)))return"You can only give access that you have yourself."}if(f.includes("th")||f.includes("rc"))return no;return""}}
return no}
module.exports={view,mayWrite,can,only,lvl,keys,PERMS,LV};
