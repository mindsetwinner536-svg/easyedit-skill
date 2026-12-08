# โหมดสตูดิโอ — เอฟเฟครอบตัวคน / หลังคน / ตัววิดีโอ (แบบคลิป "10 Effects")

ทุกช่องเวลาใช้ `"@คำที่พูด"` ได้ (ดู explainer.md) — **ภาพต้องตรงกับคำพูด** เหมือนกราฟิกอื่น
ชิ้นที่อยู่**หลังคน**: ระบบแยกคนออกจากพื้นหลังให้เอง (MODNet) แล้ววางกราฟิกระหว่างพื้นหลังกับตัวคน
→ ใช้เวลาเพิ่ม (ตัวอย่าง ~1 เท่าของความยาวคลิป, ไฟล์จริง ~3 เท่า) **บอกลูกค้าว่าอาจเกิน 30 นาที**
แยกคนได้ดีเมื่อคนอยู่กลางเฟรม พื้นหลังไม่รก แสงพอ — ถ้าขอบแหว่งให้บอกลูกค้าตรงๆ

## ลำดับชั้นภาพ
วิดีโอ → กราฟิก "behind" → ตัวคน → เอฟเฟควิดีโอ (zoom_punch / whip / reframe) → กราฟิก "front" → ซับ
เปลี่ยนชั้นของชิ้นไหนก็ได้ด้วย `"layer": "behind"` หรือ `"front"`

## เอฟเฟคของตัววิดีโอ (ทำด้วย ffmpeg ไม่ใช่กราฟิก)
| type | ทำอะไร | ค่า |
|---|---|---|
| `zoom_punch` | ซูมกระแทกเข้าหาหน้า + เบลอตอนพุ่งเข้า ค้างไว้จนถึง end | `scale` (1.3), `center` [x,y] |
| `whip` | ปัดเปลี่ยนฉาก (ใช้ตรงจุดเปลี่ยนเรื่อง) ใช้แค่ `start` | `dir`: up/down/left/right |
| `reframe` | ย่อวิดีโอเข้าไปอยู่ในกรอบ บนพื้นสีเรียบ (Pull-back Reveal, การ์ดปิดท้ายครึ่งล่าง) | `rect` [x,y,w,h] (สัดส่วนจอ), `bg` |

## ชิ้นกราฟิก
| type | ชั้นเริ่มต้น | ใช้ตอน | ค่าสำคัญ |
|---|---|---|---|
| `orbit` | หลัง+หน้า | การ์ดหมุนวนรอบตัว | `images` (หรือ "auto:6"), `turns`, `cx`, `cy`, `rx`, `ry`, `card` |
| `thumb_wall` | หลัง | กำแพงปกคลิป + ยอดวิว | `images`, `views`, `cols`, `rows`, `top`, `bottom` |
| `app_ui` | หลัง | พื้นหลังกลายเป็นหน้าแอปแชต AI + รูปหล่นลงช่องพิมพ์ | `title`, `placeholder`, `images`, `drop_at` [..] |
| `headline_wall` | หลัง | กระดาษพาดหัวข่าวเต็มผนัง | `notes`: [{text, label, meta, at}] |
| `chart_grow` | หลัง | กราฟเส้นโต + ป้ายเน้น | `labels`, `values`, `highlight`, `highlight_at`, `color` |
| `backdrop` | หลัง | เปลี่ยนพื้นหลัง (Green Screen) | `color` / `gradient` [a,b] / `split` [บน, ล่าง, จุดแบ่ง] / `image`, `vignette` |
| `phone_mockup` | หน้า | จอมือถือ + ปุ่มถูกกด | `title`, `label`, `lines`, `lines_at`, `button`, `pressed_at`, `pressed_text` |
| `task_list` | หน้า | เช็กลิสต์กระจกดำ 0/N → N/N | `title`, `items`: [{text, at}] |
| `app_frame` | หน้า | กรอบแอปรอบวิดีโอที่ reframe แล้ว + รายการงาน + แถบ rendering | `rect` (ค่าเดียวกับ reframe), `title`, `items`: [{text, at, done_at}], `total`, `progress_at` |
| `timer_pill` | หน้า | แถบจับเวลา | `time` "49:57", `count` down/up, `text` |
| `bold_label` | หน้า | ป้ายดำตัวใหญ่ + บรรทัดรอง ✱ | `text`, `sub`, `sub_at` |
| `follow_card` | หน้า | การ์ดติดตามปิดท้าย (คู่กับ reframe ครึ่งล่าง) | `text`, `subtext`, `button`, `image` (รูปโปรไฟล์), `height` |

