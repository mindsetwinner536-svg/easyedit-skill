# การ์ตูน 3D (Three.js ในโหมดอิสระ)

ใช้เมื่อลูกค้าขอ 3D อ่านคู่กับ craft.md (ช็อต สีหน้า ซับ การตรวจ) และ freeform.md
สิ่งที่ทำได้คือตัวละครแนวตุ๊กตาทรงเรียบ ไม่ใช่งานระดับหนังแอนิเมชัน บอกลูกค้าตามจริงถ้าเขาคาดหวังสูงกว่านั้น

## โครงหน้า (ต้องทำตามนี้ ไม่งั้นเฟรมเรนเดอร์ออกมาว่างหรือไม่ตรงเวลา)
```html
<script src="assets/three.min.js"></script>   <!-- ใส่ใน <head> หลัง gsap; free.py init copy ไว้ให้ -->
<!-- ใน #main ต่อจาก video -->
<canvas id="c" width="540" height="960" style="position:absolute;left:0;top:0;width:540px;height:960px;z-index:10"></canvas>
<script>
const R=new THREE.WebGLRenderer({canvas:document.getElementById("c"),antialias:true,preserveDrawingBuffer:true});
R.setPixelRatio(2); R.setSize(540,960,false); R.shadowMap.enabled=true; R.shadowMap.type=THREE.PCFSoftShadowMap;
const S=new THREE.Scene(), cam=new THREE.PerspectiveCamera(38,540/960,0.1,50);
// สร้างฉาก/ตัวละครครั้งเดียว แล้วให้ draw(t) ตั้งทุกค่าจากเวลา t อย่างเดียว
function draw(t){ /* กล้อง สีหน้า ท่า แสง */ R.render(S,cam); }
const tl=gsap.timeline({paused:true}), P={t:0};
tl.to(P,{t:DUR,duration:DUR,ease:"none",onUpdate:()=>draw(P.t)},0); draw(0);
window.__timelines=window.__timelines||{}; window.__timelines["main"]=tl;
</script>
```
ห้ามใช้ `requestAnimationFrame` `Date` `Math.random` · ห้ามสะสมค่าข้ามเฟรม (`x+=…`)

## ฝีมือ
- รูปทรง: `SphereGeometry` ย่อ/ยืด · `CapsuleGeometry` (แขนขา ผม โซฟา) · `CylinderGeometry` · ความละเอียดสูงพอ (ทรงกลม 48x32)
- ตัวละคร: หัวโต แยกกลุ่ม หัว/ตา/ม่านตา/คิ้ว/ปาก/แขน เป็น `Group` ที่จุดข้อต่อ · ประกายตาเป็นลูกเล็กสว่าง · ผมใช้หลายก้อนซ้อน ตรวจว่าไม่บังตา
- คิ้ว (แท่งแนวนอน): กังวล = ปลายด้านในยกขึ้น — คิ้วซ้ายจอหมุน z เป็นบวก คิ้วขวาจอเป็นลบ ตรวจภาพทุกครั้ง
- ฉากหลายชั้น มีของบอกสถานที่ เงาตกพื้น · กล้องเปลี่ยนระยะตามประโยคและค่อยๆ เคลื่อน
- หน้า/สิ่งสำคัญอยู่ครึ่งบน เว้นล่างให้ซับ

## ระยะกล้อง (fov 38 ผืน 540x960)
ให้ของกว้าง `s` หน่วย กว้าง `px` พิกเซลบนจอ: `ระยะ = s * 960 / (px * 0.689)`
เช่น หัวรัศมี 0.78 (กว้าง 1.56) ช็อตกลาง 230px → 9.5 หน่วย · ช็อตใกล้ 380px → 5.7 หน่วย
กล้องต้องห่างผิววัตถุอย่างน้อย 1.5 หน่วย และเช็กว่าไม่มีตัวละครอื่นขวางระหว่างกล้องกับเป้า

## ปากขยับตามเสียง
`python3 $S/scripts/free.py mouth` → ใส่ `<script src="assets/mouth.js"></script>` แล้วใน `draw(t)`:
```js
const v=window.MOUTH[Math.min(Math.floor(t*30),window.MOUTH.length-1)]||0;
mouth.scale.set(1.3-0.4*v, 0.3+1.1*v, 0.4);   // ปรับตามโครงปากของคุณ
```
ใช้ตอนเสียงนั้นเป็นของตัวละครตัวนั้น (เสียงบรรยายอาจไม่ต้องขยับ ตัดสินจากเรื่อง) การ์ตูน 2D ใช้ไฟล์เดียวกันได้

