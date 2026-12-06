import { bounds, camera, dimensions, findTip, selectedView, viewURL } from './model.mjs';

const byId = id => document.getElementById(id);
const ns = 'http://www.w3.org/2000/svg';
const chart = byId('map');
const cityInput = byId('city'), viewInput = byId('view');
const extent = byId('extent'), others = byId('others'), orientation = byId('orientation');
let snapshot, current, fit = false;
function element(name, attrs, content) {
  const el = document.createElementNS(ns, name);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  if (content !== undefined) el.textContent = content;
  return el;
}
function draw() {
  const city = snapshot.cities[current.city], record = current.view;
  const width = Math.max(270, chart.clientWidth), height = Math.max(255,chart.clientHeight);
  const all = city.records.flatMap(r => r.rings);
  const angle = Number(orientation.value);
  const topDirection = orientation.selectedOptions[0].textContent;
  byId('north-arrow').style.transform = 'rotate('+(-angle)+'deg)';
  const cam = camera(bounds(fit ? record.rings : all), width, height, Math.min(width*.125,48), angle);
  const xy = p => cam.project(p).map(v=>v.toFixed(2)).join(' ');
  function path(rings) {
    return rings.map(r=>r.map((p,i)=>(i?'L':'M')+xy(p)).join('')+'Z').join('');
  }
  const subject = record.name+' '+record.id;
  const [west,south,east,north]=city.bounds;
  const boundary=path([[[west,north],[east,north],[east,south],[west,south]]]);
  const nodes = [
    element('title',{id:'map-title'},subject+' protected footprint'),
    element('desc',{id:'map-desc'},topDirection+' is up. The selected polygon is drawn in amber. The measurements and municipal source follow the map.'),
    element('rect',{width,height,class:'beyond'}),
    element('path',{d:boundary,class:city.base==='land'?'water':'ground'}),
    element('path',{d:path(city.coast),class:city.base==='land'?'land-shape':'water-shape','fill-rule':'evenodd'})
  ];
  // Bound neighbourhood outlines to Vancouver land at the historical shoreline.
  if (city.areas.length) {
    const clip = element('clipPath',{id:'land-mask'});
    clip.append(element('path',{d:path(city.coast)}));
    nodes.push(clip,element('path',{d:path(city.areas),class:'areas','clip-path':'url(#land-mask)'}));
  }
  const overlay=element('defs',{});
  const pattern=element('pattern',{id:'grid',width:38,height:38,patternUnits:'userSpaceOnUse'});
  pattern.append(element('path',{d:'M38 0H0V38',class:'grid-line'}));overlay.append(pattern);
  const hatch=element('pattern',{id:'hatch',width:7,height:7,patternUnits:'userSpaceOnUse',patternTransform:'rotate(28)'});
  hatch.append(element('path',{d:'M0 0V7',class:'hatch-line'}));overlay.append(hatch);
  nodes.push(overlay,element('rect',{width,height,fill:'url(#grid)'}));
  if (others.checked) {
    for (const row of city.records) if (row!==record) {
      const shape=element('path',{d:path(row.rings),class:'ghost','data-id':row.id,'fill-rule':'evenodd'});
      shape.append(element('title',{},row.name+' · '+row.id));nodes.push(shape);
    }
  }
  const d=path(record.rings);
  nodes.push(element('path',{d,class:'active','fill-rule':'evenodd'}),element('path',{d,fill:'url(#hatch)','fill-rule':'evenodd','pointer-events':'none'}));
  const placedLabels=[];
  for(const [name,x,y] of city.labels){
    const [px,py]=cam.project([x,y]);
    const halfWidth=name.length*3.4;
    if (px<halfWidth || px>width-halfWidth || py<35 || py>height-38) continue;
    if (placedLabels.some(([left,top,radius])=>Math.abs(px-left)<halfWidth+radius+4 && Math.abs(py-top)<15)) continue;
    placedLabels.push([px,py,halfWidth]);
    nodes.push(element('text',{x:px,y:py,class:'map-label'},name));
  }
  const tip=findTip(record,city);
  const origins=record.origins ?? (tip ? [[record.name,...tip]] : []);
  byId('origin-legend').hidden=!origins.length;
  for (const [name,x,y] of origins) {
    const [cx,cy]=cam.project([x,y]);
    const marker=element('g',{class:'view-origin'});
    marker.append(element('title',{},name), element('circle',{cx,cy,r:8,class:'tip-ring'}),
      element('circle',{cx,cy,r:3,class:'tip'}));
    nodes.push(marker);
  }
  if (origins.length) {
    nodes[1].textContent+=' Viewing '+(origins.length===1?'point':'points')+' marked: '+origins.map(([name])=>name).join(', ')+'.';
  }
  const span = [100,200,500,1000,2000,5000,10000].filter(n=>n*cam.pixelsPerMetre<=width*.23).pop() || 50;
  const scaleWidth = span*cam.pixelsPerMetre;
  const sx = 18, sy = height-17;
  nodes.push(element('path',{d:'M'+sx+' '+(sy-5)+'v5h'+scaleWidth+'v-5',class:'scale-line'}),
    element('text',{x:sx,y:sy-10,class:'scale-label'},span>=1000?(span/1000)+' km':span+' m'));
  chart.setAttribute('viewBox','0 0 '+width+' '+height);
  chart.replaceChildren(...nodes);
}
function render(updateSelect=true) {
  const city=snapshot.cities[current.city], record=current.view;
  cityInput.value=current.city;
  if(updateSelect) viewInput.replaceChildren(...city.records.map(r=>new Option(r.name+(r.label?'':' · '+r.id),r.id)));
  viewInput.value=record.id;
  const m=dimensions(record);
  byId('reference').textContent=record.label ?? (current.city==='vancouver'?'View cone':'View plane')+' / '+record.id;
  byId('name').textContent=record.name;
  byId('subject').textContent=current.city!=='halifax'?record.description:
    record.description+' The municipality maps this protected view across part of the Halifax Regional Centre.';
  byId('area').textContent=m.area.toLocaleString('en-CA',{maximumFractionDigits:3})+' km²';
  byId('span').textContent=m.northSouth.toLocaleString('en-CA',{maximumFractionDigits:2})+' km';
  byId('source').href=record.url;byId('source').hidden=false;
  byId('source').textContent=current.city==='vancouver'?'City viewpoint guide →':'Municipal record (JSON) →';
  byId('policy').href=city.policy;byId('policy').hidden=false;
  byId('policy').textContent=current.city==='ottawa'?'Official Plan map (PDF)':'Municipal planning guidance';
  byId('permalink').href=viewURL(location.href,current.city,record.id);byId('permalink').hidden=false;
  byId('status').textContent=city.records.length+' mapped '+city.name.toLowerCase()+' · '+city.publisher+' · Retrieved '+snapshot.retrieved+(record.date?' · Municipal record dated '+record.date:'');
  extent.setAttribute('aria-pressed',String(fit));
  extent.textContent=fit?'Show city overview':'Fit selected view';
  draw();
}
function select(city, id) {
  const url=viewURL(location.href,city,id);
  current=selectedView(snapshot.cities,url.search);
  history.replaceState(null,'',url);
  render();
}
async function start() {
  const response=await fetch(new URL('./data/views.json',import.meta.url));
  if(!response.ok)throw new Error('Missing snapshot');
  snapshot=await response.json();
  cityInput.replaceChildren(...Object.entries(snapshot.cities).map(([id,city])=>new Option(city.city,id)));
  current=selectedView(snapshot.cities,location.search);
  render();
  new ResizeObserver(draw).observe(chart);
  cityInput.addEventListener('change',()=>{fit=false;select(cityInput.value,snapshot.cities[cityInput.value].default);});
  viewInput.addEventListener('change',()=>select(current.city,viewInput.value));
  for(const [id,delta] of [['next',1],['prev',-1]]) byId(id).addEventListener('click',()=>{
    const rows=snapshot.cities[current.city].records;
    select(current.city,rows[(rows.indexOf(current.view)+delta+rows.length)%rows.length].id);
  });
  others.addEventListener('change',draw);
  orientation.addEventListener('change',draw);
  extent.addEventListener('click',()=>{fit=!fit;render(false);});
  chart.addEventListener('click',event=>{
    const shape=event.target.closest('[data-id]');
    if(shape)select(current.city,shape.dataset.id);
  });
}
if (!document.documentElement.classList.contains('embedded')) start().catch(()=>{byId('status').textContent='The map could not load. Open the view index below for the municipal records.';});