## ทุกอย่างที่โชว์ต้องเป็นของลูกค้า (หรือ Easyedit)
- **แบรนด์** (`"brand"` บนสุดของ graphics.json): ชื่อ, @handle, โลโก้ ของลูกค้า — ใช้ในหน้าแอป (`app_ui`),
  หน้าต่าง (`app_frame`, `app_window`), การ์ดติดตาม (`follow_card`) ถ้าลูกค้าไม่ให้ ระบบใช้ "Easyedit"
  → ก่อนทำเอฟเฟคพวกนี้ **ถามลูกค้า 1 ครั้ง**: "ใช้ชื่อแบรนด์/แอป/@ ไหน มีโลโก้ไหม" (ไม่ตอบ = Easyedit)
- **ปกคลิป/รีล** (`images`): รูปที่ลูกค้าแนบ หรือ `"auto:N"` = ภาพจากคลิปของลูกค้าเอง ใช้ภาพจากเรฟได้ถ้าลูกค้าสั่ง
- **ยอดวิว** (`views`): ใช้ตัวเลขจริงที่ลูกค้าบอก ถ้ายังไม่บอก ระบบใส่**ตัวเลขสมมติ**ไว้ก่อน
  (`"views": []` = ไม่แสดง) → ต้องบอกลูกค้าในรายการ "ช่วยเช็ก" ทุกครั้งว่า "ยอดวิวเป็นตัวเลขสมมติ ส่งของจริงมาเปลี่ยนได้"
- **ข้อความบนจอ/หน้าแอป/มือถือ**: มาจากสิ่งที่ลูกค้าพูดหรือสั่ง ลูกค้าสั่งให้ใช้ข้อความจากเรฟก็ได้
- มีโลโก้จริงใน `logos/` หรือรูปที่แนบมา ใช้ของจริงก่อน ถ้าไม่มีและลูกค้าสั่งให้วาดแบบแบรนด์/หน้าตาแอป ก็ทำได้ ไม่ต้องถามเรื่องสิทธิ์
- สีเน้น: `"theme": {"accent": "#E0704A"}`

## โลโก้แอปแทนรีล / เป็นพื้นหลัง
- `orbit` และ `thumb_wall` ใส่ `"style": "logos"` → แสดงรูปเป็นไอคอนแอปมุมมน (ไม่ครอป ไม่มียอดวิว)
- `backdrop` ใส่ `"images": [...]` → พื้นหลังลายโลโก้เรียงสลับแถว ค่อยๆ เลื่อน อยู่หลังคน
  (`logo_size` ขนาด, `logo_opacity` ความจาง, `tile_bg` สีพื้นไอคอน, `color` สีพื้นหลัง)
- `icons_pop` (effects.md) ก็ใส่รูปโลโก้ได้ เช่น โชว์แอปเดิมแล้วขีดฆ่า
- **โลโก้แอปที่มีในสกิล** (โฟลเดอร์ `logos/`): `logo:premiere`, `logo:capcut`, `logo:chatgpt`, `logo:claude`,
  `logo:deepseek`, `logo:antigravity` — ใส่ชื่อแบบนี้ในรายการ `images`/`icons` ได้เลย หรือ `"images": "logos:all"` = ทุกตัว
  ใช้เฉพาะโลโก้ของแอปที่ถูกพูดถึงในคลิปจริง (เช่น พูดว่า "เลิกใช้ CapCut" → `logo:capcut`)
  โลโก้อื่นนอกจากนี้ใช้รูปที่ผู้ใช้แนบมา

```json
{"type": "orbit", "style": "logos", "images": ["logo:premiere", "logo:capcut", "logo:chatgpt"], "start": "@แอปตัดต่อ", "end": "@แต่-0.2"}
{"type": "backdrop", "color": "#EEF1F6", "images": "logos:all", "start": "@ทุกแอป", "end": "@สรุป-0.2"}
```

