"""ผูกเวลาของกราฟิกกับคำที่พูด แทนการใส่วินาทีเอง — ภาพจะขึ้นตรงกับเสียงพูดเสมอ

ในช่องเวลา (start / end / at / ทุกช่องที่ลงท้าย _at เช่น status_at) ใส่ข้อความขึ้นต้นด้วย @ แทนตัวเลขได้:
  "@เปิดได้ทันที"        เวลาที่เริ่มพูดวลีนี้ (ครั้งแรก นับจากกราฟิกก่อนหน้า)
  "@เปิดได้ทันที>"       เวลาที่พูดวลีนี้จบ
  "@สกิล#2"             ครั้งที่ 2 ที่พูดคำนี้ (นับจากต้นคลิป)
  "@ความเร็ว-0.2"        ขยับก่อน/หลังได้ (วินาที)
ไม่ใส่ end → แสดง `dur` วินาที (ค่าเริ่มต้น 3)
เวลาทั้งหมดคิดจากซับหลังตัดแล้ว (ต้องมี subtitles ใน edit.json)
"""
import difflib, re

def is_time_key(k):
    return k in ("start", "end", "at") or k.endswith("_at")
ANCHOR = re.compile(r"^@(?P<p>.+?)(?P<end>>)?(?:#(?P<n>\d+))?(?P<off>[+-]\d+(?:\.\d+)?)?$")


def norm(t):
    return re.sub(r"[\s*\"“”'‘’.,!?…:;()\[\]-]", "", t).lower()


class Timeline:
    """ตัวอักษรของคำพูดทั้งคลิป พร้อมเวลาของแต่ละตัว"""

    def __init__(self, cues):
        self.chars, self.t0, self.t1 = [], [], []
        for c in cues:
            words = c.get("words") or []
            if not words and c.get("text"):
                # ช่วงซับที่ไม่มีเวลาของคำ: เกลี่ยตัวอักษรตามเวลาของช่วง
                words = [{"w": c["text"], "start": c["start"], "end": c["end"]}]
            for w in words:
                txt = norm(w["w"])
                n = max(len(txt), 1)
                for k, ch in enumerate(txt):
                    self.chars.append(ch)
                    self.t0.append(w["start"] + (w["end"] - w["start"]) * k / n)
                    self.t1.append(w["start"] + (w["end"] - w["start"]) * (k + 1) / n)
        self.text = "".join(self.chars)

    def find(self, phrase, nth=None, after=0.0):
        p = norm(phrase)
        if not p or not self.text:
            return None
        hits = [m.start() for m in re.finditer(re.escape(p), self.text)]
        if hits:
            if nth:
                i = hits[min(nth, len(hits)) - 1]
            else:
                later = [h for h in hits if self.t0[h] >= after - 0.05]
                i = later[0] if later else hits[-1]
            return self.t0[i], self.t1[i + len(p) - 1], True
        # หาแบบใกล้เคียง (ซับถอดผิดนิดหน่อย) — หน้าต่างยาวเท่าวลี ค่าความเหมือน ≥ 0.75
        best, bi = 0.0, None
        L = len(p)
        for i in range(0, max(len(self.text) - L + 1, 1)):
            r = difflib.SequenceMatcher(None, p, self.text[i:i + L]).ratio()
            if r > best:
                best, bi = r, i
        if bi is not None and best >= 0.75:
            j = min(bi + L - 1, len(self.text) - 1)
            return self.t0[bi], self.t1[j], False
        return None


def resolve(spec, cues, total):
    """แปลง @วลี เป็นวินาที คืน (spec ใหม่, รายการคำเตือน)"""
    tl = Timeline(cues)
    warns = []
    cursor = [0.0]

    def conv(v, where):
        if not isinstance(v, str) or not v.startswith("@"):
            return v
        m = ANCHOR.match(v.strip())
        if not m:
            warns.append(f"{where}: อ่านไม่ออก '{v}'")
            return None
        r = tl.find(m.group("p"), int(m.group("n")) if m.group("n") else None, cursor[0])
        if not r:
            warns.append(f"{where}: ไม่พบคำว่า '{m.group('p')}' ในซับ")
            return None
        s, e, exact = r
        if not exact:
            warns.append(f"{where}: '{m.group('p')}' ไม่ตรงเป๊ะ ใช้คำที่ใกล้ที่สุดแทน")
        t = (e if m.group("end") else s) + float(m.group("off") or 0)
        return round(max(min(t, total), 0), 3)

    def conv_any(v, where):
        # ช่องเวลาที่เป็นรายการ เช่น "lines_at": ["@คำ1", "@คำ2"]
        return [conv(x, f"{where}[{j}]") for j, x in enumerate(v)] if isinstance(v, list) else conv(v, where)

    def walk(o, where):
        if isinstance(o, dict):
            for k in list(o):
                if is_time_key(k):
                    o[k] = conv_any(o[k], f"{where}.{k}")
                else:
                    walk(o[k], f"{where}.{k}")
        elif isinstance(o, list):
            for i, x in enumerate(o):
                walk(x, f"{where}[{i}]")

    items = spec.get("items", [])
    for i, it in enumerate(items):
        it["start"] = conv(it.get("start"), f"items[{i}].start")
        if it["start"] is not None:
            cursor[0] = it["start"]
        if "end" in it:
            it["end"] = conv(it["end"], f"items[{i}].end")
        for k in list(it):
            if k in ("start", "end"):
                continue
            if is_time_key(k):
                it[k] = conv_any(it[k], f"items[{i}].{k}")
            else:
                walk(it[k], f"items[{i}].{k}")  # เช่น เช็กลิสต์แต่ละข้อมี "at" ของตัวเอง
        if it["start"] is None:
            continue
        if it.get("end") is None:
            it["end"] = round(min(it["start"] + float(it.get("dur", 3.0)), total), 3)
        if it["end"] <= it["start"]:
            it["end"] = round(min(it["start"] + 0.5, total), 3)
    def drop_none(o):
        # ช่องเวลาย่อยที่หาคำไม่เจอ → ลบทิ้ง ให้เอฟเฟคใช้จังหวะเริ่มต้นแทน (ไม่ให้ทั้งกราฟิกพัง)
        if isinstance(o, dict):
            for k in [k for k in o if is_time_key(k) and o[k] is None and k not in ("start", "end")]:
                del o[k]
            for v in o.values():
                drop_none(v)
        elif isinstance(o, list):
            for i in range(len(o)):
                if isinstance(o[i], list):
                    o[i] = [x for x in o[i] if x is not None]
                drop_none(o[i])

    spec["items"] = [it for it in items if it.get("start") is not None]
    drop_none(spec["items"])
    return spec, warns
