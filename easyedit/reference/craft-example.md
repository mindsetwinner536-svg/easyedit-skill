# ตัวอย่างระดับฝีมือ (ศึกษาเทคนิค ไม่ใช่แม่แบบ)

**ห้ามใช้ตัวละคร ทรงผม ชุด สี หรือฉากนี้ซ้ำในงานลูกค้า** ออกแบบใหม่ตามเรื่องทุกครั้ง
**ห้ามคัดลอกพิกัด** ก่อนวาดให้ตัดสินใหม่จากเรื่อง: ทรงหัว (กลม/รี/เหลี่ยมมน/คางแหลม) ทรงตาและระยะห่างตา รูปคิ้ว จมูก สัดส่วนหัวต่อตัว
อย่างน้อย 3 ข้อต้องต่างจากตัวอย่างนี้ชัดเจน
สิ่งที่ให้ดู: เส้นขอบเข้มรอบทุกชิ้น · เงาข้างหน้า/ไฮไลต์ผม · ตาหลายชั้น (ตาขาว ม่านตา ประกาย เปลือกตา) · ปากหลายแบบสลับด้วย opacity ·
แยกกลุ่มชิ้นมี id ให้ขยับ · เต็มตัว · การขยับพื้นฐานตลอดเวลา + ฟังก์ชันสั้นเปลี่ยนสีหน้า คิ้ว สายตา

## ตัวละคร 1 ตัว (viewBox 300x480, id ขึ้นต้นด้วย `a`)
```html
<svg width="300" height="480" viewBox="0 0 300 480">
<g id="ahairB"><path d="M38 150 C30 30 270 30 262 150 L270 292 C240 306 222 292 214 270 L86 270 C78 292 60 306 30 292Z" fill="#2b1a1c" stroke="#15152f" stroke-width="8" stroke-linejoin="round"/></g>
<g id="abody">
 <path d="M112 392 L108 466 L142 466 L146 392Z M154 392 L158 466 L192 466 L188 392Z" fill="#f0bd96" stroke="#15152f" stroke-width="7" stroke-linejoin="round"/>
 <path d="M104 462 h42 v14 h-46z M154 462 h42 l4 14 h-46z" fill="#2a2a4a" stroke="#15152f" stroke-width="6" stroke-linejoin="round"/>
 <path d="M96 340 L204 340 L220 400 L80 400Z" fill="#2d3561" stroke="#15152f" stroke-width="7" stroke-linejoin="round"/>
 <path d="M100 262 C84 280 80 320 90 350 L210 350 C220 320 216 280 200 262 C175 250 125 250 100 262Z" fill="#e9eefb" stroke="#15152f" stroke-width="8" stroke-linejoin="round"/>
 <path d="M150 256 L132 280 L150 292 L168 280Z" fill="#fff" stroke="#15152f" stroke-width="4" stroke-linejoin="round"/>
 <path d="M150 292V348" stroke="#b9c2dc" stroke-width="3"/><circle cx="150" cy="310" r="3.5" fill="#8d97b8"/><circle cx="150" cy="330" r="3.5" fill="#8d97b8"/>
 <path d="M186 270 C206 300 206 330 200 348" stroke="#c9d2ec" stroke-width="12" fill="none" stroke-linecap="round"/>
 <g id="aarmL"><path d="M102 270 C72 288 62 330 62 362 L88 366 C90 336 98 312 114 296Z" fill="#e9eefb" stroke="#15152f" stroke-width="7" stroke-linejoin="round"/><circle cx="75" cy="378" r="17" fill="#f0bd96" stroke="#15152f" stroke-width="6"/></g>
 <g id="aarmR"><path d="M198 270 C228 288 238 330 238 362 L212 366 C210 336 202 312 186 296Z" fill="#e9eefb" stroke="#15152f" stroke-width="7" stroke-linejoin="round"/><circle cx="225" cy="378" r="17" fill="#f0bd96" stroke="#15152f" stroke-width="6"/></g>
</g>
<g id="ahead">
 <circle cx="54" cy="180" r="17" fill="#f6c8a2" stroke="#15152f" stroke-width="6"/><circle cx="246" cy="180" r="17" fill="#f6c8a2" stroke="#15152f" stroke-width="6"/>
 <path d="M56 140 C56 70 244 70 244 140 L242 188 C238 244 190 262 150 262 C110 262 62 244 58 188Z" fill="#ffd3ae" stroke="#15152f" stroke-width="8" stroke-linejoin="round"/>
 <path d="M226 130 C246 190 222 244 160 258 C206 258 240 232 242 188 L244 140Z" fill="#eeb58d" opacity=".7"/>
 <ellipse cx="82" cy="210" rx="20" ry="11" fill="#ff8f8f" opacity=".5"/><ellipse cx="218" cy="210" rx="20" ry="11" fill="#ff8f8f" opacity=".5"/>
 <g id="aeyeL"><ellipse cx="108" cy="176" rx="21" ry="25" fill="#fff"/><g id="airisL"><circle cx="108" cy="179" r="17" fill="#2a1b2e"/><circle cx="108" cy="182" r="10" fill="#0e0812"/><circle cx="115" cy="171" r="6.5" fill="#fff"/><circle cx="102" cy="188" r="3" fill="#fff" opacity=".8"/></g><path d="M85 164 Q108 143 131 164" stroke="#15152f" stroke-width="8" fill="none" stroke-linecap="round"/></g><g id="aeyeR"><ellipse cx="192" cy="176" rx="21" ry="25" fill="#fff"/><g id="airisR"><circle cx="192" cy="179" r="17" fill="#2a1b2e"/><circle cx="192" cy="182" r="10" fill="#0e0812"/><circle cx="199" cy="171" r="6.5" fill="#fff"/><circle cx="186" cy="188" r="3" fill="#fff" opacity=".8"/></g><path d="M169 164 Q192 143 215 164" stroke="#15152f" stroke-width="8" fill="none" stroke-linecap="round"/></g>
 <g id="abrowL"><path d="M80 134 Q106 122 132 134" stroke="#2b1a1c" stroke-width="10" fill="none" stroke-linecap="round"/></g>
 <g id="abrowR"><path d="M168 134 Q194 122 220 134" stroke="#2b1a1c" stroke-width="10" fill="none" stroke-linecap="round"/></g>
 <path d="M146 204 q6 6 12 0" stroke="#c9855f" stroke-width="4" fill="none" stroke-linecap="round"/>
 <g id="amNeutral"><path d="M134 232 Q150 236 166 232" stroke="#5a2230" stroke-width="7" fill="none" stroke-linecap="round"/></g>
 <g id="amSmile" opacity="0"><path d="M126 224 Q150 258 174 224Z" fill="#8a2c3c" stroke="#15152f" stroke-width="5" stroke-linejoin="round"/></g>
 <g id="amWorry" opacity="0"><path d="M132 240 Q150 222 168 240" stroke="#5a2230" stroke-width="7" fill="none" stroke-linecap="round"/></g>
 <g id="amScared" opacity="0"><ellipse cx="150" cy="236" rx="15" ry="18" fill="#6a1f30" stroke="#15152f" stroke-width="5"/></g>
 <circle cx="176" cy="240" r="4" fill="#5a2a20"/>
 <path d="M46 168 C34 52 120 34 160 40 C238 40 270 90 254 172 C236 142 228 118 220 100 C186 128 120 134 88 112 C76 128 64 150 46 168Z" fill="#2b1a1c" stroke="#15152f" stroke-width="8" stroke-linejoin="round"/>
 <path d="M84 74 Q130 50 190 62" stroke="#8a6a70" stroke-width="9" fill="none" stroke-linecap="round" opacity=".8"/>
 <path d="M196 84 l26 -10" stroke="#ff6b8a" stroke-width="12" stroke-linecap="round"/>
 <g id="asweat" opacity="0"><path d="M238 128 q18 28 0 38 q-18 -10 0 -38Z" fill="#8fd4ff" stroke="#15152f" stroke-width="4"/></g>
</g></svg>
```

