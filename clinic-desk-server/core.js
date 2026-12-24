/* Clinic Desk save engine. The same code runs in the browser (on IndexedDB) and on the server (on PostgreSQL).
   A save is a list of record changes under one transaction id. It is applied completely or not at all, and repeating the same id changes nothing. */
(function(root){
const isO=x=>!!x&&typeof x=="object"&&!Array.isArray(x),rk=x=>isO(x)?x.id??x._k??x.pid:undefined,keyed=(...a)=>a.every(l=>l==null||(Array.isArray(l)&&l.every(x=>rk(x)!=null)));
const eq=(a,b)=>{if(a===b)return true;if(!a||!b||typeof a!="object"||typeof b!="object"||Array.isArray(a)!=Array.isArray(b))return false;if(Array.isArray(a))return a.length==b.length&&a.every((x,i)=>eq(x,b[i]));for(const k of new Set([...Object.keys(a),...Object.keys(b)]))if(!eq(a[k],b[k]))return false;return true};
const copy=x=>x===undefined?undefined:JSON.parse(JSON.stringify(x));
/* amounts that go up and down: both changes are added together instead of one replacing the other */
const SUMK=new Set(["bal","wallet","q","due"]),SETK=new Set(["perms","mv","methods"]),BAD=new Set(["__proto__","constructor","prototype"]);
function merge3(b,m,t,k,path,rec,W){
if(eq(m,b))return t;if(eq(t,b))return m;
if(k=="invN")return Math.max(m||0,t||0);
if(SUMK.has(k)&&typeof b=="number"&&typeof m=="number"&&typeof t=="number")return Math.max(0,Math.round((t+m-b)*100)/100);
if(SETK.has(k)&&Array.isArray(m)&&Array.isArray(t)){const B=b||[];return t.filter(x=>m.includes(x)||!B.includes(x)).concat(m.filter(x=>!B.includes(x)&&!t.includes(x)))}
if(isO(m)&&isO(t)){const B=isO(b)?b:{},o={},r=m.name||m.n||m.no||m.w||m.reason||m.proc||rec;for(const x of new Set([...Object.keys(t),...Object.keys(m)])){if(BAD.has(x))continue;const v=merge3(B[x],m[x],t[x],x,path.concat(x),r,W);if(v!==undefined)o[x]=v}return o}
if(Array.isArray(m)&&Array.isArray(t)&&keyed(b,m,t)){const M=l=>new Map((l||[]).map(x=>[rk(x),x])),B=M(b),Mm=M(m),T=M(t),out=[],fr=[],bk=[];let seen=false;
for(const x of t){const i=rk(x);if(Mm.has(i))out.push(merge3(B.get(i),Mm.get(i),x,"",path,rec,W));else if(!B.has(i)||!eq(B.get(i),x))out.push(x)}
for(const x of m){const i=rk(x);if(T.has(i)){seen=true;continue}if(!B.has(i)||!eq(B.get(i),x))(seen?bk:fr).push(x)}
return fr.concat(out,bk)}
if(eq(m,t))return m;
if(!["h","must","log","th"].includes(k))W.push({k,rec:String(rec||""),mine:typeof m=="object"?"":String(m??""),other:typeof t=="object"?"":String(t??"")});
return m}
class Reject extends Error{constructor(m,code){super(m);this.reject=true;this.code=code||"conflict"}}
const mn=x=>{const[h,i]=String(x||"0:0").split(":");return+h*60+ +i};
/* store: seen(tx) → earlier result or null; get(keys) → Map key→{v,o}; put(list); byDate(date) → appointments; bump() → rev; bounds() ; done(tx,result) */
async function commit(store,req,hooks){hooks=hooks||{};const before=await store.seen(req.tx);if(before)return Object.assign({},before,{again:1});
const ops=(req.ops||[]).map(o=>({c:o.c,id:String(o.id),b:o.b==null?null:o.b,v:o.v==null?null:copy(o.v),f:o.f?1:0})),key=o=>o.c+"|"+o.id,W=[],cur=await store.get(ops.map(key).concat("kv|invN"));
for(const o of ops)o.t=cur.has(key(o))?cur.get(key(o)).v:null;
if(hooks.check)await hooks.check(ops,cur);
/* invoice numbers: a number already given out to someone else is replaced by the next free one, everywhere in this save */
let invN=((cur.get("kv|invN")||{}).v||{}).v||0;const inv0=invN,ren=new Map();
for(const o of ops)if(o.c=="pats"&&o.v){const old=new Set(((o.b||{}).ss||[]).concat((o.t||{}).ss||[]).map(s=>s.id));for(const s of o.v.ss||[]){if(old.has(s.id))continue;const n=+String(s.no||"").replace(/^INV-/,"");if(!(n>inv0)){const a=s.no;s.no="INV-"+(++invN);ren.set(a,s.no)}else if(n==invN+1)invN=n}}
if(ren.size)for(const o of ops){if(!o.v)continue;const nw=!o.b,v=o.v;if((o.c=="pays"||o.c=="lab")&&ren.has(v.inv)&&(nw||(o.b||{}).inv!=v.inv))v.inv=ren.get(v.inv);if(o.c=="appts"&&ren.has(v.sess)&&(o.b||{}).sess!=v.sess)v.sess=ren.get(v.sess);if(o.c=="appts"&&nw&&ren.has(v.from))v.from=ren.get(v.from);if(o.c=="pats")(v.wt||[]).forEach(w=>{const a=String(w.note||"").replace("Used for ","");if(ren.has(a)&&!((o.b||{}).wt||[]).some(x=>eq(x,w)))w.note="Used for "+ren.get(a)})}
/* appointments: no visit is paid twice, no doctor or chair is booked twice */
const mineIds=new Set(ops.filter(o=>o.c=="appts").map(o=>o.id));
for(const o of ops)if(o.c=="appts"&&o.v){const v=o.v,b=o.b,t=o.t;
if(t&&t.st=="Completed"&&v.st=="Completed"&&t.sess&&v.sess&&t.sess!=v.sess&&(!b||b.sess!=v.sess))throw new Reject("This appointment was already completed by someone else. Your copy was not saved, so the patient is not charged twice.");
const moved=!b||b.date!=v.date||b.time!=v.time||b.doc!=v.doc||(b.st=="Cancelled"&&v.st!="Cancelled"),live=!["Cancelled","Completed"].includes(v.st),chair=v.st=="In Treatment"&&v.chair&&(!b||b.chair!=v.chair||b.st!=v.st);
if(hooks.bulk||!live||!(moved||chair))continue;const day=(await store.byDate(v.date)).filter(a=>a.id!=o.id&&!mineIds.has(a.id));
if(chair&&day.some(a=>a.st=="In Treatment"&&a.chair==v.chair))throw new Reject("Someone else just used chair "+v.chair+" too. Choose another chair.");
if(moved&&!v.em){const s=mn(v.time),e=s+(v.len||30);if(day.some(a=>a.st!="Cancelled"&&a.doc==v.doc&&mn(a.time)<e&&s<mn(a.time)+(a.len||30)))throw new Reject("Someone else booked "+v.doc+" at the same time just now. This booking was not saved. Choose another time.")}}
const rev=await store.bump(),out=[],bnd=await store.bounds();let{lo,hi}=bnd;const put=[],news=ops.filter(o=>!o.t&&o.v);
/* order: new records at the top of a list keep their place at the top */
const ord=new Map();for(const o of news.filter(o=>o.f).reverse())ord.set(o,--lo);for(const o of news.filter(o=>!o.f))ord.set(o,++hi);
for(const o of ops){let v;const b=o.b,t=o.t;
if(!o.v){if(!t)continue;v=o.c=="users"||!b||eq(b,t)||(hooks.same&&hooks.same(o))?null:t;if(v)W.push({k:"deleted",rec:t.name||t.n||t.w||"",mine:"",other:""})}
else if(!t){if(b&&o.c=="users")throw new Reject("This account was deleted by someone else.");v=o.v}
else v=merge3(b||{},o.v,t,"",[],"",W);
if(o.c=="kv"&&o.id=="invN"&&v)v={v:Math.max(v.v||0,invN)};
if(hooks.final)v=hooks.final(o,v);
if(v&&t&&eq(v,t)){out.push(key(o));continue}
put.push({c:o.c,id:o.id,v,o:t?cur.get(key(o)).o:ord.get(o)||0});out.push(key(o))}
if(invN>inv0&&!ops.some(o=>o.c=="kv"&&o.id=="invN"))put.push({c:"kv",id:"invN",v:{v:invN},o:0});
await store.put(put,rev,{lo,hi});
const res={rev,warn:W.slice(0,40)};await store.done(req.tx,res,ops);return res}
const api={eq,copy,rk,isO,keyed,merge3,commit,Reject};
if(typeof module!="undefined"&&module.exports)module.exports=api;else root.CORE=api;
})(typeof globalThis!="undefined"?globalThis:this);
