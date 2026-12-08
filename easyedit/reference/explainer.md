# คลิปสอน/อธิบาย — จอแบ่ง + แผนภาพตรงคำพูด

แบบคลิป "3 Skill ที่ควรสอนให้ AI": แผงสีครีมด้านบน (แผนภาพอธิบาย) + วิดีโอคนพูดด้านล่าง
+ ซับเล็กสีขาว + คำเน้นตัวใหญ่สีส้ม ใช้กับคลิปสอน รีวิว อธิบายขั้นตอน เล่าเป็นข้อๆ

## กฎเหล็ก: ภาพต้องตรงกับคำพูด
1. **ทุกช่องเวลาใช้ `"@คำที่พูด"`** ห้ามเดาวินาทีเอง — ระบบหาเวลาจากซับให้ (ดูรูปแบบด้านล่าง)
2. **ภาพต้องแสดงสิ่งที่กำลังพูดอยู่ตอนนั้นจริงๆ** พูดว่า "ส่งลิงก์ให้ AI" → ภาพลิงก์ → AI,
   พูด "เปิดไม่ได้" → ✕ ขึ้นตอนคำนั้น, พูดรายการ 3 อย่าง → เช็กลิสต์ติ๊กทีละข้อตอนพูดแต่ละคำ
3. ข้อความบนภาพใช้คำเดียวกับที่พูด (สรุปให้สั้นได้ แต่ห้ามเปลี่ยนความหมาย ข้อมูลที่ลูกค้าสั่งเพิ่มใส่ได้)
4. แต่ละช่วงของเรื่อง (หัวข้อ 1, 2, 3…) = ชุดแผนภาพหนึ่งชุด จบเมื่อขึ้นหัวข้อถัดไป
   (`"end": "@หัวข้อถัดไป-0.15"`)
5. หลัง render ระบบพิมพ์ `⚠ กราฟิก: ไม่พบคำว่า …` ถ้าหาคำไม่เจอ → แก้คำให้ตรงกับซับ แล้ว render ใหม่
   ดูเวลาที่แปลงแล้วได้ใน `graphics.resolved.json`

### รูปแบบเวลา
| เขียน | ความหมาย |
|---|---|
| `"@เปิดได้"` | เริ่มตอนพูดคำนี้ (ครั้งแรกหลังจุดเริ่มของชิ้นนั้น) |
| `"@เปิดได้>"` | ตอนพูดคำนี้จบ |
| `"@สกิล#2"` | ครั้งที่ 2 ที่พูดคำนี้ในคลิป |
| `"@ความเร็ว-0.2"` | ขยับก่อน/หลัง (วินาที) |
| ไม่ใส่ `end` | แสดง `dur` วินาที (ค่าเริ่มต้น 3) |
ใช้ได้ทุกช่องที่ชื่อ `start`, `end`, `at` หรือลงท้าย `_at` (เช่น `status_at`, `marker_at`)
ใช้กับกราฟิกทุกชนิดได้ ไม่ใช่แค่คลิปสอน

## edit.json
```json
{"layout": {"type": "split", "panel": 0.4, "bg": "#F3EFE6"}, "subtitles": {"file": "a1.subs.json", "style": {"size": 0.05, "margin": 0.36, "highlight_color": "#F07F1E", "emphasis": ["ง่ายขึ้นทันที", "1. Caveman", "2. Agent Reach", "เปิดไม่ได้", "3. Full-Stack", "ผมส่งให้ทันที"]}}, "graphics": "graphics.json"}
```
- `layout.panel` = สัดส่วนแผงบน (0.35–0.45), `bg` สีแผง, `panel_position`: top/bottom
- ซับอยู่ในส่วนวิดีโอ: `margin` ≈ 0.3–0.38, `size` ≈ 0.05 (ใหญ่หนา)
- `emphasis` = วลีที่จะเป็น**คำเน้นตัวใหญ่สีส้ม**ใต้ซับเล็ก — ต้องเป็นข้อความที่อยู่ในซับช่วงนั้นเป๊ะ
  (เลือกจากรายการที่ `auto.py subs` พิมพ์ออกมา) ~1 วลีทุก 3–5 วินาที: ชื่อหัวข้อ ผลลัพธ์ ประโยคเด็ด
  ปรับได้: `emphasis_color`, `emphasis_size`

