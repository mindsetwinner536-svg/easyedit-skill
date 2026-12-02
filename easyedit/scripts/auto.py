#!/usr/bin/env python3
"""ตัวสั่งงานอัตโนมัติของ Easyedit — รวมหลายขั้นเป็นคำสั่งเดียว เพื่อประหยัดโควตา

  auto.py start CLIP [CLIP ...] [--ref REF] [--vocab "คำ, คำ"]
        เริ่มงานเบื้องหลัง: ติดตั้ง → ดูคลิป → หาช่วงเงียบ → ถอดเสียง แล้วหยุดรอ Claude ที่ขั้น review
  auto.py wait [--max 230]
        รอจนงานถึงจุดที่ต้องใช้ Claude / เสร็จ / พัง (หรือครบเวลา) แล้วพิมพ์สรุปสั้นๆ
  auto.py status
  auto.py subs [--fixes fixes.txt] [--max-dur 2.5] [--lines 2] [--max-chars 13]
        ใส่คำที่ Claude แก้ (บรรทัดละ `a1#3|ข้อความใหม่`, เว้นว่างหลัง | = ลบท่อนนั้น) แล้วแบ่งซับทุกคลิป
  auto.py render preview|final [--aspect 1:1] [--until 4 --still 2]
        ทำคลิปเบื้องหลัง (แล้วใช้ wait) เสร็จแล้วสร้างภาพตรวจ qa.jpg แผ่นเดียว และ copy ไปให้ลูกค้า
  auto.py resume
        ทำต่อหลังโควตาหมด/เครื่องถูกรีเซ็ต (ดึงไฟล์สำรองกลับมา แล้วทำต่อจากขั้นล่าสุด)
  auto.py sheet VIDEO OUT.jpg [N]   ภาพรวมคลิปแผ่นเดียว (N ภาพย่อ)
  auto.py qa VIDEO OUT.jpg T1 T2 …  ภาพตรวจแผ่นเดียวจากเวลาที่ระบุ
"""
import glob, json, os, shutil, subprocess, sys, time

os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.path.expanduser("~/.easyedit/npm/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.environ.get("EASYEDIT_JOB", "/tmp/job")
OUTS = "/mnt/user-data/outputs" if os.path.isdir("/mnt/user-data/outputs") else os.path.join(JOB, "out")
BACKUP = os.path.join(OUTS, "easyedit_project")
UPLOADS = os.environ.get("EASYEDIT_UPLOADS", "/mnt/user-data/uploads")
STATE = os.path.join(JOB, "job.json")
KEEP = ["job.json", "prefs.json", "*.tr.json", "*.tr.json.jsonl", "*.fixed.json", "*.subs.json", "edit.json", "graphics.json",
        "fixes.txt", "cut_*.json", "review.txt", "clip_*.json", "ref.json"]
# ขั้นที่ต้องให้ Claude ทำต่อ (wait จะกลับมาทันทีเมื่อถึงขั้นเหล่านี้)
STOP = {"review", "rendered", "failed"}


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def load():
    return json.load(open(STATE)) if os.path.exists(STATE) else None


def save(st):
    st["updated"] = time.time()
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)
    backup()


def backup():
    os.makedirs(BACKUP, exist_ok=True)
    for pat in KEEP:
        for f in glob.glob(os.path.join(JOB, pat)):
            shutil.copy(f, BACKUP)
    if os.path.exists(os.path.join(JOB, "free", "index.html")):  # โหมดอิสระ: เก็บหน้าที่ออกแบบไว้
        shutil.copy(os.path.join(JOB, "free", "index.html"), os.path.join(BACKUP, "free_index.html"))


def step(st, name, msg=""):
    st["step"], st["msg"] = name, msg
    save(st)


def py(script, *args, log=None):
    r = sh([sys.executable, os.path.join(HERE, script), *map(str, args)], cwd=JOB)
    if log:
        open(os.path.join(JOB, log), "a").write(r.stdout + r.stderr)
    if r.returncode:
        raise RuntimeError(f"{script} ล้มเหลว: {(r.stderr or r.stdout)[-800:]}")
    return r.stdout


def setup_state():
    return (sh(["bash", os.path.join(HERE, "setup.sh"), "status"]).stdout or "").strip()