## อย่าให้เป็นแท่ง
- มือ: ฝ่ามือ (ทรงกลมแบน) + นิ้ว 3-5 นิ้วเป็นแคปซูลเรียวกางต่างมุม · แขน 2 ท่อนซ้อน `Group` มีข้อศอกงอ
- ผม: หลายช่อต่างขนาดต่างมุม ปลายเรียว (`ConeGeometry`) หรือ `TubeGeometry` ตามเส้นโค้ง `CatmullRomCurve3`
- ลำตัว: `LatheGeometry` จากเส้นขอบ ได้เอว ชายเสื้อ กระโปรง ดีกว่าแคปซูลก้อนเดียว
- เงาด่างเป็นริ้ว: `light.shadow.bias=-0.0005; light.shadow.normalBias=0.02`

## จากคำพูดเป็นการกระทำ
ดูจากความหมายทั้งประโยค ไม่จับคำเฉพาะ: ใคร ทำอะไร กับอะไร ที่ไหน อารมณ์ไหน แล้วให้**เห็นการกระทำเกิดขึ้นจริง**
ตรงเวลาที่คำนั้นถูกพูด (`cues.json`) ไม่ใช่ยืนโพสท่าแล้วเลื่อนกล้อง
เช่น "ออกจากบ้าน" = ประตูเปิด ตัวละครก้าวออกมา · "ยกไม่ขึ้น" = ออกแรง ตัวเกร็ง ของไม่ขยับ
กริยาที่ไม่มีในไฟล์นี้ให้ออกแบบท่าเอง ลูกค้าบอกท่าหรือมุมกล้องมา ทำตามลูกค้า

## โครงข้อต่อและกล้อง (ศึกษาวิธี ห้ามถือเป็นแบบตัวละคร)
ออกแบบสัดส่วน ทรง สี หน้า ผม ชุด และฉากใหม่ตามเรื่องเอง สิ่งที่ควรยืมคือ**การแยกกลุ่มตามข้อต่อ**และการคุมกล้องจากเวลา:
```js
// ตัว = ราก > ลำตัว > (หัว, แขน) · ขาแยกจากลำตัว · จุดหมุนของกลุ่มอยู่ที่ข้อต่อ แล้ววางชิ้นให้ห้อยลงจากจุดนั้น
function rig(hipY,shoulderY,halfW){const root=new THREE.Group(),body=new THREE.Group(),head=new THREE.Group();root.add(body);body.add(head);head.position.y=shoulderY;
  const limb=(x,y,par)=>{const g=new THREE.Group();g.position.set(x,y,0);par.add(g);return g;};
  const arms=[-1,1].map(s=>limb(s*halfW,shoulderY,body)),legs=[-1,1].map(s=>limb(s*halfW*.4,hipY,root));
  root.userData={body,head,arms,legs};return root;}
// กล้องของ 1 ช็อต: เคลื่อนจากจุดหนึ่งไปอีกจุดแบบนุ่ม ช่วงเวลา a–b ตามประโยค
function shot(cam,t,a,b,from,to,look,look2){const k0=Math.min(1,Math.max(0,(t-a)/(b-a))),k=k0*k0*(3-2*k0),L=(x,y)=>x+(y-x)*k,l2=look2||look;
  cam.position.set(L(from[0],to[0]),L(from[1],to[1]),L(from[2],to[2]));cam.lookAt(L(look[0],l2[0]),L(look[1],l2[1]),L(look[2],l2[2]));}
```

## เทคนิคเมื่อต้องการภาพละเอียด สว่าง สมจริงขึ้น
เป็นวิธีทำ ไม่ใช่ฉากหรือตัวละครสำเร็จรูป เลือกใช้ตามเรื่องและสไตล์ที่ลูกค้าอยากได้

