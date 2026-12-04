const fold = text => text.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
export function select(rows,{province='',query='',kind='',state=''}={}){
  const words=fold(query).split(' ');
  return rows.filter(r=>{
    if((province&&r.province!==province)||(kind&&r.kind!==kind)||(state&&state!==(r.lifted?'lifted':'listed')))return false;
    const text=fold([r.name,r.kind,r.title,r.reason,r.region,r.scope,r.supply,r.reason_code,r.issued,r.lifted].join(' '));
    return words.every(w=>text.includes(w));
  });
}
export function observations(id,captures){
  return captures.map(c=>{
    const r=c.records.find(r=>r.id===id);
    return {retrieved_at:c.retrieved_at,present:!!r,label:r?.lifted?'Lifted '+r.lifted:r?'Listed in captured source':'Not found in this capture — lifting not confirmed'};
  });
}
export function csv(rows){
  const fields=['province','name','kind','issued','lifted','list_status','title','reason','reason_code','scope','supply','edition','retrieved_at','capture','url'];
  const cell=v=>'"'+String(v??'').replace(/^\s*[=+@-]/,m=>"'"+m).replaceAll('"','""')+'"';
  return '\ufeff'+[fields,...rows.map(r=>fields.map(k=>k==='list_status'?(r.lifted?'Explicit lift for this notice':'Listed in source edition'):r[k]))].map(r=>r.map(cell).join(',')).join('\r\n');
}