def wait_setup(st, need):
    """รอ setup: need='ffmpeg' รอแค่มี ffmpeg ที่ใช้ได้ / need='ready' รอจนครบทุกอย่าง"""
    while True:
        s = setup_state()
        if s.startswith("FAILED"):
            raise RuntimeError("ติดตั้งไม่สำเร็จ: " + s + " (ดู ~/.easyedit/setup.log)")
        if s.startswith("READY"):
            st["setup"] = s
            return
        if need == "ffmpeg" and shutil.which("ffprobe") and " ass " in sh(["ffmpeg", "-hide_banner", "-filters"]).stdout:
            return
        time.sleep(3)


def has_video(path):
    """มีภาพจริงไหม (ปกอัลบั้มในไฟล์ mp3 ไม่นับ)"""
    r = sh(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream_disposition=attached_pic",
            "-of", "csv=p=0", path])
    if r.returncode:
        return True  # อ่านไม่ได้: ปล่อยให้ขั้นถัดไปรายงานข้อผิดพลาดของไฟล์เอง
    return any(l.strip(", ") == "0" for l in r.stdout.splitlines())


def wrap_audio(c):
    """ลูกค้าแนบแค่เสียง: ทำวิดีโอจอดำครอบเสียง ให้ขั้นตัดต่อ/โหมดอิสระใช้ต่อได้"""
    src = c.get("audio_src") or c["src"]
    out = os.path.join(JOB, f"{c['id']}_audio.mp4")
    dur = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]).stdout.strip()
    r = sh(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s=1080x1920:r=30:d={dur}", "-i", src,
            "-map", "0:v", "-map", "1:a", "-t", dur, "-c:v", "libx264", "-preset", "veryfast", "-crf", "30",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", out])
    if r.returncode:
        raise RuntimeError(f"อ่านไฟล์เสียงไม่ได้: {src} {r.stderr[-400:]}")
    c["audio_src"], c["src"] = src, out


def make_sheet(video, out, n=24, width=220):
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]).stdout or 1)
    every = max(dur / n, 0.5)
    cols = 6
    rows = max(1, min((int(dur / every) + cols) // cols, (n + cols - 1) // cols))
    sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf",
        f"fps=1/{every:.3f},scale={width}:-2,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=16:"
        f"fontcolor=yellow:box=1:boxcolor=black@0.6,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "4", out])
    return out


def make_qa(video, out, times, width=270):
    tmp = []
    for k, t in enumerate(times[:8]):
        f = os.path.join(os.path.dirname(os.path.abspath(out)), f".qa_{k}.png")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf",
            f"scale={width}:-2,drawtext=text='{t:.1f}s':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6", f])
        if os.path.exists(f):
            tmp.append(f)
    if not tmp:
        return None
    ins = sum([["-i", f] for f in tmp], [])
    sh(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
        f"{''.join(f'[{i}:v]' for i in range(len(tmp)))}hstack=inputs={len(tmp)}" if len(tmp) > 1 else "null",
        "-q:v", "4", out])
    for f in tmp:
        os.remove(f)
    return out


# ---------------- เบื้องหลัง ----------------

