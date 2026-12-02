import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {bounds,camera,dimensions,findTip,selectedView,viewURL} from '../web/model.mjs';
const {cities}=JSON.parse(readFileSync(new URL('../web/data/views.json',import.meta.url)));
test('links resolve to the municipality and a real view, with safe unknown fallbacks',()=>{
  assert.equal(selectedView(cities,'?city=halifax&view=DART_VP5').view.name,'Dartmouth Common');
  assert.equal(selectedView(cities,'?city=constructor&view=missing').view.id,cities.vancouver.default);
  const extra={id:'APPENDED',name:'New public view'};
  const expanded={...cities,halifax:{...cities.halifax,records:[...cities.halifax.records,extra]}};
  assert.equal(selectedView(expanded,'?city=halifax&view=APPENDED').view,extra);
  assert.equal(viewURL('https://coolcode.ca/sightlines/?extra=z','halifax','HFX_VP1').searchParams.get('extra'),'z');
});
test('planar dimensions and north-up mapping',()=>{
  const record={rings:[[[0,0],[.01,0],[.01,.01],[0,.01],[0,0]]]};
  assert.deepEqual(bounds(record.rings),[0,0,.01,.01]);
  const sizes=dimensions(record);
  assert.ok(Math.abs(sizes.area-1.236)<.002);
  assert.ok(Math.abs(sizes.northSouth-1.112)<.001);
  const cam=camera([0,0,.01,.01],400,280,20);
  assert.ok(cam.project([0,.01])[1]<cam.project([0,0])[1]);
  assert.ok(cam.project([.01,0])[0]>cam.project([0,0])[0]);
});
test('each footprint has a positive measured area; a tip needs a verified near match',()=>{
  for(const city of Object.values(cities)) for(const record of city.records) assert.ok(dimensions(record).area>0);
  const b1=cities.vancouver.records.find(x=>x.id==='B1');
  assert.ok(findTip(b1,cities.vancouver));
  assert.equal(findTip(b1,{tip_near:{[b1.name]:[0,0]}}),null);
  assert.equal(findTip(cities.halifax.records[0],cities.halifax),null);
});
