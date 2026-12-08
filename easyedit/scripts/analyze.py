#!/usr/bin/env python3
"""วิเคราะห์คลิปให้ Claude ใช้วางแผน

  python3 analyze.py clip VIDEO OUTDIR
      ข้อมูลไฟล์ + ภาพรวมทีละวินาที (sheet_*.jpg) + ช่วงเงียบ → OUTDIR/clip.json
  python3 analyze.py silence VIDEO OUT.json [--min-silence 0.45] [--pad 0.12] [--db -32]
      แผนตัดช่วงเงียบ (clips สำหรับ edit.json)
  python3 analyze.py ref VIDEO OUTDIR
      ถอดสไตล์คลิปเรฟ: จังหวะตัด, ภาพถี่ช่วงที่มีตัวหนังสือ/กราฟิก → OUTDIR/ref.json + ภาพ
  python3 analyze.py refbrief VIDEO OUTDIR
      สมุดสรุปเรฟรายช็อต: ความยาว การเคลื่อนไหว จังหวะขยับ (Hz) กล้องสะดุ้ง สี ความสว่าง เรืองแสง + ภาพกลางช็อต → OUTDIR/refbrief.json
  python3 analyze.py frames VIDEO OUTDIR T1 [T2 ...]
      ดึงภาพเต็มความชัดตามเวลาที่ระบุ (ใช้ตรวจซับ/กราฟิก)
"""
import json, os, re, subprocess, sys

# เครื่องมือที่ setup.sh ติดตั้งไว้ (ffmpeg/node/hyperframes) อยู่ใน ~/.easyedit
os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.path.expanduser("~/.easyedit/npm/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def info(path):
    out = json.loads(sh(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
                         "-show_format", path]).stdout)
    v = next(s for s in out["streams"] if s["codec_type"] == "video")
    num, den = (v.get("avg_frame_rate") or "30/1").split("/")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    return {"file": os.path.abspath(path), "width": w, "height": h,
            "fps": round(int(num) / max(int(den), 1), 2), "duration": round(float(out["format"]["duration"]), 3),
            "has_audio": any(s["codec_type"] == "audio" for s in out["streams"]),
            "size_mb": round(os.path.getsize(path) / 1e6, 1)}


def silences(path, db=-32, min_sil=0.45):
    r = sh(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af",
            f"highpass=f=100,silencedetect=noise={db}dB:d={min_sil}", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return [[s, e] for s, e in zip(starts, ends + [None] * (len(starts) - len(ends)))]


def contact_sheets(path, outdir, dur, every=1.0, cols=4, rows=3):
    os.makedirs(outdir, exist_ok=True)
    every = max(every, dur / 48)  # ไม่เกิน ~48 ภาพ ต่อคลิป
    sh(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
        f"fps=1/{every:.3f},scale=320:-2,drawtext=text='%{{pts\\:hms}}':x=6:y=6:fontsize=18:"
        f"fontcolor=yellow:box=1:boxcolor=black@0.6,tile={cols}x{rows}",
        os.path.join(outdir, "sheet_%02d.jpg")])
    return sorted(f for f in os.listdir(outdir) if f.startswith("sheet_")), every