def run_pipeline():
    st = load()
    try:
        if st["step"] in ("start", "setup", "analyze"):
            step(st, "setup", "กำลังติดตั้งเครื่องมือ")
            sh(["bash", os.path.join(HERE, "setup.sh")])
            wait_setup(st, "ffmpeg")
            step(st, "analyze", "กำลังดูคลิป")
            for c in st["clips"]:
                if not has_video(c["src"]):
                    wrap_audio(c)
                    save(st)
                info = json.loads(py("analyze.py", "info", c["src"]))
                c.update({k: info[k] for k in ("width", "height", "duration", "has_audio")})
                make_sheet(c["src"], os.path.join(JOB, f"{c['id']}_sheet.jpg"), 30)
                py("analyze.py", "silence", c["src"], f"cut_{c['id']}.json")
            if st.get("ref"):
                py("analyze.py", "ref", st["ref"], "ref")
            save(st)
        if st["step"] in ("analyze", "transcribe"):
            step(st, "transcribe", "รอโมเดลถอดเสียง")
            wait_setup(st, "ready")
            for k, c in enumerate(st["clips"]):
                out = os.path.join(JOB, f"{c['id']}.tr.json")
                if os.path.exists(out) or not c.get("has_audio", True):
                    continue
                step(st, "transcribe", f"ถอดเสียงคลิป {k + 1}/{len(st['clips'])}")
                args = [c["src"], out] + (["--vocab", st["vocab"]] if st.get("vocab") else [])
                py("transcribe.py", *args, log=f"{c['id']}.tr.log")
            write_review(st)
            step(st, "review", "ถอดเสียงเสร็จ รอ Claude ตรวจแก้ซับ")
        if st["step"] == "rendering":
            # หลังเครื่องรีเซ็ต: ต้องมี ffmpeg ก่อน และถ้ามีกราฟิกต้องรอ HyperFrames ด้วย
            sh(["bash", os.path.join(HERE, "setup.sh")])
            try:
                E = json.load(open(os.path.join(JOB, "edit.json")))
                need = "ready" if E.get("graphics") or E.get("free") else "ffmpeg"
            except (OSError, ValueError):
                need = "ffmpeg"
            wait_setup(st, need)
            r = st["render"]
            out = py("render.py", "edit.json", f"--{r['kind']}", *r.get("args", []), log="render.log")
            res = json.loads([l for l in out.splitlines() if l.startswith("{")][-1])
            jpg = [l for l in out.splitlines() if l.endswith(".jpg")]
            dest = os.path.join(OUTS, os.path.basename(res["output"]))
            os.makedirs(OUTS, exist_ok=True)
            shutil.copy(res["output"], dest)
            res["deliver"] = dest
            if jpg:
                shutil.copy(jpg[-1], OUTS)
                res["still"] = os.path.join(OUTS, os.path.basename(jpg[-1]))
            res["qa"] = make_qa(res["output"], os.path.join(JOB, "qa.jpg"), qa_times(res["duration"]))
            st["render"]["result"] = res
            step(st, "rendered", "ทำคลิปเสร็จ")
    except Exception as e:  # noqa: BLE001 — ทุกความผิดพลาดต้องไปถึง Claude
        st["error"] = str(e)
        step(st, "failed", str(e)[:300])


def qa_times(dur):
    pts = set()
    try:
        # ใช้ไฟล์ที่แปลงเวลา "@คำ" เป็นวินาทีแล้ว
        g = json.load(open(os.path.join(JOB, "graphics.resolved.json")))
        for it in g.get("items", [])[:4]:
            pts.add(round((float(it["start"]) + float(it["end"])) / 2, 1))
    except (OSError, ValueError, KeyError, TypeError):
        pass
    n = 6 - len(pts)
    for k in range(max(n, 2)):
        pts.add(round(dur * (k + 0.5) / max(n, 2), 1))
    return sorted(t for t in pts if t < dur)[:8]


def write_review(st):
    lines = []
    for c in st["clips"]:
        lines.append(f"== {c['id']} {os.path.basename(c['src'])}  {c.get('width')}x{c.get('height')}  "
                     f"{c.get('duration', 0):.1f}s")
        try:
            cut = json.load(open(os.path.join(JOB, f"cut_{c['id']}.json")))["clips"]
            kept = sum(x["out"] - x["in"] for x in cut)
            lines.append(f"ตัดช่วงเงียบแล้วเหลือ {kept:.1f}s ({len(cut)} ช่วง) → cut_{c['id']}.json")
        except (OSError, ValueError, KeyError):
            pass
        trf = os.path.join(JOB, f"{c['id']}.tr.json")
        if not os.path.exists(trf):
            lines.append("(ไม่มีเสียงพูด)")
            continue
        tr = json.load(open(trf))
        for i, s in enumerate(tr["segments"]):
            flag = " !สงสัย" if s.get("suspect") else ""
            lines.append(f"{c['id']}#{i} [{s['start']:.1f}-{s['end']:.1f}]{flag} {s['text']}")
        low = [f"{w['word']}@{w['t']:.1f}" for w in tr.get("low_confidence", [])[:25]]
        if low:
            lines.append("คำไม่มั่นใจ: " + ", ".join(low))
    open(os.path.join(JOB, "review.txt"), "w").write("\n".join(lines) + "\n")


def launch():
    log = open(os.path.join(JOB, "auto.log"), "a")
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "_run"], cwd=JOB, stdout=log, stderr=log,
                     start_new_session=True)


# ---------------- คำสั่งที่ Claude ใช้ ----------------

