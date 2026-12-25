{
const M=MOCK,$=s=>document.querySelector(s),ph=$('#phone'),tst=$('#toast')
const tabs=M.tabs||{},roles=M.roles||{},flows=Object.entries(M.flows||{})
let S,timer,last='',goingBack=false,ops=[]
const pos={}
const base=()=>({stack:[{n:Object.keys(tabs)[0]||Object.keys(M.screens)[0]}],sheet:null,form:{},err:{},role:Object.keys(roles)[0]||'',pre:'',...M.fresh()})
const kit={
 toast(t){tst.textContent=t;clearTimeout(timer);timer=setTimeout(()=>tst.textContent='',3800)},
 go(n,a){S.sheet=null;S.err={};S.stack.push({n,a})},
 tab(n){S.sheet=null;S.err={};S.stack=[{n}]},
 back(){S.sheet=null;S.err={};if(S.stack.length>1)S.stack.pop()},
 sheet(k,...a){S.err={};S.sheet={k,a}},
 close(){S.sheet=null;S.err={}},
 need(o){S.err={};for(const [k,m] of Object.entries(o))if(!String(S.form[k]??'').trim())S.err[k]=m;return !Object.keys(S.err).length}
}
const view=S=>{const r=S.stack[S.stack.length-1],off=S.sheet?'inert':''
 return `<div class="body" ${off}>${M.screens[r.n](S,r.a)}</div>${tabs[r.n]?`<nav class="tabs" aria-label="Main" ${off}>${Object.entries(tabs).map(([k,v])=>`<button type="button" data-a="tab:${k}" ${k===r.n?'aria-current="page"':''}>${v}</button>`).join('')}</nav>`:''}${S.sheet?`<button type="button" class="scrim" aria-label="Close" data-a="close"></button><div class="sheet" role="dialog" aria-modal="true" aria-labelledby="sht" tabindex="-1">${M.sheets[S.sheet.k](S,...S.sheet.a)}</div>`:''}`}
const group=(t,h)=>h?`<h2>${t}</h2><div class="ops">${h}</div>`:''
const op=(t,x)=>`<button type="button" class="ob" ${x}>${esc(t)}</button>`
const panel=()=>{ops=M.other?M.other(S):[]
 $('#panel').innerHTML=group('Start with',flows.map(([t],i)=>op(t,`data-flow="${i}"`)).join(''))+group('Use the app as',Object.entries(roles).map(([k,t])=>op(t,`data-role="${k}" aria-pressed="${S.role===k}"`)).join(''))+(M.other?group('Play the other person',ops.map(([t],i)=>op(t,`data-other="${i}"`)).join('')||'<p>Nobody has anything to answer right now.</p>'):'')+group('Start over',op('Reset the phone','id="reset"'))}
const draw=()=>{
 const old=ph.querySelector('.body');if(old&&last)pos[last]=old.scrollTop
 const r=S.stack[S.stack.length-1],k=S.stack.length+r.n+(r.a??''),f=document.activeElement,had=ph.dataset.sheet
 const at=ph.contains(f)?(f.id?'#'+CSS.escape(f.id):f.dataset.a?`[data-a="${CSS.escape(f.dataset.a)}"]`:''):''
 let caret=null;try{caret=f.selectionStart}catch{}
 ph.innerHTML=view(S);ph.dataset.sheet=S.sheet?S.sheet.k:''
 ph.querySelector('.body').scrollTop=k===last||tabs[r.n]||goingBack?pos[k]||0:0
 goingBack=false;last=k
 if(S.sheet&&had!==S.sheet.k)ph.querySelector('.sheet').focus({preventScroll:true})
 else if(at){const n=ph.querySelector(at);n?.focus({preventScroll:true});if(caret!=null)try{n.setSelectionRange(caret,caret)}catch{}}
 ph.querySelector('[aria-invalid]')?.focus()
 panel()}
const run=s=>{const i=s.indexOf(':'),n=i<0?s:s.slice(0,i),rest=i<0?'':s.slice(i+1)
 if(n==='back')goingBack=true
 if(n==='toast'){S.sheet=null;kit.toast(rest)}
 else{const a=rest?rest.split(':'):[];if(M.actions?.[n])M.actions[n](S,kit,...a);else kit[n](...a)}
 draw()}
ph.addEventListener('click',e=>{const b=e.target.closest('[data-a]');if(b?.dataset.a)run(b.dataset.a)})
ph.addEventListener('keydown',e=>{if(e.key==='Escape'&&S.sheet)run('close')})
ph.addEventListener('input',e=>{const t=e.target;if(t.dataset.f&&t.type!=='password')S.form[t.dataset.f]=t.value;if(t.dataset.live!=null)draw()})
const frames=M.board.flatMap(g=>g[1])
const make=f=>{const s=base();f.set?.(s);s.stack=tabs[f.n]||f.root?[{n:f.n,a:f.a}]:[s.stack[0],{n:f.n,a:f.a}];if(f.sheet)s.sheet={k:f.sheet[0],a:f.sheet.slice(1)};return s}
document.addEventListener('click',e=>{const t=e.target.closest('[data-other],[data-role],[data-flow],[data-open],#reset');if(!t)return
 const d=t.dataset
 if(d.other)ops[d.other][1](S,kit)
 else if(d.role){S.role=d.role;kit.tab(base().stack[0].n)}
 else if(d.flow){S.sheet=null;flows[d.flow][1](S,kit)}
 else if(d.open){S=make(frames[d.open]);ph.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
 else S=base()
 last='';draw()})
const slug=t=>t.toLowerCase().replace(/[^a-z0-9]+/g,'-')
let n=0
$('#links').innerHTML=M.board.map(([t])=>`<a href="#${slug(t)}">${esc(t)}</a>`).join('')
$('#groups').innerHTML=M.board.map(([t,fs])=>`<section class="grp" id="${slug(t)}"><h3>${esc(t)}</h3><div class="frs">${fs.map(f=>{const i=n++,s=make(f);s.pre='f'+i+'-';return `<div class="fr ${f.fix||f.sheet?'fix':''}"><button type="button" data-open="${i}">${esc(f.title)}</button><div class="z" inert><div class="ph" style="--k:${f.k||1}">${view(s)}</div></div></div>`}).join('')}</div></section>`).join('')
const hot=self.claude?.hot
hot?.snapshot?.(()=>({S}))
const start=d=>{S=d?.S?.stack?d.S:base();draw()}
if(hot?.ready)hot.ready(start);else start(hot?.data)
}
