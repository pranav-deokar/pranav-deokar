const $=id=>document.getElementById(id);
const text=(tag,value,cls)=>{const el=document.createElement(tag);el.textContent=value;if(cls)el.className=cls;return el};
let data={recent:[],languages:{},calendars:{}},THREE,controls,renderer,scene,camera,root,ray,pointer,mode="atlas",objects=[],raf=0;
const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
const palette={ink:0xe9edef,red:0xffad58,olive:0x77aebd,paper:0x07151d};
const projects=[["FinPilot AI","Agentic AI / context and retrieval",[-5,2,-3],palette.red],["AquaSweep","Edge AI / research prototype",[4,2,-4],palette.olive],["Plant Disease AI","Vision / model serving",[-3,2,5],0xd87819],["Food Delivery Analytics","SQL / data quality",[5,2,4],0x4d8295]];
function renderData(){
  $("updated").textContent=data.updated?"Snapshot: "+data.updated:"Snapshot unavailable";
  $("stats").replaceChildren();
  for(const [v,label] of [[data.public_repos,"Public repositories"],[data.stars,"Stars · original repos"],[data.followers,"Followers"]]){
    const el=text("div",label);el.prepend(text("b",v??"—"));$("stats").append(el);
  }
  $("commits").replaceChildren();
  for(const c of data.recent||[]){const row=text("div","","commit"),a=text("a",c.sha);a.href="https://github.com/pranav-deokar/"+encodeURIComponent(c.repo)+"/commit/"+encodeURIComponent(c.sha);const desc=text("div",c.repo);desc.append(text("br",""),text("small",c.message));row.append(a,desc,text("small",c.date.slice(0,10)));$("commits").append(row)}
  if(!data.recent?.length)$("commits").append(text("p","No cached commits yet."));
  const entries=Object.entries(data.languages||{}).sort((a,b)=>b[1]-a[1]),total=entries.reduce((s,p)=>s+p[1],0)||1;
  $("languages").replaceChildren();
  for(const [n,v] of entries.slice(0,8)){const row=text("div","","bar"),track=text("i",""),fill=text("b","");fill.style.width=100*v/total+"%";track.append(fill);row.append(text("span",n),track,text("small",(100*v/total).toFixed(1)+"%"));$("languages").append(row)}
  if(!entries.length)$("languages").append(text("p","Language data is not available until the first successful refresh."));
  for(const y of Object.keys(data.calendars||{}).sort().reverse()){$("year").append(new Option(y,y))}
}
function clear(){if(!root)return;for(const o of [...root.children]){o.traverse(x=>{x.geometry?.dispose();if(x.material){for(const m of [].concat(x.material)){m.map?.dispose();m.dispose()}}});root.remove(o)}objects=[];$("tooltip").style.display="none"}
function material(color){return new THREE.MeshStandardMaterial({color,roughness:.76,metalness:.05})}
function label(name,position){const c=document.createElement("canvas");c.width=512;c.height=112;const g=c.getContext("2d");g.fillStyle="#07151d";g.fillRect(0,0,512,112);g.strokeStyle="#365564";g.strokeRect(1,1,510,110);g.fillStyle="#e9edef";g.font="bold 24px Georgia";g.textAlign="center";g.fillText(name,256,65);const map=new THREE.CanvasTexture(c);map.colorSpace=THREE.SRGBColorSpace;const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map,depthTest:false}));sprite.position.set(...position);sprite.scale.set(4.8,1.05,1);root.add(sprite)}
function atlas(){clear();const center=new THREE.Mesh(new THREE.IcosahedronGeometry(1.25,1),material(palette.red));center.position.y=2;center.userData={title:"Engineering practice",detail:"Applied AI · software · analytics · edge"};root.add(center);objects.push(center);label("Engineering practice",[0,4.2,0]);for(const [n,desc,pos,col] of projects){const mesh=new THREE.Mesh(new THREE.DodecahedronGeometry(.9),material(col));mesh.position.set(...pos);mesh.userData={title:n,detail:desc};root.add(mesh);objects.push(mesh);const geo=new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0,2,0),new THREE.Vector3(...pos)]);root.add(new THREE.Line(geo,new THREE.LineBasicMaterial({color:0x77aebd})));label(n,[pos[0],3.65,pos[2]])}const ring=new THREE.Mesh(new THREE.TorusGeometry(3.1,.028,6,90),material(palette.olive));ring.rotation.x=Math.PI/2;ring.position.y=.04;root.add(ring);$("status").textContent="Four selected projects, arranged in a 3D engineering constellation. Hover or tap a node for details."}
function city(){clear();const y=$("year").value,cal=y==="rolling"?data.calendar:data.calendars?.[y];if(!cal?.days?.length){$("status").textContent="Contribution calendar unavailable. The scheduled API refresh may need a read-only GitHub token. No activity is fabricated.";return}
  const days=[...cal.days].sort((a,b)=>a[0].localeCompare(b[0])),first=new Date(days[0][0]+"T00:00:00Z"),origin=first.getTime()-first.getUTCDay()*86400000,max=Math.max(...days.map(d=>d[1]),1),last=Math.round((new Date(days.at(-1)[0]+"T00:00:00Z").getTime()-origin)/86400000),cols=Math.floor(last/7)+1;
  for(const [day,count] of days){const offset=Math.round((new Date(day+"T00:00:00Z").getTime()-origin)/86400000),x=(Math.floor(offset/7)-(cols-1)/2)*.33,z=(offset%7-3)*.72,h=count===0?.05:.15+4.7*Math.sqrt(count/max),color=count===0?0x173746:count/max>.66?palette.red:count/max>.25?palette.olive:0x526e7a;
    const cube=new THREE.Mesh(new THREE.BoxGeometry(.27,h,.59),material(color));cube.position.set(x,h/2,z);cube.userData={title:day,detail:count+" contribution"+(count===1?"":"s")};root.add(cube);objects.push(cube)}
  $("status").textContent=cal.total.toLocaleString()+" GitHub contributions · "+(y==="rolling"?"last 12 months":y)+" · calendar snapshot: "+(data.calendar_updated||"cached")+". Building height uses a square-root scale; select a building for its exact count.";
}
function switchMode(next){mode=next;$("atlas").setAttribute("aria-pressed",String(mode==="atlas"));$("city").setAttribute("aria-pressed",String(mode==="city"));$("year").disabled=mode!=="city";if(!root)return;mode==="atlas"?atlas():city();reset()}
function reset(){if(!camera)return;camera.position.set(mode==="city"?17:13,mode==="city"?17:12,mode==="city"?16:13);controls.target.set(0,1,0);controls.update();renderer.render(scene,camera)}
function pick(e){if(!renderer||!objects.length)return;const r=renderer.domElement.getBoundingClientRect();pointer.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);ray.setFromCamera(pointer,camera);const hit=ray.intersectObjects(objects,false)[0];const tip=$("tooltip");if(hit){tip.textContent=hit.object.userData.title+" — "+hit.object.userData.detail;tip.style.display="block"}else tip.style.display="none"}
async function init3D(){try{
  THREE=await import("https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js");
  // Import maps are supplied in index.html so OrbitControls shares the same Three.js module.
  const {OrbitControls}=await import("https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/controls/OrbitControls.js");
  scene=new THREE.Scene();scene.background=new THREE.Color(0x102a36);camera=new THREE.PerspectiveCamera(42,1,.1,100);renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.outputColorSpace=THREE.SRGBColorSpace;$("fallback").remove();$("scene").prepend(renderer.domElement);root=new THREE.Group();scene.add(root);scene.add(new THREE.HemisphereLight(0xffffff,0x345566,2.2));const light=new THREE.DirectionalLight(0xffffff,2.5);light.position.set(5,12,8);scene.add(light);const grid=new THREE.GridHelper(30,30,0x527b88,0x365564);scene.add(grid);controls=new OrbitControls(camera,renderer.domElement);controls.enableDamping=!reduced;controls.minDistance=5;controls.maxDistance=45;controls.maxPolarAngle=Math.PI/2.02;ray=new THREE.Raycaster();pointer=new THREE.Vector2();renderer.domElement.addEventListener("pointermove",pick);renderer.domElement.addEventListener("pointerdown",pick);renderer.domElement.addEventListener("pointerleave",()=>$("tooltip").style.display="none");
  const resize=()=>{const box=$("scene");renderer.setSize(box.clientWidth,box.clientHeight);camera.aspect=box.clientWidth/box.clientHeight;camera.updateProjectionMatrix();renderer.render(scene,camera)};new ResizeObserver(resize).observe($("scene"));switchMode(mode);resize();
  if(reduced){controls.addEventListener("change",()=>renderer.render(scene,camera))}else{const frame=()=>{raf=requestAnimationFrame(frame);controls.update();renderer.render(scene,camera)};frame()}
  document.addEventListener("visibilitychange",()=>{if(reduced)return;if(document.hidden){cancelAnimationFrame(raf);raf=0}else if(!raf){const frame=()=>{raf=requestAnimationFrame(frame);controls.update();renderer.render(scene,camera)};frame()}})
}catch(e){console.warn("3D unavailable",e);$("status").textContent="3D unavailable on this browser or network. The project index and public activity below remain usable."}}
$("atlas").onclick=()=>switchMode("atlas");$("city").onclick=()=>switchMode("city");$("year").onchange=()=>{if(root&&mode==="city")city()};$("reset").onclick=reset;
try{const r=await fetch("data.json",{cache:"no-cache"});if(!r.ok)throw Error("data unavailable");data=await r.json()}catch(e){console.warn(e)}renderData();init3D();