def cmd_start(a):
    import argparse
    ap = argparse.ArgumentParser(prog="auto.py start")
    ap.add_argument("clips", nargs="+"); ap.add_argument("--ref")
    ap.add_argument("--mode", help=argparse.SUPPRESS)  # เลิกใช้แล้ว (ไม่มีโหมดประหยัด) รับไว้เฉยๆ กันคำสั่งเก่าพัง
    ap.add_argument("--vocab", default="")
    o = ap.parse_args(a)
    os.makedirs(JOB, exist_ok=True)
    st = {"vocab": o.vocab, "ref": os.path.abspath(o.ref) if o.ref else None,
          "clips": [{"id": f"a{i + 1}", "src": os.path.abspath(c), "size": os.path.getsize(c)} for i, c in enumerate(o.clips)],
          "step": "start", "msg": "เริ่มงาน", "started": time.time()}
    save(st)
    launch()
    print(f"เริ่มแล้ว {len(st['clips'])} คลิป — ใช้ `auto.py wait` รอผล")


def summary(st):
    el = time.time() - st.get("started", time.time())
    head = f"[{st['step']}] {st.get('msg', '')}  (ผ่านไป {el / 60:.1f} นาที)"
    if st["step"] == "review":
        sheets = " ".join(sorted(glob.glob(os.path.join(JOB, "a*_sheet.jpg"))))
        return head + f"\nภาพรวมคลิป: {sheets}\n" + open(os.path.join(JOB, "review.txt")).read()
    if st["step"] == "rendered":
        return head + "\n" + json.dumps(st["render"]["result"], ensure_ascii=False)
    if st["step"] == "failed":
        return head + "\n" + st.get("error", "")
    return head


def cmd_wait(a):
    mx = float(a[a.index("--max") + 1]) if "--max" in a else 230
    t0 = time.time()
    st = load()
    if not st:
        sys.exit("ยังไม่มีงาน — ใช้ auto.py start หรือ resume")
    while st["step"] not in STOP and time.time() - t0 < mx:
        time.sleep(3)
        st = load()
        # ตัวเบื้องหลังหายไปกลางทาง (เครื่องรีเซ็ต) → บอกให้ resume
        if time.time() - st.get("updated", 0) > 600 and st["step"] not in STOP:
            print("งานค้างนานผิดปกติ — ใช้ auto.py resume")
            break
    print(summary(st))


def apply_fixes(path):
    changed = {}
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if "|" not in line or "#" not in line.split("|", 1)[0]:
            continue
        key, text = line.split("|", 1)
        cid, idx = key.strip().split("#")
        changed.setdefault(cid, {})[int(idx)] = text.strip()
    return changed


def cmd_subs(a):
    st = load()
    fixes = apply_fixes(os.path.join(JOB, a[a.index("--fixes") + 1])) if "--fixes" in a else {}
    extra = []
    if st.get("vocab") and "--words" not in a:
        extra += ["--words", st["vocab"]]  # คำใบ้ตอนถอดเสียง = ชื่อเฉพาะที่ห้ามตัดกลางคำ
    for k in ("--max-dur", "--lines", "--max-chars", "--min-dur", "--max-words", "--words"):
        if k in a:
            extra += [k, a[a.index(k) + 1]]
    for c in st["clips"]:
        trf = os.path.join(JOB, f"{c['id']}.tr.json")
        if not os.path.exists(trf):
            continue
        tr = json.load(open(trf))
        segs = []
        for i, s in enumerate(tr["segments"]):
            t = fixes.get(c["id"], {}).get(i, s["text"])
            if t:
                segs.append(dict(s, text=t))
        tr["segments"] = segs
        json.dump(tr, open(os.path.join(JOB, f"{c['id']}.fixed.json"), "w"), ensure_ascii=False)
        print(f"== {c['id']}")
        print(py("subs.py", f"{c['id']}.fixed.json", f"{c['id']}.subs.json", *extra), end="")
    backup()


def cmd_render(a):
    st = load()
    kind = a[0]
    st["render"] = {"kind": kind, "args": a[1:]}
    step(st, "rendering", f"กำลังทำคลิป ({kind})")
    launch()
    print("เริ่มทำคลิปแล้ว — ใช้ `auto.py wait` รอผล")


