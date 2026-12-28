import {select,csv} from './model.mjs?v=atlantic2';
const $=id=>document.getElementById(id);
const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n};
const date=s=>s.slice(0,16).replace('T',' ')+' UTC';
const provinces={MB:'Manitoba',NB:'New Brunswick',NL:'Newfoundland and Labrador',NS:'Nova Scotia',SK:'Saskatchewan'};
const kinds={DND:'Do not drink',BWA:'Boil water advisory',PDWA:'Precautionary advisory',EBWO:'Emergency boil water order'};
const cache=new Map();
let index,config,current,shown=[],limit=18,token=0;
async function get(path){
  if(cache.has(path))return cache.get(path);
  const r=await fetch('./data/'+path+'.json');
  if(!r.ok)throw Error('Saved data could not be loaded. Check the official sources below.');
  const data=await r.json();cache.set(path,data);return data;
}
function choices(id,items,value,all){
  const n=$(id);
  n.replaceChildren(...(all?[new Option(all,'')]:[]),...items.map(([v,label])=>new Option(label,v)));
  if(items.some(([v])=>v===value))n.value=value;
}
function record(r){
  const a=el('article');a.className='record';
  const badge=el('strong',r.lifted?'Lifted '+r.lifted+' · this notice only':'Listed in this source edition');
  badge.className='flag';
  a.id='notice-'+r.id;
  if(location.hash==='#'+a.id){
    a.classList.add('selected-notice');
    a.tabIndex=-1;
  }
  a.dataset.status=r.lifted?'lifted':'listed';
  a.append(badge,el('h3',r.name+' · '+r.province),el('p',r.title+' ('+r.kind+') · Issued '+r.issued),
    el('p',r.reason+(r.reason_code?' ('+r.reason_code+')':'')),el('p','Coverage · '+r.scope));
  if(r.operating_period)a.append(el('p',[r.region,r.operating_period].filter(Boolean).join(' · ')));
  if(r.source_timeframe)a.append(el('p','Source resolution category · '+r.source_timeframe+' (the end date may change)'));
  a.append(el('p',(r.source_id==='nb-orders'?'Printed page date · ':'Source edition · ')+r.edition));
  if(current.id==='history')a.append(el('p','Last seen in a capture saved '+date(r.retrieved_at)+'.'));
  const link=el('a',r.lifted?'Open official record ↗':'Open official source ↗');
  link.href=r.url;link.target='_blank';link.rel='noopener noreferrer';
  const details=el('details');details.append(el('summary','Capture history for this notice'));
  details.ontoggle=async()=>{
    if(!details.open||details.childElementCount>1)return;
    try{
      const archive=await get('history'),events=archive.events[r.id],list=el('ul');
      let previous='';
      if(!events)throw Error('History is unavailable. Reload the page.');
      for(const entry of archive.dates){
        if(!entry.coverage.includes(r.source_id))continue;
        const status=events[entry.id];
        if(status)previous=status;
        if(!previous)continue;
        const label=status==='listed'?'Listed':status?'Lifted '+status:previous==='listed'?'Absent · lifting unconfirmed':'Absent · earlier lifting record retained';
        list.prepend(el('li',date(entry.date)+' · '+label));
      }
      details.append(list,el('p','History begins with our first capture. This list starts when we first saw the entry. A changed description may appear separately. Check the original sources.'));
    }catch(e){details.append(el('p',e.message))}
  };
  const direct=el('a','Link to this notice');
  direct.href='?'+new URLSearchParams({q:r.name,province:r.province,capture:r.capture})+'#'+a.id;
  const links=el('div');
  links.className='notice-links';
  links.append(link,direct);
  a.append(links,details);
  return a;
}
function display(){
  const out=$('results');
  const selected=shown.findIndex(r=>'#notice-'+r.id===location.hash);
  const records=selected>0?[shown[selected],...shown.slice(0,selected),...shown.slice(selected+1)]:shown;
  out.replaceChildren(...records.slice(0,limit).map(record));
  if(!shown.length)out.append(el('p','No match within these sources and filters. This does not mean your water is safe or that no advisory exists. Check your supplier and health authority.'));
  $('more').hidden=shown.length<=limit;
}
let regional=[];
function showRegional(query,province){
  const box=$('regional-matches');
  const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  const terms=fold(query).split(' ').filter(Boolean);
  const matches=province||!terms.length?[]:regional.filter(([text])=>{
    const words=' '+fold(text)+' ';
    return terms.every(term=>term.length<=2?words.includes(' '+term+' '):words.includes(term));
  });
  box.hidden=!matches.length;
  box.replaceChildren();
  if(!matches.length)return;
  box.append(el('strong','Other regional sources'),el('p','Separate from the five provincial lists, dates, filters and CSV below.'));
  const list=el('ul');
  for(const [,label,url] of matches){
    const li=el('li'),link=el('a',label);
    link.href='./'+url;li.append(link);list.append(li);
  }
  box.append(list);
}
function render(){
  if(!current)return;
  const province=$('province').value,kind=$('kind').value,query=$('query').value,state=$('state').value;
  const applied=['capture','province','state','kind'].map(id=>$(id)).filter(field=>
    field.value && (field.id!=='capture'||field.value!==index.latest));
  $('applied').textContent=applied.length?' · '+applied.map(f=>f.selectedOptions[0].textContent).join(' · '):'';
  showRegional(query,province);
  shown=select(current.records,{province,kind,query,state}).sort((a,b)=>Boolean(a.lifted)-Boolean(b.lifted)||b.issued.localeCompare(a.issued)||a.name.localeCompare(b.name));
  const lifted=shown.filter(r=>r.lifted).length;
  let note=current.id==='history'?'All saved editions, showing each entry as last seen.':
    'Saved '+date(current.retrieved_at)+'.';
  if(current.id!=='history'&&!current.sources.some(s=>s.id==='nl-listed'))note+=' This capture predates Newfoundland and Labrador coverage.';
  if(current.id!=='history'&&current.sources.some(s=>s.id==='nl-listed')&&!current.sources.some(s=>s.id==='nl-nca'))note+=' This capture excludes NL non-consumption advisories. Check the original list.';
  if(current.sources?.some(s=>s.id==='ns-outage'))note+=' Nova Scotia reported an outage. This capture has no Nova Scotia observations. Choose All saved editions for earlier entries.';
  else if(current.id!=='history'&&!current.sources.some(s=>s.id==='ns-supplies'))note+=' This capture predates Nova Scotia and New Brunswick coverage.';
  if(province==='NS')note+=' Check the named facility. A notice can be limited to one supply.';
  if(province==='NB')note+=' Past order tables start with 2020 and can include earlier issue dates. Check the affected streets and any Do Not Drink restriction.';
  if(province==='NL'||/rocky harbour|gull pond/i.test(query))note+=' NL lifting reports cover 30 days. Our saved editions begin in December 2026, so earlier short orders may be missing.';
  if(current.id!=='history'&&current.id!==index.latest)note+=' You selected an older capture.';
  if(current.id===index.latest && current.sources.some(s=>s.id.startsWith('nl-')&&Date.now()-Date.parse(s.edition)>7*86400000))note+=' At least one NL report is over a week old. Check the province directly.';
  if(state==='lifted'||lifted)note+=' A lift applies only to that issue date. Other notices may still apply.';
  $('status').textContent=shown.length+' matching records · '+(shown.length-lifted)+' listed · '+lifted+' explicitly lifted. '+note;
  $('share-status').textContent='';
  $('export').disabled=!shown.length;
  limit=18;display();
  const p=new URLSearchParams({province,q:query,capture:current.id,kind,state});
  history.replaceState(null,'','?'+p+location.hash);
}
// A saved capture is a snapshot of the sources, not an advisory issue date.
function showPeriod(id){
  const place=index.captures.findIndex(row=>row.id===id);
  const row=index.captures[place];
  $('older').disabled=place<=0;
  $('newer').disabled=place<0 || place===index.captures.length-1;
  $('latest').disabled=id===index.latest;
  $('stamp').textContent=row
    ? 'Saved '+date(row.retrieved_at)+' · '+(place+1)+' of '+index.captures.length
    : 'Across '+index.captures.length+' saved editions';
}
async function load(id){
  showPeriod(id);
  const ticket=++token;
  current=null;$('results').replaceChildren();$('more').hidden=true;
  $('export').disabled=$('share').disabled=true;$('status').textContent='Opening the saved lists…';
  try{
    const c=await get(id==='history'?'history':'captures/'+id);
    if(ticket!==token)return;
    const editions=Object.fromEntries((c.sources||[]).map(s=>[s.id,s.edition]));
    current=id==='history'?{...c,id}:{...c,records:c.records.map(r=>({...r,capture:id,edition:editions[r.source_id],retrieved_at:c.retrieved_at}))};
    $('share').disabled=false;render();
  }catch(e){if(ticket===token)$('status').textContent=e.message}
}
async function start(){
  const p=new URLSearchParams(location.search);
  // Preserve early typing, including a deliberate clear during a slow download.
  const input=$('query'), submit=$('search-form').querySelector('button');
  let edited=input.value!==input.defaultValue;
  if(!edited && p.has('q'))input.value=p.get('q');
  function forgetNotice(){
    edited=true;
    if(location.hash.startsWith('#notice-'))history.replaceState(null,'',location.pathname+location.search);
  }
  $('search-form').addEventListener('input',forgetNotice,true);
  input.oninput=()=>{edited=true};
  $('search-form').onsubmit=e=>e.preventDefault();
  if(!$('state').value && ['listed','lifted'].includes(p.get('state')))$('state').value=p.get('state');
  const [idx,res]=await Promise.all([get('index'),fetch('./config.json')]);
  index=idx;config=await res.json();
  const wanted=p.get('capture');
  const period=wanted==='history'||index.captures.some(c=>c.id===wanted)?wanted:index.latest;
  choices('capture',[[index.latest,'Latest saved lists'],['history','All saved editions'],...index.captures.slice().reverse().filter(c=>c.id!==index.latest).map(c=>[c.id,date(c.retrieved_at)])],period);
  choices('province',Object.entries(provinces),p.get('province')??config.default_province,'All covered provinces');
  const latest=await get('captures/'+index.latest);
  const types=[...new Set([...Object.keys(kinds),...latest.records.map(r=>r.kind)])].sort();
  choices('kind',types.map(k=>[k,kinds[k]?k+' · '+kinds[k]:k]),p.get('kind'),'All types');
  if(!edited && !p.has('q'))input.value=config.default_query;
  submit.disabled=false;
  function showResults(){
    const target=$('regional-matches').hidden?$('status'):$('regional-matches');
    target.tabIndex=-1;
    target.focus({preventScroll:true});
    if(target.getBoundingClientRect().bottom>innerHeight-250 || target.getBoundingClientRect().top<0){
      target.scrollIntoView({block:'start'});
    }
  }
  $('search-form').onsubmit=e=>{e.preventDefault();render();showResults()};
  $('query').oninput=render;
  for(const id of ['province','kind','state'])$(id).onchange=render;
  $('capture').onchange=()=>load($('capture').value);
  function stepEdition(offset){
    forgetNotice();
    const dropdown=$('capture');
    const at=index.captures.findIndex(c=>c.id===dropdown.value);
    const row=offset===0?index.captures.find(c=>c.id===index.latest):index.captures[at+offset];
    if (!row || (at<0 && offset!==0)) return;
    dropdown.value=row.id;
    load(row.id);
  }
  $('older').onclick=()=>stepEdition(-1);
  $('newer').onclick=()=>stepEdition(1);
  $('latest').onclick=()=>stepEdition(0);
  function reset(query='',period=index.latest,province=''){
    forgetNotice();
    $('query').value=query;
    for(const id of ['province','kind','state'])$(id).value='';
    $('province').value=province;
    $('capture').value=period;
    return load(period);
  }
  for(const b of document.querySelectorAll('[data-town]'))b.onclick=async()=>{
    await reset(b.dataset.town,'history',b.dataset.province);showResults();
  };
  $('clear').onclick=()=>reset();
  $('more').onclick=()=>{const first=limit;limit+=18;display();$('results').children[first]?.querySelector('a')?.focus()};
  $('export').onclick=()=>{
    const a=el('a');a.href=URL.createObjectURL(new Blob([csv(shown)],{type:'text/csv;charset=utf-8'}));
    a.download='water-advisories-'+current.id+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
  };
  $('share').onclick=async()=>{
    try{await navigator.clipboard.writeText(location.href);$('share-status').textContent='Selection link copied.'}
    catch{$('share-status').textContent='Copy the URL from your address bar.'}
  };
  get('regions').then(rows=>{regional=rows;showRegional($('query').value,$('province').value)}).catch(()=>{});
  await load(period);
  if(!edited && document.activeElement===document.body && location.hash.startsWith('#notice-') && current){
    const chosen=document.getElementById(location.hash.slice(1));
    if(chosen){
      chosen.focus({preventScroll:true});
      if(chosen.getBoundingClientRect().top>innerHeight*.45){
        document.querySelector('.reservoir + .notice').scrollIntoView({block:'start'});
      }
    }else{
      $('status').textContent='This notice was not found in the selected edition. Check the supplier directly. '+$('status').textContent;
    }
  }
}
start().catch(()=>{$('status').textContent='Could not open the saved lists. Use the official sources below.'});