## การขยับ (GSAP บนไทม์ไลน์ `tl`)
```js
const f=(s,a,b,t)=>tl.fromTo(s,a,Object.assign({immediateRender:false},b),t);
// life: breathing, hair, blinking, curtains, lamp
["a","b","c","d"].forEach(p=>{
  tl.fromTo("#"+p+"body",{y:0},{y:3,duration:0.8,repeat:11,yoyo:true,ease:"sine.inOut"},0);
  tl.fromTo("#"+p+"head",{y:0,rotation:-1.5,svgOrigin:"150 260"},{y:4,rotation:1.5,svgOrigin:"150 260",duration:1.15,repeat:7,yoyo:true,ease:"sine.inOut"},0);
  tl.fromTo("#"+p+"hairB",{y:0},{y:4,duration:1.15,repeat:7,yoyo:true,ease:"sine.inOut"},0.08);
  [1.1,3.0,4.7,6.3,8.6].forEach(t=>{ f("#"+p+"eyeL",{scaleY:1,svgOrigin:"108 176"},{scaleY:0.08,svgOrigin:"108 176",duration:0.07,repeat:1,yoyo:true},t); f("#"+p+"eyeR",{scaleY:1,svgOrigin:"192 176"},{scaleY:0.08,svgOrigin:"192 176",duration:0.07,repeat:1,yoyo:true},t); });
});
tl.fromTo(".curt",{skewX:-2},{skewX:3,duration:1.7,repeat:5,yoyo:true,ease:"sine.inOut"},0);
tl.fromTo(".glow",{opacity:1},{opacity:0.72,duration:0.65,repeat:15,yoyo:true,ease:"sine.inOut"},0);
tl.fromTo(".leaf",{rotation:-3},{rotation:3,duration:1.4,repeat:6,yoyo:true,ease:"sine.inOut",transformOrigin:"50% 100%"},0);
const face=(p,m,t)=>["Neutral","Smile","Worry","Scared"].forEach(k=>tl.set("#"+p+"m"+k,{opacity:k===m?1:0},t));
const brow=(p,deg,y,t)=>{ tl.to("#"+p+"browL",{rotation:-deg,y:y,svgOrigin:"106 130",duration:0.25,ease:"back.out(2)"},t); tl.to("#"+p+"browR",{rotation:deg,y:y,svgOrigin:"194 130",duration:0.25,ease:"back.out(2)"},t); };
const look=(p,x,y,t,d)=>tl.to(["#"+p+"irisL","#"+p+"irisR"],{x:x,y:y,duration:d||0.2,ease:"power2.out"},t);
```
