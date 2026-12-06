export function selectedView(cities, search) {
  const params = new URLSearchParams(search);
  const city = Object.hasOwn(cities, params.get('city')) ? params.get('city') : 'vancouver';
  const records = cities[city].records;
  return { city, view: records.find(r => r.id === params.get('view')) || records.find(r => r.id === cities[city].default) || records[0] };
}

export function localGrid(latitude) {
  const xMetres = 111195 * Math.cos(latitude * Math.PI / 180);
  const yMetres = 111195;
  return ([x, y]) => [x * xMetres, y * yMetres];
}

export function bounds(rings) {
  let west = Infinity, south = Infinity, east = -Infinity, north = -Infinity;
  for (const ring of rings) for (const [x, y] of ring) {
    west = Math.min(west, x); east = Math.max(east, x);
    south = Math.min(south, y); north = Math.max(north, y);
  }
  return [west, south, east, north];
}

export function dimensions(record) {
  const [west, south, east, north] = bounds(record.rings);
  const project = localGrid((south+north)/2);
  const [originX, originY] = project([west, south]);
  const [x, y] = project([east, north]);
  let twiceArea = 0;
  for (const ring of record.rings) {
    const pts = ring.map(project).map(([x,y]) => [x-originX,y-originY]);
    for (let i=1; i<pts.length; i++) {
      twiceArea += pts[i-1][0]*pts[i][1]-pts[i][0]*pts[i-1][1];
    }
  }
  return { area:Math.abs(twiceArea)/2e6, eastWest:(x-originX)/1000, northSouth:(y-originY)/1000 };
}

export function camera(extent, width, height, margin, orientation=0) {
  const [w,s,e,n] = extent;
  const grid = localGrid((s+n)/2);
  const [x0,y0] = grid([(w+e)/2,(s+n)/2]);
  const [x1,y1] = grid([w,s]), [x2,y2] = grid([e,n]);
  const angle = -orientation * Math.PI/180;
  const cos = Math.cos(angle), sin = Math.sin(angle);
  const rotatedWidth = Math.abs((x2-x1)*cos) + Math.abs((y2-y1)*sin);
  const rotatedHeight = Math.abs((x2-x1)*sin) + Math.abs((y2-y1)*cos);
  const pixelsPerMetre = Math.min((width-2*margin)/rotatedWidth,(height-2*margin)/rotatedHeight);
  return {pixelsPerMetre, project(point) {
    const [x,y] = grid(point);
    const dx = x-x0, dy = y0-y;
    return [width/2+(dx*cos-dy*sin)*pixelsPerMetre, height/2+(dx*sin+dy*cos)*pixelsPerMetre];
  }};
}

export function findTip(record, city) {
  const known = city.tip_near?.[record.name];
  if (!known) return null;
  const project = localGrid(known[1]);
  const [x,y] = project(known);
  let min = 35, point = null;
  for (const coordinate of record.rings[0]) {
    const [cx,cy] = project(coordinate);
    const gap = Math.hypot(cx-x,cy-y);
    if (gap < min) { min=gap; point=coordinate; }
  }
  return point;
}

export function viewURL(url, city, id) {
  const next = new URL(url);
  next.hash = 'views';
  for (const key of ['embed','scene','floors','distance']) next.searchParams.delete(key);
  next.searchParams.set('city',city);
  next.searchParams.set('view',id);
  return next;
}
