import test from 'node:test';
import assert from 'node:assert/strict';
import {scenes,block,sightline,readScene,position} from '../web/skyline-model.mjs';

test('a touching roof blocks the rising line at the near edge',()=>{
  const p=sightline('vancouver',{floors:29,distance:500});
  assert.equal(p.limit,87);
  assert.equal(p.hit,460);
  assert.equal(p.gap,0);
  assert.equal(p.best,28);
});
test('a falling ray can enter through the roof before the far edge',()=>{
  const p=sightline('halifax',{floors:32,distance:360});
  assert.equal(p.edge,400);
  assert.ok(p.hit>320 && p.hit<400);
  assert.equal(p.best,31);
});
test('best fit clears the line and the next whole floor intersects it in every scenario',()=>{
  for(const city of Object.keys(scenes)) for(let distance=block.near;distance<=block.far;distance+=block.step){
    const {best}=sightline(city,{distance,floors:1});
    assert.ok(best>=1 && best<=block.max);
    assert.equal(sightline(city,{distance,floors:best}).hit,null);
    if(best<block.max)assert.notEqual(sightline(city,{distance,floors:best+1}).hit,null);
  }
});
test('drag and URL controls clamp, snap and restore safely',()=>{
  assert.deepEqual(position(1000,257),{floors:60,distance:260});
  assert.deepEqual(readScene('?scene=ottawa&floors=5&distance=400'),{city:'ottawa',floors:5,distance:400});
  assert.deepEqual(readScene('?scene=__proto__&floors=NaN&distance=1'),{city:'vancouver',floors:19,distance:150});
});

test('signed angles recover the slope and line height without rounding the floor test',()=>{
  for(const [city,degrees] of Object.entries({vancouver:8.53,ottawa:3.89,halifax:-5.88})){
    const p=sightline(city,scenes[city]);
    assert.equal(Number(p.angle.toFixed(2)),degrees);
    const tangent=Math.tan(p.angle*Math.PI/180);
    assert.ok(Math.abs(tangent-p.slope)<1e-12);
    assert.ok(Math.abs(scenes[city].eye+tangent*p.edge-p.limit)<1e-10);
  }
});
