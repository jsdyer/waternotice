# Water Notice

[Open the tool](https://coolcode.ca/waternotice/).

<!-- coolcode:guide -->
Search dated drinking-water advisories by community, system, reason or province. Starts with Saskatchewan WSA/Environment-regulated systems and Manitoba public-system boil-water advisories. Every result names its issue date, source edition and coverage; absence never means all clear. Change the saved capture, inspect each record's presence history, export filtered CSV, or share a reproducible selection. The separate First Nations directory links systems and communities to the ISC map and displays its issue, long-term and lifted dates. Eight provincial community pages publish actual records and retained capture histories. Use the issuing authority for current instructions.
<!-- /coolcode:guide -->

## Data and boundaries

- Saskatchewan: [WSA/Environment active PDF](https://waterquality.saskatchewan.ca/GoCReports/EnvActive.pdf), PDWA and EBWO in the original terminology. SHA-regulated lists and unlisted private wells are outside coverage. © Government of Saskatchewan, accurate non-commercial reproduction under [its copyright terms](https://www.saskatchewan.ca/Copyright). Revisit permission before any commercial reuse.
- Manitoba: [Current_BWAPWS](https://services.arcgis.com/mMUesHYPkXjaFGfS/arcgis/rest/services/Current_BWAPWS/FeatureServer/0), under the [Manitoba Open Data Licence](https://www.gov.mb.ca/legal/copyright.html). Only public-system BWA records; avoidance advisories, semi-public systems and private wells need separate sources. Map service edit date is shown as source edition, not proof that every advisory was rechecked then.
- Indigenous Services Canada: the [official map](https://isc.gc.ca/eng/1620925418298/1620925434679) reports active and lifted long-term advisories on ISC-supported public systems on reserves. The map dataset provides its own generation date. The page assigns the publisher’s active/lifted classification and reports initial, long-term and lifted dates independently. An empty date remains unknown. Shared community names or provincial boundaries do not identify the same system.
- Newfoundland and Labrador is an official-source link, not imported coverage. Its current report downloads failed during implementation; historical open-data files were not substituted for a current advisory list.

Records are public system notices, not personal medical information. No account, location, upload or browser history storage is required. Search runs in the browser. Selection links disclose the selected query and capture. The standard aggregate counter receives only the tool ID.

History starts at the first capture. The source fingerprint and dated files are retained. Absence in a subsequent capture is labelled **lifting not confirmed**; neither source adapter infers a lifted date. Issue dates are retained unchanged. The tool is not an emergency notification service.

## Expand or customize

Edit `web/config.json` for the initial province/query and community guides. Any community, system or reason in the source capture can be searched; presets do not limit the searchable records. A new guide must match a real record in at least one retained capture. Older capture files remain selectable if later coverage differs.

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

The build is offline. Collection validates both sources before writing a new capture. A failed collection or test cannot deploy over the previous good site. GitHub Actions refreshes daily and accepts manual dispatch, commits changed captures with the Actions bot identity and publishes through Pages. The separate schedule guard and independent CoolCode watchdog protect scheduling and monitor retrieval age; source edition is a different freshness measure.

Push native changes directly to this repository with author **and** committer `911357+jsdyer@users.noreply.github.com`. Preserve the working GitHub authorization. No ZIP handoff. After a successful Pages run, synchronize the hub catalogue, README guide, sitemap and watchdog registry following the hub's tool lifecycle.