def scene_cuts(path, thr=0.3):
    r = sh(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"select='gt(scene,{thr})',showinfo",
            "-an", "-f", "null", "-"])
    return [round(float(x), 2) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def cmd_clip(path, outdir):
    i = info(path)
    sheets, every = contact_sheets(path, outdir, i["duration"])
    i["silences"] = silences(path) if i["has_audio"] else []
    i["sheets"] = [os.path.join(outdir, s) for s in sheets]
    i["sheet_every_sec"] = round(every, 2)
    json.dump(i, open(os.path.join(outdir, "clip.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(i, ensure_ascii=False, indent=1))


def cmd_silence(path, out, min_sil=0.45, pad=0.12, db=-32):
    i = info(path)
    keep, t = [], 0.0
    for s, e in silences(path, db, min_sil):
        e = i["duration"] if e is None else e
        if s - t > 0.15:
            keep.append([max(t - pad, 0), min(s + pad, i["duration"])])
        t = e
    if i["duration"] - t > 0.15:
        keep.append([max(t - pad, 0), i["duration"]])
    # รวมช่วงที่ซ้อนกันจากการเผื่อขอบ
    merged = []
    for s, e in keep:
        if merged and s <= merged[-1][1]:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    clips = [{"src": i["file"], "in": round(s, 3), "out": round(e, 3)} for s, e in merged]
    kept = sum(c["out"] - c["in"] for c in clips)
    json.dump({"clips": clips}, open(out, "w"), ensure_ascii=False, indent=1)
    print(f"เหลือ {kept:.1f} วิ จาก {i['duration']:.1f} วิ (ตัดออก {i['duration'] - kept:.1f} วิ, {len(clips)} ช่วง)")


def motion_events(path, outdir, dur, fps=10, max_events=24):
    """หา "เหตุการณ์โมชั่น" ในเรฟ: ช่วงที่มีของเข้า/ออก/เปลี่ยนในภาพ (การ์ด ไอคอน กรอบ ข้อความ)
    คืนรายการ [{t0,t1,peak,region,bbox}] + ภาพแถบ 3 เฟรม (ก่อน/กลาง/หลัง) ต่อเหตุการณ์"""
    try:
        import cv2, numpy as np
    except ImportError:
        return [], []
    cap = cv2.VideoCapture(path)
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(int(round(src_fps / fps)), 1)
    prev, rows, i = None, [], 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        if i % step == 0:
            g = cv2.cvtColor(cv2.resize(fr, (120, int(120 * fr.shape[0] / fr.shape[1]))), cv2.COLOR_BGR2GRAY)
            if prev is not None:
                m = cv2.absdiff(g, prev) > 28
                ys, xs = np.nonzero(m)
                box = None
                if len(xs) > 12:
                    box = [float(np.percentile(xs, 3)) / g.shape[1], float(np.percentile(ys, 3)) / g.shape[0],
                           float(np.percentile(xs, 97)) / g.shape[1], float(np.percentile(ys, 97)) / g.shape[0]]
                rows.append((i / src_fps, float(m.mean()), box))
            prev = g
        i += 1
    if not rows:
        return [], []
    mags = np.array([r[1] for r in rows])
    thr = max(0.012, float(np.median(mags)) * 2.5)
    events, cur = [], None
    for t, mg, box in rows:
        if mg > thr:
            if cur and t - cur["t1"] <= 0.35:
                cur["t1"] = t; cur["peak"] = max(cur["peak"], mg)
                if box:
                    cur["boxes"].append(box)
            else:
                cur = {"t0": t, "t1": t, "peak": mg, "boxes": [box] if box else []}
                events.append(cur)
    out = []
    for e in events:
        b = np.mean(e["boxes"], axis=0).tolist() if e["boxes"] else [0, 0, 1, 1]
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        region = ("บน" if cy < 0.34 else "กลาง" if cy < 0.67 else "ล่าง") + ("-ซ้าย" if cx < 0.34 else "-ขวา" if cx > 0.67 else "")
        out.append({"t0": round(e["t0"], 2), "t1": round(e["t1"], 2), "peak": round(e["peak"], 3),
                    "region": region, "bbox": [round(v, 2) for v in b]})
    out = sorted(sorted(out, key=lambda x: -x["peak"])[:max_events], key=lambda x: x["t0"])
    # ภาพแถบ: ต่อเหตุการณ์ 3 เฟรม (ก่อน/กลาง/จบ) เรียงเป็นแถว
    sheets, per = [], 6
    for n in range(0, len(out), per):
        rws = []
        for e in out[n:n + per]:
            tiles = []
            for tt in (max(e["t0"] - 0.15, 0), (e["t0"] + e["t1"]) / 2, min(e["t1"] + 0.2, dur - 0.05)):
                cap.set(cv2.CAP_PROP_POS_MSEC, tt * 1000)
                ok, fr = cap.read()
                if not ok:
                    fr = np.zeros((16, 9, 3), np.uint8)
                f = 220 / fr.shape[1]
                fr = cv2.resize(fr, None, fx=f, fy=f)
                cv2.putText(fr, f"{tt:.1f}s", (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                tiles.append(fr)
            h = min(t_.shape[0] for t_ in tiles)
            rws.append(np.hstack([t_[:h] for t_ in tiles]))
        w = max(r_.shape[1] for r_ in rws)
        rws = [cv2.copyMakeBorder(r_, 0, 4, 0, w - r_.shape[1], cv2.BORDER_CONSTANT) for r_ in rws]
        f = os.path.join(outdir, f"events_{n // per + 1:02d}.jpg")
        cv2.imwrite(f, np.vstack(rws))
        sheets.append(f)
    return out, sheets


def cmd_ref(path, outdir):
    i = info(path)
    os.makedirs(outdir, exist_ok=True)
    cuts = scene_cuts(path)
    shots = [b - a for a, b in zip([0] + cuts, cuts + [i["duration"]])]
    sheets, every = contact_sheets(path, outdir, i["duration"], every=0.5)
    # ภาพถี่ 8 ภาพ/วินาที ช่วง 2 วินาทีแรก เพื่อดูท่าเข้าของตัวหนังสือ/กราฟิก
    sh(["ffmpeg", "-v", "error", "-y", "-t", "2", "-i", path, "-vf",
        "fps=8,scale=270:-2,tile=4x4", os.path.join(outdir, "intro_motion.jpg")])
    for k, t in enumerate([i["duration"] * f for f in (0.15, 0.4, 0.65, 0.9)]):
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
            os.path.join(outdir, f"full_{k}.jpg")])
    events, ev_sheets = motion_events(path, outdir, i["duration"])
    r = {**i, "motion_events": events, "event_sheets": ev_sheets, "scene_cuts": cuts, "shot_count": len(shots),
         "avg_shot_sec": round(sum(shots) / len(shots), 2), "shortest_shot_sec": round(min(shots), 2),
         "sheets": [os.path.join(outdir, s) for s in sheets], "sheet_every_sec": round(every, 2),
         "intro_motion": os.path.join(outdir, "intro_motion.jpg"),
         "full_frames": [os.path.join(outdir, f"full_{k}.jpg") for k in range(4)],
         "aspect": f"{i['width']}:{i['height']}"}
    json.dump(r, open(os.path.join(outdir, "ref.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in r.items() if k != "motion_events"}, ensure_ascii=False, indent=1))
    if events:
        print("เหตุการณ์โมชั่นในเรฟ (เวลาเริ่ม-จบ, ตำแหน่งบนจอ, ความแรง) — ภาพ ก่อน/กลาง/จบ ของแต่ละเหตุการณ์อยู่ใน event_sheets (6 เหตุการณ์ต่อแผ่น เรียงตามเวลา):")
        for n, e in enumerate(events, 1):
            print(f"  {n:2d}. {e['t0']:6.2f}-{e['t1']:6.2f}s  {e['region']:<10} แรง {e['peak']:.3f}  กรอบ {e['bbox']}")


def cmd_frames(path, outdir, times):
    os.makedirs(outdir, exist_ok=True)
    for t in times:
        f = os.path.join(outdir, f"frame_{float(t):08.2f}.jpg")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", path, "-frames:v", "1", "-q:v", "3", f])
        print(f)


def cmd_refbrief(path, outdir, fps=12):
    """สมุดสรุปเรฟ: ทุกช็อต (ความยาว การเคลื่อนไหว จังหวะขยับ กล้องสั่น สี ความสว่าง) + ภาพกลางช็อต → OUTDIR/refbrief.json"""
    import numpy as np
    os.makedirs(outdir, exist_ok=True)
    i = info(path)
    gw, gh = 36, 64
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", f"fps={fps},scale={gw}:{gh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8)[: len(raw) // (gw * gh * 3) * gw * gh * 3].reshape(-1, gh, gw, 3).astype(np.float32)
    g = fr.mean(axis=3)
    d = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))               # พลังงานการเคลื่อนไหวรายเฟรม
    cuts = [0] + [k + 1 for k in np.where(d > max(18.0, d.mean() + 4 * d.std()))[0]] + [len(g)]
    shots = []
    for a, b in zip(cuts, cuts[1:]):
        if b - a < 3:
            continue
        seg = d[a:b - 1] if b - a > 2 else d[a:b]
        seg = seg[np.abs(seg - np.median(seg)) < 18.0] if len(seg) > 3 else seg
        x = seg - seg.mean()
        rate = 0.0
        if len(x) >= 12 and x.std() > 0.05:
            sp = np.abs(np.fft.rfft(x * np.hanning(len(x)))); fq = np.fft.rfftfreq(len(x), 1 / fps)
            band = (fq > 0.8) & (fq < 5)
            if band.any():
                rate = float(fq[band][sp[band].argmax()])
        mid = fr[(a + b) // 2]
        top, bot = mid[: gh // 2].mean(axis=(0, 1)), mid[gh // 2:].mean(axis=(0, 1))
        hexc = lambda c: "#%02x%02x%02x" % tuple(int(v) for v in c)
        shakes = int((np.abs(np.diff(seg)) > seg.std() * 2.5 + 1.5).sum()) if len(seg) > 4 else 0
        shots.append({"start": round(a / fps, 2), "end": round(b / fps, 2), "dur": round((b - a) / fps, 2),
                      "motion": round(float(seg.mean()), 2), "motion_peak_at": round((a + int(seg.argmax())) / fps, 2),
                      "rhythm_hz": round(rate, 2), "jerks": shakes, "bright": round(float(mid.mean()) / 255, 2),
                      "top": hexc(top), "bottom": hexc(bot), "glow": bool(mid.max(axis=2).ravel().max() > 250 and (mid.mean(axis=2) > 235).mean() > 0.01)})
    for n, sh in enumerate(shots):
        t = (sh["start"] + sh["end"]) / 2
        sh["frame"] = os.path.join(outdir, f"ref_shot_{n:02d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", path, "-frames:v", "1", "-vf", "scale=270:-2", sh["frame"]])
    out = {"file": i["file"], "duration": i["duration"], "shots": shots,
           "avg_shot_sec": round(sum(s_["dur"] for s_ in shots) / max(len(shots), 1), 2)}
    json.dump(out, open(os.path.join(outdir, "refbrief.json"), "w"), ensure_ascii=False, indent=1)
    sheet = os.path.join(outdir, "refbrief_sheet.jpg")
    cols = 8; rows = (len(shots) + cols - 1) // cols
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "1", "-i", os.path.join(outdir, "ref_shot_%02d.jpg"), "-vf", f"tile={cols}x{rows}", "-frames:v", "1", sheet])
    print(f"ช็อต {len(shots)} ช็อต เฉลี่ย {out['avg_shot_sec']} วิ → {sheet}")
    for n, sh in enumerate(shots):
        print(f"{n:2d} {sh['start']:6.1f}-{sh['end']:6.1f} ขยับ {sh['motion']:5.1f} จังหวะ {sh['rhythm_hz']:.1f}Hz สะดุ้ง {sh['jerks']} สว่าง {sh['bright']:.2f} {sh['top']}/{sh['bottom']}{' เรืองแสง' if sh['glow'] else ''}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "info":
        print(json.dumps(info(a[1]), ensure_ascii=False))
    elif a[0] == "clip":
        cmd_clip(a[1], a[2])
    elif a[0] == "silence":
        kw = {}
        for k, v in zip(a[3::2], a[4::2]):
            kw[{"--min-silence": "min_sil", "--pad": "pad", "--db": "db"}[k]] = float(v)
        cmd_silence(a[1], a[2], **kw)
    elif a[0] == "ref":
        cmd_ref(a[1], a[2])
    elif a[0] == "refbrief":
        cmd_refbrief(a[1], a[2])
    elif a[0] == "frames":
        cmd_frames(a[1], a[2], a[3:])
    else:
        sys.exit(__doc__)