## แผนภาพทั้งหมด (graphics.json)
| type | ใช้ตอน | ค่าสำคัญ |
|---|---|---|
| `heading` | หัวข้อแผง (มีเลขกลมได้) | `text` (`*คำ*` = สีเน้น), `number` |
| `step_cards` | บอกว่ามีกี่ข้อ (1 2 3) | `count`, `active`, `changes: [{"at": "@…", "active": 2}]` |
| `pill` | ป้ายสั้นสรุป | `text`, `icon`, `style`: dark / accent / danger / light |
| `doc_card` | เอกสาร/คำตอบยาว | `text` (หัวการ์ด), `lines`, `highlight_at`, `magnifier_at` |
| `flow` | A → B (ส่งอะไรให้อะไร, ก่อน → หลัง) | `from`/`to`: `{"kind": doc/url/box/card/icon, "text", "icon"}`, `to_at`, `status`: x/check, `status_at` |
| `browser` | หน้าเว็บ/แอป | `scan_at` (แถบสแกน), `marker_at` + `marker_label` (จุดแดงชี้) |
| `checklist` | รายการหลายข้อ ติ๊กทีละข้อ | `items: [{"text", "at": "@…"}]` |
| `icon_badge` | ไอคอนใหญ่ (เตือน, ไอเดีย, เงิน…) | `icon`, `label`, `size`, `color` |
| `comment_input` | ชวนคอมเมนต์ | `text` (พิมพ์เอง), `type_at`, `reply`, `reply_at`, `placeholder` |

ไอคอนเพิ่ม: triangle-alert globe arrow-right arrow-up file-text youtube link-2 circle-x list-checks
book-open graduation-cap pen-line user (+ ชุดใน effects.md) · ถ้าต้องการภาพที่ไม่มีในคลัง ใช้ `custom`
ธีมสี: `"theme": {"accent": "#F07F1E"}` (ส้ม) เปลี่ยนได้ทั้งชุด · ทุกชิ้นปรับขนาดด้วย `"scale"`
ย้ายกราฟิกทั้งชุดพร้อมกัน (ให้ตำแหน่งตรงกับเรฟ): `"zoom": {"y": 0.06}` เลื่อนลง 6% ของจอ · `{"scale": 1.2, "origin": [0.5, 0]}` ขยายทั้งชุด
— เทียบภาพนิ่งเรฟกับของเราที่เวลาเดียวกันก่อน ถ้าชิ้นงานขนาดเท่ากันแต่ตำแหน่งต่าง ใช้ `y` อย่าใช้ `scale`