## ตัวอย่างเต็ม (ทดสอบแล้ว 10 เอฟเฟค + การ์ดปิดท้าย)
```json
{"brand": {"name": "ชื่อแบรนด์ลูกค้า", "handle": "@ลูกค้า", "logo": "/mnt/user-data/uploads/logo.png"},
 "items": [
  {"type": "orbit", "images": "auto:6", "start": "@Orbit", "end": "@Couch Wall-0.2"}, 
  {"type": "thumb_wall", "images": "auto:6", "start": "@Couch Wall", "end": "@UI World-0.2"}, 
  {"type": "app_ui", "images": "auto:3", "start": "@UI World", "end": "@Digital-0.1"}, 
  {"type": "zoom_punch", "scale": 1.35, "start": "@Zoom", "end": "@Phone-0.1"}, 
  {"type": "backdrop", "color": "#0d0d0d", "vignette": 0.6, "start": "@Phone", "end": "@Checklist-0.15"}, 
  {"type": "whip", "dir": "up", "start": "@Phone"}, 
  {"type": "phone_mockup", "title": "มือถือด้านหลัง", "lines": ["พบ 3 จุดที่ปรับได้", "ย้ายงบไปจุดที่ดีกว่า"], "lines_at": ["@Phone+0.4", "@Mockup"], "pressed_at": "@Mockup>", "pressed_text": "Approved ✓", "start": "@Phone", "end": "@Checklist-0.15"}, 
  {"type": "task_list", "title": "เช็กลิสต์", "items": [{"text": "ส่งคลิปให้ AI", "at": "@Checklist+0.3"}, {"text": "สั่งให้ตัดต่อ", "at": "@Checklist+0.7"}, {"text": "รับงานเสร็จ", "at": "@Checklist+1.1"}], "start": "@Checklist", "end": "@Headline-0.2"}, 
  {"type": "headline_wall", "notes": [{"text": "ทุกคนพูดถึงมัน"}, {"text": "ทำได้จริงใน 1 วัน"}, {"text": "คนทำตามแล้ว 10,000 คน"}, {"text": "ผลลัพธ์ที่ไม่คาดคิด"}, {"text": "ใครๆ ก็เริ่มได้"}, {"text": "วิธีที่ไม่มีใครบอก"}], "start": "@Headline", "end": "@Chart-0.1"}, 
  {"type": "chart_grow", "highlight": "กราฟพุ่ง", "start": "@Chart", "end": "@Pull-back-0.1"}, 
  {"type": "reframe", "rect": [0.04, 0.1, 0.6, 0.6], "bg": "#F4F1EA", "start": "@Pull-back", "end": "@Green-0.1"}, 
  {"type": "app_frame", "rect": [0.04, 0.1, 0.6, 0.6], "items": [{"text": "ถอดเสียง"}, {"text": "เลือกเทคที่ดีที่สุด"}, {"text": "ตัดช็อต"}, {"text": "ใส่คำบรรยาย"}, {"text": "เรนเดอร์"}], "start": "@Pull-back", "end": "@Green-0.1"}, 
  {"type": "backdrop", "split": ["#F4F1EA", "#5B3DF5", 0.58], "start": "@Green", "end": "@กดติดตาม-0.1"}, 
  {"type": "timer_pill", "time": "49:57", "text": "เขียนหน้าขายของ", "start": "@Green", "end": "@กดติดตาม-0.1"}, 
  {"type": "bold_label", "text": "ฉากโฟกัส", "sub": "ที่เหลือรอก่อน", "start": "@Green+0.2", "end": "@กดติดตาม-0.1"}, 
  {"type": "reframe", "rect": [0, 0.5, 1, 0.5], "bg": "#141414", "start": "@กดติดตาม", "end": 20.5}, 
  {"type": "follow_card", "text": "ติดตามไว้นะครับ", "subtext": "กดติดตามเพื่อดูต่อ", "start": "@กดติดตาม", "end": 20.5}
 ]}
```


# ชุดสตูดิโอ 2 (แบบคลิป "20 Video Effects")

## เอฟเฟควิดีโอเพิ่ม (ffmpeg)
| type | ทำอะไร | ค่า |
|---|---|---|
| `zoom_portal` | วงกลมเล็กที่จุดหนึ่งโชว์ภาพซูมหน้า แล้วขยายเต็มจอ ค้างภาพซูมถึง end | `cx`,`cy` (ตำแหน่งวง), `r`, `zoom`, `center` |
| `person_outline` | ขอบสติกเกอร์รอบตัวคน (Paper Cutout) ใช้คู่ `backdrop` `"preset": "popart"` | `px` (12), `color` |
| `dolly` | Dolly Zoom: พื้นหลังถอยออก ตัวคนนิ่ง | `scale` (0.75 = ย่อพื้นหลังเหลือ 75%), `cy` |
| `lens_blur` | วงกลมเบลอสว่าง (ใกล้เคียง Liquid Glass) ใช้คู่ `glass_lens` ตำแหน่งเดียวกัน | `cx`,`cy`,`r` |
`person_outline` และ `dolly` ใช้ระบบแยกคน (ช้าลงเหมือนกราฟิกหลังคน)

