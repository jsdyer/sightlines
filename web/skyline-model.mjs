// Fictional side views. The drawn elevation uses a different scale from distance.
export const scenes = {
  vancouver:{city:'Vancouver', target:'Mountain peak', eye:18, top:168, floors:19, distance:500},
  ottawa:{city:'Ottawa', target:'Clock face', eye:38, top:106, floors:28, distance:580},
  halifax:{city:'Halifax', target:'Ship’s mast', eye:135, top:32, floors:23, distance:360},
};
export const block = {width:80, floor:3, max:60, near:150, far:850, step:10, span:1000};
const clamp = (x,min,max) => Math.min(max,Math.max(min,x));
export function position(floors,distance) {
  return {floors:clamp(Math.round(floors),1,block.max),
    distance:clamp(Math.round(distance/block.step)*block.step,block.near,block.far)};
}
export function readScene(search) {
  const p = new URLSearchParams(search);
  const city = Object.hasOwn(scenes,p.get('scene')) ? p.get('scene') : 'vancouver';
  const value = k => /^\d{1,4}$/.test(p.get(k)) ? Number(p.get(k)) : scenes[city][k];
  return {city,...position(value('floors'),value('distance'))};
}
export function sightline(city,{floors,distance}) {
  const {eye,top} = scenes[city];
  // A horizontal roof must clear both edges. On a falling line the far edge controls.
  const edge = distance + (top >= eye ? -1 : 1) * block.width/2;
  const rise = eye*block.span + (top-eye)*edge;
  const roof = floors*block.floor;
  const gap = (rise-roof*block.span)/block.span;
  const best = Math.min(block.max,Math.ceil(rise/(block.span*block.floor))-1);
  const hit = gap>0 ? null : top < eye && roof < eye+(top-eye)*(distance-block.width/2)/block.span
    ? (roof-eye)*block.span/(top-eye) : distance-block.width/2;
  // Compute the angle for display only. The exact ratio decides roof contact.
  const delta = top-eye;
  const slope = delta/block.span;
  const angle = Math.atan2(delta,block.span)*180/Math.PI;
  return {roof,edge,limit:rise/block.span,gap,best,hit,delta,slope,angle};
}
