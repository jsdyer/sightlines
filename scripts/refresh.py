"""Retrieve and validate the municipal footprints and generalized map context."""
import datetime as dt
import json
import math
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT/'web/data/views.json'
VAN = 'https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/'
HRM = 'https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/View_Planes/FeatureServer/0'
WATER = 'https://nsgiwa.novascotia.ca/arcgis/rest/services/BASE/BASE_NSTDB_10k_Water_UT83/MapServer/8'
OTTAWA = 'https://maps.ottawa.ca/arcgis/rest/services/OfficialPlan/MapServer/'
ONTARIO_WATER = 'https://ws.lioservices.lrc.gov.on.ca/arcgis2/rest/services/LIO_OPEN_DATA/LIO_Open01/MapServer/25'


def fetch(url, *, timeout=100, **params):
    if params:
        url += '?' + urlencode(params)
    with urlopen(Request(url, headers={'User-Agent': 'CoolCode-Sightlines/1.0 (+https://coolcode.ca/sightlines/)'}), timeout=timeout) as response:
        result = json.load(response)
    if 'error' in result:
        raise ValueError(f'{urlsplit(url).hostname} returned {result["error"]}')
    return result


def van_rows(layer):
    url = VAN + layer + '/records'
    page = fetch(url, limit=100)
    rows = list(page['results'])
    while len(rows) < page['total_count']:
        more = fetch(url, limit=100, offset=len(rows))['results']
        if not more:
            raise ValueError('Incomplete Vancouver response')
        rows.extend(more)
    return rows


def arcgis_features(layer, fields):
    url = layer + '/query'
    result = fetch(url, where='1=1', outFields=fields, outSR=4326, f='geojson')
    expected = fetch(url, where='1=1', returnCountOnly='true', f='json')['count']
    if not expected or len(result['features']) != expected or result.get('exceededTransferLimit'):
        raise ValueError(f'Empty or incomplete ArcGIS layer: {layer}')
    return result['features']


def rounded(points):
    return [[round(x, 6), round(y, 6)] for x, y in points]


def rings(geometry):
    if geometry['type'] == 'Polygon':
        return geometry['coordinates']
    if geometry['type'] == 'MultiPolygon':
        return [ring for polygon in geometry['coordinates'] for ring in polygon]
    raise ValueError('Expected polygon geometry')


def simplify(line, tolerance=0.000085):
    """Douglas–Peucker in degrees on the contextual shoreline only."""
    if len(line) < 3:
        return line
    a, b = line[0], line[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    norm = dx*dx + dy*dy
    def distance(p):
        t = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy)/norm)) if norm else 0
        return math.hypot(p[0] - a[0] - t*dx, p[1] - a[1] - t*dy)
    index = max(range(1, len(line)-1), key=lambda i: distance(line[i]))
    if distance(line[index]) <= tolerance:
        return [a, b]
    return simplify(line[:index+1], tolerance)[:-1] + simplify(line[index:], tolerance)


def clip(ring, bounds):
    """Clip contextual hydrography to the atlas extent. View footprints are never clipped."""
    for axis, bound, sign in [(0,bounds[0],1),(0,bounds[2],-1),(1,bounds[1],1),(1,bounds[3],-1)]:
        if not ring:
            break
        out = []
        prev = ring[-1]
        for point in ring:
            a, b = (prev[axis]-bound)*sign, (point[axis]-bound)*sign
            if (a < 0) != (b < 0):
                t = a/(a-b)
                out.append([prev[k] + t*(point[k]-prev[k]) for k in range(2)])
            if b >= 0:
                out.append(point)
            prev = point
        ring = out
    return rounded(ring) if len(ring) >= 3 else []


