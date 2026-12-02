#!/usr/bin/env python3
"""โหมดอิสระ: Claude ออกแบบทั้งคลิปเป็นหน้า HyperFrames (HTML + GSAP) เอง — วิดีโออยู่ในหน้าเว็บ
จัดวาง/หมุน/แบ่งจอ/ใส่กรอบ/มาสก์/ทำอะไรก็ได้ เหมือนสั่ง Claude Code ให้ตัดใน HyperFrames

  free.py init [--force]       สร้างโปรเจกต์ $JOB/free/ จาก edit.json (คลิปที่ตัดแล้ววางตามเวลาให้แล้ว)
  free.py sync                 แก้ edit.json (ตัด/เร่ง) แล้ว → ปรับเวลาของ <video id="segN"> ใน index.html ตาม
  free.py lint                 ตรวจโค้ด HyperFrames
  free.py snap T [T ...]       ภาพนิ่งที่เวลา T (วินาที) ไว้ดูงานเร็วๆ ก่อนทำทั้งคลิป → free/snap.jpg
  (ทำคลิป: ใส่ "free": "free" ใน edit.json แล้วใช้ auto.py render preview|final ตามปกติ
   ซับ/เพลง/เสียงเอฟเฟค/โทนสี จาก edit.json ใส่ทับให้หลังเรนเดอร์)
"""
import filecmp, glob, hashlib, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.path.expanduser("~/.easyedit/npm/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))

import render as R  # noqa: E402

JOB = os.environ.get("EASYEDIT_JOB", "/tmp/job")
FONT_DIRS = [os.path.join(HERE, "..", "fonts"), os.path.expanduser("~/.easyedit/fonts")]
GSAP = [os.path.expanduser("~/.easyedit/gsap.min.js"), os.path.join(HERE, "..", "assets", "gsap.min.js")]
# ขนาดไฟล์จริงที่ HyperFrames ขยายได้ตรงๆ (ออกแบบที่ครึ่งหนึ่ง แล้วเรนเดอร์ 2 เท่า)
RES = {(1080, 1920): "portrait", (1920, 1080): "landscape", (1080, 1080): "square"}


def hf_skill_dir():
    """คู่มือ HyperFrames ฉบับเต็ม (ชุดเดียวกับที่ Claude Code ใช้) มากับตัวติดตั้ง"""
    for root in [os.path.expanduser("~/.easyedit/npm/lib/node_modules"), "/usr/local/lib/node_modules",
                 "/usr/lib/node_modules", "/opt/node22/lib/node_modules"]:
        d = os.path.join(root, "hyperframes", "dist", "skills", "hyperframes")
        if os.path.isdir(d):
            return d
    r = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True)
    d = os.path.join(r.stdout.strip(), "hyperframes", "dist", "skills", "hyperframes")
    return d if os.path.isdir(d) else None


def font_css():
    seen, out = set(), []
    for d in FONT_DIRS:
        for f in sorted(glob.glob(os.path.join(d, "*.[ot]tf"))):
            name = os.path.basename(f)
            if name in seen:
                continue
            seen.add(name)
            fam, _, w = os.path.splitext(name)[0].partition("-")
            w = w if w.isdigit() else "400"
            out.append(f'@font-face{{font-family:"{fam}";src:url("fonts/{name}");font-weight:{w}}}')
    return "\n".join(out)


def load_edit():
    E = json.load(open(os.path.join(JOB, "edit.json")))
    infos = {}
    for c in E["clips"]:
        c["src"] = c["src"] if os.path.isabs(c["src"]) else os.path.join(JOB, c["src"])
        infos.setdefault(c["src"], R.probe(c["src"]))
        c.setdefault("in", 0.0)
        c.setdefault("out", infos[c["src"]]["dur"])
    return E, R.expand_speed(E["clips"]), infos


def canvas(E):
    W, H = R.out_size(E.get("aspect", "9:16"), int(E.get("short_side", 1080)))
    return W // 2 // 2 * 2, H // 2 // 2 * 2, (W, H)


def seg_attrs(c, st, asset):
    sp = R.speed_of(c)
    a = (f'src="{asset}" data-start="{st:.3f}" data-duration="{R.clip_len(c):.3f}" '
         f'data-media-start="{c["in"]:.3f}"')
    if abs(sp - 1) > 1e-3:
        a += f' data-playback-rate="{sp:.4f}"'
    vol = float(c.get("volume", 1.0))
    a += ' playsinline data-has-audio="true"' + (f' data-volume="{vol}"' if vol != 1 else "") if vol > 0 else " muted playsinline"
    return a


