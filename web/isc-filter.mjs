const form = document.querySelector('#isc-filter');
const query = document.querySelector('#isc-query');
const provinces = document.querySelector('#isc-provinces');
const groups = [...document.querySelectorAll('#isc-list section')];
function normalize(value) {
  return value.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase().trim();
}
function filter() {
  const term = normalize(query.value);
  if (provinces) provinces.hidden = Boolean(term);
  let count = 0;
  for (const group of groups) {
    let matches = 0;
    for (const item of group.querySelectorAll('li[data-search]')) {
      item.hidden = !normalize(item.dataset.search).includes(term);
      if (!item.hidden) matches++;
    }
    group.hidden = !matches;
    count += matches;
  }
  document.querySelector('#isc-count').textContent = count + (count === 1 ? ' community' : ' communities');
}
form.hidden = false;
form.addEventListener('submit', event => event.preventDefault());
query.addEventListener('input', filter);
filter();
