// All series and dated notices remain available when scripting is off.
const area = document.querySelector('#bc-area');
const charts = document.querySelectorAll('[data-area]');
function chooseArea() {
  for (const chart of charts) chart.hidden = chart.dataset.area !== area.value;
}
area.addEventListener('change', () => {
  chooseArea();
  history.replaceState(null, '', '#bc-snapshot-' + area.value);
});
chooseArea();
document.querySelector('#area-tools').hidden = false;

const search = document.querySelector('#event-filter');
const episodes = [...document.querySelectorAll('.bc-event')];
const normalize = text => text.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
function filterEvents() {
  const terms = normalize(search.value).split(' ');
  let matches = 0;
  for (const episode of episodes) {
    const text = normalize(episode.textContent);
    episode.hidden = !terms.every(term => text.includes(term));
    if (!episode.hidden) matches++;
  }
  document.querySelector('#event-count').textContent = matches
    ? matches + ' of ' + episodes.length + ' selected notices'
    : 'No match in this selection. Check the local authority for your system.';
}
search.addEventListener('input', filterEvents);
document.querySelector('#event-tools').hidden = false;
filterEvents();

function revealTarget() {
  const target = document.getElementById(location.hash.slice(1));
  const panel = target?.closest('[data-area]');
  if (panel) {
    area.value = panel.dataset.area;
    chooseArea();
    document.querySelector('#bc-snapshot').scrollIntoView();
  }
  if (target?.matches('.bc-event[hidden]')) {
    search.value = '';
    filterEvents();
    target.scrollIntoView();
  }
}
window.addEventListener('hashchange', revealTarget);
revealTarget();
