import * as T from 'three'
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js'
window.run=async(D,M,A,C)=>{
const $=id=>document.getElementById(id),V=(...a)=>new T.Vector3(...a),clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v)),f=(v,n=1)=>v==null?'—':v.toFixed(n).replace('-','−'),sg=v=>v==null?'—':(v>0?'+':'')+f(v)
async function unpack(str){let d=Uint8Array.fromBase64?Uint8Array.fromBase64(str):Uint8Array.from(atob(str),c=>c.charCodeAt(0));return new Uint8Array(await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer())}
let band=1,zone=1,type=0,view=0,level=-1,t=30,play=false,last=0,dirty=true
const win=$('viewport'),r=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true}),scene=new T.Scene(),cam=new T.OrthographicCamera(-10,10,10,-10,.1,120),dir=V(),ap=V(...D.ap)
win.prepend(r.domElement);r.localClippingEnabled=true;cam.up.set(0,0,1)
const ctrl=new OrbitControls(cam,r.domElement);ctrl.minZoom=.5;ctrl.maxZoom=7;ctrl.maxPolarAngle=Math.PI*.62;ctrl.addEventListener('change',()=>dirty=true)
const groups=D.levels.map(()=>new T.Group());scene.add(...groups)
const sun=new T.DirectionalLight(0xfff2da,2.05);sun.position.set(4,10,15)
const fill=new T.DirectionalLight(0xd3ecff,1.28);fill.position.set(-5,-8,6)
const sky=new T.HemisphereLight(0xffffff,0xb6ceff,1.72);sky.position.set(0,0,10);scene.add(sun,fill,sky)
const grid=new T.GridHelper(42,42,0x3b5775,0x334764);grid.rotation.x=Math.PI/2;grid.position.z=-3.06;grid.material.transparent=true;grid.material.opacity=.28;grid.material.depthWrite=false;grid.renderOrder=-10;scene.add(grid)
const cut=new T.Plane(V(-1,1,0).normalize(),3.4/Math.SQRT2),objects=[]
for(const {z,layer,mat,v,f} of D.mesh){
 if(z>=4)continue
 let g=new T.BufferGeometry(),idx=[]
 for(let face of f)for(let k=2;k<face.length;k++)idx.push(face[0],face[k-1],face[k])
 g.setAttribute('position',new T.Float32BufferAttribute(v.flat(),3));g.setIndex(idx);g=g.toNonIndexed();g.computeVertexNormals()
 let roof=layer==='Roof and fascia',stair=layer.startsWith('Stair'),deck=layer==='Platform',wall=layer==='Structure'||layer==='Inferred closure',detail=layer==='Joinery'||layer==='Exterior details'||layer==='Finish'||layer==='Garage finish',glass=mat==='Glass'
 let solid=new T.MeshStandardMaterial({color:'#'+D.palette[mat],roughness:.8,side:T.DoubleSide,transparent:glass,opacity:glass?.58:1,depthWrite:!glass})
 let ghost=new T.MeshBasicMaterial({color:stair?0x55e5cc:deck?0x5a86b0:wall?0x79abdc:0x97a5c5,transparent:true,opacity:stair?.21:deck?.085:wall?.039:.062,side:T.DoubleSide,depthWrite:false,forceSinglePass:true})
 let body=new T.Mesh(g,ghost);groups[z].add(body)
 let wire=new T.LineSegments(new T.EdgesGeometry(g,28),new T.LineBasicMaterial({color:stair?0x68f4d6:deck?0x95c2e8:wall?0x89b6e0:0x90b4d3,transparent:true,opacity:stair?.49:deck?.48:wall?.26:.13,depthWrite:false}))
 wire.renderOrder=2;groups[z].add(wire)
 objects.push(()=>{let full=view===2||view===1||view===4&&!$('show').checked
  body.visible=view!==3&&(!detail||full)&&(!roof||(view===2||view===4&&!$('show').checked)&&level<0)&&!(layer==='Exterior details'&&level>=0)
  body.material=full?solid:ghost;solid.clippingPlanes=view===1?[cut]:[]
  wire.visible=body.visible&&!full
 })
}
const dot=new T.Mesh(new T.SphereGeometry(.113,24,16),new T.MeshBasicMaterial({color:0xffec98,transparent:true,depthTest:false}));dot.position.copy(ap);dot.renderOrder=20;scene.add(dot)
const beacon=new T.Group();scene.add(beacon)
function line(arr,color,dash=false){
 let g=new T.BufferGeometry().setFromPoints(arr),m=new (dash?T.LineDashedMaterial:T.LineBasicMaterial)({color,transparent:true,opacity:.85,depthTest:false,...(dash?{dashSize:.09,gapSize:.11}:{})}),o=new T.Line(g,m);o.renderOrder=18;o.computeLineDistances();beacon.add(o);return o
}
let shaft=line([ap,V(2.1,-.65,4.6)],0xffcd6d,true),rings=[],rect=[]
for(let h of [-1.8,0,3.04]){
 rings.push(line(Array.from({length:65},(_,k)=>V(2.1+.25*Math.cos(k*Math.PI/32),-.65+.25*Math.sin(k*Math.PI/32),h)),0xffcf68))
 if(h>=0)rect.push(line([[4.175,1.875],[6.975,1.875],[6.975,3.825],[4.175,3.825],[4.175,1.875]].map(([x,y])=>V(x,y,h+.03)),0x58eed6,true))
}
let N=528000,buf=[],tex=()=>{let q=new T.Data3DTexture(new Uint8Array(N),88,100,60);q.format=T.RedFormat;q.minFilter=q.magFilter=T.LinearFilter;q.unpackAlignment=1;return q}
let region=tex();region.image.data=await unpack(D.mask);region.minFilter=region.magFilter=T.NearestFilter;region.needsUpdate=true
let u={region:{value:region},arrive:{value:tex()},now:{value:0},first:{value:false},a:{value:tex()},b:{value:tex()},rd:{value:dir},timeMix:{value:0},section:{value:false},lev:{value:-1},lo:{value:V(-4.875,-6.675,-2.925)},ext:{value:V(13.2,15,9)},intensity:{value:1}}
let box=new T.BoxGeometry(13.2,15,9);box.translate(1.725,.825,1.575)
let volume=new T.Mesh(box,new T.ShaderMaterial({side:T.BackSide,transparent:true,depthTest:false,depthWrite:false,uniforms:u,vertexShader:`varying vec3 pos;void main(){pos=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,fragmentShader:`
uniform highp sampler3D a,b,arrive,region;uniform bool first;uniform float now;uniform float timeMix,intensity;uniform vec3 rd,lo,ext;uniform bool section;uniform int lev;varying vec3 pos;
vec3 ramp(float q){
 vec3 c=mix(vec3(.145,.13,.36),vec3(.39,.30,.84),smoothstep(.10,.25,q));
 c=mix(c,vec3(.73,.4,1.),smoothstep(.25,.40,q));c=mix(c,vec3(1.,.29,.59),smoothstep(.4,.55,q));
 c=mix(c,vec3(1.,.61,.32),smoothstep(.55,.7,q));c=mix(c,vec3(1.,.92,.6),smoothstep(.70,.85,q));return mix(c,vec3(1.),smoothstep(.85,1.,q));
}
void main(){
 vec3 dir=rd+vec3(1.e-7);vec3 d=max((pos-lo)/dir,(pos-lo-ext)/dir);
 float len=min(d.x,min(d.y,d.z));float peak=0.;float density=0.;float front=0.;float ridge=0.;
 vec3 p=pos-dir*.04;
 for(int j=0;j<222;j++,p-=dir*.102){
  if(float(j)*.102>=len)break;
  if(section&&p.x-p.y>3.4)continue;
  vec3 uvw=(p-lo)/ext;
  if(lev>=0&&abs(texture(region,uvw).r*255.-float(lev+1))>.3)continue;
  float q=mix(texture(a,uvw).r,texture(b,uvw).r,timeMix)*5.10;
  if(q>.1){
   float age=now-texture(arrive,uvw).r*255.;
   float w=smoothstep(-3.,0.,age)*(1.-smoothstep(2.,8.,age));
   if(first&&w<.015)continue;
   ridge=max(ridge,w*smoothstep(.13,.44,q));
   front=max(front,q*w);
   peak=max(peak,q);density+=max(0.,q-.25);
  }
 }
 if(peak<.10)discard;
 float power=smoothstep(.13,.68,peak);
 vec3 c=ramp(peak);
 float alpha=min(.94,.64*power+.10*(1.-exp(-density*.15))+.44*ridge);
 if(first)alpha*=ridge;
 c+=vec3(.05,.075,.10)*ridge;
 gl_FragColor=vec4(c*1.10,alpha*intensity);
}`}))
volume.renderOrder=10;volume.frustumCulled=false;scene.add(volume)
const labs=['Basement','Main floor','Upstairs','Garage'],freq=['2.4','5','6'],cols=['#25245b','#644dd6','#bb66ff','#ff4a97','#ff9b52','#ffeb98','#ffffff'],diff=['#749cff','#263455','#64e4d6','#f2ffbe']
function color(x,p=cols){x=clamp(x)* (p.length-1);let a=Math.min(Math.floor(x),p.length-2),q=x-a;return '#'+[1,3,5].map(k=>Math.round(parseInt(p[a].slice(k,k+2),16)*(1-q)+q*parseInt(p[a+1].slice(k,k+2),16)).toString(16).padStart(2,'0')).join('')}
const L=()=>M[band].levels[zone],val=v=>type===0?(v-255)/6:type===1?-v:(v-128)/8,shade=v=>type===0?color(1+v/42):type===1?color((v+90)/60):color((v+4)/12,diff)
let proj,probe=new T.Mesh(new T.SphereGeometry(.103,18,18),new T.MeshBasicMaterial({color:0xfcfdff,transparent:true,depthTest:false}));probe.renderOrder=22;probe.visible=false;scene.add(probe)
function canvas(id){
 let c=$(id),w=c.clientWidth,h=c.clientHeight,d=2;c.width=d*w;c.height=d*h;let ctx=c.getContext('2d');ctx.scale(d,d);return [ctx,w,h]
}
function drawMap(){
 let [c,w,h]=canvas('map'),s=Math.min((w-8)/12.4,(h-7)/(zone===1?13.9:11.25)),X=x=>w/2+(x-1.49)*s,Y=y=>h/2+((zone===1?.53:2.05)-y)*s
 let l=L(),grid=l[['cross','heat','change'][type]],pix=document.createElement('canvas');pix.width=88;pix.height=100;let m=pix.getContext('2d')
 for(let i=0;i<8800;i++){let v=grid[i];if(!v)continue;m.fillStyle=shade(val(v));m.fillRect(i%88,99-Math.floor(i/88),1,1)}
 c.drawImage(pix,X(-4.875),Y(8.325),13.2*s,15*s)
 for(let [x,y,u,v,window] of D.lines[zone]){
  c.strokeStyle='#071121af';c.lineWidth=window?2:3.4;c.beginPath();c.moveTo(X(x),Y(y));c.lineTo(X(u),Y(v));c.stroke();c.strokeStyle=window?'#9eaec0':'#dde9fa';c.lineWidth=window?.7:1.5;c.stroke()
 }
 function ring(x,y,r,col,inside='#071121'){c.beginPath();c.arc(X(x),Y(y),r,0,2*Math.PI);c.fillStyle=inside;c.fill();c.strokeStyle=col;c.lineWidth=1.4;c.stroke()}
 if(type===1)for(let [x,y,z,v] of l.samples)ring(x,y,2.35,'#182035',shade(v))
 c.setLineDash([3,2]);c.lineWidth=2;c.strokeStyle='#041426';c.strokeRect(X(4.175),Y(3.825),2.8*s,1.95*s);c.strokeStyle='#68ffe4';c.strokeRect(X(4.175),Y(3.825),2.8*s,1.95*s);c.setLineDash([])
 ring(ap.x,ap.y,6,'#ffca6d');ring(ap.x,ap.y,2,'#ffca6d','#ffca6d')
 if(probe.visible)ring(probe.position.x,probe.position.y,4,'#fff','#0006')
 proj=e=>{let rect=$('map').getBoundingClientRect(),x=(e.clientX-rect.left-X(0))/s,y=(Y(0)-e.clientY+rect.top)/s,a=Math.round((x+4.8)/.15),b=Math.round((y+6.6)/.15),v=grid[88*b+a];return {x,y,value:a>=0&&a<88&&v?val(v):null}}
}
const keys=['Gold marks the router axis. Aqua marks stairs. Click to probe.','Survey dots with nearby interpolation. Click to probe.','Aqua favors open stairs. Blue favors closed. Click to probe.']
function hover(e,click=false){
 let {x,y,value}=proj(e),ok=value!==null
 $('hover').textContent=ok?[f(value)+' dB from floor peak',f(value,0)+' dBm • interpolated',sg(value)+' dB • open minus closed'][type]+'   ·   '+f(x)+', '+f(y)+' m':keys[type]
 if(click){
   probe.visible=ok;probe.position.set(x,y,D.levels[zone].z+(type===0?.1:1.24))
   if(ok&&level>=0&&level!==zone){level=zone;update(true)}
   if(ok&&view===1&&x-y>3.4){view=0;update(true)}
   drawMap();dirty=true
  }
}
$('map').onpointermove=e=>hover(e);$('map').onclick=e=>hover(e,true);$('map').onpointerleave=()=>$('hover').textContent=keys[type]
function graph(){
 let [c,w,h]=canvas('trace'),arr=L().history
 c.fillStyle='#1e3045';c.fillRect(0,h*.68,w,1)
 for(let i of [0,1]){
  c.beginPath();for(let j=0;j<112;j++)c.lineTo(j*w/111,h*(.68+(i?.28:-.62)*Math.sqrt(arr[j][i])))
  c.strokeStyle=i?'#f995be':'#64e4d6';c.lineWidth=1.6;c.stroke()
 }
 c.fillStyle='#ffca6d';c.fillRect(t*w/111-1,0,2,h)
}
function facts(){
 let {survey:q,models:m}=L(),s=m[0],seal=m[zone],d=q.axis[1]-q.stairs[1],n=q.matched
 let row=(title,v)=>'<div class="stat"><span>'+title+'</span><b>'+v+'</b></div>'
 $('low').textContent=['−42 dB','−90 dBm','−4 dB'][type];$('high').textContent=['Peak · 0 dB','−30 dBm','+8 dB'][type];$('mapGrad').style.background=type===2?'linear-gradient(90deg,'+diff.join(',')+')':''
 $('hover').textContent=keys[type]
 $('facts').innerHTML='<div class="over" style="margin-bottom:6px">Survey · '+q.n+' occupied tiles</div>'+row('Above router <small>· '+q.axis[0]+'</small>',f(q.axis[1])+' dBm')+row('Near stairs <small>· '+q.stairs[0]+'</small>',f(q.stairs[1])+' dBm')+row('From floor below <small>· '+n[0]+' pairs</small>',sg(n[1])+' dB')+
 '<p>'+(type===1?'After matching distance and walls, the stairs read '+sg(q.controlled[1])+' dB versus peers ('+q.controlled[0]+' tiles).':type===2?'Closing the opening below changes the modeled signal by '+f(seal.delta[0],2)+' dB overall and '+sg(seal.delta[2])+' dB near the stairs.':'The strongest modeled crossing outside the stairs is '+f(Math.hypot(s.entry[0]-ap.x,s.entry[1]-ap.y))+' m from the router axis. Closing the stairs changes nearby levels by '+sg(seal.delta[2])+' dB.')+'</p>'
 $('back').textContent='Down / up '+f(100*s.reverse,2)+'% · model'
 $('guide').innerHTML='<h2>One pulse from the basement</h2><p>Lot shows the edited site. Send a pulse to reveal the interior. In House, select Garage to see the simplified vehicles. The solver uses more detailed surfaces at 5 cm resolution. The site and neighboring buildings provide context. Only indoor pulse samples are displayed.</p><p>Choose a band and press Send pulse. Space pauses or resumes. Drag the timeline to inspect echoes. The pulse stops after one pass. Front only highlights the first brief interval when each cell comes within 12 dB of its own peak. Leave it off to see later reflections. The meters always include the full field. Switch to Section to cut through the router and stairs, or isolate a floor. Turn Pulse off to inspect the rooms.</p><h3>'+freq[band]+' GHz · '+labs[zone]+'</h3><p>The observed signal is '+f(d)+' dB stronger near the router axis than near the stairs. The best surveyed cluster is '+f(q.strong[2])+' dBm around ('+f(q.strong[0])+', '+f(q.strong[1])+') m. The strongest simulated solid-floor crossing is ('+f(s.entry[0])+', '+f(s.entry[1])+') m. A receiver hears signals from many directions, so these spots can differ.</p><h3>Read the maps</h3><p>Click a colored area to pin a white probe and read the animated pulse level in relative dB. Peak jumps to its strongest frame. It samples the nearest cell at the crossing plane for Upward flow, or at 1.24 m above the floor for the other maps. Gold marks the basement router’s projection. The dashed aqua box is the stair opening. Upward flow integrates the modeled pulse just above the floor, relative to that plane’s peak. Survey shows tile medians and interpolation within 1.6 m. Stair effect subtracts a second simulation with the opening directly below filled in, at about 1.24 m high. Gaps have no map value.</p><h3>Can the stairs explain it?</h3><p>In this simulation '+f(100*s.stairShare)+'% of upward flow crosses the stair footprint. Changing both decks from low to high loss moves that estimate from '+f(100*(m[4]||s).stairShare)+'% to '+f(100*(m[8]||s).stairShare)+'%. These scenarios test assumptions. The survey cannot determine the true share or identify flooring materials. The trace shows square-root-scaled directional flow on one scale. A return can include reflections and interference.</p><h3>Strength and timing</h3><p>The three bars show the current peak on each level relative to this band’s source peak. The 3D color shows the strongest pulse along each sightline. Playback uses scaled wavelengths and slowed model time. Compare actual survey dBm across bands. The survey has no transmitter identifier. The one-router source is imposed in the simulation. The baseline fit averaged '+f(M[band].cv[0].mae)+' dB absolute error across held-out spatial blocks.</p>'
 drawMap();graph()
}
function select(id,n){[...$(id).children].forEach((btn,i)=>{btn.classList.toggle('on',i===n);btn.setAttribute('aria-pressed',n===i)})}
function bind(id,fn){[...$(id).children].forEach((btn,i)=>btn.onclick=()=>fn(i))}
let extras=await Promise.all(D.extras.map(async(str,j)=>{
 let bytes=await unpack(str),v=new DataView(bytes.buffer),N=bytes.length/9,xyz=new Float32Array(N*3),rgb=new Uint8Array(N*3)
 let lut=Array.from({length:256},(_,i)=>Math.round(255*(i/255)**2.2))
 for(let p=0;p<N;p++)for(let a=0;a<3;a++){
 xyz[p*3+a]=v.getInt16(p*9+2*a,true)/(j?1000:500)
 rgb[p*3+a]=lut[bytes[p*9+6+a]]
 }
 let g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(xyz,3));g.setAttribute('color',new T.BufferAttribute(rgb,3,true));g.computeVertexNormals()
 let m=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.72})
 let o=new T.Mesh(g,m);scene.add(o);return o
}))
let pad=new T.Mesh(new T.PlaneGeometry(5.88,6.54),new T.MeshStandardMaterial({color:0x596676,side:T.DoubleSide}));pad.position.set(-1.27,4.94,-.028);scene.add(pad)
function lot(){
 extras[0].visible=level===-1&&(view===2||view===4)
 for(let o of extras.slice(1)){o.visible=(level===-1||level===3)&&view!==3;o.material.clippingPlanes=view===1?[cut]:[]}
 pad.visible=false
 if(view===4)grid.visible=false
}

function resize(){
 let w=win.clientWidth,h=win.clientHeight,a=w/h
 r.setPixelRatio(Math.min(1.65,devicePixelRatio));r.setSize(w,h)
 let z=(level<0&&view===4?59:level<0&&view===2?23:level===3?11:level!==-1?16.4:view===1?13.4:17.85),x=(level<0&&view===4?65:level<0&&view===2?26:level===3?11:level!==-1?16:view===1?19:21)
 let size=Math.max(z,x/a)/2
 cam.top=size;cam.bottom=-size;cam.left=-size*a;cam.right=size*a;cam.updateProjectionMatrix();dirty=true
}
function camera(){
 let q=level<0&&view===4?V(0,8,0):level===3?V(-1.2,4.8,.4):level>=0?V(1.5,level===2?2:.56,D.levels[level].z+.74):V(1.42,.83,view===2?2.08:1.34)
 ctrl.target.copy(q);cam.position.copy(q).add(level===3?V(-9,9,26):level>=0?V(5,-10,22):[V(15,-20,9),V(18,-18,3.6),V(-15,24,11),V(5,-10,22),V(14,-23,36)][view]);cam.zoom=1;ctrl.update();resize()
}
function update(reset=false){

 $('floor').value=level;$('floor').options[0].disabled=view===3
 select('views',view===4?3:view);select('zones',zone-1);select('bands',band);select('maps',type)
 groups.forEach((g,i)=>g.visible=level<0||level===i)
 objects.forEach(fn=>fn());u.section.value=view===1;u.lev.value=level;u.intensity.value=view===3?.78:1
 let visible=$('tags').checked&&!(view===2&&level<0||view===4&&!$('show').checked)
 dot.visible=visible&&level<=0;beacon.visible=visible;shaft.visible=level<0
 rings.forEach((o,i)=>o.visible=level<0||level===i)
 rect.forEach((o,i)=>o.visible=level<0||level===i+1)
 volume.visible=$('show').checked;$('legend').hidden=!volume.visible
 grid.visible=level<0;lot()
 $('hint').textContent=(view===4?'Approximate site · indoor pulse':view===2?level===3?'Vehicle study': 'Reconstructed shell · inferred roof':view===1?'Cut through router & stairs':'Drag to orbit · Scroll to zoom')+'   /   '+(level<0?'All levels':labs[level])
 if(reset)camera()
 dirty=true
}
function transport(on){play=on;last=performance.now();$('play').textContent=on?'Ⅱ':'▶';dirty=true}
function seek(time,on=false){t=clamp(time,0,111);$('track').value=t;transport(on)}
function send(){if(view===2&&level<0){view=0;update(true)}$('show').checked=true;update();seek(0,true)}
function pause(){if(t>=111){send();return}transport(!play)}
bind('bands',i=>{band=i;seek(t>=111?0:t);update();facts()})
bind('zones',i=>{zone=i+1;probe.visible=false;let reset=level>=0;if(reset)level=zone;update(reset);facts()})
bind('maps',i=>{type=i;probe.visible=false;update();facts()})
bind('views',i=>{view=i===3?4:i;level=-1;$('show').checked=i<2;probe.visible=false;update(true)})
$('floor').onchange=e=>{level=+e.target.value;if(view===4&&level>=0)view=2;if(level===1||level===2)zone=level;probe.visible=false;update(true);facts()}
$('reset').onclick=camera;$('go').onclick=send;$('play').onclick=pause
$('track').oninput=e=>seek(+e.target.value)
$('first').onchange=()=>{if($('first').checked)$('show').checked=true;update()};$('show').onchange=$('tags').onchange=()=>update()
$('jump').onclick=()=>{if(view===2&&level<0)view=1;$('show').checked=true;update(true);seek(L().models[0].upPeak)}
$('evidence').onclick=()=>$('help').showModal();$('close').onclick=()=>$('help').close()
$('trace').onclick=e=>seek(e.offsetX/e.currentTarget.clientWidth*111)
window.onkeydown=e=>{if($('help').open||e.target.tagName==='SELECT')return;if(e.code==='Space'){e.preventDefault();pause()}else if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();seek(t+(e.key==='ArrowRight'?1:-1))}}
const meters=labs.slice(0,3).map((name,i)=>{let el=document.createElement('div');el.className='meter';el.innerHTML='<span>'+name+'</span><div><i></i></div><b></b>';$('meters').append(el);return [el.querySelector('i'),el.querySelector('b')]})
function label(id,p,ok){
 let el=$(id);el.hidden=!ok;if(!ok)return
 let v=p.clone().project(cam);el.style.left=clamp((v.x+1)*.5*win.clientWidth,68,win.clientWidth-68)+'px';el.style.top=clamp((1-v.y)*.5*win.clientHeight,99,win.clientHeight-82)+'px'
}
let pinPeak=0
$('atPeak').onclick=()=>{$('show').checked=true;update();seek(pinPeak)}
$('clearPin').onclick=()=>{probe.visible=false;dirty=true;drawMap()}
function readProbe(j,k,mix){
 $('inspect').hidden=!probe.visible
 label('pin',probe.position,probe.visible)
 if(!probe.visible)return
 let {x,y,z}=probe.position,ind=Math.round((x+4.8)/.15)+88*(Math.round((y+6.6)/.15)+100*Math.round((z+2.85)/.15))
 let data=buf[band],v=(1-mix)*data[ind+j*N]+mix*data[ind+k*N],max=0
 pinPeak=0
 for(let i=0;i<112;i++)if(data[ind+i*N]>max){max=data[ind+i*N];pinPeak=i}
 $('pin').textContent=v>0?f(2*v-100,0)+' dB':'Below display range'
 $('spot').textContent=max?'Probe peak '+f(2*max-100,0)+' dB · frame '+(pinPeak+1):'No pulse sample here'
 $('atPeak').disabled=!max
}
let prev=-1,arrival=[]
function draw(){
 let j=Math.floor(t),k=Math.min(111,j+1),mix=t-j
 $('track').value=t;$('clock').textContent=String(j+1).padStart(3,'0')+' / 112'
 if(prev!==band*112+j){
  prev=band*112+j
  for(let [tex,n] of [[u.a.value,j],[u.b.value,k]]){tex.image.data=buf[band].subarray(n*N,(n+1)*N);tex.needsUpdate=true}
 }
 if(u.arrive.value.image.data!==arrival[band]){u.arrive.value.image.data=arrival[band];u.arrive.value.needsUpdate=true}
 u.now.value=t;u.first.value=$('first').checked;u.timeMix.value=mix;meters.forEach(([bar,txt],i)=>{let c=C[band][i],v=c[j]*(1-mix)+c[k]*mix;txt.textContent=v< -99?'— dB':f(v,0)+' dB';bar.style.width=clamp((v+90)/90)*100+'%';bar.style.background=color((v+90)/90)})
 cam.updateMatrixWorld();cam.getWorldDirection(dir)
 label('router',ap,dot.visible);label('stairs',V(5.6,2.85,level===0?-.36:level===1?.34:3.45),beacon.visible&&level!==3)
 readProbe(j,k,mix);
 graph();r.render(scene,cam);dirty=false
}
function tick(now){
 if(play){t=Math.min(111,t+Math.min(160,Math.max(0,now-last))*.012*(+$('speed').value));last=now;dirty=true;if(t>=111)transport(false)}
 if(dirty)draw()
 requestAnimationFrame(tick)
}
await Promise.all([...M.map(async (m,b)=>{buf[b]=await unpack(A[b]);if(buf[b].length!==112*N)throw Error('Incomplete pulse data');for(let i of [1,2])for(let k of ['cross','heat','change'])m.levels[i][k]=await unpack(m.levels[i][k])})])
for(let b=0;b<3;b++){
 let data=buf[b],high=new Uint8Array(N),at=new Uint8Array(N);at.fill(112)
 for(let n=0;n<112;n++)for(let k=0;k<N;k++)high[k]=Math.max(high[k],data[n*N+k])
 for(let n=111;n>=0;n--)for(let k=0;k<N;k++)if(data[n*N+k]>=Math.max(7,high[k]-6))at[k]=n
 arrival[b]=at
}
$('load').hidden=true;update(true);facts();draw()
new ResizeObserver(()=>{resize();drawMap();graph()}).observe(win)
new ResizeObserver(drawMap).observe($('mapWrap'))
window.shot=(b,v,z,m,time,a=0,fl=-1,show=true)=>{let reset=b!==band||v!==view||z!==zone||type!==m||fl!==level;band=b;view=v;level=fl;zone=z;type=m;$('show').checked=show;seek(time);if(reset){facts();update(true)}else update()
 if(a!==0){camera();cam.position.sub(ctrl.target).applyAxisAngle(V(0,0,1),a).add(ctrl.target);ctrl.update()}draw()}
window.ready=true;requestAnimationFrame(tick)
}
