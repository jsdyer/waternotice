"""Selected historical BC advisories, separate from current lists and regional totals."""
from datetime import date
from html import escape as h
from typing import NamedTuple


class Event(NamedTuple):
    start: str
    end: str
    kind: str
    sources: tuple
    note: str = ''
    report_range: bool = False


HEMLOCK = 'https://hemlockvalleyutilities.com/boil-water-advisory-lifted-hemlock-valley-water-system'
ABBOTSFORD = 'https://www.abbotsford.ca/'
ISLAND = 'https://inspections.myhealthdepartment.com/island-health/program-drinking-water/inspection/?inspectionID='
RDCO = 'https://www.rdco.com/news/posts/water-quality-advisory-removed-for-'
RUPERT = 'https://www.princerupert.ca/'
REPORT_2023 = ('2023 city report, p. 12 (PDF)', RUPERT + 'sites/7/files/2024-05/2024-05-03-%20Annual%20Water%20Report_FINAL.pdf#page=12')
REPORT_2024 = ('2024 city report, p. 12 (PDF)', RUPERT + 'sites/7/files/2025-04/2024%20Annual%20Water%20Report_final.pdf#page=12')
REPORT_2025 = ('2025 city report, p. 16 (PDF)', RUPERT + 'sites/7/files/2026-06/2026-04_01%20Annual%20Water%20Report_FINAL_changes%20highlighted.pdf#page=16')

# Keep linked changes together, including episodes spanning two annual reports.
SYSTEMS = {
    'hemlock-valley': ('Hemlock Valley Water System', 'Fraser Health', [
        Event('2026-02-06', '2026-02-10', 'Boil water advisory',
              (('Hemlock Valley Utilities lift notice', HEMLOCK + '/'),)),
        Event('2026-02-14', '2026-02-23', 'Boil water advisory',
              (('Hemlock Valley Utilities lift notice', HEMLOCK + '-2/'),)),
        Event('2026-03-14', '2026-04-09', 'Boil water advisory',
              (('Hemlock Valley Utilities lift notice', HEMLOCK + '-3/'),)),
    ]),
    'sumas-prairie': ('Sumas Prairie, Abbotsford', 'Fraser Health', [
        Event('2021-11-18', '2021-12-20', 'Boil water and do not use advisories',
              (('Abbotsford change notice', ABBOTSFORD + 'city-hall/news-media/do-not-use-water-advisory-flush-only-issued-sumas-prairie'),
               ('Boil advisory reinstated (PDF)', ABBOTSFORD + 'sites/default/files/2021-12/Boil%20Water%20Advisory%20December%209%20Sumas%20Prairie.pdf'),
               ('Lift notice (PDF)', ABBOTSFORD + 'sites/default/files/2021-12/BWA%20Sumas%20Prairie%20Rescind%20Dec%2020.pdf')),
              'In the affected area, the City replaced the boil water advisory with a do not use advisory (flush only) on November 24. The boil water advisory resumed on December 9.'),
    ]),
    'sunnydale': ('Sunnydale Golf Society, Courtenay', 'Island Health', [
        Event('2025-09-15', '2025-09-26', 'Boil water notification',
              (('Island Health inspection', ISLAND + 'C25A8C3C-A981-4054-A1DE-3CA907A63735'),)),
        Event('2026-08-20', '2026-09-08', 'Boil water notification',
              (('Island Health start record', ISLAND + 'D5843B13-2930-49A0-974E-FD0E5B5EF2EB'),
               ('Island Health lift record', ISLAND + 'AE4C551C-75F0-4E09-A909-560294418499'))),
    ]),
    'star-place': ('Star Place Water System', 'Interior Health', [
        Event('2026-03-27', '2026-04-29', 'Water quality advisory',
              (('Regional District of Central Okanagan lift notice', RDCO + 'star-place-water-system/'),)),
    ]),
    'falcon-ridge': ('Falcon Ridge Water System', 'Interior Health', [
        Event('2026-03-26', '2026-08-19', 'Water quality advisory',
              (('Regional District of Central Okanagan lift notice', RDCO + 'falcon-ridge-water-system/'),)),
    ]),
    'grindrod': ('Grindrod Water Utility', 'Interior Health', [
        Event('2024-07-18', '2024-07-25', 'Precautionary boil water notice',
              (('Regional District of North Okanagan notice', 'https://www.rdno.ca/our-communities/rdno-news/grindrod-water-precautionary-boil-water-notice-and-no-outdoor-watering'),)),
    ]),
    'prince-rupert': ('Prince Rupert', 'Northern Health', [
        Event('2023-10-18', '2023-12-18', 'Boil water notice and water quality advisory',
              (('City boil water notice', RUPERT + 'index-pages/news/boil-water-notice-effect-0'), REPORT_2023),
              'On November 8, the City replaced the boil water notice with a water quality advisory. The December lift applies to that advisory.'),
        Event('2024-07-19', '2024-08-01', 'Precautionary boil water notice',
              (REPORT_2024, ('City lift notice', RUPERT + 'index-pages/news/boil-water-notice-lifted-1')),
              'The City reported communications and generator failures at the treatment facility.'),
        Event('2024-09-10', '2024-10-11', 'Boil water notice', (REPORT_2024,),
              'The City reported elevated bacteria levels and lifted the notice after flushing and testing.', report_range=True),
        Event('2024-10-26', '2024-10-28', 'Boil water notice',
              (REPORT_2024, ('City lift notice', RUPERT + 'index-pages/news/boil-water-notice-lifted-3')),
              'The City reported an equipment failure at the treatment site.'),
        Event('2024-11-24', '2025-02-28', 'Boil water notice',
              (REPORT_2024, REPORT_2025, ('City lift notice', RUPERT + 'index-pages/news/boil-water-notice-lifted-4')),
              'Both annual reports describe the same notice, counted once here.'),
        Event('2025-08-06', '2025-10-03', 'Boil water notice',
              (REPORT_2025, ('City lift notice', RUPERT + 'index-pages/news/boil-water-notice-lifted-5')),
              'The City reported total coliform bacteria in samples from one part of the community.'),
        Event('2025-11-01', '2025-12-19', 'Boil water notice',
              (REPORT_2025, ('City lift notice', RUPERT + 'index-pages/news/boil-water-notice-removed')),
              'The City reported a risk of contamination during construction.'),
    ]),
    'eastbourne': ('Eastbourne Water System', 'Vancouver Coastal Health', [
        Event('2026-10-09', '2026-10-19', 'Boil water advisory',
              (('Sunshine Coast Regional District lift notice', 'https://www.scrd.ca/news/boil-water-advisory-lifted-for-eastbourne/'),)),
    ]),
}