**สีไม่ซีด** — เท็กซ์เจอร์จาก canvas ต้องตั้งเป็น sRGB ไม่งั้นสีดำกลายเป็นเทา สีแดงกลายเป็นชมพู:
```js
function srgb(t){t.colorSpace=THREE.SRGBColorSpace;t.encoding=3001;t.anisotropy=8;return t;}
```
ฉากสว่างอิ่มสี เริ่มจาก `HemisphereLight` ~2 + `DirectionalLight` ~2 จากด้านหน้าบน + ไฟขอบสีเย็นด้านหลัง ~0.9 แล้วปรับจากภาพ
ฉากกว้าง (บ้านทั้งหลัง ถนน) เพิ่ม `cam.far` และขอบเขต `sun.shadow.camera`

**ผิวสัมผัส** (อิฐ ไม้ หญ้า ถนน ผนัง) — วาดบน canvas แล้วใช้เป็น `map` + `RepeatWrapping` สุ่มด้วยตัวเลขมีเมล็ด
`let seed=7; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;`

**กล่องขอบมน** (ตัวละครบล็อก เฟอร์นิเจอร์) — คมแข็งแบบ `BoxGeometry` ดูหยาบ:
```js
function rgeo(w,h,d,r){const s=new THREE.Shape(),x=w/2-r,y=h/2-r;s.moveTo(-x,-y);s.lineTo(x,-y);s.lineTo(x,y);s.lineTo(-x,y);s.closePath();
  const g=new THREE.ExtrudeGeometry(s,{depth:d-2*r,bevelEnabled:true,bevelThickness:r,bevelSize:r,bevelSegments:4,curveSegments:4});
  g.translate(0,0,-(d-2*r)/2);g.computeVertexNormals();return g;}
```

**เดิน** — แขนขาเป็น `Group` ที่จุดข้อต่อ ขาสลับกัน แขนสวนกับขา ตัวเด้งเล็กน้อย และ**ต้องเลื่อนตำแหน่งไปด้วย**ให้สัมพันธ์กับก้าว:
```js
function walk(p,t){const u=p.userData,s=Math.sin(t*2*Math.PI);   // u.body, u.legs[2], u.arms[2]
  u.body.position.y=Math.abs(s)*.14-.07;
  u.legs.forEach((l,i)=>l.rotation.x=(i?-s:s)*.65); u.arms.forEach((a,i)=>a.rotation.x=(i?s:-s)*.65);}
```
ท่าอื่น (เต้น วิ่ง นั่ง ยก ล้ม) ใช้หลักเดียวกัน: ทุกค่าคำนวณจาก `t` และคนละคนเหลื่อมจังหวะกัน

**เข้าออกประตู** — ผนังประกอบจากหลายกล่องเว้น**ช่องจริง** มีพื้นและผนังในที่สว่างอุ่นด้านหลัง บานประตูอยู่ใน `Group`
ที่ขอบบานพับแล้วหมุน `y` · ช่องกว้างและสูงกว่าตัวละคร · ตัวละครเริ่มหลังผนังแล้วเดินผ่านช่องออกมา
ของอื่นที่เปิดปิด (หน้าต่าง ลิ้นชัก ฝากล่อง) ใช้จุดหมุนแบบเดียวกัน

**บ้าน/อาคารไม่แบน** — หลังคาจั่วมีชายคา (`ExtrudeGeometry` สามเหลี่ยม) หน้าต่างมีกรอบ ซี่ และขอบล่าง ระเบียง เสา ขั้นบันได
และของประกอบหน้า-กลาง-หลัง

**แสงเรือง** (หลอดไฟ โคม หน้าต่าง) — วัสดุ `emissive` ซ้อน `Sprite` วงนุ่มจาก radial gradient
`blending:THREE.AdditiveBlending, depthWrite:false`

**ให้ภาพมีมิติ** — วางตัวหรือของบางส่วนใกล้กล้อง (ไหล่คนอื่น ใบไม้ ขอบประตู) โดยไม่บังหน้าตัวหลัก
ของใกล้กล้องมองเห็นช่วงแคบมาก ตรวจภาพทั้งช็อตกว้างและช็อตใกล้

ข้อความบนป้ายใน 3D ที่วาดลง canvas: เรียก `document.fonts.load('900 60px Kanit', ข้อความ)` ก่อน และวาดใหม่ใน `draw(t)`
ไม่งั้นเฟรมแรกๆ ได้ฟอนต์ผิด