## ตัวอย่างเต็ม (ทดสอบแล้ว ตรงกับคลิปเรฟทุกจังหวะ)
```json
{"theme": {"accent": "#F07F1E"}, "zoom": {"y": 0.06}, "items": [
  {"type": "heading", "text": "3 Skill ที่ควร*สอนให้ AI*", "start": "@3 skill", "end": "@1. Caveman-0.15"}, 
  {"type": "step_cards", "count": 3, "active": 1, "start": "@3 skill", "end": "@1. Caveman-0.15"}, 
  {"type": "pill", "text": "ทำงานง่ายขึ้นทันที", "icon": "zap", "start": "@ง่ายขึ้นทันที", "end": "@1. Caveman-0.15", "y": 0.27}, 
  {"type": "heading", "number": 1, "text": "Caveman", "start": "@1. Caveman", "end": "@แต่ถ้างาน-0.1"}, 
  {"type": "flow", "from": {"kind": "doc", "text": "คำตอบปกติ"}, "to": {"kind": "card", "text": "Caveman"}, "start": "@1. Caveman", "to_at": "@ตอบสั้น", "end": "@แต่ถ้างาน-0.1"}, 
  {"type": "pill", "text": "สั้น · ตรงประเด็น", "style": "accent", "start": "@เนื้อหาสำคัญ", "end": "@แต่ถ้างาน-0.1", "x": 0.68, "y": 0.33}, 
  {"type": "heading", "text": "งานละเอียด *ควรระวัง*", "start": "@แต่ถ้างาน", "end": "@2. Agent Reach-0.15"}, 
  {"type": "doc_card", "text": "", "lines": 8, "magnifier_at": "@ความละเอียด", "start": "@แต่ถ้างาน", "end": "@2. Agent Reach-0.15", "x": 0.33}, 
  {"type": "icon_badge", "icon": "triangle-alert", "label": "ระวังไว้นิดนึง", "start": "@ควรระวัง", "end": "@2. Agent Reach-0.15", "x": 0.68}, 
  {"type": "heading", "number": 2, "text": "Agent Reach", "start": "@2. Agent Reach", "end": "@แต่พอใส่-0.1"}, 
  {"type": "flow", "from": {"kind": "url", "text": "https://youtube.com/..."}, "to": {"kind": "box", "text": "AI"}, "start": "@ส่งลิงก์", "to_at": "@ให้ AI", "status": "x", "status_at": "@เปิดไม่ได้", "end": "@แต่พอใส่-0.1"}, 
  {"type": "pill", "text": "เปิดลิงก์ไม่ได้", "style": "danger", "start": "@เปิดไม่ได้", "end": "@แต่พอใส่-0.1", "y": 0.31}, 
  {"type": "heading", "text": "ใส่แล้ว *เปิดได้ทันที*", "start": "@แต่พอใส่", "end": "@3. Full-Stack-0.15"}, 
  {"type": "flow", "from": {"kind": "url", "text": "https://youtube.com/..."}, "to": {"kind": "box", "text": "AI"}, "start": "@แต่พอใส่", "to_at": "@ตัวนี้", "status": "check", "status_at": "@เปิดได้", "end": "@3. Full-Stack-0.15"}, 
  {"type": "pill", "text": "เว็บ", "icon": "globe", "start": "@ทั้งเว็บ", "end": "@3. Full-Stack-0.15", "x": 0.3, "y": 0.33}, 
  {"type": "pill", "text": "YouTube", "icon": "youtube", "start": "@YouTube", "end": "@3. Full-Stack-0.15", "x": 0.55, "y": 0.33}, 
  {"type": "heading", "number": 3, "text": "Full-Stack Audit", "start": "@3. Full-Stack", "end": "@ใครที่อยาก-0.15"}, 
  {"type": "browser", "start": "@3. Full-Stack", "scan_at": "@ช่วยตรวจ", "marker_at": "@ควรแก้", "marker_label": "แก้ตรงนี้", "end": "@ใครที่อยาก-0.15"}, 
  {"type": "pill", "text": "เหมาะกับคนทำเว็บ", "start": "@เหมาะกับคนทำเว็บไซต์", "end": "@ใครที่อยาก-0.15", "x": 0.25, "y": 0.35}, 
  {"type": "checklist", "items": [{"text": "ความปลอดภัย", "at": "@ความปลอดภัย"}, {"text": "ดีไซน์", "at": "@ดีไซน์"}, {"text": "ความเร็ว", "at": "@ความเร็ว"}], "start": "@ความปลอดภัย-0.1", "end": "@ใครที่อยาก-0.15"}, 
  {"type": "heading", "text": "อยากติดตั้ง *คอมเมนต์เลย*", "start": "@ใครที่อยาก", "end": 32.2}, 
  {"type": "comment_input", "text": "สกิล", "type_at": "@สกิล", "reply": "ผม*ส่งให้ทันที*", "reply_at": "@ผมส่ง", "start": "@ใครที่อยาก", "end": 32.2}
 ]}
```