def assets_for(clips, proj):
    """copy ไฟล์คลิปเข้าโปรเจกต์ (ชื่อสั้น v1.mp4 …) คืน map src → assets/…"""
    m = {}
    for c in clips:
        if c["src"] not in m:
            name = f"v{len(m) + 1}{os.path.splitext(c['src'])[1].lower() or '.mp4'}"
            dst = os.path.join(proj, "assets", name)
            if not os.path.exists(dst) or not filecmp.cmp(dst, c["src"], shallow=False):
                shutil.copy(c["src"], dst)
            m[c["src"]] = "assets/" + name
    return m


def output_cues(E, clips):
    S = E.get("subtitles") or {}
    cues = []
    for sf in S.get("files") or ([S["file"]] if S.get("file") else []):
        cues += R.remap_cues(json.load(open(os.path.join(JOB, sf))), clips)
    cues.sort(key=lambda c: c["start"])
    return cues


def write_cues(proj, cues):
    """เวลาของคำพูดในคลิปที่ตัดแล้ว บรรทัดละช่วง (อ่านง่าย ประหยัดโควตา) + เวลาทีละคำ"""
    with open(os.path.join(proj, "cues.json"), "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(
            {"start": round(c["start"], 2), "end": round(c["end"], 2), "text": c["text"],
             "words": [[w["w"], round(w["start"], 2)] for w in c.get("words", [])]}, ensure_ascii=False)
            for c in cues) + "\n]\n")


def cmd_init(force=False):
    E, clips, _ = load_edit()
    proj = os.path.join(JOB, "free")
    if os.path.exists(os.path.join(proj, "index.html")) and not force:
        sys.exit("มีโปรเจกต์อยู่แล้ว (free/index.html) — แก้ไฟล์นั้นต่อ หรือใช้ --force เพื่อเริ่มใหม่")
    for d in ("assets", "fonts"):
        os.makedirs(os.path.join(proj, d), exist_ok=True)
    gsap = next((g for g in GSAP if os.path.exists(g)), None)
    if not gsap:
        sys.exit("ไม่พบ gsap.min.js — รัน setup.sh ก่อน")
    shutil.copy(gsap, os.path.join(proj, "assets", "gsap.min.js"))
    shutil.copy(os.path.join(HERE, "..", "vendor", "three.min.js"), os.path.join(proj, "assets", "three.min.js"))  # งาน 3D (three-d.md)
    for d in FONT_DIRS:
        for f in glob.glob(os.path.join(d, "*.[ot]tf")):
            shutil.copy(f, os.path.join(proj, "fonts"))
    open(os.path.join(proj, "hyperframes.json"), "w").write("{}")
    m = assets_for(clips, proj)
    starts, total = R.timeline(clips)
    W, H, _ = canvas(E)
    vids = "\n".join(
        f'  <video id="seg{i}" class="clip seg" {seg_attrs(c, starts[i], m[c["src"]])} data-track-index="{i + 1}" '
        f'style="z-index:{i + 1}"></video>' for i, c in enumerate(clips))
    cues = output_cues(E, clips)
    write_cues(proj, cues)
    page = f'''<!doctype html>
<html lang="th"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<script src="assets/gsap.min.js"></script>
<style>
{font_css()}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:#000}}
#main{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:#000;font-family:"Kanit",sans-serif}}
/* คลิปที่ตัดแล้ว: เต็มจอเป็นค่าเริ่มต้น — ย้าย/ย่อ/หมุน/ใส่กรอบได้ตามใจ (อย่าแก้ data-start/duration/media-start) */
.seg{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover}}
</style></head><body>
<div id="main" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{vids}
  <!-- ใส่ฉาก/กราฟิก/ข้อความเพิ่มตรงนี้ (เวลาของคำพูดอยู่ใน cues.json) -->
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
// แอนิเมชันทั้งหมดใส่ใน tl ด้วย fromTo/to ที่เวลา (วินาที) ตาม cues.json
tl.set({{}}, {{}}, {total:.3f});
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
</script></body></html>
'''
    open(os.path.join(proj, "index.html"), "w").write(page)
    d = hf_skill_dir()
    print(f"สร้างโปรเจกต์แล้ว: {proj}/index.html  (ผืนงาน {W}x{H}, ยาว {total:.2f} วิ, คลิปย่อย {len(clips)} ท่อน)")
    print(f"เวลาของคำพูด (ใช้วางแอนิเมชันให้ตรงเสียง): {proj}/cues.json  ({len(cues)} ช่วง)")
    if d:
        print(f"คู่มือ HyperFrames ฉบับเต็ม: {d}/SKILL.md  และ {d}/references/ (อ่านเฉพาะส่วนที่ต้องใช้)")
    print('ต่อไป: แก้ index.html → free.py lint → free.py snap 1 5 9 → ใส่ "free": "free" ใน edit.json → auto.py render preview')