## ความน่ากลัว (เมื่อเรื่องต้องการ)
เห็นทีละส่วน (นิ้วเกาะขอบ → ตา → เงา) · นิ่งก่อนแล้วขยับกระตุกสั้น · ส่องจากล่างหรือข้างให้เบ้าตาเป็นเงา ·
สัดส่วนผิดธรรมชาติเล็กน้อย (แขนยาว คอเอียง) · อยู่ในที่ที่คนดูเห็นก่อนตัวละคร · ลดสีสดและแก้มชมพูของตัวละครอื่น

## โทนแสง — เลือก/ผสมตามเรื่องและคำสั่ง ไม่ล็อกแค่สองแบบ
- **นุ่มแบบดินปั้น**: `HemisphereLight` + `DirectionalLight` อุ่น (เงานุ่ม) + ไฟจุดจากโคม สีสว่างอิ่ม ผิว `roughness` สูง
- **มืดสยอง**: `AmbientLight` น้ำเงินอ่อนมาก + `SpotLight` แบบไฟฉายที่ขยับหาของ (เริ่มราว intensity 40 อย่าให้หน้าขาวจ้า) + แสงขอบสีเย็น
  ให้ผีเห็นแค่บางส่วน (ตา เงา มือ) ไฟกะพริบตรงจังหวะตกใจ

## ตรวจ
ระหว่างแก้ใช้ `free.py peek` (เร็ว) รอบสุดท้าย `free.py snap` ทุกช็อต: หน้าไม่ถูกบัง/ไม่จ้า · สีหน้าถูกอารมณ์ · ของไม่ทะลุกัน · ของสำคัญอยู่ในเฟรม
เรนเดอร์ช้ากว่าการ์ตูน 2D · เงา `mapSize` 1024-2048 พอ

## สูตรพลังและหลักการขยับ (ศึกษาวิธี ปรับขนาด สี จังหวะ ตามงานและคำสั่งลูกค้า ทุกอย่างเปิด/ปิดแยกกันได้)
หลักการขยับ: **เตรียมท่า → ทำ → ค้างตามแรง** (ถอยก่อนพุ่ง เลยเป้านิดแล้วเข้าที่) · การเดินให้ก้าวตรงกับระยะที่ตัวละครขยับจริง ไม่ให้เท้าไถล
ถ้ามีเรฟ ใช้ตัวเลขจาก `analyze.py refbrief` (จังหวะขยับ Hz ของช็อตที่เดิน/ปล่อยพลัง) เป็นความถี่ก้าวและความเร็ว
```js
function anticip(k){k=Math.min(1,Math.max(0,k));if(k<.3)return -.18*Math.sin(k/.3*Math.PI/2);const u=(k-.3)/.7;return -.18+(1.18+.12*Math.sin(u*Math.PI))*(1-Math.pow(1-u,3));}
// เดินตามระยะจริง: dist = ระยะสะสม ณ เวลา t · stride = ความยาวก้าว
function walkAt(p,dist,stride){const u=p.userData,s=Math.sin(dist/stride*Math.PI);u.body.position.y=Math.abs(s)*.14-.07;
  u.legs.forEach((l,i)=>l.rotation.x=(i?-s:s)*.65);u.arms.forEach((a,i)=>a.rotation.x=(i?s:-s)*.65);}
// รวมพลัง: ละอองไหลเข้าหามือช่วง len ก่อนเวลา t0
function charge(wisps,hand,t,t0,len){const k=Math.min(1,Math.max(0,(t-(t0-len))/len));wisps.forEach((w,i)=>{const a=i*2.399,r=(1-k)*3+.1;
  w.position.set(hand.x+Math.cos(a)*r,hand.y+Math.sin(a*1.3)*r*.7,hand.z+Math.sin(a)*r*.5);w.visible=k>0&&k<1;});}
// ปล่อย: วงคลื่นขยาย (ring เป็นวงแบน วัสดุ additive) + แสงวาบ (PointLight) ที่ t0
function burst(ring,light,t,t0){const k=Math.max(0,t-t0);ring.visible=k>0&&k<1.2;const s=1+k*18;ring.scale.set(s,s,1);
  ring.material.opacity=Math.max(0,1-k/1.2);light.intensity=k>0?40*Math.exp(-k*6):0;}
// จอสั่น: บวกค่านี้เข้าตำแหน่งกล้อง · amp หน่วยฉาก
function shake(t,t0,amp,dur){const k=t-t0;if(k<0||k>dur)return[0,0];const f=(1-k/dur)*amp;return[Math.sin(k*90)*f,Math.cos(k*77)*f];}
// ลำแสง: m = กระบอก (CylinderGeometry รัศมี 1 สูง 1, วัสดุ additive) ยืดจาก from ไป to ภายใน len วินาที
function beam(m,from,to,t,t0,len){const k=Math.min(1,Math.max(0,(t-t0)/len)),d=new THREE.Vector3().subVectors(to,from),L=d.length()*k,p=1+.15*Math.sin(t*40);
  m.visible=k>0;m.position.copy(from).addScaledVector(d.clone().normalize(),L/2);m.scale.set(p,Math.max(L,1e-4),p);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0,1,0),d.clone().normalize());}
```
รอยแตกพื้น: กล่องแบนเรืองสีส้ม วางสุ่มด้วย `rnd()` มีเมล็ด ให้ `emissiveIntensity` ไล่ขึ้นตามเวลา · เปลี่ยนสีพลังตามเรื่อง (ฟ้า ส้ม เขียว ม่วง) ไม่ล็อกสี

