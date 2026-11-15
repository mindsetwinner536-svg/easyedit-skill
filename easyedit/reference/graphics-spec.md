# graphics.json — กราฟิกเคลื่อนไหว (HyperFrames)

render.py เรียก `graphics.py` ให้เองตามขนาดภาพ/fps ของแต่ละรอบ (มีแคช) ได้วิดีโอพื้นใสซ้อนบนคลิป
**เวลา `start`/`end` = วินาทีในคลิปที่ตัดแล้ว** · `x`,`y` = จุดกึ่งกลาง เป็นสัดส่วนของจอ (0–1)

```json
{"items": [
  {"type": "title", "text": "ไม่ต้องตัดเอง\n*AI* ตัดให้", "start": 0, "end": 3, "y": 0.15},
  {"type": "label", "text": "HOW TO • 6 ขั้นตอน", "start": 0.3, "end": 3, "y": 0.07, "bg": "#FFD400", "color": "#111"},
  {"type": "callout", "text": "กดตรงนี้", "start": 5, "end": 7, "x": 0.6, "y": 0.5, "arrow": "down", "loop": "pulse"},
  {"type": "number", "text": "1", "start": 8, "end": 10, "x": 0.12, "y": 0.1, "anim_in": "drop"},
  {"type": "lower_third", "text": "ครูนิดหน่อย", "subtext": "สอนใช้ AI", "start": 12, "end": 16},
  {"type": "sticker", "text": "🔥", "start": 9, "end": 12, "x": 0.82, "y": 0.2},
  {"type": "title", "text": "พิมพ์ *AI* มาในไลน์", "start": 30, "end": 34, "anim_in": "typewriter",
   "by_aspect": {"16:9": {"y": 0.2, "size": 0.05}}}
]}
```

## ชนิด (type)
| type | ใช้ทำ |
|---|---|
| title | พาดหัวตัวใหญ่ขอบหนา (`*คำ*` = สีเน้น, `\n` = ขึ้นบรรทัด) |
| label | ป้ายมีพื้นสี มุมมน (ป้ายส้ม/เขียวแบบรีล) |
| callout | กล่องข้อความ + หัวลูกศร `arrow`: down/up/left/right |
| lower_third | แถบชื่อด้านล่างซ้าย + `subtext` |
| number | ตัวเลขใหญ่ (ขั้นตอนที่ 1, 2, 3) |
| sticker | อีโมจิ/คำสั้นๆ ขยับดุ๊กดิ๊ก |
| custom | เขียนเอง: `html`, `css`, `js` (ใช้ `tl` timeline ของ GSAP, ค่า `W`,`H`) |

## ค่าที่ปรับได้ทุกชนิด
`size` (สัดส่วนความสูงจอ), `font`, `weight`, `color`, `bg`, `stroke` (สีขอบ), `stroke_px` (ความหนาขอบ
ค่าเริ่มต้น 10 ที่จอ 1080), `shadow` (true/false), `shadow_px` (4), `shadow_opacity` (0.55), `accent`,
`radius`, `anchor` (center/left/right), `style` (CSS เพิ่ม),
`anim_in`: pop · fade · slide_up · slide_down · slide_left · slide_right · bounce · zoom_blur · drop · typewriter
`anim_out`: fade · pop · slide_up · slide_down · slide_left · slide_right · none
`loop` (ระหว่างแสดง): pulse · float · wiggle
`by_aspect`: ค่าที่ใช้แทนเฉพาะบางขนาดภาพ เช่น `{"16:9": {"y": 0.2}}`

## กฎวาง
- 9:16: หลีกเลี่ยง 12% บนสุด และ 25% ล่างสุด (UI ของแอปบัง) ยกเว้นตั้งใจ
- อย่าทับหน้าคน และอย่าทับซับ — ดูภาพจาก `analyze.py frames` ก่อนส่งทุกครั้ง
- ข้อความบนจอควรสั้น (≤ 2 บรรทัด, บรรทัดละ ≤ ~14 ตัวอักษรในแนวตั้ง) ค้างอย่างน้อย 1.5 วิ
- custom: ระบบห่อ html ให้เป็น element ที่มีเวลา start/end แล้ว (ตัวที่จะขยับใช้ selector `#gN .in` หรือ id ของตัวเอง)
  และแอนิเมชันต้องอยู่ใน `tl` เท่านั้น (ห้ามใช้ setTimeout/CSS animation — ภาพจะไม่ตรงเฟรม)