def cmd_sync():
    E, clips, _ = load_edit()
    proj = os.path.join(JOB, "free")
    p = os.path.join(proj, "index.html")
    s = open(p).read()
    m = assets_for(clips, proj)
    starts, total = R.timeline(clips)
    have = sorted(int(x) for x in re.findall(r'id="seg(\d+)"', s))
    for i, c in enumerate(clips):
        attrs = seg_attrs(c, starts[i], m[c["src"]])
        if i in have:
            s = re.sub(rf'(<video id="seg{i}" class="[^"]*") [^>]*?(data-track-index=)', rf'\1 {attrs} \2', s, count=1)
        else:
            s = s.replace("</div>\n<script>", f'  <video id="seg{i}" class="clip seg" {attrs} data-track-index="{i + 1}" '
                          f'style="z-index:{i + 1}"></video>\n</div>\n<script>', 1)
    for i in have:
        if i >= len(clips):
            s = re.sub(rf'\s*<video id="seg{i}"[^>]*></video>', "", s)
    s = re.sub(r'(id="main"[^>]*data-duration=")[\d.]+', rf"\g<1>{total:.3f}", s, count=1)
    s = re.sub(r"tl\.set\(\{\}, \{\}, [\d.]+\)", f"tl.set({{}}, {{}}, {total:.3f})", s)
    open(p, "w").write(s)
    write_cues(proj, output_cues(E, clips))
    print(f"ปรับเวลาแล้ว: {len(clips)} ท่อน ยาว {total:.2f} วิ (ท่อนที่เพิ่ม/ลบ ให้ตรวจตำแหน่ง/สไตล์ใน index.html)")


def lint(proj):
    r = subprocess.run(["hyperframes", "lint", proj, "--json"], capture_output=True, text=True)
    try:
        j = json.loads(r.stdout or "{}")
    except ValueError:
        return r.stdout + r.stderr, 0
    errs = [f for f in j.get("findings", j.get("issues", [])) if f.get("severity") == "error"]
    return json.dumps(errs or j, ensure_ascii=False, indent=1)[:4000], j.get("errorCount", len(errs))


def render(proj, out, final, fps):
    """เรนเดอร์ทั้งหน้าเป็น mp4 (มีแคช: ไฟล์ในโปรเจกต์ไม่เปลี่ยน = ไม่ต้องทำใหม่)"""
    E = json.load(open(os.path.join(JOB, "edit.json")))
    W, H, full = canvas(E)
    h = hashlib.md5()
    for f in sorted(glob.glob(os.path.join(proj, "**", "*"), recursive=True)):
        if os.path.isfile(f) and "/renders/" not in f and not f.endswith("snap.jpg"):
            h.update(f.encode()); h.update(str(os.path.getsize(f)).encode())
            if f.endswith((".html", ".css", ".js", ".json")):
                h.update(open(f, "rb").read())
    h.update(f"{final}:{fps}".encode())
    out = out or os.path.join(JOB, f"free_{'final' if final else 'preview'}_{h.hexdigest()[:10]}.mp4")
    if os.path.exists(out):
        return out
    msg, n = lint(proj)
    if n:
        sys.stderr.write(msg + "\n")
        sys.exit(f"โค้ด HyperFrames มีข้อผิดพลาด {n} จุด — แก้ index.html ตามด้านบนแล้วทำใหม่")
    cmd = ["hyperframes", "render", "-f", str(fps), "-q", "standard", "--quiet", "-o", out]
    if final and full in RES:
        cmd += ["--resolution", RES[full]]
    print("กำลังเรนเดอร์หน้า HyperFrames" + (" (ไฟล์จริง)" if final else ""), flush=True)
    r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        sys.stderr.write((r.stdout + r.stderr)[-4000:])
        sys.exit("เรนเดอร์โหมดอิสระไม่สำเร็จ")
    return out


