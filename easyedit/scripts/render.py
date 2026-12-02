#!/usr/bin/env python3
"""ทำคลิปจากแผนตัดต่อ (edit.json): ตัด → ครอปตามขนาดภาพ → ซับ → กราฟิก → ไฟล์ mp4

ใช้:  python3 render.py EDIT.json --preview   (ตัวอย่างความชัดต่ำ เร็ว)
      python3 render.py EDIT.json --final     (ไฟล์จริงความชัดเต็ม)

รูปแบบ edit.json ดูใน reference/edit-spec.md
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile

import anchors

# เครื่องมือที่ setup.sh ติดตั้งไว้ (ffmpeg/node/hyperframes) อยู่ใน ~/.easyedit
os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.path.expanduser("~/.easyedit/npm/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = [os.path.join(HERE, "..", "fonts"), os.path.expanduser("~/.easyedit/fonts")]
SFX_DIR = os.path.join(HERE, "..", "sfx")


def sfx_names():
    return sorted(f[:-4] for f in os.listdir(SFX_DIR) if f.endswith(".wav")) if os.path.isdir(SFX_DIR) else []

ASPECTS = {"9:16": (9, 16), "4:5": (4, 5), "1:1": (1, 1), "16:9": (16, 9), "4:3": (4, 3), "3:4": (3, 4)}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(" ".join(cmd) + "\n" + r.stderr[-3000:])
        raise SystemExit(f"ffmpeg ล้มเหลว (exit {r.returncode})")
    return r.stdout


def probe(path):
    out = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams",
                          "-show_format", path]))
    v = next(s for s in out["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    rot = int((v.get("tags") or {}).get("rotate", 0) or 0)
    for sd in v.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", rot) or rot)
    if abs(rot) in (90, 270):
        w, h = h, w
    has_audio = any(s["codec_type"] == "audio" for s in out["streams"])
    return {"w": w, "h": h, "dur": float(out["format"]["duration"]), "audio": has_audio}


def out_size(aspect, short_side):
    a, b = ASPECTS.get(aspect) or tuple(int(x) for x in aspect.split(":"))
    if a <= b:
        w, h = short_side, round(short_side * b / a)
    else:
        w, h = round(short_side * a / b), short_side
    return w - w % 2, h - h % 2


def face_center(src, t0, t1):
    """ตำแหน่งแนวนอน/แนวตั้งของหน้าคน (0..1) เฉลี่ยในช่วงคลิป ถ้าไม่เจอคืน None"""
    try:
        import cv2
    except ImportError:
        return None
    cap = cv2.VideoCapture(src)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    xs, ys = [], []
    t = t0
    while t < t1:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        sc = 360 / max(g.shape)
        g = cv2.resize(g, None, fx=sc, fy=sc)
        faces = casc.detectMultiScale(g, 1.1, 5, minSize=(18, 18))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            xs.append((x + w / 2) / g.shape[1]); ys.append((y + h / 2) / g.shape[0])
        t += max((t1 - t0) / 8, 0.4)
    if not xs:
        return None
    xs.sort(); ys.sort()
    return xs[len(xs) // 2], ys[len(ys) // 2]


def face_box(src, t0, t1):
    """กรอบหน้าคน (x0,y0,x1,y1 สัดส่วน 0..1 ของภาพต้นฉบับ) ค่ากลางในช่วงคลิป ขยายครอบผมและคาง ถ้าไม่เจอหน้า = None"""
    try:
        import cv2
    except ImportError:
        return None
    cap = cv2.VideoCapture(src)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    bs, t, step = [], t0, max((t1 - t0) / 10, 0.3)
    while t < t1:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        sc = 360 / max(g.shape)
        g = cv2.resize(g, None, fx=sc, fy=sc)
        faces = casc.detectMultiScale(g, 1.1, 5, minSize=(18, 18))
        if len(faces):
            x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
            bs.append((x / g.shape[1], (y - 0.25 * h) / g.shape[0],
                       (x + w) / g.shape[1], (y + 1.1 * h) / g.shape[0]))
        t += step
    cap.release()
    if not bs:
        return None
    return tuple(float(sorted(b[i] for b in bs)[len(bs) // 2]) for i in range(4))


def face_avoid(cues, clips, starts, infos, W, H, fit):
    """กรอบหน้าคน (พิกัดภาพที่ออกจริง 0..1) ของแต่ละช่วงซับ ใช้ให้ซับหลบหน้า ไม่มี = None"""
    cache, out = {}, []
    for c in cues:
        box = None
        for i, cl in enumerate(clips):
            if not (starts[i] <= c["start"] < starts[i] + clip_len(cl)):
                continue
            if cl.get("fit", fit) in ("fit", "blur") or cl["src"] not in infos:
                break
            key = (cl["src"], cl["in"], cl["out"])
            if key not in cache:
                cache[key] = face_box(*key)
            b = cache[key]
            if b:
                sw, sh = infos[cl["src"]]["w"], infos[cl["src"]]["h"]
                s = max(W / sw, H / sh)
                ox, oy = (sw * s - W) / 2, (sh * s - H) / 2
                z = float(cl.get("zoom", 1.0))
                box = tuple(min(max(0.5 + ((v * sw * s - o) / d - 0.5) * z, 0.0), 1.0)
                            for v, o, d in ((b[0], ox, W), (b[1], oy, H), (b[2], ox, W), (b[3], oy, H)))
            break
        out.append(box)
    return out


def clip_filter(info, clip, W, H, fit, fps):
    """ตัวกรองภาพของ 1 คลิป: ครอป/ย่อ/ซูม ให้ได้ขนาด WxH"""
    sw, sh = info["w"], info["h"]
    dur = clip["out"] - clip["in"]
    z0 = float(clip.get("zoom", 1.0)); z1 = float(clip.get("zoom_to", z0))
    mode = clip.get("fit", fit)
    if mode == "blur":
        return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=20:2,eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={fps},setsar=1")
    if mode == "fit":
        return (f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,"
                f"fps={fps},setsar=1")
    # ครอปเต็มจอ ตามหน้าคน (face) หรือกึ่งกลาง (center)
    cx, cy = clip.get("center") or (None, None)
    if cx is None and mode == "face":
        fc = face_center(clip["src"], clip["in"], clip["out"])
        cx, cy = fc if fc else (0.5, 0.45)
    cx = 0.5 if cx is None else cx
    cy = 0.45 if cy is None else cy
    # ขนาดหลังสเกลให้ครอบเต็มกรอบ แล้วขยายเพิ่มตามซูม
    cover = max(W / sw, H / sh)
    if z0 == z1:
        sw2, sh2 = round(sw * cover * z0 / 2) * 2, round(sh * cover * z0 / 2) * 2
        x = f"'min(max({cx}*iw-{W}/2,0),iw-{W})'"
        y = f"'min(max({cy}*ih-{H}/2,0),ih-{H})'"
        return f"scale={sw2}:{sh2},crop={W}:{H}:{x}:{y},fps={fps},setsar=1"
    # ซูมเคลื่อน (punch-in / ค่อยๆ ซูม) ตลอดช่วงคลิป
    z = f"({z0}+({z1}-{z0})*min(t/{max(dur, 0.01)},1))"
    return (f"fps={fps},scale=w='trunc({sw}*{cover}*{z}/2)*2':h='trunc({sh}*{cover}*{z}/2)*2':eval=frame,"
            f"crop={W}:{H}:'min(max({cx}*iw-{W}/2,0),iw-{W})':'min(max({cy}*ih-{H}/2,0),ih-{H})',setsar=1")


def speed_of(c):
    return max(float(c.get("speed", 1.0)), 0.05)


def clip_len(c):
    """ความยาวในคลิปที่ตัดแล้ว (หลังเร่ง/ชะลอความเร็ว)"""
    return (c["out"] - c["in"]) / speed_of(c)


def expand_speed(clips):
    """แตก "slowmo" (ช่วงสโลว์/เร่ง + ค่อยๆ เปลี่ยนความเร็ว) เป็นคลิปย่อยหลายท่อน
    "slowmo": {"from": 3.2, "to": 4.5, "speed": 0.4, "ramp": 0.3}  (เวลาในคลิปต้นฉบับ)
    แต่ละท่อนจำ "_group" = คลิปเดิม ใช้ย้ายเวลาซับให้ต่อเนื่อง"""
    out = []
    for gi, c in enumerate(clips):
        sm = c.get("slowmo")
        segs = sm if isinstance(sm, list) else ([sm] if sm else [])
        base = speed_of(c)
        cuts = []  # (in, out, speed)
        t = c["in"]
        for m in sorted(segs, key=lambda m: float(m["from"])):
            a, b = max(float(m["from"]), c["in"]), min(float(m["to"]), c["out"])
            if b - a < 0.05 or a < t:
                continue
            sp, r = float(m.get("speed", 0.4)), max(float(m.get("ramp", 0.25)), 0)
            steps = 4 if r > 0 else 0
            ra = min(r, (a - t)) if steps else 0
            rb = min(r, c["out"] - b) if steps else 0
            if a - ra > t + 0.01:
                cuts.append((t, a - ra, base))
            for k in range(steps):  # ค่อยๆ ช้าลง
                if ra > 0.02:
                    f = (k + 0.5) / steps
                    cuts.append((a - ra + ra * k / steps, a - ra + ra * (k + 1) / steps, base + (sp - base) * f))
            cuts.append((a, b, sp))
            for k in range(steps):  # ค่อยๆ กลับมาเร็วเท่าเดิม
                if rb > 0.02:
                    f = (k + 0.5) / steps
                    cuts.append((b + rb * k / steps, b + rb * (k + 1) / steps, sp + (base - sp) * f))
            t = b + rb
        if t < c["out"] - 0.01:
            cuts.append((t, c["out"], base))
        if not segs:
            cuts = [(c["in"], c["out"], base)]
        for k, (a, b, sp) in enumerate(cuts):
            d = {kk: v for kk, v in c.items() if kk != "slowmo"}
            d.update({"in": a, "out": b, "speed": sp, "_group": gi, "_first": k == 0, "_last": k == len(cuts) - 1})
            if k:
                d.pop("transition", None)
            out.append(d)
    return out


TRANSITIONS = {  # ชื่อที่ลูกค้าเรียก → ทรานซิชันของ ffmpeg xfade
    "fade": "fade", "dissolve": "dissolve", "crossfade": "fade", "fadeblack": "fadeblack", "black": "fadeblack",
    "fadewhite": "fadewhite", "white": "fadewhite", "wipe": "wipeleft", "wipeleft": "wipeleft", "wiperight": "wiperight",
    "wipeup": "wipeup", "wipedown": "wipedown", "slide": "slideleft", "slideleft": "slideleft", "slideright": "slideright",
    "slideup": "slideup", "slidedown": "slidedown", "push": "smoothleft", "smoothleft": "smoothleft",
    "smoothright": "smoothright", "smoothup": "smoothup", "smoothdown": "smoothdown", "circle": "circleopen",
    "circleopen": "circleopen", "circleclose": "circleclose", "radial": "radial", "zoom": "zoomin", "zoomin": "zoomin",
    "pixel": "pixelize", "pixelize": "pixelize", "blur": "hblur", "hblur": "hblur", "squeeze": "squeezeh",
    "squeezeh": "squeezeh", "squeezev": "squeezev", "diagonal": "diagtl", "diagtl": "diagtl", "distance": "distance",
    "rectcrop": "rectcrop", "horzopen": "horzopen", "vertopen": "vertopen", "wind": "hlwind", "hlwind": "hlwind",
    "coverleft": "coverleft", "revealleft": "revealleft",
}


def transition_of(c):
    """"transition": "fade" หรือ {"type": "slideleft", "dur": 0.4, "sfx": "whoosh"} (ใส่ที่คลิปที่ตามมา)"""
    t = c.get("transition")
    if not t or not c.get("_first", True):
        return None
    t = {"type": t} if isinstance(t, str) else dict(t)
    name = str(t.get("type", "fade")).lower().replace("_", "").replace("-", "").replace(" ", "")
    if name in ("none", "cut", "whip", "flash"):
        return None  # whip / flash ใช้เป็นเอฟเฟคใน graphics.json
    t["xfade"] = TRANSITIONS.get(name, name)
    t["dur"] = min(max(float(t.get("dur", 0.4)), 0.1), 1.5)
    return t


def timeline(clips):
    """เวลาเริ่มของแต่ละท่อนในคลิปที่ตัดแล้ว (ทรานซิชันทำให้คลิปซ้อนกัน เวลาจึงหดลง)"""
    starts, t = [], 0.0
    for i, c in enumerate(clips):
        tr = transition_of(c) if i else None
        if tr:
            prev = clip_len(clips[i - 1])
            tr["dur"] = min(tr["dur"], prev * 0.5, clip_len(c) * 0.5)
            t -= tr["dur"]
        starts.append(t)
        t += clip_len(c)
    return starts, t


def color_filter(cfg, base="."):
    """ปรับสี: preset / ค่าเอง / ไฟล์ LUT (.cube) — คืนตัวกรอง ffmpeg ต่อท้ายได้ทันที ('' = ไม่ปรับ)"""
    if not cfg:
        return ""
    if isinstance(cfg, str):
        cfg = {"preset": cfg}
    PRESETS = {
        "warm": "colorbalance=rs=0.06:bs=-0.06:rm=0.05:bm=-0.05:rh=0.03:bh=-0.03,eq=saturation=1.08",
        "cool": "colorbalance=rs=-0.06:bs=0.07:rm=-0.04:bm=0.05,eq=saturation=1.02",
        "cinematic": "colorbalance=rs=-0.07:gs=-0.02:bs=0.09:rh=0.08:gh=0.02:bh=-0.07,eq=contrast=1.08:saturation=0.92,vignette=PI/5",
        "teal_orange": "colorbalance=rs=-0.1:bs=0.12:rm=0.06:bm=-0.06:rh=0.1:bh=-0.1,eq=contrast=1.06:saturation=1.05",
        "vivid": "eq=saturation=1.35:contrast=1.06,vibrance=intensity=0.15",
        "bright": "eq=brightness=0.04:contrast=1.03:saturation=1.08:gamma=1.05",
        "moody": "eq=brightness=-0.04:contrast=1.12:saturation=0.82,colorbalance=bs=0.04:bm=0.02,vignette=PI/4",
        "vintage": "curves=preset=vintage,eq=saturation=0.85",
        "film": "curves=preset=medium_contrast,colorbalance=rs=0.03:bh=-0.04,eq=saturation=0.9,noise=alls=7:allf=t",
        "bw": "hue=s=0,eq=contrast=1.15",
        "fade": "curves=all='0/0.08 0.5/0.5 1/0.94',eq=saturation=0.85",
    }
    fs = []
    p = str(cfg.get("preset", "")).lower().replace(" ", "_").replace("-", "_")
    if p:
        if p not in PRESETS:
            raise SystemExit(f"ไม่มีโทนสี '{p}' — มี: {', '.join(PRESETS)}")
        fs.append(PRESETS[p])
    if cfg.get("lut"):
        lp = cfg["lut"] if os.path.isabs(cfg["lut"]) else os.path.join(base, cfg["lut"])
        if not os.path.isfile(lp):
            raise SystemExit(f"ไม่พบไฟล์ LUT: {cfg['lut']}")
        fs.append("lut3d=file='" + lp.replace("\\", "/").replace("'", "\\'").replace(":", "\\:") + "'")
    eq = {k: cfg[k] for k in ("brightness", "contrast", "saturation", "gamma") if k in cfg}
    if eq:
        fs.append("eq=" + ":".join(f"{k}={float(v)}" for k, v in eq.items()))
    if cfg.get("temperature"):  # -1 (ฟ้าเย็น) … 1 (ส้มอุ่น)
        k = max(min(float(cfg["temperature"]), 1), -1) * 0.12
        fs.append(f"colorbalance=rs={k:.3f}:bs={-k:.3f}:rm={k * 0.8:.3f}:bm={-k * 0.8:.3f}")
    if cfg.get("vignette"):
        fs.append("vignette=PI/4")
    if cfg.get("grain"):
        fs.append(f"noise=alls={int(float(cfg['grain']) * 20)}:allf=t")
    if not fs:
        return ""
    st = float(cfg.get("strength", 1.0))
    if st >= 0.99:
        return "," + ",".join(fs)
    # ความแรง < 1: ผสมภาพที่ปรับแล้วกับภาพเดิม
    return f",format=yuv444p,split[cg_a][cg_b];[cg_b]{','.join(fs)}[cg_c];[cg_c][cg_a]blend=all_mode=normal:all_opacity={st},format=yuv420p"


def atempo_chain(sp):
    """ffmpeg atempo รับได้ทีละ 0.5–2 เท่า → ต่อกันหลายตัว"""
    fs = []
    while sp < 0.5:
        fs.append("atempo=0.5"); sp /= 0.5
    while sp > 2.0:
        fs.append("atempo=2.0"); sp /= 2.0
    if abs(sp - 1) > 1e-3:
        fs.append(f"atempo={sp:.4f}")
    return fs


def remap_cues(subs, clips):
    """ย้ายเวลาซับจากเวลาของคลิปต้นฉบับ มาเป็นเวลาในคลิปที่ตัดแล้ว (รองรับเร่ง/ชะลอ และทรานซิชัน)"""
    if subs.get("timeline") == "output":
        return subs["cues"]
    starts, _ = timeline(clips)
    groups = {}
    for i, c in enumerate(clips):
        groups.setdefault(c.get("_group", i), []).append((c, starts[i]))

    def fmap(segs, t):
        # เวลาในต้นฉบับ → เวลาในคลิปที่ตัดแล้ว ภายในคลิปเดียวกัน
        for c, st in segs:
            if t <= c["out"] + 1e-6:
                return st + (max(t, c["in"]) - c["in"]) / speed_of(c)
        c, st = segs[-1]
        return st + clip_len(c)

    out = []
    for segs in groups.values():
        c0 = segs[0][0]
        if not c0.get("subs", True):
            continue
        lo, hi = c0["in"], segs[-1][0]["out"]
        for cue in subs["cues"]:
            src = cue.get("source") or subs.get("source")
            if src and os.path.abspath(src) != os.path.abspath(c0["src"]):
                continue
            s, e = max(cue["start"], lo), min(cue["end"], hi)
            if e - s < 0.2:
                continue
            words = [dict(w, start=fmap(segs, max(w["start"], lo)), end=fmap(segs, min(w["end"], hi)))
                     for w in cue.get("words", []) if w["end"] > lo and w["start"] < hi]
            out.append(dict(cue, start=fmap(segs, s), end=fmap(segs, e), words=words))
    return out


def ass_color(hexcol, alpha=0.0):
    h = hexcol.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{int(alpha * 255):02X}{b}{g}{r}".upper()


def ass_time(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def resolve_font(name, weight):
    """หาไฟล์ฟอนต์ชื่อ-น้ำหนักที่ใกล้ที่สุด คืน (ชื่อ family ภายในไฟล์, ต้องทำตัวหนาเทียมไหม)"""
    import glob, re
    best = None
    for d in FONTS:
        for f in glob.glob(os.path.join(d, "*.[ot]tf")):
            m = re.match(r"(.+?)-(\d{3})\.[ot]tf$", os.path.basename(f))
            if m and m.group(1).lower() == name.replace(" ", "").lower():
                diff = abs(int(m.group(2)) - weight)
                if best is None or diff < best[0]:
                    best = (diff, f, int(m.group(2)))
    if not best:
        return name, weight >= 600
    fam = subprocess.run(["fc-scan", "--format", "%{family[0]}", best[1]], capture_output=True, text=True).stdout
    return (fam or name), (weight >= 600 and best[2] < 600)


# ท่าเข้าของซับทั้งช่วง (ใส่หน้าข้อความ)
INTROS = {
    "none": "",
    "fade": r"{\fad(120,80)}",
    "pop": r"{\fad(60,60)\fscx70\fscy70\t(0,140,\fscx106\fscy106)\t(140,220,\fscx100\fscy100)}",
    "bounce": r"{\fad(40,60)\fscx40\fscy40\t(0,120,\fscx118\fscy118)\t(120,200,\fscx94\fscy94)\t(200,260,\fscx100\fscy100)}",
    "zoom": r"{\fad(80,60)\fscx135\fscy135\blur6\t(0,180,\fscx100\fscy100\blur%(blur)s)}",
    "slide": r"{\fad(100,60)\move(%(x)d,%(y2)d,%(x)d,%(y)d,0,180)}",
    "drop": r"{\fad(60,60)\move(%(x)d,%(y0)d,%(x)d,%(y)d,0,160)}",
}
# ท่าที่เล่นทีละคำตามเสียงพูด (ต้องมีเวลาของคำจาก subs.py)
WORD_ANIMS = {"word", "word_pop", "typewriter", "karaoke"}


def split_words(text, words):
    """แยกข้อความซับเป็นชิ้น [(ข้อความคั่น, ลำดับคำ, คำ)] + ส่วนท้าย โดยรักษาการขึ้นบรรทัดเดิม"""
    parts, pos = [], 0
    for i, w in enumerate(words):
        j = text.find(w["w"], pos)
        if j < 0:
            continue
        parts.append((text[pos:j], i, w["w"]))
        pos = j + len(w["w"])
    return parts, text[pos:]


def esc(t):
    return t.replace("\n", r"\N")


def word_events(c, anim, hl, base_color):
    """สร้าง Dialogue หลายบรรทัดสำหรับท่าที่เล่นทีละคำ"""
    text = c.get("text") or "\n".join(c.get("lines", []))
    ws = c["words"]
    parts, tail = split_words(text, ws)
    if anim == "karaoke":
        # ระบายสีไล่ตามเสียงพูด ทั้งช่วงเป็น event เดียว
        body, t = [], c["start"]
        for gap, i, w in parts:
            dur = max(ws[i]["end"] - max(ws[i]["start"], t), 0.05)
            lead = max(ws[i]["start"] - t, 0)
            if lead > 0.01:
                body.append("{\\k%d}" % round(lead * 100))
            body.append(esc(gap) + "{\\kf%d}" % round(dur * 100) + w)
            t = ws[i]["end"]
        return [(c["start"], c["end"], "{\\1c%s\\2c%s}" % (hl, base_color) + "".join(body) + esc(tail))]
    out = []
    for k in range(len(ws)):
        s = c["start"] if k == 0 else ws[k]["start"]
        e = ws[k + 1]["start"] if k + 1 < len(ws) else c["end"]
        if e - s < 0.02:
            continue
        body = []
        for gap, i, w in parts:
            if anim == "typewriter":
                # คำที่ยังไม่พูดซ่อนไว้ (โปร่งใส) ตำแหน่งคำเลยไม่ขยับ
                body.append(esc(gap) + (w if i <= k else "{\\alpha&HFF&}" + w + "{\\alpha&H00&}"))
            elif i == k:
                pop = "\\fscx118\\fscy118\\t(0,140,\\fscx100\\fscy100)" if anim == "word_pop" else ""
                undo = "\\fscx100\\fscy100" if pop else ""
                body.append(esc(gap) + "{\\c%s%s}" % (hl, pop) + w + "{\\c%s%s}" % (base_color, undo))
            else:
                body.append(esc(gap) + w)
        out.append((s, e, "".join(body) + esc(tail)))
    return out


def mark_keywords(text, keywords):
    """ใส่ * ล้อมคำสำคัญ (ถ้ายังไม่ได้ใส่) — ใช้ร่วมกับ *คำ* ที่ Claude ใส่เองในซับ"""
    for kw in sorted(set(k for k in keywords if k), key=len, reverse=True):
        out, pos = [], 0
        while True:
            j = text.find(kw, pos)
            if j < 0:
                break
            inside = text[:j].count("*") % 2 == 1  # อยู่ใน *...* แล้ว
            out.append(text[pos:j] + (kw if inside else f"*{kw}*"))
            pos = j + len(kw)
        text = "".join(out) + text[pos:]
    return text


def color_stars(text, hl, base):
    """*คำ* → ใส่สีเน้น"""
    parts = text.split("*")
    return "".join(p if i % 2 == 0 else "{\\c%s}%s{\\c%s}" % (hl, p, base) for i, p in enumerate(parts))


_COMB = re.compile(r"[ัิ-ฺ็-๎]")


def make_ass(cues, style, W, H, path, avoid=None):
    unit = min(W, H) / 1080  # ค่าที่เป็นพิกเซลอ้างอิงจอ 1080 แล้วย่อ/ขยายตามขนาดจริง
    st = {"font": "Kanit", "weight": 900, "size": 0.064, "color": "#FFFFFF",
          "outline_color": "#000000", "outline_px": 0,
          "shadow_px": 7, "shadow_color": "#000000", "shadow_opacity": 0.85, "blur": 0,
          "box": False, "box_color": "#000000", "box_opacity": 0.6,
          "position": "bottom", "margin": 0.20, "animation": "pop", "highlight_color": "#F07F1E",
          "letter_spacing": 0, "keywords": [],
          # คำเน้นตัวใหญ่ใต้ซับ (ต้องเป็นข้อความที่อยู่ในซับช่วงนั้นเป๊ะๆ)
          "emphasis": [], "emphasis_color": "#FF8A1F", "emphasis_size": 0.085, "emphasis_outline_px": 0}
    st.update(style or {})
    st["font"], fake_bold = resolve_font(st["font"], int(st.get("weight", 700)))
    fs = round(H * st["size"]) if st["size"] < 1 else int(st["size"])
    # ขนาดอ้างอิงจากด้านสั้น จะได้พอดีทั้งแนวตั้งและแนวนอน
    if W > H:
        fs = round(min(W, H) * st["size"] * 1.6) if st["size"] < 1 else int(st["size"])
    # ความหนาขอบ: outline_px (พิกเซลที่จอ 1080) หรือ outline (สัดส่วนของขนาดตัวอักษร แบบเดิม)
    outline = round(fs * st["outline"]) if "outline" in (style or {}) else round(st["outline_px"] * unit)
    shadow = round(st["shadow_px"] * unit) if "shadow" not in (style or {}) else round(fs * st["shadow"])
    align = {"bottom": 2, "center": 5, "top": 8}[st["position"]]
    mv = round(H * st["margin"]) if st["position"] != "center" else 0
    border_style = 3 if st["box"] else 1
    back = ass_color(st["box_color"], 1 - st["box_opacity"]) if st["box"] else \
        ass_color(st["shadow_color"], 1 - st["shadow_opacity"])
    blur = round(st["blur"] * unit, 2)
    efs = round(min(W, H) * st["emphasis_size"] * (16 / 9 if W <= H else 1)) if st["emphasis_size"] < 1 \
        else int(st["emphasis_size"])
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: S,{st['font']},{fs},{ass_color(st['color'])},{ass_color(st['highlight_color'])},{ass_color(st['outline_color'])},{back},{-1 if fake_bold else 0},0,0,0,100,100,{st['letter_spacing']},0,{border_style},{outline if not st['box'] else round(fs * 0.25)},{shadow},{align},{round(W * 0.06)},{round(W * 0.06)},{mv},1
Style: E,{st['font']},{efs},{ass_color(st['emphasis_color'])},{ass_color(st['emphasis_color'])},{ass_color(st['outline_color'])},{back},{-1 if fake_bold else 0},0,0,0,100,100,0,0,1,{round(st['emphasis_outline_px'] * unit)},{shadow},{align},{round(W * 0.04)},{round(W * 0.04)},{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    anim = st["animation"]
    nlines = lambda c: (c.get("text") or "\n".join(c.get("lines", []))).count("\n") + 1

    def place(idx, c):
        """ซับทับหน้าคน -> ย้ายไปแถบว่างใต้หน้า (หรือเหนือหน้า) ไม่ทับ = ไม่แตะ"""
        box = avoid[idx] if avoid and idx < len(avoid) else None
        if not box or not st.get("avoid_face", True):
            return ""
        th, pad = fs * 1.2 * nlines(c), H * 0.02
        if align == 2:
            bot = H - mv; top = bot - th
        elif align == 8:
            top = mv; bot = top + th
        else:
            top = (H - th) / 2; bot = top + th
        fy0, fy1 = box[1] * H, box[3] * H
        if bot < fy0 - pad / 2 or top > fy1 + pad / 2:
            return ""
        for b in (fy1 + pad + th, fy0 - pad):  # ใต้หน้าก่อน แล้วค่อยเหนือหน้า
            if b - th >= H * 0.05 and b <= H * 0.86 and (b - th >= fy1 or b <= fy0):
                return "{\\an2\\pos(%d,%d)}" % (W // 2, round(b))
        return ""

    def fit_size(c):
        """บรรทัดยาวเกินความกว้างจอ -> ลดขนาดเฉพาะช่วงนั้น (เหลือไม่ต่ำกว่า 70%)"""
        text = (c.get("text") or "\n".join(c.get("lines", []))).replace("*", "")
        n = max(len(_COMB.sub("", ln)) for ln in text.split("\n"))
        if n * fs * 0.6 <= W * 0.9:
            return ""
        return "{\\fs%d}" % max(int(W * 0.9 / (n * 0.6)), int(fs * 0.7))

    x = W // 2
    y = {2: H - mv, 5: H // 2, 8: mv}[align]
    pre = INTROS.get(anim if anim not in WORD_ANIMS else "fade" if anim == "typewriter" else "pop", "")
    pre = pre % {"x": x, "y": y, "y2": y + round(fs * 0.6), "y0": y - round(fs * 1.2), "blur": blur} \
        if "%(" in pre else pre
    soft = "{\\blur%s}" % blur if blur else ""
    lines = []
    hl = ass_color(st["highlight_color"])
    base = ass_color(st["color"])
    epop = r"{\fad(40,60)\fscx40\fscy40\t(0,130,\fscx112\fscy112)\t(130,220,\fscx100\fscy100)}"
    for ci, c in enumerate(cues):
        text = c.get("text") or "\n".join(c.get("lines", []))
        plain = text.replace("*", "")
        emp = next((e for e in sorted(st["emphasis"], key=len, reverse=True) if e and e in plain), None)
        if emp:
            # ซับ 2 ชั้น: ซับเล็ก (ส่วนที่เหลือ) อยู่ตำแหน่งเดิม คำเน้นตัวใหญ่โผล่ "ใต้" ซับเล็ก
            # (ตำแหน่งซับเล็กไม่กระโดดไปมา อ่านต่อเนื่อง — แบบคลิปสอนทั่วไป)
            small = " ".join(plain.replace(emp, " ").split())
            t0, t1 = ass_time(c["start"]), ass_time(c["end"])
            low = max(mv - round(efs * 1.05), round(H * 0.02)) if align == 2 else mv
            lines.append(f"Dialogue: 1,{t0},{t1},E,,0,0,{low},,{soft}{epop}{emp}")
            if small:
                lines.append(f"Dialogue: 0,{t0},{t1},S,,0,0,0,,{soft}" +
                             color_stars(mark_keywords(small, st["keywords"]), hl, base))
            continue
        if anim in WORD_ANIMS and c.get("words"):
            if "*" in text:  # ท่าทีละคำไฮไลต์คำที่พูดอยู่แล้ว ตัดเครื่องหมายเน้นออก
                c = dict(c, text=text.replace("*", ""))
            evs = word_events(c, anim, hl, ass_color(st["color"]))
            for k, (s, e, body) in enumerate(evs):
                # ท่าเข้าเล่นแค่ตอนซับโผล่ครั้งแรก คำถัดๆ ไปไม่เด้งทั้งบรรทัดซ้ำ
                lead = pre if k == 0 and anim != "typewriter" else ""
                lines.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},S,,0,0,0,,{place(ci, c)}{fit_size(c)}{soft}{lead}{body}")
            continue
        text = color_stars(mark_keywords(text, st["keywords"]), hl, base)
        lines.append(f"Dialogue: 0,{ass_time(c['start'])},{ass_time(c['end'])},S,,0,0,0,,{place(ci, c)}{fit_size(c)}{soft}{pre}" +
                     text.replace("\n", r"\N"))
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")


# ชนิดที่เป็นเอฟเฟคของตัววิดีโอ (ไม่ใช่กราฟิก) — ทำด้วย ffmpeg หลังวางตัวคนแล้ว
VIDEO_FX = {"zoom_punch", "whip", "reframe", "zoom_portal", "lens_blur", "person_outline", "dolly"}
MATTE_FX = {"person_outline", "dolly"}  # เอฟเฟควิดีโอที่ต้องแยกคนก่อน
# กราฟิกที่อยู่ "หลังคน" เป็นค่าเริ่มต้น (เปลี่ยนได้ด้วย "layer": "front")
BEHIND_DEFAULT = {"thumb_wall", "app_ui", "headline_wall", "chart_grow", "backdrop", "frame_escape", "studio_set"}
BOTH_LAYERS = {"orbit", "headline_storm", "magazine"}


def render_graphics(spec, layer, base, W, H, fps, total, E, final):
    """ทำกราฟิก 1 ชั้นด้วย HyperFrames (มีแคช) คืน path ของ .webm พื้นใส"""
    gspec = os.path.join(base, f"graphics.{layer}.json")
    json.dump(spec, open(gspec, "w"), ensure_ascii=False, indent=1)
    # แคชเปลี่ยนตามแผนกราฟิก + ขนาด + โค้ดที่วาด (อัปเดตสกิลแล้วต้องวาดใหม่)
    code = b"".join(open(os.path.join(HERE, f), "rb").read()
                    for f in ("graphics.py", "effects.py", "explainer.py", "studio.py", "studio2.py") if os.path.exists(os.path.join(HERE, f)))
    key = hashlib.md5(open(gspec, "rb").read() + code +
                      f"{W}x{H}@{fps}:{total:.3f}:{E.get('aspect')}:{final}".encode()).hexdigest()[:10]
    gout = os.path.join(base, f"graphics_{layer}_{W}x{H}_{key}.webm")
    if not os.path.exists(gout):
        print(f"กำลังทำกราฟิกเคลื่อนไหว ({layer})", flush=True)
        cmd = [sys.executable, os.path.join(HERE, "graphics.py"), gspec, gout, "--size", f"{W}x{H}", "--fps", str(fps),
               "--duration", f"{total:.3f}", "--aspect", E.get("aspect", "9:16")] + ([] if final else ["--draft"])
        if subprocess.run(cmd).returncode:
            raise SystemExit("ทำกราฟิกไม่สำเร็จ ดู error ด้านบน")
    return gout


def fill_auto_thumbs(spec, video, base, W, total):
    """"images": "auto" หรือ "auto:8" → ดึงภาพจากคลิปของลูกค้าเองมาใช้เป็นปกคลิป"""
    for k, it in enumerate(spec.get("items", [])):
        v = it.get("images")
        if not (isinstance(v, str) and v.startswith("auto")):
            continue
        cnt = int(v.split(":")[1]) if ":" in v else 6
        d = os.path.join(base, "thumbs"); os.makedirs(d, exist_ok=True)
        files = []
        for j in range(cnt):
            t = total * (j + 0.5) / cnt
            f = os.path.join(d, f"t{k}_{j}.jpg")
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                 "-vf", f"scale={max(W // 3, 180)}:-2", "-q:v", "4", f])
            files.append(f)
        it["images"] = files


def total_hint(items):
    """ความยาวที่พอสำหรับสตรีมสีคงที่ (มากกว่าเวลาจบของเอฟเฟคตัวสุดท้าย)"""
    return f"{max([float(x.get('end', 0)) for x in items] + [1]) + 1:.2f}"


def video_fx_filters(items, W, H):
    """เอฟเฟคของตัววิดีโอ → ตัวกรอง ffmpeg ({IN}/{OUT} = ชื่อสตรีม) เวลา start/end มาจาก anchors แล้ว"""
    out = []
    for it in sorted(items, key=lambda x: (x["type"] == "reframe", x["start"])):
        s, e = float(it["start"]), float(it["end"])
        if it["type"] == "zoom_punch":
            # ซูมกระแทกเข้าหาจุด (ค่าเริ่มต้นหน้าคน ~ กลางบน) + เบลอเคลื่อนไหวตอนพุ่งเข้า
            z = float(it.get("scale", 1.3))
            cx, cy = it.get("center", [0.5, 0.38])
            p = f"(clip((t-{s})/0.16,0,1)*clip(({e}-t)/0.22,0,1))"
            out.append(f"[{{IN}}]scale=w='trunc(iw*(1+{z - 1}*{p})/2)*2':h='trunc(ih*(1+{z - 1}*{p})/2)*2':eval=frame,"
                       f"crop={W}:{H}:'clip(iw*{cx}-{W}/2,0,iw-{W})':'clip(ih*{cy}-{H}/2,0,ih-{H})',"
                       f"gblur=sigma=14:steps=2:enable='between(t,{s},{s + 0.12})',setsar=1[{{OUT}}]")
        elif it["type"] == "whip":
            # ปัดเปลี่ยนฉาก: ช่วงสั้นๆ รอบจุดตัด ภาพขยายแล้วพุ่งขึ้น/ลง/ซ้าย/ขวา + เบลอทิศทางเดียว
            # (นอกช่วงนี้ภาพต้องเท่าเดิม — ขยายเฉพาะตอนปัด)
            d = it.get("dir", "up")
            c = s
            on = f"between(t,{c - 0.14},{c + 0.14})"
            sh = f"(clip((t-{c - 0.14})/0.28,0,1)*2-1)"
            vert = d in ("up", "down")
            sign = -1 if d in ("up", "left") else 1
            k = f"(1+0.4*{on})"
            off = f"{sign}*{'ih' if vert else 'iw'}*0.12*{sh}*{on}"
            cx = f"(iw-{W})/2" + ("" if vert else f"+{off}")
            cy = f"(ih-{H})/2" + (f"+{off}" if vert else "")
            out.append(f"[{{IN}}]scale=w='trunc(iw*{k}/2)*2':h='trunc(ih*{k}/2)*2':eval=frame,"
                       f"crop={W}:{H}:'{cx}':'{cy}',"
                       f"gblur=sigma={2 if vert else 40}:sigmaV={40 if vert else 2}:enable='between(t,{c - 0.12},{c + 0.12})',"
                       f"setsar=1[{{OUT}}]")
        elif it["type"] == "zoom_portal":
            # วงกลมพอร์ทัล: เริ่มเป็นวงเล็กที่จุด (cx,cy) โชว์ภาพซูมหน้า แล้วขยายจนเต็มจอ ค้างภาพซูมจนถึง end
            z = float(it.get("zoom", 1.6))
            cx, cy = it.get("cx", 0.25), it.get("cy", 0.42)
            fx, fy = it.get("center", [0.5, 0.38])
            r0 = float(it.get("r", 0.1)) * W
            R = (W * W + H * H) ** 0.5
            D = max(e - s, 0.2)
            rr = f"({r0}+({R}-{r0})*pow(clip((T-0.5)/0.6,0,1),2))"
            out.append(f"[{{IN}}]split=2[pa{{OUT}}][pb{{OUT}}];"
                       f"[pb{{OUT}}]trim=start={s}:end={e},setpts=PTS-STARTPTS,scale=trunc(iw*{z}/2)*2:trunc(ih*{z}/2)*2,"
                       f"crop={W}:{H}:'clip(iw*{fx}-{W}/2,0,iw-{W})':'clip(ih*{fy}-{H}/2,0,ih-{H})',format=rgba[pz{{OUT}}];"
                       f"color=black:s={W}x{H}:d={D:.3f},format=gray,geq=lum='255*lte(hypot(X-{cx * W},Y-{cy * H}),{rr})'[pm{{OUT}}];"
                       f"[pz{{OUT}}][pm{{OUT}}]alphamerge,setpts=PTS+{s}/TB[pq{{OUT}}];"
                       f"[pa{{OUT}}][pq{{OUT}}]overlay=0:0:eof_action=pass[{{OUT}}]")
        elif it["type"] == "lens_blur":
            # ใกล้เคียง Liquid Glass: วงกลมเบลอ+สว่างขึ้น (ใช้คู่กับกราฟิก glass_lens ที่ตำแหน่งเดียวกัน)
            cx, cy, r = it.get("cx", 0.5) * W, it.get("cy", 0.38) * H, it.get("r", 0.22) * W
            sz = int(2 * r) // 2 * 2
            x0, y0 = int(cx - r), int(cy - r)
            out.append(f"[{{IN}}]split=2[la{{OUT}}][lb{{OUT}}];"
                       f"[lb{{OUT}}]crop={sz}:{sz}:{max(x0, 0)}:{max(y0, 0)},gblur=sigma=6,eq=brightness=0.06:saturation=1.15,format=rgba[lc{{OUT}}];"
                       f"color=black:s={sz}x{sz}:d={total_hint(items)},format=gray,geq=lum='255*lte(hypot(X-{sz / 2},Y-{sz / 2}),{sz / 2 - 1})'[lm{{OUT}}];"
                       f"[lc{{OUT}}][lm{{OUT}}]alphamerge[ld{{OUT}}];"
                       f"[la{{OUT}}][ld{{OUT}}]overlay={max(x0, 0)}:{max(y0, 0)}:enable='between(t,{s},{e})':eof_action=pass[{{OUT}}]")
        elif it["type"] == "reframe":
            # ย่อวิดีโอลงไปอยู่ในกรอบ (Pull-back Reveal / การ์ดปิดท้าย) พื้นหลังสีเรียบ ค่อยๆ ย่อเข้า-ขยายออก
            X, Y, TW, TH = it.get("rect", [0.06, 0.12, 0.6, 0.62])
            tx, ty, tw, th = round(X * W), round(Y * H), round(TW * W) // 2 * 2, round(TH * H) // 2 * 2
            ar = tw / th
            cw, ch = (round(H * ar) // 2 * 2, H) if W / H > ar else (W, round(W / ar) // 2 * 2)
            cov_w = max(W, round(H * ar))
            cov_h = round(cov_w / ar)
            bg = it.get("bg", "#F3EFE6").lstrip("#")
            raw = f"(clip((t-{s})/0.45,0,1)*clip(({e}-t)/0.35,0,1))"
            p = f"({raw}*{raw}*(3-2*{raw}))"
            ww = f"({cov_w}+({tw}-{cov_w})*{p})"
            hh = f"({cov_h}+({th}-{cov_h})*{p})"
            xx = f"({(W - cov_w) / 2}+({tx}-{(W - cov_w) / 2})*{p})"
            yy = f"({(H - cov_h) / 2}+({ty}-{(H - cov_h) / 2})*{p})"
            on = f"between(t,{s},{e})"
            out.append(f"[{{IN}}]split=2[ra{{OUT}}][rb{{OUT}}];"
                       f"[rb{{OUT}}]crop={cw}:{ch},scale=w='trunc({ww}/2)*2':h='trunc({hh}/2)*2':eval=frame[rs{{OUT}}];"
                       f"[ra{{OUT}}]drawbox=0:0:iw:ih:color=0x{bg}:t=fill:enable='{on}'[rc{{OUT}}];"
                       f"[rc{{OUT}}][rs{{OUT}}]overlay=x='{xx}':y='{yy}':enable='{on}':eval=frame[{{OUT}}]")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edit")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--preview", action="store_true")
    g.add_argument("--final", action="store_true")
    ap.add_argument("-o", "--out")
    ap.add_argument("--aspect", help="ทับค่า aspect ใน edit.json เช่น 1:1, 16:9")
    ap.add_argument("--until", type=float, help="ทำแค่ N วินาทีแรก (ไว้ทำภาพตัวอย่างสไตล์เร็วๆ)")
    ap.add_argument("--still", type=float, help="บันทึกภาพนิ่งที่วินาทีนี้เป็น .jpg ด้วย")
    a = ap.parse_args()
    E = json.load(open(a.edit))
    if a.aspect:
        E["aspect"] = a.aspect
    base = os.path.dirname(os.path.abspath(a.edit))
    final = a.final
    short = int(E.get("short_side", 1080)) if final else int(E.get("preview_short_side", 720))
    W, H = out_size(E.get("aspect", "9:16"), short)
    fps = int(E.get("fps", 30)) if final else int(E.get("preview_fps", 24))
    fit = E.get("fit", "face")
    clips = E["clips"]
    infos = {}
    for c in clips:
        c["src"] = os.path.join(base, c["src"]) if not os.path.isabs(c["src"]) else c["src"]
        infos.setdefault(c["src"], probe(c["src"]))
        c.setdefault("in", 0.0)
        c.setdefault("out", infos[c["src"]]["dur"])
    clips = expand_speed(clips)  # ช่วงสโลว์โม/สปีดแรมป์ → คลิปย่อย
    if a.until:
        cut, left = [], a.until
        for c in clips:
            if left <= 0.05:
                break
            c = dict(c)
            if clip_len(c) > left:
                c["out"] = c["in"] + left * speed_of(c)
            left -= clip_len(c)
            cut.append(c)
        clips = cut
    free_cues = None
    if E.get("free"):
        # โหมดอิสระ: ทั้งหน้า (วิดีโอ+ฉาก+แอนิเมชัน) ทำใน HyperFrames → ได้ mp4 แล้วใส่ซับ/เพลง/เสียงทับตรงนี้
        import free as FR
        S0 = E.get("subtitles") or {}
        free_cues = []
        for sf in S0.get("files") or ([S0["file"]] if S0.get("file") else []):
            free_cues += remap_cues(json.load(open(os.path.join(base, sf))), clips)
        free_cues.sort(key=lambda c: c["start"])
        FR.JOB = base
        vid = FR.render(os.path.join(base, E["free"]), None, final, fps)
        infos[vid] = probe(vid)
        clips = [{"src": vid, "in": 0.0, "out": min(infos[vid]["dur"], a.until or 1e9), "fit": "fit", "_group": 0}]
        E = {k: v for k, v in E.items() if k not in ("layout", "background")}
    out = a.out or os.path.join(base, ("final" if final else "sample" if a.until else "preview")
                                + f"_{E.get('aspect', '9:16').replace(':', 'x')}.mp4")
    tmp = tempfile.mkdtemp(prefix="easyedit_")
    preset, crf = ("medium", 20) if final else ("veryfast", 23)

    # 1) ตัดแต่ละคลิปเป็นขนาดเดียวกันหมด (+ ความเร็ว + โทนสี)
    parts = []
    L = E.get("layout") or {}
    split = L.get("type") == "split"
    Hv = int(round(H * (1 - float(L.get("panel", 0.4)))) // 2 * 2) if split else H
    vy = (H - Hv if L.get("panel_position", "top") == "top" else 0) if split else 0
    for i, c in enumerate(clips):
        info = infos[c["src"]]
        dur = c["out"] - c["in"]
        sp = speed_of(c)
        olen = dur / sp
        pre = f"setpts=(PTS-STARTPTS)/{sp:.4f}," if abs(sp - 1) > 1e-3 else ""
        if abs(sp - 1) > 1e-3 and c.get("smooth"):
            # สโลว์โมลื่น: เติมเฟรมระหว่างกลาง (blend เร็ว / motion สวยกว่าแต่ช้ามาก)
            pre += (f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc," if c["smooth"] == "motion"
                    else f"framerate=fps={fps},")
        vf = pre + clip_filter(info, c, W, Hv, fit, fps) + color_filter(c.get("color", E.get("color")), base)
        if split:
            # จอแบ่ง: แผงสีสำหรับแผนภาพ + วิดีโอคนพูดอีกส่วน
            vf += f",pad={W}:{H}:0:{vy}:color=0x{L.get('bg', '#F3EFE6').lstrip('#')}"
        p = os.path.join(tmp, f"p{i:03d}.mp4")
        vol = float(c.get("volume", 1.0))
        af = ["aresample=48000", "aformat=channel_layouts=stereo"] + atempo_chain(sp) + [
            f"volume={vol}", "afade=t=in:d=0.02", f"afade=t=out:st={max(olen - 0.03, 0):.3f}:d=0.03"]
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{c['in']:.3f}", "-t", f"{dur:.3f}", "-i", c["src"]]
        if not info["audio"]:
            cmd += ["-f", "lavfi", "-t", f"{olen:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        cmd += ["-filter_complex", f"[0:v]{vf}[v];[{0 if info['audio'] else 1}:a]{','.join(af)},apad[a]",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf - 4),
                "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", "-t", f"{olen:.3f}", p]
        run(cmd)
        parts.append(p)
        print(f"ตัดคลิป {i + 1}/{len(clips)}", flush=True)

    joined = os.path.join(tmp, "joined.mp4")
    starts, total = timeline(clips)
    trans = [transition_of(c) if i else None for i, c in enumerate(clips)]
    if any(trans):
        # ทรานซิชันระหว่างคลิป: ซ้อนภาพ (xfade) + เสียงค่อยๆ ข้าม (acrossfade)
        ins, f, cur_v, cur_a, cur_len = [], [], "nv0", "0:a", clip_len(clips[0])
        for i, p in enumerate(parts):
            ins += ["-i", p]
            f.append(f"[{i}:v]setpts=PTS-STARTPTS,fps={fps},format=yuv420p,settb=AVTB[nv{i}]")
        for i in range(1, len(parts)):
            tr = trans[i]
            if tr:
                td = min(tr["dur"], cur_len * 0.5, clip_len(clips[i]) * 0.5)
                f.append(f"[{cur_v}][nv{i}]xfade=transition={tr['xfade']}:duration={td:.3f}:offset={cur_len - td:.3f}[jv{i}];"
                         f"[{cur_a}][{i}:a]acrossfade=d={td:.3f}[ja{i}]")
                cur_len += clip_len(clips[i]) - td
            else:
                f.append(f"[{cur_v}][{cur_a}][nv{i}][{i}:a]concat=n=2:v=1:a=1[cv{i}][ja{i}];[cv{i}]settb=AVTB[jv{i}]")
                cur_len += clip_len(clips[i])
            cur_v, cur_a = f"jv{i}", f"ja{i}"
        run(["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(f), "-map", f"[{cur_v}]",
             "-map", f"[{cur_a}]", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf - 4),
             "-pix_fmt", "yuv420p", "-r", str(fps), "-c:a", "aac", "-b:a", "192k", joined])
    else:
        lst = os.path.join(tmp, "list.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined])

    # 2) ซ้อนชั้น: วิดีโอ → กราฟิกหลังคน → ตัวคน (matte) → เอฟเฟควิดีโอ → กราฟิกหน้าคน → ซับ
    inputs, fc, last = ["-i", joined], [], "0:v"
    S = E.get("subtitles")
    cues = []
    if S and (S.get("file") or S.get("files")):
        for sf in S.get("files") or [S["file"]]:
            cues += remap_cues(json.load(open(os.path.join(base, sf))), clips)
        cues.sort(key=lambda c: c["start"])
    if free_cues is not None:
        cues = free_cues
    n = [1]

    def add_input(path, webm=False):
        inputs.extend((["-c:v", "libvpx-vp9"] if webm else []) + ["-i", path])
        n[0] += 1
        return n[0] - 1

    vfx, layers, spec = [], {"behind": [], "front": []}, {}
    if E.get("graphics"):
        # เวลาแบบ "@คำที่พูด" → วินาทีจริงจากซับ (ภาพขึ้นตรงกับเสียงพูด)
        spec, warns = anchors.resolve(json.load(open(os.path.join(base, E["graphics"]))), cues, total)
        for w in warns:
            print("⚠ กราฟิก:", w, flush=True)
        fill_auto_thumbs(spec, joined, base, W, total)
        json.dump(spec, open(os.path.join(base, "graphics.resolved.json"), "w"), ensure_ascii=False, indent=1)
        for it in spec["items"]:
            if it.get("type") in VIDEO_FX:
                vfx.append(it)
            elif it.get("type") in BOTH_LAYERS:  # เช่น orbit: ครึ่งหลังอยู่หลังคน ครึ่งหน้าอยู่หน้าคน
                layers["behind"].append(dict(it, _half="back"))
                layers["front"].append(dict(it, _half="front"))
            else:
                layers[it.get("layer") or ("behind" if it.get("type") in BEHIND_DEFAULT else "front")].append(it)
    gfx = {k: render_graphics(dict(spec, items=v), k, base, W, H, fps, total, E, final)
           for k, v in layers.items() if v}

    mfx = [it for it in vfx if it["type"] in MATTE_FX]
    vfx = [it for it in vfx if it["type"] not in MATTE_FX]
    BG = E.get("background")
    if BG:
        # เปลี่ยนพื้นหลังหลังคน: "background": {"image": "bg.jpg"} / {"video": ...} / {"color": "#..."} / {"blur": 25}
        BG = dict(BG) if isinstance(BG, dict) else ({"color": BG} if str(BG).startswith("#") else {"image": BG})
        BG.setdefault("start", 0)
        BG.setdefault("end", total)
        r, w = anchors.resolve({"items": [BG]}, cues, total)
        for x in w:
            print("⚠ พื้นหลัง:", x, flush=True)
        BG = r["items"][0] if r["items"] else None
    if gfx.get("behind") or mfx or BG:
        # แยกคนออกจากพื้นหลัง: พื้นหลัง (+dolly) → กราฟิกหลังคน → ขอบสติกเกอร์ → ตัวคน
        mkey = hashlib.md5(json.dumps(clips, sort_keys=True).encode() + f"{W}x{H}@{fps}:{final}".encode()).hexdigest()[:10]
        matte = os.path.join(base, f"matte_{W}x{H}_{mkey}.mp4")
        if not os.path.exists(matte):
            print("กำลังแยกคนออกจากพื้นหลัง", flush=True)
            if subprocess.run([sys.executable, os.path.join(HERE, "matte.py"), joined, matte,
                               "--quality", "fine" if final else "fast"]).returncode:
                raise SystemExit("แยกคนไม่สำเร็จ")
        mi = add_input(matte)
        outl = [it for it in mfx if it["type"] == "person_outline"]
        fc.append(f"[0:v]split=2[base0][base1];[{mi}:v]format=gray,scale={W}:{H},split={1 + len(outl)}[mat]"
                  + "".join(f"[mo{k}]" for k in range(len(outl))) + ";[base1][mat]alphamerge[person]")
        bg = "base0"
        if BG:
            s0, e0 = float(BG["start"]), float(BG["end"])
            cover = f"scale={W}:{Hv}:force_original_aspect_ratio=increase,crop={W}:{Hv},setsar=1"
            if BG.get("blur") is not None and not any(BG.get(k) for k in ("image", "video", "color")):
                # โหมดหน้าชัดหลังเบลอ (พอร์ตเทรต)
                fc.append(f"[{bg}]split=2[bgo][bgx];[bgx]crop={W}:{Hv}:0:{vy},gblur=sigma={float(BG['blur'] or 25)}[bgs]")
                bg = "bgo"
            elif BG.get("color"):
                fc.append(f"color=c=0x{BG['color'].lstrip('#')}:s={W}x{Hv}:r={fps}:d={total + 1:.2f}[bgs]")
            else:
                f = BG.get("image") or BG.get("video")
                f = f if os.path.isabs(f) else os.path.join(base, f)
                if not os.path.isfile(f):
                    raise SystemExit(f"ไม่พบไฟล์พื้นหลัง: {f}")
                if BG.get("image"):
                    inputs.extend(["-loop", "1", "-framerate", str(fps), "-t", f"{total + 1:.2f}", "-i", f])
                else:
                    inputs.extend(["-stream_loop", "-1", "-i", f])
                n[0] += 1
                fc.append(f"[{n[0] - 1}:v]fps={fps},{cover},trim=duration={total + 1:.2f},setpts=PTS-STARTPTS"
                          + (f",gblur=sigma={float(BG['blur'])}" if BG.get("blur") else "")
                          + color_filter(BG.get("color_grade") or E.get("color"), base) + "[bgs]")
            fc.append(f"[{bg}][bgs]overlay=0:{vy}:enable='between(t,{s0},{e0})':eof_action=pass,setsar=1[bgr]")
            bg = "bgr"
        for k, it in enumerate(it for it in mfx if it["type"] == "dolly"):
            # Dolly Zoom: พื้นหลังค่อยๆ "ถอยออก" (ย่อ) แต่ตัวคนอยู่กับที่ — ย่อพื้นหลังไว้ คนในพื้นหลังจะเล็กลง
            # จนหลบอยู่หลังตัวคนจริง ขอบที่ว่างเติมด้วยภาพเดิมแบบเบลอ (ถ้าขยายพื้นหลัง จะเห็นหัวคนซ้อน)
            s0, e0 = float(it["start"]), float(it["end"])
            z = min(float(it.get("scale", 0.75)), 0.95)
            cy = float(it.get("cy", 0.45))
            p = f"(clip((t-{s0})/{max(e0 - s0, 0.1)},0,1)*between(t,{s0},{e0}))"
            f = f"(1-{1 - z}*{p})"
            fc.append(f"[{bg}]split=2[dla{k}][dlb{k}];[dla{k}]gblur=sigma=18[dlbl{k}];"
                      f"[dlb{k}]scale=w='trunc({W}*{f}/2)*2':h='trunc({H}*{f}/2)*2':eval=frame[dls{k}];"
                      f"[dlbl{k}][dls{k}]overlay=x='({W}-w)/2':y='({H}-h)*{cy}':eval=frame,setsar=1[dl{k}]")
            bg = f"dl{k}"
        if gfx.get("behind"):
            bi = add_input(gfx["behind"], webm=True)
            fc.append(f"[{bi}:v]scale={W}:{H}[bh];[{bg}][bh]overlay=0:0:eof_action=pass[bgc]")
            bg = "bgc"
        for k, it in enumerate(outl):
            # ขอบสติกเกอร์รอบตัวคน (Paper Cutout): ขยาย matte ออกแล้วเติมสี วางใต้ตัวคน
            npx = max(1, round(float(it.get("px", 12)) * min(W, H) / 1080))
            col = it.get("color", "#FFFFFF").lstrip("#")
            fc.append(f"[mo{k}]" + ",".join(["dilation"] * npx) + f",format=gray[dm{k}];"
                      f"color=c=0x{col}:s={W}x{H}:r={fps}:d={total + 1}[cl{k}];[cl{k}][dm{k}]alphamerge[ol{k}];"
                      f"[{bg}][ol{k}]overlay=0:0:enable='between(t,{it['start']},{it['end']})'[olb{k}]")
            bg = f"olb{k}"
        fc.append(f"[{bg}][person]overlay=0:0[comp]")
        last = "comp"
    for k, f in enumerate(video_fx_filters(vfx, W, H)):
        fc.append(f.replace("{IN}", last).replace("{OUT}", f"fx{k}"))
        last = f"fx{k}"
    overlays = list(E.get("overlays", []))
    if gfx.get("front"):
        overlays.insert(0, {"file": gfx["front"], "start": 0})
    for ov in overlays:
        f = ov["file"] if os.path.isabs(ov["file"]) else os.path.join(base, ov["file"])
        i = add_input(f, webm=f.endswith(".webm"))
        st = float(ov.get("start", 0))
        fc.append(f"[{i}:v]scale={W}:{H},setpts=PTS-STARTPTS+{st}/TB[o{i}];"
                  f"[{last}][o{i}]overlay=0:0:eof_action=pass[v{i}]")
        last = f"v{i}"
    if S and cues and not S.get("hidden"):
        ass = os.path.join(tmp, "subs.ass")
        avoid = None
        if free_cues is None and (S.get("style") or {}).get("avoid_face", True):
            try:
                avoid = face_avoid(cues, clips, starts, infos, W, H, fit)
            except Exception as ex:  # ตรวจหน้าไม่ได้ ก็วางซับตามปกติ
                print("ตรวจตำแหน่งหน้าไม่ได้ วางซับตามปกติ:", ex)
        make_ass(cues, S.get("style"), W, H, ass, avoid)
        shutil.copy(ass, os.path.join(base, "last_subs.ass"))
        fontsdir = next((d for d in FONTS if os.path.isdir(d)), FONTS[0])
        extra = os.path.expanduser("~/.easyedit/fonts")
        if os.path.isdir(extra) and os.listdir(extra):
            # รวมฟอนต์ที่โหลดเพิ่มกับฟอนต์ในสกิลไว้ที่เดียว
            fontsdir = os.path.join(tmp, "fonts"); os.makedirs(fontsdir)
            for d in FONTS:
                if os.path.isdir(d):
                    for f in os.listdir(d):
                        shutil.copy(os.path.join(d, f), fontsdir)
        fc.append(f"[{last}]ass='{ass}':fontsdir='{fontsdir}'[vs]"); last = "vs"
    n = n[0]
    amap = "0:a"
    M = E.get("music")
    if M and M.get("file"):
        mf = M["file"] if os.path.isabs(M["file"]) else os.path.join(base, M["file"])
        inputs += ["-stream_loop", "-1", "-i", mf]
        n += 1
        mv = float(M.get("volume", 0.15))
        duck = ",sidechaincompress=threshold=0.05:ratio=6:attack=20:release=300" if M.get("duck", True) else ""
        if duck:
            fc.append(f"[0:a]asplit[sa][sc];[{n - 1}:a]volume={mv}[m0];[m0][sc]sidechaincompress=threshold=0.05:"
                      f"ratio=6:attack=20:release=300[m];[sa][m]amix=inputs=2:duration=first:normalize=0[am]")
        else:
            fc.append(f"[{n - 1}:a]volume={mv}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[am]")
        amap = "[am]"
    # เสียงเอฟเฟค: "sfx" ใน edit.json + "sfx" ที่ติดมากับกราฟิก/เอฟเฟค/ทรานซิชัน
    hits = []
    for it in E.get("sfx", []):
        it = dict(it)
        it["start"] = it.pop("at", it.get("start", 0))
        hits.append(it)
    if hits:
        r, w = anchors.resolve({"items": hits}, cues, total)
        for x in w:
            print("⚠ เสียงเอฟเฟค:", x, flush=True)
        hits = r["items"]
    for it in spec.get("items", []) if spec else []:
        if it.get("sfx"):
            sx = it["sfx"] if isinstance(it["sfx"], dict) else {"sound": it["sfx"]}
            hits.append(dict(sx, start=float(it.get("sfx_at", it["start"])) + float(sx.get("offset", 0))))
    for i, c in enumerate(clips):
        tr = trans[i]
        if tr and tr.get("sfx"):
            hits.append({"sound": tr["sfx"], "start": max(starts[i] - 0.15, 0), "volume": tr.get("sfx_volume", 0.8)})
    if hits:
        legs = []
        for k, h in enumerate(hits):
            snd = h.get("sound") or h.get("file")
            f = os.path.join(SFX_DIR, f"{snd}.wav")
            if not os.path.isfile(f):
                f = snd if os.path.isabs(snd) else os.path.join(base, snd)
            if not os.path.isfile(f):
                raise SystemExit(f"ไม่มีเสียง '{snd}' — มี: {', '.join(sfx_names())}")
            inputs += ["-i", f]
            ms = int(max(float(h["start"]), 0) * 1000)
            fc.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,"
                      f"volume={float(h.get('volume', 0.7))},adelay={ms}|{ms}[sx{k}]")
            legs.append(f"[sx{k}]")
            n += 1
        src = amap if amap.startswith("[") else f"[{amap}]"
        fc.append(f"{src}{''.join(legs)}amix=inputs={len(legs) + 1}:duration=first:normalize=0,alimiter=limit=0.95[asx]")
        amap = "[asx]"
    cmd = ["ffmpeg", "-v", "error", "-y"] + inputs
    if fc:
        cmd += ["-filter_complex", ";".join(fc), "-map", f"[{last}]" if last != "0:v" else "0:v"]
    else:
        cmd += ["-map", "0:v"]
    cmd += ["-map", amap, "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
            "-maxrate", "8M" if final else "6M", "-bufsize", "16M" if final else "12M",
            "-r", str(fps), "-c:a", "aac", "-b:a", "192k" if final else "128k", "-movflags", "+faststart",
            "-shortest", out]
    run(cmd)
    shutil.rmtree(tmp, ignore_errors=True)
    if a.still is not None:
        jpg = os.path.splitext(out)[0] + f"_{a.still:g}s.jpg"
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.still), "-i", out, "-frames:v", "1", "-q:v", "2", jpg])
        print(jpg)
    info = probe(out)
    print(json.dumps({"output": out, "width": info["w"], "height": info["h"],
                      "duration": round(info["dur"], 2), "size_mb": round(os.path.getsize(out) / 1e6, 1)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
