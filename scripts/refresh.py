"""Retrieve both municipal layers and generalized map context. Build and validate before replacing the snapshot."""
import datetime as dt
import json
import math
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
VAN = 'https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/'
HRM = 'https://services2.arcgis.com/11XBiaBYA9Ep0yNJ/arcgis/rest/services/View_Planes/FeatureServer/0'
WATER = 'https://nsgiwa.novascotia.ca/arcgis/rest/services/BASE/BASE_NSTDB_10k_Water_UT83/MapServer/8'


def fetch(url, **params):
    if params:
        url += '?' + urlencode(params)
    with urlopen(Request(url, headers={'User-Agent': 'CoolCode-Sightlines/1.0 (+https://coolcode.ca/sightlines/)'}), timeout=100) as response:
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
    query = dict(where='1=1', outFields='VP_NAME,SDATE', outSR=4326, f='geojson')
    features = fetch(HRM+'/query', **query)
    expected = fetch(HRM+'/query', where='1=1', returnCountOnly='true', f='json')['count']
    if len(features['features']) != expected or features.get('exceededTransferLimit'):
        raise ValueError('Incomplete Halifax view plane response')
    records = []
    groups = {'HFX':'Halifax Citadel', 'DART':'Dartmouth Common'}
    for feature in features['features']:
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


def main():
    cfg = json.loads((ROOT/'data/config.json').read_text())
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = {key:pool.submit(f,cfg[key]) for key,f in [('vancouver',vancouver),('halifax',halifax)]}
        cities = {key:future.result() for key,future in futures.items()}
    for city in cities.values():
        validate(city)
    snapshot = dict(retrieved=dt.datetime.now(dt.timezone.utc).date().isoformat(),cities=cities)
    target = ROOT/'web/data/views.json'
    temp = target.with_suffix('.tmp')
    temp.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(',',':'))+'\n')
    temp.replace(target)
    print(' / '.join(f'{c["city"]}: {len(c["records"])}' for c in cities.values()))


if __name__ == '__main__':
    main()
