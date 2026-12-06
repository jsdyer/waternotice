const input=document.querySelector('#place');
const rows=[...document.querySelectorAll('.regional-row')];
const fold=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
function filter(){
  const words=fold(input.value).split(' ');
  let n=0;
  for(const row of rows){
    const text=fold(row.textContent);
    row.hidden=!words.every(w=>text.includes(w));
    if(!row.hidden)n++;
  }
  document.querySelector('#matches').textContent=n?n+' of '+rows.length:'No match here. Check the official source and supplier.';
}
input.addEventListener('input',filter);
document.querySelector('#regional-filter').hidden=false;
filter();