def cmd_snap(times):
    proj = os.path.join(JOB, "free")
    E = json.load(open(os.path.join(JOB, "edit.json")))
    vid = render(proj, None, False, int(E.get("preview_fps", 24)))
    if E.get("subtitles"):  # ภาพตรวจต้องเห็นซับ: ใส่ซับ/สีแบบเดียวกับ preview (หน้า HyperFrames ใช้แคชเดิม)
        subbed = os.path.join(proj, "_snap_sub.mp4")
        E2 = os.path.join(JOB, "_snap_edit.json")  # edit.json อาจยังไม่มี "free" ตอนตรวจภาพ
        with open(E2, "w", encoding="utf-8") as fh:
            json.dump(dict(E, free="free"), fh)
        r = subprocess.run([sys.executable, os.path.join(HERE, "render.py"), E2, "--preview", "--out", subbed],
                           capture_output=True, text=True)
        if r.returncode:
            print("⚠ ใส่ซับในภาพตรวจไม่สำเร็จ ภาพนี้ไม่มีซับ:", (r.stderr or r.stdout)[-300:])
        else:
            vid = subbed
        os.remove(E2)
    outs = []
    for k, t in enumerate(times):
        f = os.path.join(proj, f"_snap{k}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", vid, "-frames:v", "1", "-vf", "scale=360:-2", f])
        outs.append(f)
    jpg = os.path.join(proj, "snap.jpg")
    n = len(outs)
    if n > 1:
        W = 360
        H = int(round(W * canvas(E)[1] / canvas(E)[0] / 2) * 2)
        layout = "|".join(f"{(i % 4) * W}_{(i // 4) * H}" for i in range(n))
        fc = "".join(f"[{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={layout}:fill=black"
    else:
        fc = "null"
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum((["-i", f] for f in outs), []) + ["-filter_complex", fc, jpg])
    for f in outs:
        os.remove(f)
    if os.path.exists(os.path.join(proj, "_snap_sub.mp4")):
        os.remove(os.path.join(proj, "_snap_sub.mp4"))
    print(jpg)


def cmd_peek(times):
    """ภาพตรวจเฉพาะเฟรม ไม่เรนเดอร์ทั้งคลิป (เร็ว แต่ไม่มีซับ)"""
    proj = os.path.join(JOB, "free")
    out = os.path.join(proj, "peek")
    shutil.rmtree(out, ignore_errors=True)
    # --describe false: ห้ามส่งภาพของลูกค้าออกไปบริการภายนอก
    r = subprocess.run(["hyperframes", "snapshot", proj, "--at", ",".join(f"{t:g}" for t in times), "--no-end",
                        "--describe", "false", "-o", out], capture_output=True, text=True)
    shots = sorted(glob.glob(os.path.join(out, "frame*.png")))
    if r.returncode or not shots:
        sys.exit("ถ่ายภาพตรวจไม่สำเร็จ ใช้ free.py snap แทน: " + (r.stderr or r.stdout)[-500:])
    jpg = os.path.join(proj, "peek.jpg")
    n = len(shots)
    W, H = 360, int(round(360 * canvas(json.load(open(os.path.join(JOB, "edit.json"))))[1] /
                          canvas(json.load(open(os.path.join(JOB, "edit.json"))))[0] / 2) * 2)
    fc = "".join(f"[{i}]scale={W}:{H}[s{i}];" for i in range(n))
    if n > 1:
        layout = "|".join(f"{(i % 4) * W}_{(i // 4) * H}" for i in range(n))
        fc += "".join(f"[s{i}]" for i in range(n)) + f"xstack=inputs={n}:layout={layout}:fill=black"
    else:
        fc += "[s0]null"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *sum((["-i", f] for f in shots), []),
                    "-filter_complex", fc, "-frames:v", "1", jpg], check=True)
    print(jpg)


def cmd_mouth():
    """ความดังของเสียงทีละเฟรม (0-1) → free/assets/mouth.js สำหรับปากตัวละครขยับตามเสียง"""
    import numpy as np
    E, clips, _ = load_edit()
    vals = []
    for c in clips:
        sp = min(max(R.speed_of(c), 0.5), 2)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(c["in"]), "-t", str(c["out"] - c["in"]), "-i", c["src"],
                            "-ac", "1", "-ar", "16000", "-af", f"atempo={sp}", "-f", "s16le", "-"],
                           capture_output=True, check=True)
        x = np.frombuffer(r.stdout, dtype="<i2").astype(np.float32) / 32768
        n = round(R.clip_len(c) * 30)
        for i in range(n):
            part = x[i * len(x) // n:(i + 1) * len(x) // n]
            vals.append(float(np.sqrt(np.mean(part ** 2))) if len(part) else 0.0)
    top = float(np.percentile(vals, 95)) or 1
    out = [round(min(max(v / top - 0.08, 0) * 1.1, 1), 2) for v in vals]
    path = os.path.join(JOB, "free", "assets", "mouth.js")
    open(path, "w").write("window.MOUTH=" + json.dumps(out) + ";\n")
    print(f"{path} ({len(out)} เฟรม ที่ 30 fps)")


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "init":
        cmd_init("--force" in a)
    elif a[0] == "sync":
        cmd_sync()
    elif a[0] == "lint":
        msg, n = lint(os.path.join(JOB, "free"))
        print("ผ่าน ไม่มีข้อผิดพลาด" if not n else msg)
    elif a[0] == "peek":
        cmd_peek([float(t) for t in a[1:]] or [1.0])
    elif a[0] == "mouth":
        cmd_mouth()
    elif a[0] == "snap":
        cmd_snap([float(t) for t in a[1:]] or [1.0])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