## แสงฟุ้งทั้งภาพ (bloom) — สวิตช์เปิด/ปิด ลูกค้าไม่เอาก็ใช้ `R.render(S,cam)` ปกติ
ส่วนสว่างของภาพฟุ้งออกเหมือนเอนจินเกม ใช้แทน `R.render(S,cam)` ใน `draw(t)` · `W,H` = ขนาดจริงของผืน (ผืนครึ่ง 540x960 ที่ pixelRatio 2 = 1080x1920) · เรนเดอร์ช้าลงราว 1.3–2 เท่า
```js
function makeBloom(R,W,H){const o={minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter},rt=new THREE.WebGLRenderTarget(W,H,o),a=new THREE.WebGLRenderTarget(W>>1,H>>1,o),b=new THREE.WebGLRenderTarget(W>>1,H>>1,o);
  const quad=new THREE.Mesh(new THREE.PlaneGeometry(2,2)),oc=new THREE.OrthographicCamera(-1,1,1,-1,0,1),sc=new THREE.Scene();sc.add(quad);
  const mat=(f,u)=>new THREE.ShaderMaterial({uniforms:u,vertexShader:"varying vec2 v;void main(){v=uv;gl_Position=vec4(position,1.);}",fragmentShader:f,depthTest:false,depthWrite:false});
  const bright=mat("uniform sampler2D t;uniform float th;varying vec2 v;void main(){vec4 c=texture2D(t,v);float l=max(c.r,max(c.g,c.b));gl_FragColor=vec4(c.rgb*smoothstep(th,th+.25,l),1.);}",{t:{value:null},th:{value:.72}});
  const blur=mat("uniform sampler2D t;uniform vec2 d;varying vec2 v;void main(){vec4 s=texture2D(t,v)*.227;s+=(texture2D(t,v+d*1.38)+texture2D(t,v-d*1.38))*.316;s+=(texture2D(t,v+d*3.23)+texture2D(t,v-d*3.23))*.07;gl_FragColor=s;}",{t:{value:null},d:{value:new THREE.Vector2()}});
  const comp=mat("uniform sampler2D t,g;uniform float k;varying vec2 v;void main(){vec3 c=texture2D(t,v).rgb+texture2D(g,v).rgb*k;gl_FragColor=vec4(pow(c,vec3(1./2.2)),1.);}",{t:{value:null},g:{value:null},k:{value:.9}});
  const pass=(m,from,to)=>{quad.material=m;m.uniforms.t.value=from.texture;R.setRenderTarget(to);R.render(sc,oc);};
  return function(S,cam,strength,th){R.setRenderTarget(rt);R.render(S,cam);bright.uniforms.th.value=th==null?.72:th;pass(bright,rt,a);
    for(let i=0;i<3;i++){blur.uniforms.d.value.set(2.2/(W>>1),0);pass(blur,a,b);blur.uniforms.d.value.set(0,2.2/(H>>1));pass(blur,b,a);}
    comp.uniforms.g.value=a.texture;comp.uniforms.k.value=strength;pass(comp,rt,null);};}
// ใช้: const bloom=makeBloom(R,1080,1920); ใน draw(t): bloom(S,cam,0.9); (strength 0 = ไม่ฟุ้ง) ถ้าสีผิดเพี้ยน ปรับเกณฑ์ที่ th
```