def render(suggestions):
    articles = []
    seen = set()
    for slug, (name, region, events) in SYSTEMS.items():
        for index, event in enumerate(sorted(events, key=lambda e: e.start, reverse=True)):
            key = f'event-{slug}-{event.start}'
            days = (date.fromisoformat(event.end) - date.fromisoformat(event.start)).days
            if days < 0 or key in seen or not event.sources:
                raise ValueError(f'Check dates, sources and uniqueness for {key}')
            seen.add(key)
            if index == 0:
                suggestions.append([f'BC British Columbia {name} {region}', f'{name} · BC advisory history',
                                    'british-columbia/#' + key])
            links = ' · '.join(f'<a href="{h(url)}">{h(label)}</a>' for label, url in event.sources)
            start, end = ('Reported start', 'Reported end') if event.report_range else ('Began', 'Lifted')
            note = f'<p class="bc-event-note">{h(event.note)}</p>' if event.note else ''
            articles.append(f'''<article class="bc-event" id="{key}">
<h3><a href="#{key}">{h(name)} · {event.start}</a></h3>
<p>{h(region)} · <strong>{h(event.kind)}</strong></p>
<p class="bc-event-dates">{start} <time datetime="{event.start}">{event.start}</time> · {end} <time datetime="{event.end}">{event.end}</time> · {days} days elapsed</p>
{note}
<p class="bc-event-sources">{links}</p></article>''')
    return f'''<section id="bc-events">
<h2>Selected past drinking water advisories</h2>
<p>These examples cover {len(SYSTEMS)} systems in five health regions. Local notices, inspection records and annual reports give the dates. Coverage is incomplete, and a notice may apply to just one facility or part of a community. Check with your supplier for current instructions.</p>
<p>Elapsed days measure the gap between dates across all changes in an episode. “Reported end” marks the last date in a published range when we have no separate lift notice. We never assume a lift based on a missing listing.</p>
<label id="event-tools" hidden>Filter past advisories <input id="event-filter" type="search" placeholder="System, region, type or year"></label>
<span id="event-count" role="status">{len(articles)} selected episodes</span>
<div class="bc-event-list">{''.join(articles)}</div></section>'''