def vancouver(city):
    rows = van_rows('view-cones')
    records = []
    for row in rows:
        ref = row['url']
        if urlsplit(ref).netloc != 'vancouver.ca' or urlsplit(ref).scheme != 'https':
            raise ValueError('Review the new Vancouver record URL')
        ring_set = [rounded(r) for r in rings(row['geom']['geometry'])]
        records.append(dict(id=row['view_number'], name=row['view_cone_name'], description=row['description'],
                            url=ref, rings=ring_set))
    # The municipal shoreline follows the city's west side. Connect its two
    # far eastern ends outside the displayed area to create the land mask.
    shoreline = sorted((r['geom']['geometry']['coordinates'] for r in van_rows('shoreline-2002')),
                       key=len, reverse=True)[0]
    if not (-123.04 < shoreline[0][0] < -123.00 and 49.28 < shoreline[0][1] < 49.31
            and shoreline[-1][1] < 49.22):
        raise ValueError('Review the 2002 shoreline endpoints before changing the land mask')
    mask = simplify(shoreline) + [[-122.97,shoreline[-1][1]],[-122.97,shoreline[0][1]]]
    areas = [rounded(simplify(ring)) for row in van_rows('local-area-boundary') for ring in rings(row['geom']['geometry'])]
    return dict(city, records=sorted(records, key=lambda v:(v['name'], v['id'])), base='land',
                coast=[clip(mask, city['bounds'])], areas=areas)


def halifax(city):
    records = []
    groups = {'HFX':'Halifax Citadel', 'DART':'Dartmouth Common'}
    for feature in arcgis_features(HRM, 'VP_NAME,SDATE'):
        prop = feature['properties']
        key = prop['VP_NAME']
        prefix, number = re.fullmatch(r'(HFX|DART)_VP(\d+)',key).groups()
        source_date = dt.datetime.fromtimestamp(prop['SDATE']/1000, dt.timezone.utc).date().isoformat() if prop.get('SDATE') is not None else ''
        records.append(dict(id=key, name=groups[prefix], description=f'{groups[prefix]} view plane {int(number)}.',
                            url=HRM+'/query?'+urlencode(dict(where=f"VP_NAME='{key}'",outFields='*',f='pjson')),
                            date=source_date, rings=[rounded(r) for r in rings(feature['geometry'])]))
    extent = ','.join(map(str,city['bounds']))
    water = fetch(WATER+'/query', where="FEAT_CODE='WACO40'", geometry=extent, geometryType='esriGeometryEnvelope',
                  inSR=4326, outSR=4326, spatialRel='esriSpatialRelIntersects', maxAllowableOffset='0.00008',
                  geometryPrecision=6, outFields='FEAT_CODE', f='geojson')
    if water.get('exceededTransferLimit'):
        raise ValueError('Incomplete coastal-water response')
    coast = [ring for f in water['features'] for r in rings(f['geometry']) if (ring:=clip(r,city['bounds']))]
    if not coast:
        raise ValueError('No coastal water in the map extent')
    return dict(city, records=sorted(records,key=lambda r:(r['name'],int(r['id'].split('VP')[1]))),
                base='water', coast=coast, areas=[])


def ottawa_record_url(layer, oid):
    return OTTAWA + layer + '/query?' + urlencode(dict(where=f'OBJECTID={oid}', outFields='*', f='pjson'))


def ottawa_context(bounds, retrieved):
    try:
        water = fetch(ONTARIO_WATER+'/query', timeout=20, where='1=1', geometry=','.join(map(str,bounds)),
                      geometryType='esriGeometryEnvelope', inSR=4326, outSR=4326, spatialRel='esriSpatialRelIntersects',
                      maxAllowableOffset='0.00006', geometryPrecision=6, outFields='OBJECTID', f='geojson')
        features = sorted(water['features'], key=lambda feature: feature['properties']['OBJECTID'])
        coast = [ring for feature in features for source_ring in rings(feature['geometry'])
                 if (ring:=clip(source_ring,bounds))]
        if water.get('exceededTransferLimit') or not coast:
            raise ValueError('Empty or incomplete Ottawa water context')
        return coast, retrieved
    except (OSError, ValueError, KeyError):
        previous = json.loads(SNAPSHOT.read_text()) if SNAPSHOT.exists() else {}
        city = previous.get('cities', {}).get('ottawa', {})
        if city.get('bounds') != bounds or not city.get('coast'):
            raise
        context_date = city.get('context_retrieved', previous['retrieved'])
        print(f'Ontario Hydro Network unavailable. Kept the Ottawa map context retrieved {context_date}.')
        return city['coast'], context_date


