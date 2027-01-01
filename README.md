# Clear the Lot, the website

An interactive map of how long homes wait for approval, for a permit and to be finished, in every Orange County jurisdiction.

Clear the Lot is an independent project by [Ashton Peng](https://ayawningp.github.io/). It is not affiliated with any city, the
county or the state. It is a prototype, not legal, financial or lending advice. Check with the city before relying on a figure.

A long wait does not prove a city caused it. Waits include the applicant's own time, and these dates cannot tell the two apart.

## What is public, and what is not

- **Published:** city totals, and the state's own permit records (Annual Progress Reports, [free to reuse, CC0](https://data.ca.gov/dataset/housing-element-annual-progress-report-apr-data-by-jurisdiction-and-year)).
- **Never published:** records from city portals, addresses, parcel numbers, permit numbers, names, or codes made from them.

The collecting happens on one computer, in a separate repository. This one only ever receives the finished totals.
`pipeline/checks.py` enforces that on the computer, on every pull request and again before publishing.

## Use it

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m http.server 8000 -p HTTP/1.1 -d site   then open http://localhost:8000
    .venv\Scripts\python -m pytest                                all tests, in Chrome
    .venv\Scripts\python update.py                                rebuild from new records

| Where | What |
|---|---|
| `site/` | The website, exactly as published. No build step, nothing loaded from elsewhere except the visitor counter |
| `site/settings.js` | Names, links and accounts |
| `pipeline/export.py` | Turns raw records into totals. The only file that reads raw records; runs beside them |
| `pipeline/build.py` | Turns totals into the site's files |
| `pipeline/changes.py` | Decides which changes need a reason |
| `pipeline/checks.py` | Stops anything that should not be public |
| `data/` | City outlines, written notes, and the date each source was collected |
| `history/` | Every quarter's figures |
| `docs/` | [Quarterly update](docs/quarterly-update.md), [publishing](docs/publishing.md), [corrections](docs/corrections-form.md) |

Three.js (MIT) and the Gabarito font (OFL) are in `site/vendor/` with their licenses. City outlines: Overture Maps, © OpenStreetMap contributors and others.
