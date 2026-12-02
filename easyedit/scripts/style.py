#!/usr/bin/env python3
"""ความจำสไตล์ของ Easyedit — ให้ "ตัดแบบเดิม" ได้ทุกแชต และเรียนรู้จากที่ลูกค้าสั่งแก้

  style.py learn "ข้อความ"        จดสิ่งที่ลูกค้าชอบ/ไม่ชอบ (ใช้กับทุกคลิปต่อไป) → prefs.json ของงานนี้
  style.py save NAME [--note ".."] เก็บสไตล์ของงานนี้ (ซับ สี เลย์เอาต์ กราฟิก เสียง หน้าโหมดอิสระ + สิ่งที่เรียนรู้)
                                  → easyedit_style_NAME.json ในไฟล์ส่งลูกค้า (ดาวน์โหลดเก็บไว้ใช้แชตอื่น)
  style.py list                   สไตล์ที่หาเจอ: ที่ลูกค้าแนบมา / ที่บันทึกในแชตนี้ / ที่ติดมากับสกิล (styles/)
  style.py show NAME|FILE         พิมพ์สไตล์ (ให้ Claude อ่านแล้วทำตาม)
  style.py bake FILE              (สำหรับเจ้าของสกิล) copy ไฟล์สไตล์เข้า styles/ ของสกิล → zip ใหม่แล้วอัปโหลด
                                  สกิลจะ "จำถาวร" ใช้ได้ทุกแชตโดยไม่ต้องแนบ
"""
import glob, json, os, shutil, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_STYLES = os.path.join(HERE, "..", "styles")
JOB = os.environ.get("EASYEDIT_JOB", "/tmp/job")
OUTS = "/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.path.join(JOB, "out")
UPLOADS = "/mnt/user-data/uploads"
LOCAL = os.path.expanduser("~/.easyedit/styles")
PREFS = os.path.join(JOB, "prefs.json")


