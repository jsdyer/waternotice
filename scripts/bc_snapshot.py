"""March 31 advisory counts from BC Provincial Health Officer reports."""

from bc_fiscal import _ANNUAL, _EARLY, _REPORTS, _UPDATE


_REPORT_2023 = _REPORTS + 'pho-drinking-water-annual-report-2022-23.pdf'

AREAS = (
    ('all', 'Five regional health authorities combined'),
    ('island', 'Island Health'),
    ('northern', 'Northern Health'),
    ('coastal', 'Vancouver Coastal Health'),
    ('interior', 'Interior Health'),
    ('fraser', 'Fraser Health'),
)

# Island, Northern, Vancouver Coastal, Interior, Fraser. The source column order
# varies by report. Each triple gives boil, quality, do not use/consume.
SNAPSHOTS = {
    2014: ((30, 2, None), (43, 1, None), (39, 0, None), (352, 47, None), (7, 0, None)),
    2015: ((14, 2, 1), (54, 1, 1), (45, 0, 0), (357, 47, 1), (6, 0, 0)),
    2016: ((21, 2, 0), (52, 0, 1), (49, 0, 0), (361, 46, 1), (8, 0, 0)),
    2017: ((30, 2, 2), (54, 1, 1), (52, 0, 0), (398, 55, 1), (7, 0, 0)),
    2018: ((77, 13, 0), (46, 1, 1), (52, 0, 0), (421, 68, 7), (5, 0, 0)),
    2019: ((42, 2, 0), (55, 2, 1), (56, 0, 0), (409, 64, 10), (6, 0, 0)),
    2020: ((42, 2, 0), (72, 4, 2), (59, 0, 0), (396, 61, 16), (7, 2, 0)),
    2021: ((41, 2, 0), (98, 22, 4), (50, 2, 0), (404, 76, 15), (9, 2, 0)),
    2022: ((39, 4, 0), (130, 26, 4), (52, 1, 4), (428, 87, 19), (5, 4, 0)),
    2023: ((36, 2, 0), (124, 30, 6), (59, 2, 4), (474, 94, 23), (7, 3, 0)),
    2024: ((25, 1, 0), (115, 29, 7), (59, 7, 5), (479, 98, 27), (8, 2, 0)),
}

# Independently reported totals in Fig. 6.3, 2023/24.
TOTALS = (521, 529, 541, 603, 691, 647, 663, 725, 803, 864, 862)


def _total(values):
    return sum(n for n in values if n is not None)


def _series():
    if sorted(SNAPSHOTS) != list(range(2014, 2014 + len(TOTALS))):
        raise ValueError('Incomplete March 31 series')
    series = {key: [] for key, _ in AREAS}
    for year, expected in enumerate(TOTALS, start=2014):
        regions = SNAPSHOTS[year]
        if len(regions) != len(AREAS) - 1:
            raise ValueError(f'Missing or extra region in {year}')
        for (area, _), counts in zip(AREAS[1:], regions):
            if len(counts) != 3 or (counts[2] is None) != (year == 2014):
                raise ValueError(f'Invalid advisory categories for {area} in {year}')
            reported = counts[:2] if year == 2014 else counts
            if any(type(n) is not int or n < 0 for n in reported):
                raise ValueError(f'Invalid advisory counts for {area} in {year}')
            series[area].append((year, counts))
        combined = tuple(sum(column) if column[0] is not None else None for column in zip(*regions))
        if _total(combined) != expected:
            raise ValueError(f'March {year} total does not match Figure 6.3')
        series['all'].append((year, combined))
    return series


def _table(area, name, records):
    peak = max(_total(counts) for _, counts in records)
    rows = []
    for year, counts in reversed(records):
        cells = ''.join(f'<td>{n}</td>' if n is not None else
                        '<td aria-label="Not collected">—</td>' for n in counts)
        bars = ''.join(f'<i style="width:{100 * (n or 0) / peak:.4f}%"></i>' for n in counts)
        rows.append(f'<tr><th scope="row">{year}</th>{cells}<td>{_total(counts)}</td></tr>'
                    '<tr class="bc-chart-row" aria-hidden="true"><td colspan="5">'
                    f'<span class="bc-bar" aria-hidden="true">{bars}</span></td></tr>')
    return f'''<div data-area="{area}">
<h3 id="bc-snapshot-{area}">{name}</h3>
<table aria-labelledby="bc-snapshot-{area}">
<thead><tr><th scope="col">Year</th><th scope="col" aria-label="Boil water notices">Boil</th>
<th scope="col" aria-label="Water quality advisories">Quality</th>
<th scope="col" aria-label="Do not use or do not consume notices">Avoid</th>
<th scope="col">Total</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>'''


def render():
    series = _series()
    options = ''.join(f'<option value="{key}">{name}</option>' for key, name in AREAS)
    tables = ''.join(_table(key, name, series[key]) for key, name in AREAS)
    return f'''<section id="bc-snapshot" aria-labelledby="bc-snapshot-title">
<h2 id="bc-snapshot-title">Active on March 31, 2014–2024</h2>
<p>One day per year across the five regions. A long advisory can appear more than once.
Short ones can fall between dates. FNHA reports separately.</p>
<label id="area-tools" hidden="hidden" for="bc-area">Health authority
<select id="bc-area">{options}</select></label>
<p class="bc-key"><strong>Boil</strong> water notice · <strong>Quality</strong> advisory · <strong>Avoid</strong> use or consumption</p>
{tables}
<p>Each chart scales to its own highest total. In 2014 the third category was uncollected (—).
In 2015–2022 it covers do not use notices. In 2023 and 2024 it includes do not consume notices too.</p>
<p>BC Provincial Health Officer reports (PDF) ·
<a href="{_EARLY}#page=169">2014–2017, Table 7.3</a> ·
<a href="{_UPDATE}#page=108">2018–2022, Table 6.11</a> ·
<a href="{_REPORT_2023}#page=40">2023, Table 11</a> ·
<a href="{_ANNUAL}#page=52">2024, Table 6.1</a> ·
<a href="{_ANNUAL}#page=53">Regional totals, Fig. 6.3</a></p>
</section>'''