def remap_missing(st):
    """เครื่องรีเซ็ตแล้วคลิปเดิมอาจถูกวางที่อื่น/แนบใหม่: หาไฟล์ชื่อเดิม (หรือขนาดเท่าเดิม) ในโฟลเดอร์อัปโหลดแล้วผูกกลับ
    คืนรายการคลิปที่ยังหาไม่เจอ"""
    cands = [f for f in glob.glob(os.path.join(UPLOADS, "**", "*"), recursive=True) if os.path.isfile(f)]
    still, moved = [], {}
    for c in st["clips"]:
        key = "audio_src" if c.get("audio_src") else "src"  # งานจากเสียง: หาไฟล์เสียงเดิม ไม่ใช่วิดีโอครอบ
        if os.path.exists(c[key]):
            continue
        name = os.path.basename(c[key])
        hit = next((f for f in cands if os.path.basename(f) == name), None)
        if not hit and c.get("size"):
            hit = next((f for f in cands if os.path.getsize(f) == c["size"]), None)
        if hit:
            moved[c[key]] = hit
            c[key] = hit
        else:
            still.append(c[key])
    # แผนตัด/ข้อมูลคลิปที่เซฟไว้อ้างที่อยู่ไฟล์เดิม → เปลี่ยนเป็นที่อยู่ใหม่ด้วย
    for pat in ("edit.json", "cut_*.json", "clip_*.json", "graphics.json"):
        for f in glob.glob(os.path.join(JOB, pat)):
            txt = open(f, encoding="utf-8").read()
            new = txt
            for old, now in moved.items():
                new = new.replace(json.dumps(old, ensure_ascii=False)[1:-1], json.dumps(now, ensure_ascii=False)[1:-1])
            if new != txt:
                open(f, "w", encoding="utf-8").write(new)
    return still


def cmd_resume(_):
    if not os.path.exists(STATE) and os.path.exists(os.path.join(BACKUP, "job.json")):
        os.makedirs(JOB, exist_ok=True)
        for f in glob.glob(os.path.join(BACKUP, "*")):
            shutil.copy(f, JOB)
    st = load()
    if not st:
        sys.exit("ไม่พบงานเดิม — ต้องเริ่มใหม่ด้วย auto.py start")
    missing = remap_missing(st)
    if missing:
        sys.exit("ไม่พบคลิปเดิม (เครื่องถูกรีเซ็ต) บอกลูกค้าให้แนบคลิปเดิมมาใหม่ในแชตนี้ แล้วรัน `auto.py resume` อีกครั้ง "
                 "(งานที่ทำไว้ เช่น ถอดเสียง ซับ แผนตัด ไม่หาย จะทำต่อจากเดิม): " + ", ".join(missing))
    save(st)  # จำที่อยู่คลิปที่ผูกกลับแล้ว
    sh(["bash", os.path.join(HERE, "setup.sh")])  # เครื่องรีเซ็ต → ติดตั้งใหม่ / ยังอยู่ → ข้าม
    for c in st["clips"]:
        if c.get("audio_src") and not os.path.exists(c["src"]):
            wait_setup(st, "ffmpeg")
            wrap_audio(c)
    save(st)
    saved = os.path.join(JOB, "free_index.html")
    if os.path.exists(saved) and not os.path.exists(os.path.join(JOB, "free", "index.html")):
        # โหมดอิสระ: สร้างโปรเจกต์ใหม่ (คลิป/ฟอนต์) แล้วใส่หน้าที่ออกแบบไว้กลับเข้าไป
        wait_setup(st, "ffmpeg")
        py("free.py", "init", "--force")
        shutil.copy(saved, os.path.join(JOB, "free", "index.html"))
    if st["step"] == "review":
        print(summary(st))
        return
    if st.get("render") and os.path.exists(os.path.join(JOB, "edit.json")) and \
            st["step"] in ("rendering", "rendered", "failed"):
        st["step"] = "rendering"
    else:
        # ทำซ้ำตั้งแต่ดูคลิป (เร็ว) ไฟล์ถอดเสียงที่เสร็จแล้วจะข้าม ที่ค้างอยู่ทำต่อจาก .jsonl
        st["step"] = "setup"
    st.pop("error", None)
    save(st)
    launch()
    print(f"ทำต่อจากขั้น {st['step']} — ใช้ `auto.py wait`")


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    c, rest = a[0], a[1:]
    if c == "_run":
        run_pipeline()
    elif c == "start":
        cmd_start(rest)
    elif c == "wait":
        cmd_wait(rest)
    elif c == "status":
        st = load(); print(summary(st) if st else "ยังไม่มีงาน")
    elif c == "subs":
        cmd_subs(rest)
    elif c == "render":
        cmd_render(rest)
    elif c == "resume":
        cmd_resume(rest)
    elif c == "sheet":
        print(make_sheet(rest[0], rest[1], int(rest[2]) if len(rest) > 2 else 24))
    elif c == "qa":
        print(make_qa(rest[0], rest[1], [float(t) for t in rest[2:]]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