def jload(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def places():
    return [UPLOADS, OUTS, LOCAL, SKILL_STYLES]


def find_all():
    seen, out = set(), []
    for d in places():
        for f in sorted(glob.glob(os.path.join(d, "**", "*.json"), recursive=True)):
            j = jload(f)
            if isinstance(j, dict) and j.get("easyedit_style"):
                key = (j.get("name"), j.get("saved"))
                if key not in seen:
                    seen.add(key)
                    out.append((f, j))
    return out


def find(name):
    if os.path.isfile(name):
        return name, jload(name)
    hits = [(f, j) for f, j in find_all() if j.get("name") == name or os.path.basename(f) in (name, f"easyedit_style_{name}.json")]
    if not hits:
        sys.exit(f"ไม่พบสไตล์ '{name}' — ใช้ style.py list ดูที่มี หรือให้ลูกค้าแนบไฟล์ easyedit_style_….json มา")
    return max(hits, key=lambda h: h[1].get("saved", 0))


def cmd_learn(text):
    p = jload(PREFS, [])
    if text not in p:
        p.append(text)
    os.makedirs(JOB, exist_ok=True)
    json.dump(p, open(PREFS, "w"), ensure_ascii=False, indent=1)
    print(f"จำไว้แล้ว ({len(p)} ข้อ): {text}")


def cmd_save(name, note=""):
    E = jload(os.path.join(JOB, "edit.json"), {})
    if not E:
        sys.exit("ยังไม่มี edit.json ในงานนี้")
    G = jload(os.path.join(JOB, E["graphics"])) if isinstance(E.get("graphics"), str) else None
    keep = {k: E[k] for k in ("aspect", "fit", "layout", "color", "background", "music", "short_side") if k in E}
    for k in ("music", "background"):  # ไฟล์ของลูกค้าไม่ติดไปกับสไตล์ — เก็บแค่การตั้งค่า
        if isinstance(keep.get(k), dict):
            keep[k] = {kk: v for kk, v in keep[k].items() if kk not in ("file", "image", "video")} | {"_needs_file": True}
    clips = E.get("clips", [])
    style = {
        "easyedit_style": 1,
        "name": name,
        "saved": time.time(),
        "note": note,
        "prefs": jload(PREFS, []),  # สิ่งที่ลูกค้าสั่งแก้/ชอบ — ใช้กับทุกคลิป
        "edit": keep,
        "subtitles_style": (E.get("subtitles") or {}).get("style", {}),
        "clip_defaults": {k: clips[0][k] for k in ("zoom", "zoom_to", "center", "fit", "smooth") if clips and k in clips[0]},
        "transitions": [c["transition"] for c in clips if c.get("transition")][:5],
        "slowmo_used": any(c.get("slowmo") or c.get("speed") for c in clips),
        "sfx": E.get("sfx", []),
        "graphics": G,  # ตัวอย่างเต็มของงานนี้: เวลาแบบ "@คำ" ต้องเปลี่ยนให้ตรงกับคำพูดของคลิปใหม่
    }
    fi = os.path.join(JOB, E["free"], "index.html") if E.get("free") else None
    if fi and os.path.exists(fi):
        style["free_html"] = open(fi, encoding="utf-8").read()  # โหมดอิสระ: หน้าที่ออกแบบไว้ (ใช้เป็นแม่แบบ)
    for d in (OUTS, LOCAL):
        os.makedirs(d, exist_ok=True)
        json.dump(style, open(os.path.join(d, f"easyedit_style_{name}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    out = os.path.join(OUTS, f"easyedit_style_{name}.json")
    print(f"บันทึกสไตล์ '{name}' แล้ว: {out}  ({os.path.getsize(out) // 1024 + 1} KB, จำได้ {len(style['prefs'])} ข้อ)")


def cmd_list():
    hits = find_all()
    if not hits:
        print("ยังไม่มีสไตล์ที่บันทึกไว้")
    for f, j in sorted(hits, key=lambda h: h[1].get("saved", 0)):  # ล่าสุดอยู่ล่างสุด
        where = "ติดมากับสกิล" if f.startswith(os.path.abspath(SKILL_STYLES)) or "/styles/" in f else \
            "ลูกค้าแนบมา" if f.startswith(UPLOADS) else "บันทึกในแชตนี้"
        print(f"- {j.get('name')}  [{where}]  {time.strftime('%Y-%m-%d', time.localtime(j.get('saved', 0)))}"
              f"  {j.get('note', '')}  prefs={len(j.get('prefs', []))}  {'โหมดอิสระ' if j.get('free_html') else ''}  → {f}")


def cmd_show(name):
    f, j = find(name)
    html = j.pop("free_html", None)
    print(f"# สไตล์ {j.get('name')} ({f})")
    print(json.dumps(j, ensure_ascii=False, indent=1))
    if html:
        os.makedirs(JOB, exist_ok=True)
        p = os.path.join(JOB, "style_free_template.html")
        open(p, "w", encoding="utf-8").write(html)
        print(f"\nหน้าโหมดอิสระของสไตล์นี้: {p}  (free.py init แล้ว copy ส่วนออกแบบมาใส่ เปลี่ยนเวลาตาม cues.json ใหม่)")
    # สิ่งที่เรียนรู้ติดมาด้วย → ใส่ใน prefs ของงานนี้ทันที
    if j.get("prefs"):
        os.makedirs(JOB, exist_ok=True)
        p = jload(PREFS, [])
        json.dump(p + [x for x in j["prefs"] if x not in p], open(PREFS, "w"), ensure_ascii=False, indent=1)


def cmd_bake(path):
    j = jload(path)
    if not (isinstance(j, dict) and j.get("easyedit_style")):
        sys.exit("ไม่ใช่ไฟล์สไตล์ของ Easyedit")
    os.makedirs(SKILL_STYLES, exist_ok=True)
    dst = os.path.join(SKILL_STYLES, f"easyedit_style_{j['name']}.json")
    shutil.copy(path, dst)
    print(f"ใส่ในสกิลแล้ว: {dst} — zip โฟลเดอร์ easyedit ใหม่แล้วอัปโหลดแทนของเดิม")


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "learn" and len(a) > 1:
        cmd_learn(" ".join(a[1:]))
    elif a[0] == "save" and len(a) > 1:
        cmd_save(a[1], a[a.index("--note") + 1] if "--note" in a else "")
    elif a[0] == "list":
        cmd_list()
    elif a[0] == "show" and len(a) > 1:
        cmd_show(a[1])
    elif a[0] == "bake" and len(a) > 1:
        cmd_bake(a[1])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
