# Sightlines

[Open Sightlines](https://coolcode.ca/sightlines/) or [browse the protected view index](https://coolcode.ca/sightlines/results/). Trace view cones in Vancouver, key views and a viewshed in Ottawa, or a view plane in Halifax Regional Municipality. The rotatable map opens north-up and uses a checked-in geographic snapshot.

<!-- coolcode:guide -->
Drag a tower up or sideways in three illustrated skylines. Try fitting the tallest whole floor below the line, then move the tower towards the ship in Halifax to see the opposite effect from Vancouver. Open **Show the trigonometry** to see the angle and work out which edge of the roof matters as you move it. These profiles use invented elevations and distances. For actual municipal footprints, choose a city and a named or numbered view. Fit the selected footprint, rotate the map to any cardinal direction, switch off neighbouring outlines, or open the municipality’s source for the selected record. See Vancouver’s view cones, Ottawa’s Parliament Hill views including the Beechwood Cemetery viewshed, and Halifax and Dartmouth’s numbered view planes. Each result has a shareable URL and approximate horizontal area and span.
<!-- /coolcode:guide -->

## Build a skyscraper

[Play the skyline simulator](https://coolcode.ca/sightlines/#play). Drag the orange roof, or use the floor and distance sliders with a keyboard. Try **Fit tallest tower** and add one floor. The dashed segment marks the part of the line beyond the obstruction. In the initial Vancouver example, the near edge is 460 m from the viewer. The line there is 87 m high, so a 29th floor would touch it. Twenty-eight floors fit. In the downhill Halifax example, the far edge controls instead.

[Try the right triangle](https://coolcode.ca/sightlines/#trig). In Vancouver, the line rises 150 m over 1,000 m. Its slope is 0.15 and its angle is about 8.53° above horizontal. Move the tower and watch the clearance change while the angle stays fixed. Switch to Halifax to see a negative angle. The calculation uses the full slope even when the displayed angle is rounded.

Each drawing is a fictional side elevation inspired by a city. Eye and landmark heights are relative to the tower base. The simulator interpolates between them and checks the lower edge of the line over an 80 m wide roof. Each floor is 3 m high. The background scenery has no effect on visibility. These dimensions are independent of the municipal polygons and cannot determine an allowable building height.

On the full page, changing a scenario updates the shareable URL with the scene, floors and distance. The compact V2 version at `?embed=1#play` skips the map download and leaves its URL unchanged. Neither mode stores drawings or needs a location lookup.

## Data and interpretation

- The [City of Vancouver view-cone dataset](https://opendata.vancouver.ca/explore/dataset/view-cones/) supplies record identifiers, names, descriptions, links and polygons. The contextual [shoreline](https://opendata.vancouver.ca/explore/dataset/shoreline-2002/) was digitized from 2002 imagery. Local-area outlines and shoreline use the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
- [HRM’s View Planes](https://data-hrm.hub.arcgis.com/datasets/2d6aaec8751c4a83841679288f3757bb_0/explore) include the Halifax Citadel and Dartmouth Common groups. Their source-date field is distinct from the retrieval date. Contains information licensed under the [Open Government Licence – Halifax](https://data-hrm.hub.arcgis.com/pages/open-data-licence).
- Ottawa’s [Official Plan Schedule C6-A](https://documents.ottawa.ca/sites/default/files/schedule_c6a_op_bil.pdf) supplies the [Central Area key views](https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/17), [key viewing points](https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/15) and [Beechwood viewshed](https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/25). A central Ottawa marker appears when a source viewpoint matches a footprint vertex to five decimal places. The two Beechwood markers come from the City’s mapped viewpoints. The linked plan also shows view sequences and height controls. Contains information licensed under the [Open Government Licence – City of Ottawa](https://ottawa.ca/en/city-hall/open-transparent-and-accountable-government/open-data/open-data-licence-version-20).
- The Province of Nova Scotia provides coastal-water polygons from the [Nova Scotia Topographic DataBase](https://data.novascotia.ca/d/h8jb-hzrm) under the [Nova Scotia Open Government Licence](https://novascotia.ca/opendata/licence.asp).
- Ottawa’s map includes generalized waterways from the [Ontario Hydro Network](https://data.ontario.ca/dataset/ontario-hydro-network-waterbody) under the [Open Government Licence – Ontario](https://www.ontario.ca/page/open-government-licence-ontario).
- The map uses the current names [Kìwekì Point](https://ncc-ccn.gc.ca/places/kiweki-point) and [Kichi Zībī Mīkan](https://ncc-ccn.gc.ca/business/renaming-process-kichi-zibi-mikan). The City’s GIS location descriptions use Nepean Point and Ottawa River Parkway.
- Display uses a local equirectangular projection. Context shorelines are generalized and trimmed to a city envelope. Source view vertices are rounded to six decimal places. Areas are projected horizontal areas; spans measure the north–south extent. Mapped tips are shown only when a previously reviewed Vancouver origin is within 35 metres of a published vertex. No origin is inferred from Halifax’s shoreline-clipped polygons. Building heights and visibility from individual properties require municipal guidance.
- All map data loads from this project. City, view and display selections are processed locally; the selected city and view are shareable as URL parameters. Following a source link opens the publisher’s website.

## Expand or customize

Edit the simulation presets and dimensions in `web/skyline-model.mjs`. Keep the range inputs, SVG scales and illustrated target positions in `web/index.html` and `web/skyline.mjs` aligned with any dimensional changes. Add matching artwork when adding a scene. The municipal map refresh is independent of these illustrations.

Edit city labels, the initial view, map extent, reviewed Vancouver tip coordinates or Ottawa viewpoint labels in `data/config.json`. The selected municipal polygon layers are imported in full. A new record automatically appears in the selector and matching city guide. New municipal groups require a reviewed mapping in `scripts/refresh.py` and `scripts/guides.py`. If a boundary extends beyond the configured context envelope, review and expand the envelope before publishing. To publish another snapshot, run:

```sh
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
```

Review the diff in `web/data/views.json`, including changes in source IDs, dates, geometry and counts. The refresh writes the replacement only after the municipal footprints validate. The Pages workflow checks the sources on the seventh of each month and can be run on demand with its `refresh` input set to `true`. A successful check records the UTC retrieval date in the snapshot and publishes it at `data/refresh.json`. Source editions can stay the same across multiple checks. If Ottawa’s water service is unavailable, the last water geometry for the same extent keeps its own retrieval date. Builds from `main` and pull requests use the saved data and run offline. To preview, run `python3 -m http.server -d dist 8000`.
