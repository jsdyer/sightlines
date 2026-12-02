# Sightlines

[Open Sightlines](https://coolcode.ca/sightlines/) or [browse the protected view index](https://coolcode.ca/sightlines/results/). Trace a published Vancouver view cone or a Halifax Regional Municipality view plane on a rotatable map that opens north-up. The interactive application works against a checked-in geographic snapshot.

<!-- coolcode:guide -->
Choose a city and a named or numbered view. Fit the selected footprint, rotate the map to any cardinal direction, switch off neighbouring outlines, or open the municipality’s source for the selected record. Vancouver records describe the view’s distant subject. Halifax records identify numbered planes at the Citadel and Dartmouth Common. Each result has a shareable URL and approximate horizontal area and span.
<!-- /coolcode:guide -->

## Data and interpretation

- The [City of Vancouver view-cone dataset](https://opendata.vancouver.ca/explore/dataset/view-cones/) supplies record identifiers, names, descriptions, links and polygons. The contextual [shoreline](https://opendata.vancouver.ca/explore/dataset/shoreline-2002/) was digitized from 2002 imagery. Local-area outlines and shoreline use the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
- [HRM’s View Planes](https://data-hrm.hub.arcgis.com/datasets/2d6aaec8751c4a83841679288f3757bb_0/explore) include the Halifax Citadel and Dartmouth Common groups. Their source-date field is distinct from the retrieval date. Contains information licensed under the [Open Government Licence – Halifax](https://data-hrm.hub.arcgis.com/pages/open-data-licence).
- The Province of Nova Scotia provides coastal-water polygons from the [Nova Scotia Topographic DataBase](https://data.novascotia.ca/d/h8jb-hzrm) under the [Nova Scotia Open Government Licence](https://novascotia.ca/opendata/licence.asp).
- Display uses a local equirectangular projection. Context shorelines are generalized and trimmed to a city envelope. Source view vertices are rounded to six decimal places. Areas are projected horizontal areas; spans measure the north–south extent. Mapped tips are shown only when a previously reviewed Vancouver origin is within 35 metres of a published vertex. No origin is inferred from Halifax’s shoreline-clipped polygons. Building heights and visibility from individual properties require municipal guidance.
- All map data loads from this project. City, view and display selections are processed locally; the selected city and view are shareable as URL parameters. Following a source link opens the publisher’s website.

## Expand or customize

Edit city labels, the initial view, map extent or reviewed Vancouver tip coordinates in `data/config.json`. Both municipal layers are imported in full. A new record automatically appears in the selector and matching city guide. New municipal groups require a reviewed mapping in `scripts/refresh.py` and `scripts/guides.py`. If a boundary extends beyond the configured context envelope, review and expand the envelope before publishing. To publish another snapshot, run:

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

Review the diff in `web/data/views.json`, including changes in source IDs, dates, geometry and counts. The refresh writes the replacement only after all sources validate. Commit the reviewed snapshot and code to `main`. The Pages workflow tests and builds offline and deploys `dist/`. Source layers change irregularly and refresh is on demand. To preview, run `python3 -m http.server -d dist 8000`.
