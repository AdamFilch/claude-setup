const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const btn=(t,a,c='')=>`<button type="button" class="btn ${c}" data-a="${esc(a)}">${t}</button>`
const field=(S,id,label)=>{const e=S.err[id],i=S.pre+id;return `<div class="f"><label for="${i}">${label}</label><input id="${i}" data-f="${id}" value="${esc(S.form[id])}" ${e?`aria-invalid="true" aria-describedby="${i}-e"`:''}>${e?`<span class="er" id="${i}-e">${e}</span>`:''}</div>`}
const item=(S,id)=>S.items.find(i=>i.id==id)
const state=i=>i.ask==='sent'?'Waiting for Mira':i.ask==='yes'?'Yours to collect':'Free'

const MOCK={
 fresh:()=>({items:[{id:1,t:'Camping stove',ask:null},{id:2,t:'Board game',ask:'sent'}]}),
 tabs:{home:'Home',you:'You'},
 roles:{member:'Member',admin:'Admin'},
 screens:{
  home:S=>`<div class="c"><h1>Things to borrow</h1>${S.items.map(i=>`<button type="button" class="card" data-a="go:item:${i.id}"><h3>${esc(i.t)}</h3><p class="soft">${state(i)}</p></button>`).join('')||'<div class="card"><h3>Nothing here yet</h3><p class="soft">Add the first thing to lend.</p></div>'}${btn('Add a thing','go:add')}</div>`,
  item:(S,id)=>{const i=item(S,id);return `<div class="c">${btn('Back','back','alt')}<h1>${esc(i.t)}</h1><p class="soft">${state(i)}</p>${i.ask?'':btn('Ask to borrow',`sheet:ask:${id}`)}</div>`},
  add:S=>`<div class="c">${btn('Back','back','alt')}<h1>Add a thing</h1>${field(S,'t','Name')}${btn('Save','save')}</div>`,
  you:S=>`<div class="c"><h1>You</h1><p>${S.role==='admin'?'You manage this club.':'You are a member.'}</p></div>`
 },
 sheets:{ask:(S,id)=>`<h2 id="sht">Ask for ${esc(item(S,id).t)}?</h2><p>Mira gets an alert.</p>${btn('Send request','ask:'+id)}${btn('Not now','close','alt')}`},
 actions:{
  ask(S,kit,id){item(S,id).ask='sent';kit.close();kit.toast('Request sent.')},
  save(S,kit){if(!kit.need({t:'Enter a name.'}))return;S.items.push({id:Date.now(),t:S.form.t,ask:null});S.form={};kit.back();kit.toast('Added.')}
 },
 other:S=>S.items.filter(i=>i.ask==='sent').map(i=>[`Mira lends you the ${i.t.toLowerCase()}`,(S,kit)=>{i.ask='yes';kit.toast('Mira said yes.')}]),
 flows:{'Borrow a thing':(S,kit)=>kit.tab('home'),'Add a thing':(S,kit)=>{kit.tab('home');kit.go('add')}},
 board:[
  ['Main screens',[{title:'Home',n:'home'},{title:'Home, empty',n:'home',set:S=>S.items=[]},{title:'Home, large text',n:'home',k:1.35},{title:'Item',n:'item',a:1},{title:'Item, asked',n:'item',a:2},{title:'You, admin',n:'you',set:S=>S.role='admin'}]],
  ['Forms and sheets',[{title:'Add, missing name',n:'add',set:S=>S.err={t:'Enter a name.'}},{title:'Ask to borrow',n:'item',a:1,sheet:['ask',1]}]]
 ]
}