## กราฟิกเพิ่ม
| type | ชั้น | ใช้ตอน | ค่าสำคัญ |
|---|---|---|---|
| `series_header` | หน้า | หัวซีรีส์ค้างทั้งคลิป + ป้ายเลขข้อ/ชื่อหัวข้อเปลี่ยนตามคำพูด + แถบความคืบหน้า | `title`, `total`, `sections`: [{n, title, at}] |
| `chat_window` | หน้า | หน้าแชตเต็มจอ วิดีโออยู่ในข้อความ (Chat Takeover) — คู่ `reframe` rect เดียวกัน | `rect`, `message`, `message_at`, `title` |
| `frame_escape` | หลัง | รอบนอกมืด กรอบรูปเอียง คนหลุดออกจากกรอบ | `frame` [x,y,w,h], `rotate`, `color` |
| `check_pops` | หน้า | ป้ายติ๊กถูกเล็กเด้งข้างหัว | `items`: [{text, at}], `x`, `y` |
| `headline_storm` | หลัง+หน้า | แถบพาดหัวเอียงพุ่งเข้าจากสองข้าง | `lines`: [{text, tag, at}] |
| `studio_set` | หลัง | ฉากสตูดิโอมืด ไฟซอฟต์บ็อกซ์ + ป้าย ON AIR | `sign` |
| `editor_frame` | หน้า | หน้าโปรแกรมตัดต่อ + ไทม์ไลน์ (B-roll Overlay) — คู่ `reframe` | `rect`, `title` |
| `magazine` | หลัง+หน้า | ปกนิตยสาร: ชื่อหัวใหญ่หลังคน + พาดหัวรอง/บาร์โค้ด/ป้ายวงกลม | `masthead` (ค่าเริ่มต้น = แบรนด์), `lines`, `badge`, `bg` |
| `glass_break` | หน้า | กระจกแตก + แฟลช | `cx`, `cy` |
| `viewfinder` | หน้า | ช่องมองกล้อง REC + ตัวเลขซูม — คู่ `zoom_punch` | `zoom_text` |
| `device_frame` | หน้า | กรอบมือถือรอบวิดีโอ — คู่ `reframe` | `rect` |
| `upload_card` | หน้า | การ์ดเครื่องมือ + แท็ก + ช่องวางไฟล์ + ไฟล์หล่น + ช่องพิมพ์คำสั่ง (ปิดท้าย) | `title`, `tags`, `file`, `file_at`, `prompt`, `prompt_at` |
| `handle_pill` | หน้า | ป้ายโปรไฟล์ @ ของแบรนด์ | `handle`, `subtext` |
| `glass_lens` | หน้า | ขอบ/ไฮไลต์วงกระจก (คู่ `lens_blur`) | `cx`,`cy`,`r` |

- `backdrop` มีพื้นหลังสำเร็จรูป: `"preset": "popart"` (ส้ม+วงกลม+ดาว) และ `"preset": "city"` (เมืองยามเย็น)
- `orbit` / `thumb_wall` แบบ `"style": "logos"` ใส่ชื่อไอคอนในคลังได้ด้วย (เช่น "mic", "scissors")
- ซับทีละคำแบบคลิปนี้: `auto.py subs --max-words 1` + style `"size": 0.06, "animation": "pop"`
- **Liquid Glass ของจริง (บิดภาพเหมือนเลนส์) ทำไม่ได้** ใช้ `lens_blur` + `glass_lens` แทน และบอกลูกค้าว่าเป็นแบบใกล้เคียง

