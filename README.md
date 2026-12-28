# Water Notice

[Open the tool](https://coolcode.ca/waternotice/).

Search a community, facility or supply. Each matching card shows the notice, issue date, coverage and source edition. **Link to this notice** opens that specific record in the saved capture with other matches for the same name. Verify current instructions with the supplier, including when nothing matches.

Open **Dates, filters & more** for province and type filters, examples, CSV and sharing. Use Older and Newer beside Search period to step through saved editions with your filters intact. Latest returns to the newest saved edition. The timestamp identifies when the list was captured. Check the supplier for current instructions.

<!-- coolcode:guide -->
Try Gaspé for Québec regional counts, Hay River for past territorial lifts or Hemlock Valley for three separate BC boil advisories. Search Langley for Fraser Health. These links appear separately from the five provincial notice lists. Try Grates Cove in Newfoundland and Labrador with Do not drink selected. The non-consumption list is separate from boil notices. Try Rocky Harbour. Two notices can cover Gull Pond at once. Match the issue date before reading a lift. Search all saved editions for earlier records and check the supplier for instructions today.
<!-- /coolcode:guide -->

## Additional regional sources

- [Québec](https://coolcode.ca/waternotice/quebec/) shows CoolCode municipal totals calculated from the [17 official regional lists](https://www.quebec.ca/agriculture-environnement-et-ressources-naturelles/eau/potable-usees-pluviales/eau-potable/qualite-eau-potable/avis-ebullition-avis-non-consommation/liste-avis-ebullition-non-consommation). Consult each original list for systems and dates. [Provincial copyright](https://www.quebec.ca/droit-auteur). The daily refresh checks both table types in every region and validates the image markers that distinguish boil and non-consumption entries. An incomplete check retains the previous dated totals and displays a warning. This summary has no lifting history. Run `python3 scripts/quebec.py` to check it separately.
- [Northwest Territories](https://coolcode.ca/waternotice/northwest-territories/) compares elapsed days for selected past advisories from the [GNWT archive](https://www.hss.gov.nt.ca/en/services/boil-water-advisories/past-boil-water-advisories). Review the dates and update `web/data/northwest.json` manually. Preserve the Sambaa K’e date discrepancy note.
- [British Columbia](https://coolcode.ca/waternotice/british-columbia/) compares March 31 counts by authority and advisory type for 2014–2024. The BC Provincial Health Officer reports fiscal-year issues and resolutions for the five regions combined (2012/13–2023/24) and separately for FNHA (2017/18–2021/22). Never add these series together or derive individual lifts from snapshots. The page also links selected past notices from suppliers and health authorities, including changes in advisory type. These fixed historical editions sit outside the daily refresh. Use the six authority links and confirm current instructions locally.

The main search suggests these regional pages when the province filter is clear. Their different units and dates stay outside the individual-notice CSV, retained captures and capture counts.

## Data and boundaries

- Nova Scotia lists [municipal and registered public supplies](https://novascotia.ca/nse/water/boiladvisory.asp). Search by facility, community or county. A facility can have its own supply. The provincial display date can advance without a change to the underlying orders. We preserve issue and explicit removal dates. Crown copyright © Government of Nova Scotia, [terms](https://www.novascotia.ca/copyright). CoolCode is independent of the province.
- New Brunswick publishes [current orders](https://www.gnb.ca/en/topic/laws-safety/health-environment-advisories/boil-orders.html) and [past orders from 2020](https://www.gnb.ca/en/topic/laws-safety/health-environment-advisories/boil-orders/past-boil-orders.html). Its printed page date may lag changes. The archive has no single edition date. End dates keep their original precision, including a year alone. A blank Do Not Drink field remains unknown. An explicit Yes is separately searchable as DND. © Government of New Brunswick, [terms](https://www.gnb.ca/en/admin/disclaimer.html).
- Saskatchewan: [WSA/Environment active PDF](https://waterquality.saskatchewan.ca/GoCReports/EnvActive.pdf), PDWA and EBWO in the original terminology. SHA-regulated lists and unlisted private wells are outside coverage. © Government of Saskatchewan, accurate non-commercial reproduction under [its copyright terms](https://www.saskatchewan.ca/Copyright). Revisit permission before any commercial reuse.
- Manitoba: [Current_BWAPWS](https://services.arcgis.com/mMUesHYPkXjaFGfS/arcgis/rest/services/Current_BWAPWS/FeatureServer/0), under the [Manitoba Open Data Licence](https://www.gov.mb.ca/legal/copyright.html). Only public-system BWA records; avoidance advisories, semi-public systems and private wells need separate sources. Map service edit date is shown as source edition, not proof that every advisory was rechecked then.
- Indigenous Services Canada: the [official map](https://isc.gc.ca/eng/1620925418298/1620925434679) reports active and lifted long-term advisories on ISC-supported public systems on reserves. The map dataset provides its own generation date. The page assigns the publisher’s active/lifted classification and reports initial, long-term and lifted dates independently. An empty date remains unknown. Shared community names or provincial boundaries do not identify the same system.
- Newfoundland and Labrador publishes [boil and non-consumption notices](https://www.gov.nl.ca/eccc/waterres/drinkingwater/advisories/). We import the public-supply boil list and the separate list of notices lifted in the last 30 days. The separate non-consumption list is imported as DND (non-consumption), including site-specific building and park notices. Scope and reasons remain exactly as published; no lifting dates are inferred. Older captures explicitly identify the missing coverage. © Government of Newfoundland and Labrador, [terms](https://www.gov.nl.ca/disclaimer/). The reports are dated and their URLs change content. Consult the supplier for instructions today.
- [Rocky Harbour](https://coolcode.ca/waternotice/communities/rocky-harbour-newfoundland/) illustrates overlapping notices. The December 3, 2026 provincial reports list an August 11 disinfection interruption on Gull Pond and record a November 20 lift for a separate October 26 repair notice. These observations describe that edition only.

Records are public system notices, not personal medical information. No account, location, upload or browser history storage is required. Search runs in the browser. Selection links disclose the selected query and capture. The standard aggregate counter receives only the tool ID.

CoolCode observations start at the first capture of each source. Provincial archives can include earlier orders. Newfoundland and Labrador coverage began December 4, 2026. A notice lifted in July could already have left both lists, regardless of its reason. The source fingerprint and dated files are retained. Only explicit provincial lifting records receive dates. Absence alone never establishes clearance. Search all saved editions to see each distinct notice as last observed. The NL key includes the community, service area, supply, issue date, reason code and wording. Corrections can create separate entries. Issue dates are retained unchanged. The tool is not an emergency notification service.

## Expand or customize

For BC, check the linked provincial tables against the page and update the triples in `scripts/bc_snapshot.py` in the documented region order, the independent totals and the regional test cases. Retain a missing value for the uncollected 2014 category. Update `scripts/bc_fiscal.py` with dated figures and page links, checking overlapping editions. Add sourced start and end dates to `scripts/bc_events.py`, keeping replacements within one episode and marking report-only ranges. Never infer an end from a disappearance. Check authority URLs and the review date in `scripts/regions.py`. Run the offline tests and build below, then check the chart, notice search and outgoing links before publishing.

Edit `web/config.json` for the initial province/query and community guides. Any community, system or reason in the source capture can be searched; presets do not limit the searchable records. A new guide must match a real record in at least one retained capture. Older capture files remain selectable if later coverage differs.

The build creates the all-editions history index from retained captures, including those predating Atlantic coverage. The expandable directory links directly to official resources in jurisdictions without imported provincial or territorial data. To change the provincial examples edit the buttons in `web/index.html`. The NL non-consumption adapter in `scripts/nl_nonconsumption.py` separately checks the three section headings, row dates, identifiers, and location-specific restrictions. The NL boil-water adapter in `scripts/newfoundland.py` reads PDF word positions with Poppler and checks page numbering, headings, dates and record identities. Review its column boundaries against both provincial PDFs after layout changes.

The Nova Scotia and New Brunswick adapters in `scripts/maritimes.py` fingerprint the parsed rows to ignore unrelated HTML changes. They match on province, facility or affected location, and issue date. Changed wording may split a notice across records. Inspect missing annual tables, changed headers, duplicate orders or inconsistent dates before accepting a changed layout.

Add another jurisdiction as an explicit adapter in `scripts/refresh.py`, retaining its terminology, dates, coverage and licence. Validate changed schemas, pagination and duplicate identifiers before publication. Do not treat removal from an active list as confirmed lifting. A confirmed-lifted source needs its own explicit event and date.

## Refresh, check and publish

Python 3.12+, Node 24 and `pdftotext` (`poppler-utils`) are required for collection. No API key or secret.

```sh
python3 scripts/refresh.py
python3 scripts/isc.py
python3 -m unittest discover -s tests -v
node --test tests/*.test.mjs
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

The build is offline. Collection validates all provincial reports before writing a new capture. Unexpected source failures stop publication. When Nova Scotia explicitly publishes its advisory outage message instead of the two tables, other provinces can refresh. That capture excludes Nova Scotia, warns readers, and leaves the previous successful check in `data/status.json` under `ns_checked_at`. Earlier records keep their original dates. A missing source creates no absence or lifting event. Check report dates separately from retrieval time. GitHub Actions refreshes daily and accepts manual dispatch, commits changed captures with the Actions bot identity and publishes through Pages. The separate schedule guard and independent CoolCode watchdog protect scheduling and monitor retrieval age; source edition is a different freshness measure.

Push native changes directly to this repository with author **and** committer `911357+jsdyer@users.noreply.github.com`. Preserve the working GitHub authorization. No ZIP handoff. After a successful Pages run, synchronize the hub catalogue, README guide, sitemap and watchdog registry following the hub's tool lifecycle.

The ISC directory groups histories by province. Each community links to the previous and next names in its province, in alphabetical order. These links do not imply proximity or a shared water supply. If community names coincide in a province, the build includes the ISC community number in the title, heading and directory labels. The separate provincial guides link to others from the same province.

ISC community pages count and separate records marked active and lifted in the dated source edition. Each advisory has a direct fragment link using its publisher ID. A link can disappear if the publisher removes that record in a later edition.

The community field accepts input while saved lists are opening. A new search takes precedence over the older query in a shared link. The browser test delays the index, enters Grates Cove on a Newfoundland and Labrador link, then checks both results and the updated URL.