def ottawa(city, retrieved):
    points = arcgis_features(OTTAWA+'15', 'KEYVIEW_NO,LOCATION,DESCR_EN,ANNEX_EN')
    keypoints = {}
    beechwood_origins = []
    for point in points:
        props = point['properties']
        x, y = point['geometry']['coordinates'][:2]
        if props['DESCR_EN'] == 'Keypoint View':
            keypoints[round(x, 5), round(y, 5)] = (props['KEYVIEW_NO'].strip(), props['LOCATION'], x, y)
        if props['ANNEX_EN'] == '12' and props['KEYVIEW_NO'] in {'1', '2'}:
            beechwood_origins.append([props['DESCR_EN'], round(x, 6), round(y, 6)])
    if len(beechwood_origins) != 2:
        raise ValueError('Review the published Beechwood viewpoints')

    records = []
    for feature in arcgis_features(OTTAWA+'17', 'OBJECTID'):
        oid = feature['properties']['OBJECTID']
        polygons = rings(feature['geometry'])
        vertices = {(round(x, 5), round(y, 5)) for ring in polygons for x, y in ring}
        record = dict(id=f'C6A-GIS-{oid}', name=f'Central Area key view {oid}', label=f'GIS record {oid}',
                      description='Key-view footprint from Ottawa’s Official Plan, Schedule C6-A.',
                      url=ottawa_record_url('17', oid), rings=[rounded(ring) for ring in polygons])
        # An exact GIS vertex match identifies the viewpoint without guessing from a cone's direction.
        matches = vertices & keypoints.keys()
        if len(matches) == 1:
            number, location, x, y = keypoints[matches.pop()]
            name = city['view_names'].get(number, location)
            record.update(id=f'C6A-{number}', name=name, label=f'Key viewpoint {number}',
                          description=location.rstrip('.') + '. The City maps this key view under Schedule C6-A.',
                          origins=[[name, round(x, 6), round(y, 6)]])
        records.append(record)

    for feature in arcgis_features(OTTAWA+'25', 'OBJECTID'):
        oid = feature['properties']['OBJECTID']
        records.append(dict(id=f'BEECHWOOD-{oid}', name='Beechwood Cemetery', label='Beechwood viewshed',
                            description='Trace the protected view toward the Parliament Buildings from the Tommy Douglas Memorial and Poet’s Hill.',
                            origins=sorted(beechwood_origins), url=ottawa_record_url('25', oid),
                            rings=[rounded(ring) for ring in rings(feature['geometry'])]))

    coast, context_date = ottawa_context(city['bounds'], retrieved)
    return dict(city, records=records, base='water', coast=coast, areas=[], context_retrieved=context_date)


def validate(city):
    rows = city['records']
    ids = {r['id'] for r in rows}
    if len(ids) != len(rows) or city['default'] not in ids:
        raise ValueError('Review missing or duplicate view identifiers')
    xmin, ymin, xmax, ymax = city['bounds']
    for record in rows:
        if not record['rings']:
            raise ValueError('No view footprint')
        for ring in record['rings']:
            if len(ring)<4 or ring[0] != ring[-1] or not all(xmin<=x<=xmax and ymin<=y<=ymax for x,y in ring):
                raise ValueError(f'Review geometry or map extent for {record["id"]}')
        if not all(name and xmin<=x<=xmax and ymin<=y<=ymax for name,x,y in record.get('origins', [])):
            raise ValueError(f'Review the viewpoint for {record["id"]}')


def main():
    cfg = json.loads((ROOT/'data/config.json').read_text())
    retrieved = dt.datetime.now(dt.timezone.utc).date().isoformat()
    with ThreadPoolExecutor(max_workers=len(cfg)) as pool:
        futures = {
            'vancouver': pool.submit(vancouver, cfg['vancouver']),
            'ottawa': pool.submit(ottawa, cfg['ottawa'], retrieved),
            'halifax': pool.submit(halifax, cfg['halifax']),
        }
        cities = {key:future.result() for key,future in futures.items()}
    for city in cities.values():
        validate(city)
    snapshot = dict(retrieved=retrieved,cities=cities)
    temp = SNAPSHOT.with_suffix('.tmp')
    temp.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(',',':'))+'\n')
    temp.replace(SNAPSHOT)
    print(' / '.join(f'{c["city"]}: {len(c["records"])}' for c in cities.values()))


if __name__ == '__main__':
    main()
