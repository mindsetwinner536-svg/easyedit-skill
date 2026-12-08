# โหมดเอฟเฟค — การ์ด UI ลอย สไตล์รีลขายของ/เทค

ใส่ใน `graphics.json` เหมือนกราฟิกอื่น (`items`) วิดีโอเต็มจอ เอฟเฟคซ้อนด้านบนเป็นชั้นพื้นใส
เวลา = เวลาในคลิปที่ตัดแล้ว · x/y = จุดกึ่งกลาง (0–1) · ทุกชิ้นปรับขนาดได้ด้วย `"scale": 1.2`
สีทั้งชุดมาจาก `theme` (ค่าเริ่มต้นธีมฟ้า) ลูกค้าสั่งเปลี่ยนสีได้ เช่น `"theme": {"accent": "#FF7A1A"}`

```json
{"theme": {"accent": "#3DA5FF"}, "brand": {"name": "ชื่อแบรนด์ลูกค้า"},
 "items": [
  {"type": "icons_pop", "icons": ["film", "scissors", "sparkles", "bot"], "start": 0.5, "end": 3.2, "cross_at": 1.8, "y": 0.22},
  {"type": "app_window", "text": "Exporting...", "progress": 87, "start": 3.5, "end": 6.5, "y": 0.24},
  {"type": "listening", "label": "AI", "text": "กำลังฟัง...", "start": 7, "end": 9.5, "y": 0.2},
  {"type": "flash", "start": 9.8, "end": 10.2}
 ]}
```

## เอฟเฟคทั้งหมด
| type | คืออะไร | ค่าที่ใช้บ่อย |
|---|---|---|
| `icons_pop` | ไอคอนเด้งเรียงทีละตัว | `icons` (ชื่อไอคอนหรือรูป) · `cross_at` (เวลาที่วงแดงขีดฆ่า) · `icon_size` |
| `app_window` | หน้าต่างโปรแกรมลอย + แถบความคืบหน้าวิ่ง | `title`, `text`, `progress`, `icon`, `rotate`, `width` |
| `listening` | การ์ดไมค์ "กำลังฟัง..." + คลื่นเสียงขยับ | `label`, `text`, `icon` |
| `flash` | แฟลชสว่างเต็มจอ ใช้เปลี่ยนช่วง/เน้นจังหวะ | `start`/`end` ห่าง ~0.4 วิ · `color`, `strength` |

เอฟเฟคเดิมยังใช้ร่วมได้: `title`, `label`, `callout`, `lower_third`, `number`, `sticker`, `custom`
(ดู graphics-spec.md) — ถ้าต้องการอะไรที่ไม่มีในคลัง เขียน `custom` เอง

## ไอคอนและรูป
- ชื่อไอคอนในคลัง (Lucide, ไลเซนส์ ISC): calendar zap code users tag mic check folder message-circle
  play star heart shopping-cart clock gift flame scissors film sparkles bell send rocket trending-up
  dollar-sign download upload x circle-check badge-percent lightbulb target trophy video camera
  wand-sparkles bot brain phone mail map-pin link lock shield-check thumbs-up eye percent truck
  package smartphone monitor music image layers cpu settings search
- อีโมจิใส่ตรงๆ ได้ (เช่น `"icon": "🔥"`)
- โลโก้แอปในสกิล: `"logo:capcut"`, `"logo:premiere"`, `"logo:chatgpt"`, `"logo:claude"`, `"logo:deepseek"`, `"logo:antigravity"`
  (เช่น `icons_pop` โชว์แอปเดิมแล้วขีดฆ่า: `"icons": ["logo:premiere", "logo:capcut"]`)
- **รูปของลูกค้า**: ใส่ path ไฟล์ที่แนบมาในช่อง `image`, `icon` หรือในรายการ `icons` ระบบ copy ให้เอง
  (เช่นไอคอนแอปจริงที่ลูกค้าส่งมา, โลโก้)
- มีรูปโลโก้จากลูกค้าให้ใช้รูปจริง ถ้าไม่มี และลูกค้าสั่งให้ทำโลโก้/ไอคอนของแบรนด์ ก็วาดให้ได้ ไม่ต้องถามเรื่องสิทธิ์

## ข้อควรระวัง
- เวลาเรนเดอร์: เอฟเฟคเยอะ ไฟล์จริงใช้ ~3–4 เท่าของความยาวคลิป (คลิป 37 วิ ≈ 4.7 นาที บนเครื่อง 4 คอร์)
  → บอกลูกค้าก่อนว่าอาจเกิน 30 นาที
- ข้อความในหน้าต่าง/การ์ดควรสั้น (≤ 25 ตัวอักษร) ไม่อย่างนั้นจะกว้างเกินจอ
- แนวนอน (16:9) ใช้ `by_aspect` ย้ายตำแหน่ง เช่น ไปขวา `{"16:9": {"x": 0.78, "y": 0.2}}`