## ตัวอย่างเต็ม (ทดสอบแล้ว 16 เอฟเฟค เวลาแบบตัวเลข — งานจริงใช้ "@คำที่พูด")
```json
{"brand": {"name": "Jarvis", "handle": "@jarvis.ai"}, "items": [
  {"type": "series_header", "title": "20 เอฟเฟคตัดต่อด้วย AI", "total": 20, "start": 0, "end": 25.7, "sections": [{"n": 1, "title": "Orbit", "at": 0}, {"n": 2, "title": "Chat Takeover", "at": 1.6}, {"n": 3, "title": "Frame Escape", "at": 3.2}, {"n": 5, "title": "Checklist Pop", "at": 4.8}, {"n": 6, "title": "Headline Storm", "at": 6.4}, {"n": 7, "title": "Zoom Portal", "at": 8.0}, {"n": 9, "title": "Studio Reveal", "at": 9.6}, {"n": 10, "title": "B-roll Overlay", "at": 11.2}, {"n": 11, "title": "Paper Cutout", "at": 12.8}, {"n": 12, "title": "Dolly Zoom", "at": 14.4}, {"n": 13, "title": "Magazine Cover", "at": 16.0}, {"n": 14, "title": "Liquid Glass", "at": 17.6}, {"n": 17, "title": "Frame Break", "at": 19.2}, {"n": 18, "title": "Digital Zoom", "at": 20.8}, {"n": 19, "title": "Phone Mockup", "at": 22.4}, {"n": 20, "title": "ปิดท้าย", "at": 24.0}
 ]}, 
  {"type": "orbit", "style": "logos", "images": ["mic", "scissors", "film", "sparkles", "logo:capcut", "video"], "card": 11, "start": 0, "end": 1.55}, 
  {"type": "reframe", "rect": [0.42, 0.33, 0.48, 0.4], "bg": "#0E1118", "start": 1.6, "end": 3.15}, 
  {"type": "chat_window", "rect": [0.42, 0.33, 0.48, 0.4], "message": "ตัดคลิปนี้ ใส่ซับทุกคำ แล้วใส่เอฟเฟคให้หน่อย", "start": 1.6, "end": 3.15}, 
  {"type": "frame_escape", "start": 3.2, "end": 4.75}, 
  {"type": "check_pops", "items": [{"text": "ตัดต่อ"}, {"text": "ใส่ซับ"}, {"text": "ใส่เอฟเฟค"}], "start": 4.8, "end": 6.35}, 
  {"type": "headline_storm", "lines": [{"text": "AI ตัดคลิปให้แล้ว"}, {"text": "20 เอฟเฟคในคลิปเดียว"}, {"text": "ไม่ต้องเปิดโปรแกรม", "tag": "NEW"}, {"text": "ซับทุกคำอัตโนมัติ"}, {"text": "ทำบนมือถือได้"}], "start": 6.4, "end": 7.95}, 
  {"type": "zoom_portal", "cx": 0.22, "cy": 0.42, "zoom": 1.7, "start": 8.0, "end": 9.55}, 
  {"type": "studio_set", "start": 9.6, "end": 11.15}, 
  {"type": "reframe", "rect": [0.08, 0.2, 0.84, 0.36], "bg": "#0E1118", "start": 11.2, "end": 12.75}, 
  {"type": "editor_frame", "rect": [0.08, 0.2, 0.84, 0.36], "start": 11.2, "end": 12.75}, 
  {"type": "backdrop", "preset": "popart", "start": 12.8, "end": 14.35}, 
  {"type": "person_outline", "px": 14, "start": 12.8, "end": 14.35}, 
  {"type": "dolly", "scale": 0.72, "start": 14.4, "end": 15.95}, 
  {"type": "magazine", "lines": ["AI ตัดต่อ", "แทนคุณ", "20 เอฟเฟค"], "badge": "20", "start": 16.0, "end": 17.55}, 
  {"type": "lens_blur", "cx": 0.5, "cy": 0.4, "r": 0.2, "start": 17.6, "end": 19.15}, 
  {"type": "glass_lens", "cx": 0.5, "cy": 0.4, "r": 0.2, "start": 17.6, "end": 19.15}, 
  {"type": "glass_break", "cx": 0.5, "cy": 0.4, "start": 19.2, "end": 20.75}, 
  {"type": "zoom_punch", "scale": 1.5, "start": 20.8, "end": 22.35}, 
  {"type": "viewfinder", "zoom_text": "2.6×", "start": 20.8, "end": 22.35}, 
  {"type": "reframe", "rect": [0.25, 0.2, 0.5, 0.56], "bg": "#0E1118", "start": 22.4, "end": 23.95}, 
  {"type": "device_frame", "rect": [0.25, 0.2, 0.5, 0.56], "start": 22.4, "end": 23.95}, 
  {"type": "reframe", "rect": [0, 0.62, 1, 0.38], "bg": "#0E1118", "start": 24.0, "end": 25.7}, 
  {"type": "upload_card", "tags": ["ตัดต่อ", "ซับ", "ฮุก", "เอฟเฟค"], "file": "คลิปดิบ.mp4", "file_at": 24.6, "prompt_at": 25.0, "y": 0.33, "start": 24.0, "end": 25.7}, 
  {"type": "handle_pill", "subtext": "AI ตัดต่อวิดีโอ", "start": 24.0, "end": 25.7}
 ]}
```
