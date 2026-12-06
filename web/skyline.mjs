import {block, position, readScene, scenes, sightline} from './skyline-model.mjs?v=2';

const $ = id => document.getElementById(id);
const embedded = document.documentElement.classList.contains('embedded');
let state = readScene(location.search);
const svg = $('profile');
const scene = () => scenes[state.city];
const X = metres => 70 + metres * .61;
const Y = metres => 310 - metres * 1.3;
function attrs(id, values) {
  for (const [k,v] of Object.entries(values)) $(id).setAttribute(k,v);
}
function cityscape() {
  const skyline = $('back-city');
  skyline.replaceChildren();
  const heights = {
    vancouver:[58,84,35,49,105,61,72,34,53,87,42,51,67,53,33,62,41,20],
    ottawa:[30,41,53,22,46,35,18,45,57,28,19,14,26,39,12],
    halifax:[43,31,19,41,30,35,28,38,49,22,34,33,42,25],
  };
  for (const [i,h] of heights[state.city].entries()) {
    const tower = document.createElementNS(svg.namespaceURI,'rect');
    tower.setAttribute('x',98+i*30);
    tower.setAttribute('y',288-h);
    tower.setAttribute('width',22+(i%3)*4);
    tower.setAttribute('height',h);
    tower.setAttribute('fill',i%3===1?'#335856':'url(#windows)');
    skyline.append(tower);
  }
  for (const [id,show] of Object.entries({mountains:state.city==='vancouver',capital:state.city==='ottawa',
    coast:state.city==='halifax',ship:state.city==='halifax',boats:state.city!=='halifax'})) {
    $(id).style.display = show ? '' : 'none';
  }
  svg.dataset.city = state.city;
  for (const b of $('scenarios').children) b.setAttribute('aria-pressed',String(b.value===state.city));
  const {city,target} = scene();
  $('landmark').textContent = '◎ '+target;
  const link = $('city-map');
  link.textContent = 'Explore the '+city+' view map →';
  link.href = './?city='+state.city+'#views';
  if (embedded) link.target = '_top';
}
const metres = n => Number(Math.abs(n).toFixed(2))+' m';
const number = n => Number(n.toFixed(6)).toLocaleString('en-CA',{maximumFractionDigits:6}).replace('-','−');
function triangle(result) {
  const {eye,top,target,city}=scene();
  const {roof,edge,limit,gap,best,delta,slope,angle}=result;
  const rising=delta>=0, direction=rising?'above':'below';
  const degrees=number(Number(Math.abs(angle).toFixed(2)))+'°';
  const half=block.width/2;
  const side=rising?'near':'far';
  const scale=450/block.span;
  const x=m=>25+m*scale, y=m=>187-m*scale;
  const label=degrees+' '+direction+' horizontal';
  $('tri-angle').textContent=label;
  $('tri-to').textContent=target;
  $('tri-span').textContent=number(block.span)+' m horizontally';
  attrs('tri-from',{y:y(eye)-17});
  attrs('tri-to',{y:rising?y(top)-17:y(top)+22});
  attrs('tri-eye',{cy:y(eye)});
  attrs('tri-target',{cy:y(top)});
  attrs('tri-tower',{x:x(state.distance-half),y:y(roof),width:block.width*scale,height:roof*scale});
  attrs('tri-edge',{cx:x(edge),cy:y(limit)});
  const legs='M25 '+y(eye)+'H475V'+y(top);
  attrs('tri-area',{d:legs+'Z'});
  attrs('tri-legs',{d:legs});
  attrs('tri-ray',{d:'M25 '+y(eye)+'L475 '+y(top)});
  attrs('tri-square',{d:'M464 '+y(eye)+'v'+(rising?-11:11)+'h11'});
  const radians=angle*Math.PI/180, radius=43;
  attrs('tri-arc',{d:'M'+(25+radius)+' '+y(eye)+'A43 43 0 0 '+(rising?0:1)+' '+
    (25+radius*Math.cos(radians))+' '+(y(eye)-radius*Math.sin(radians))});
  $('tri-desc').textContent='From the viewer, the line runs '+label+' to the '+target.toLowerCase()+
    '. At the '+side+' edge, the line is '+number(limit)+' m above ground and the roof is '+roof+' m high.';
  for (const k of ['distance','floors']) {
    $('math-'+k).value=state[k];
    attrs('math-'+k,{'aria-valuetext':$(k).getAttribute('aria-valuetext')});
  }
  $('math-location').textContent=$('distance-label').textContent;
  $('math-height').textContent=$('height-label').textContent;
  $('assumptions').textContent='In the '+city+' example your eye is '+eye+' m above the site and the '+
    target.toLowerCase()+' is '+top+' m above it. The line '+(rising?'rises':'falls')+' '+metres(delta)+
    ' over '+number(block.span)+' m. '+(rising?'Looking up gives a positive angle.':'Looking down gives a negative angle.');
  $('angle-work').textContent='tan(θ) = ('+top+' − '+eye+') ÷ '+number(block.span)+' = '+number(slope)+
    '\nθ = arctan('+number(slope)+') ≈ '+number(Number(angle.toFixed(2)))+'°';
  $('edge-explanation').textContent='The angle stays the same as you move the tower. Because this line '+
    (rising?'rises':'falls')+', check the '+side+' edge, '+half+' m '+(rising?'before':'past')+
    ' the centre. Multiply that distance by the slope and add your eye height.';
  $('edge-work').textContent='Distance = '+state.distance+(rising?' − ':' + ')+half+' = '+edge+' m'+
    '\nLine height = '+eye+' + '+edge+' × ('+number(slope)+') = '+number(limit)+' m';
  $('roof-rule').textContent='Each floor adds '+block.floor+' m. A roof that touches the line blocks the view. Keep its height strictly below '+number(limit)+' m.';
  $('roof-work').textContent='Roof = '+state.floors+' × '+block.floor+' = '+roof+' m'+
    '\nClearance = '+number(limit)+' − '+roof+' = '+number(gap)+' m';
  $('math-result').textContent=(gap>0?'View clear. ':gap===0?'The roof touches the line. ':'View blocked. ')+
    'At this spot, '+best+' floors fit ('+best*block.floor+' m). Floor '+(best+1)+' reaches '+(best+1)*block.floor+' m.';
}
function draw() {
  const {distance,floors} = state;
  $('tower-link').href = './?'+new URLSearchParams({scene:state.city,floors,distance})+'#play';
  const {eye,top,target} = scene();
  const result = sightline(state.city,state);
  const {roof,gap,best,hit} = result;
  $('floors').value = floors;
  $('distance').value = distance;
  const height = floors+(floors===1?' floor':' floors')+' · '+roof+' m';
  $('height-label').textContent = height;
  $('distance-label').textContent = distance+' m';
  attrs('floors',{'aria-valuetext':height});
  attrs('distance',{'aria-valuetext':distance+' metres'});
  if ($('trig').open) triangle(result);
  const clear = gap>0;
  const perfect = clear && floors===best;
  $('verdict').dataset.result = clear ? 'clear':'blocked';
  $('visibility').textContent = perfect ? 'Perfect fit!' : clear ? 'View clear' : 'View blocked';
  $('clearance').textContent = perfect ? 'One more floor would block the view.' :
    clear ? metres(gap)+' of clearance. Try building higher.' :
    gap===0 ? 'The roof touches the line. Remove one floor.' :
    'The roof crosses the line by '+metres(gap)+'. Try lowering it.';
  $('profile-desc').textContent = height+', '+distance+' m from the viewer. '+target+'. '+$('visibility').textContent+'. '+$('clearance').textContent;
  attrs('lookout',{transform:'translate(0 '+Y(eye)+')'});
  attrs('eye',{cy:Y(eye)});
  for (const id of ['aim','centre']) attrs(id,{cy:Y(top)});
  attrs('building',{transform:'translate('+X(distance-block.width/2)+' '+Y(roof)+')'});
  for (const id of ['facade','shade']) attrs(id,{height:310-Y(roof)});
  attrs('roof-grip',{transform:'translate('+X(distance)+' '+Y(roof)+')'});
  const from='M70 '+Y(eye), to='L680 '+Y(top);
  const cross = hit===null ? '' : X(hit)+' '+Y(eye+(top-eye)*hit/block.span);
  attrs('halo',{d:from+to});
  attrs('visible',{d:from+(clear?to:'L'+cross)});
  attrs('blocked',{d:clear?'':'M'+cross+to});
  attrs('hit',clear ? {visibility:'hidden'} : {visibility:'visible',cx:X(hit),cy:Y(eye+(top-eye)*hit/block.span)});
}
function save() {
  if (embedded) return;
  const url = $('trig').open ? $('tower-link').href.replace('#play','#trig') : $('tower-link').href;
  if (url!==location.href) history.replaceState(null,'',url);
}
function change(floors,distance) {
  Object.assign(state,position(floors,distance));
  draw();
}
function reset(city) {
  const {floors,distance}=scenes[city];
  state={city,floors,distance};
  cityscape();
  draw();
  save();
}
for (const [id,item] of Object.entries(scenes)) {
  const b=document.createElement('button');
  b.type='button';
  b.textContent=item.city;
  b.value=id;
  b.onclick=()=>reset(id);
  $('scenarios').append(b);
}
$('fit-tower').onclick=()=>{change(sightline(state.city,state).best,state.distance);save();};
$('reset-tower').onclick=()=>reset(state.city);
$('trig').addEventListener('toggle',()=>{
  if ($('trig').open) triangle(sightline(state.city,state));
});
for (const id of ['floors','distance']) {
  const mirror=$('math-'+id);
  for (const key of ['min','max','step']) mirror[key]=$(id)[key];
  mirror.oninput=()=>change(Number($('math-floors').value),Number($('math-distance').value));
  mirror.onchange=save;
  $(id).oninput=()=>change(Number($('floors').value),Number($('distance').value));
  $(id).onchange=save;
}
let drag;
function local(event) {
  return new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse());
}
svg.addEventListener('pointerdown',event=>{
  if (!event.isPrimary || event.button!==0 || !event.target.closest('#roof-grip,#building')) return;
  event.preventDefault();
  svg.setPointerCapture(event.pointerId);
  drag={id:event.pointerId,start:local(event),...state};
});
svg.addEventListener('pointermove',event=>{
  if (drag?.id!==event.pointerId) return;
  const p=local(event);
  change(drag.floors-(p.y-drag.start.y)/(1.3*block.floor),drag.distance+(p.x-drag.start.x)/.61);
});
svg.addEventListener('lostpointercapture',event=>{
  if (drag?.id===event.pointerId) {drag=null;save();}
});
function show() {
  const lesson = location.hash==='#trig';
  const wantsMap = !lesson && location.hash!=='#play' && (location.hash==='#views' || new URLSearchParams(location.search).has('city'));
  $('play').hidden = wantsMap && !embedded;
  if (lesson) {
    $('trig').open=true;
    $('trig').scrollIntoView();
  }
  if (location.hash==='#play' && !embedded) $('play').scrollIntoView();
  if (location.hash==='#views' && !embedded) $('views').scrollIntoView();
}
$('start-skyline').hidden = false;
if (embedded) {
  $('tower-link').target = '_top';
  $('tower-link').textContent = 'Open this tower in Sightlines';
}
cityscape();
draw();
show();
addEventListener('hashchange',show);
