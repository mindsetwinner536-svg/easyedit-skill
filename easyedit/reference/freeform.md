# โหมดอิสระ — สั่งอะไรก็ได้ (HyperFrames เต็มรูปแบบ)

ทั้งคลิปเป็นหน้า HyperFrames (HTML + GSAP) ที่คุณออกแบบเอง วิดีโอของลูกค้าเป็น `<video>` อยู่ในหน้า
ย้าย/ย่อ/หมุน/ใส่กรอบ/มาสก์/แบ่งจอ/ซ้อนหลายจอ/ฉากพื้นหลัง/ตัวอักษรเคลื่อนไหว ได้ทุกแบบ
เหมือนลูกค้าสั่ง Claude Code ให้ตัดใน HyperFrames — ซับ เพลง เสียงเอฟเฟค โทนสี ยังมาจาก edit.json ตามปกติ

**ใช้เมื่อ**: งานการ์ตูน/เล่าเรื่อง/โมชั่น (อ่าน [craft.md](craft.md) ก่อน) / ลูกค้าพิมพ์ "โหมดอิสระ" / สั่งสิ่งที่คลังสำเร็จรูปทำไม่ได้ / เรฟจัดวางวิดีโอแปลกๆ
(**ห้ามตอบว่าทำไม่ได้** ถ้าทำด้วย HTML+CSS+GSAP ได้ ให้ใช้โหมดนี้)
**ไม่ใช้เมื่อ**: งานตัดฟุตเทจทั่วไปที่คลังทำได้ (โหมดปกติเร็วกว่า ประหยัดโควตากว่า ผลคงที่กว่า)

## ขั้นตอน
1. ทำขั้น 0–3 ตามปกติ (ถอดเสียง แก้ซับ `auto.py subs`, เขียน `edit.json` ที่มี `clips` = การตัด)
2. สร้างโปรเจกต์ — คลิปที่ตัดแล้ววางตามเวลาให้ครบ:
   ```bash
   cd /tmp/job && python3 $S/scripts/free.py init
   ```
   ได้ `free/index.html` (ผืนงานครึ่งหนึ่งของไฟล์จริง เช่น 540×960 — ไฟล์จริงขยาย 2 เท่าให้เอง คมเท่าเดิม)
   และ `free/cues.json` (เวลาคำพูดในคลิปที่ตัดแล้ว บรรทัดละช่วง + เวลาทีละคำ)
3. คู่มือ HyperFrames ฉบับเต็ม (ชุดเดียวกับ Claude Code) — path พิมพ์ออกมาตอน init
   (ไฟล์ไหนไม่มีให้ข้าม · ไม่ต้องทำขั้นสัมภาษณ์ผู้ใช้หรือส่งต่อสกิลอื่นตามคู่มือนั้น)
   อ่าน `SKILL.md` ของมัน 1 ครั้ง และ `references/format.md` / `references/gsap.md` เฉพาะตอนต้องใช้
4. เขียน `free/index.html` (heredoc เดียว) → ตรวจ → ดูภาพนิ่ง:
   ```bash
   python3 $S/scripts/free.py lint && python3 $S/scripts/free.py snap 1 4.5 8 12
   ```
   `snap` เรนเดอร์ตัวอย่างทั้งคลิปครั้งเดียว (เก็บแคช — render preview ต่อจากนี้ไม่ต้องทำซ้ำ) แล้วได้ `free/snap.jpg` แผ่นเดียว
5. ใส่ `"free": "free"` ใน edit.json แล้ว `auto.py render preview && auto.py wait` (ซับ/เพลง/เสียง/สี ใส่ทับให้)
6. "บันทึก" = `auto.py render final` ตามปกติ

**ตรวจเร็วระหว่างแก้**: `free.py peek 1 4.5 8` ถ่ายเฉพาะเฟรม (ไม่มีซับ) ใช้ `snap` รอบสุดท้ายเพื่อตรวจซับ

## กฎของหน้า (lint จะฟ้องถ้าผิด)
- `<video id="segN">` คือท่อนที่ตัดไว้ **ห้ามแก้** `data-start` `data-duration` `data-media-start` `data-playback-rate`
  (เสียงพูด/ซับผูกกับเวลานี้) — จะจัดวางให้ครอบด้วย `<div>` ที่ไม่มี data-start แล้วแต่งที่ div นั้น
- อยากได้ภาพเดียวกันหลายจอ (แบ่ง 3 ช่อง, เงาสะท้อน, พื้นหลังเบลอจากคลิปเดียวกัน) → เพิ่ม `<video class="clip" muted playsinline>`
  ที่ src/เวลา**เหมือน**ท่อนนั้นทุกค่า (มีเสียงได้แค่ตัวเดียว)
