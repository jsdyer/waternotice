"""Fiscal-year advisory activity in BC Provincial Health Officer reports."""

from html import escape


_REPORTS = (
    'https://www2.gov.bc.ca/assets/gov/health/about-bc-s-health-care-system/'
    'office-of-the-provincial-health-officer/reports-publications/drinking-water-reports/'
)
_EARLY = 'https://www2.gov.bc.ca/assets/gov/environment/air-land-water/water/documents/pho-drinking-water-report-2019.pdf'
_UPDATE = _REPORTS + 'drinkingwaterreportupdateweb.pdf'
_ANNUAL = _REPORTS + 'opho_drinking_water_report_fy_23-24_accessible.pdf'

# Fiscal start year, issued, resolved. The first report plots resolved first.
# Figure 6.7 overlaps Figure 6.4 for three years. Use the later edition once.
REGIONAL = (
    (2012, 268, 247), (2013, 314, 302), (2014, 274, 346),
    (2015, 289, 257), (2016, 476, 450),
    (2017, 501, 467), (2018, 503, 477),
    (2019, 513, 530), (2020, 443, 413), (2021, 456, 406),
    (2022, 552, 462), (2023, 781, 629),
)
FNHA = (
    (2017, 39, 45), (2018, 34, 44), (2019, 35, 26),
    (2020, 33, 35), (2021, 59, 62),
)


def _table(heading_id, records):
    rows = []
    previous = None
    for year, issued, resolved in records:
        if any(type(n) is not int or n < 0 for n in (year, issued, resolved)):
            raise ValueError('Expected a fiscal start year and two non-negative counts')
        if previous is not None and year != previous + 1:
            raise ValueError('Fiscal years must be consecutive and unique')
        previous = year
        rows.append(f'<tr><th scope="row">{year}/{(year + 1) % 100:02d}</th>'
                    f'<td>{issued}</td><td>{resolved}</td></tr>')
    if not rows:
        raise ValueError('Missing BC fiscal records')
    return (f'<table aria-labelledby="{escape(heading_id)}"><thead><tr>'
            '<th scope="col">Fiscal year</th><th scope="col">Issued</th>'
            '<th scope="col">Resolved</th></tr></thead>'
            f'<tbody>{"".join(reversed(rows))}</tbody></table>')


def render():
    return f'''<section id="bc-fiscal" aria-labelledby="bc-fiscal-title">
<h2 id="bc-fiscal-title">Advisories issued and resolved by fiscal year</h2>
<p>Each year runs from April 1 to March 31. A system can have several advisories.
A resolution can close a notice issued in an earlier year. These counts cannot tell
you which individual notices were lifted or how many remained active on March 31.</p>
<p>The BC Provincial Health Officer reports two series with different coverage.
Compare years within each table and avoid adding the two series together.</p>
<div class="bc-fiscal-grid">
<div><h3 id="bc-fiscal-regions">Five regional health authorities combined</h3>
{_table("bc-fiscal-regions", REGIONAL)}
<p>Regional counts (PDF) · <a href="{_EARLY}#page=170">2012/13–2016/17, Fig. 7.5</a> ·
<a href="{_UPDATE}#page=113">2017/18–2018/19, Fig. 6.7</a> ·
<a href="{_ANNUAL}#page=54">2019/20–2023/24, Fig. 6.4</a></p>
<p>Northern Health data were missing from the
<a href="{_EARLY}#page=169">March 2013 snapshot (Table 7.3, PDF)</a>.
The report does not say whether that gap affected the 2012/13 fiscal counts.</p></div>
<div><h3 id="bc-fiscal-fnha">First Nations Health Authority</h3>
{_table("bc-fiscal-fnha", FNHA)}
<p>FNHA reports advisory activity in First Nations communities across BC.
An advisory can affect a single building. The report gives no duration breakdown here,
so these figures cannot be compared directly with the ISC long-term records.</p>
<p><a href="{_UPDATE}#page=117">FNHA figures for 2017/18–2021/22, Fig. 6.11 (PDF)</a></p></div>
</div></section>'''