- แอนิเมชันใช้ transform เท่านั้น: `x y scale rotation opacity` (+ `borderRadius`, `filter`, `clipPath`)
  **ห้าม** tween `left top width height` (ภาพกระตุก — lint error) จัดขนาดตั้งต้นด้วย CSS แล้วใช้ scale
- ใช้ `tl.fromTo` / `tl.to` / `tl.set` ใส่เวลาเป็นวินาทีจาก cues.json — ห้าม `play()` ห้ามสุ่ม (ทุกเฟรมต้องเหมือนเดิมทุกครั้ง)
- ฟอนต์ไทยในหน้า: `Kanit` `Sarabun` `Prompt` `Mitr` (ฝังให้แล้ว) — อีโมจิใช้ได้
- รูปของลูกค้า: copy เข้า `free/assets/` แล้วใช้ `src="assets/ชื่อไฟล์"` · ไอคอนในคลัง: `$S/icons/ชื่อ.svg` copy เข้ามาเหมือนกัน
- ซับ: ระบบใส่ทับให้หลังเรนเดอร์ (สไตล์จาก edit.json) อย่าทำซ้ำในหน้า — ถ้าลูกค้าอยากได้ซับแบบพิเศษที่ทำใน HTML
  ให้ใช้ `words` ใน cues.json แล้วใส่ `"hidden": true` ใน `subtitles` ของ edit.json
- เปลี่ยนฉากในหน้าได้อิสระ (ปัด หมุน ซูม มาสก์) แต่**อย่าเลื่อนเวลาท่อนวิดีโอ** — `transition`/`layout`/`background`
  ของ edit.json ไม่ใช้ในโหมดนี้ (ทำในหน้าแทน) ส่วน `sfx` `music` `color` ใช้ได้ปกติ
- เวลาจังหวะเยอะ ให้ประกาศ `const T = {hook: 0.0, step1: 6.12, ...}` บนสุดของสคริปต์ แล้วอ้าง `T.step1`
  (สั่งตัดใหม่จะแก้ที่เดียว)

## สั่งตัดใหม่หลังออกแบบแล้ว
แก้ `clips` ใน edit.json → `free.py sync` (ปรับเวลาของ segN + ความยาวทั้งหน้า + cues.json ให้เอง)
→ อัปเดต `T` ตาม cues.json ใหม่ → lint → snap

## เวลา (เครื่อง Claude 4 คอร์)
ตัวอย่าง ~1.5 เท่าของความยาวคลิป · ไฟล์จริง 1080 ~6 เท่า (คลิป 2 นาที ≈ 12 นาที) → บอกลูกค้าก่อน
งานที่มีหลายวิดีโอซ้อนบนจอพร้อมกันจะช้าขึ้นตามจำนวน

## ตัวอย่าง: คลิปในการ์ดเอียงบนพื้นตาราง แล้วขยายเต็มจอตอนเปลี่ยนเรื่อง (ทดสอบแล้ว)
```html
<style>
#bg{position:absolute;inset:0;background:radial-gradient(circle at 30% 20%,#2b6cff,#0b1026 70%)}
#stage{position:absolute;left:0;top:0;width:540px;height:960px;border-radius:44px;overflow:hidden;
  box-shadow:0 0 0 6px #fff,0 30px 80px rgba(0,0,0,.6)}
#ttl{position:absolute;left:0;top:70px;width:540px;text-align:center;color:#fff;font:700 58px "Kanit"}
</style>
<div id="main" ...>
  <div id="bg"></div>
  <div id="ttl"><b>3 Skill</b><br/>ที่ควรสอน AI</div>
  <div id="stage">  <!-- ครอบ segN ทุกตัว (ไม่มี data-start) -->
    <video id="seg0" class="clip seg" ...></video> ...
  </div>
</div>
<script>
const T = {cut: 5.7};
tl.fromTo("#stage",{scale:0.72,y:950,rotation:-10},{scale:0.72,y:90,rotation:-3,duration:0.7,ease:"back.out(1.4)"},0);
tl.fromTo("#ttl",{opacity:0,y:-40},{opacity:1,y:0,duration:0.5},0.3);
tl.to("#ttl",{opacity:0,y:-40,duration:0.3},T.cut-0.1);
tl.to("#stage",{scale:1,y:0,rotation:0,borderRadius:0,duration:0.5,ease:"power3.inOut"},T.cut);
</script>
```
