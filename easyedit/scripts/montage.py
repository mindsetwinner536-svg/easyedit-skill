#!/usr/bin/env python3
"""ตัดต่อตามจังหวะเพลง

  montage.py beats MUSIC [OUT]     หาจังหวะ → beats.json (วิเคราะห์เรฟให้ใส่ OUT เช่น ref_beats.json) ในโฟลเดอร์งาน (bpm, เวลาทุกบีต, บีตที่ดรอป)
  montage.py sheet VIDEO [OUT start end n]   แผ่นภาพ+เวลา หาท่าพีคและจุดครอป
  montage.py build plan.json       ต่อช็อตตามบีต + ใส่เพลง/เสียงพูด → base.mp4, edit.json (โหมดอิสระ), montage.json
  montage.py selftest              ตรวจตัวจับจังหวะด้วยเสียงเคาะที่รู้ความเร็ว

รูปแบบ plan.json อยู่ใน reference/beat-edit.md
"""
import hashlib, json, os, subprocess, sys, time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
JOB = os.environ.get("EASYEDIT_JOB", "/tmp/job")
SR, HOP, WIN = 22050, 256, 1024
FPS = 30


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


def load_audio(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<i2").astype(np.float32) / 32768


def analyze(x):
    """คืน (bpm, เวลาบีต, ดัชนีบีตที่ดรอป)"""
    n = max((len(x) - WIN) // HOP, 1)
    frames = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP][:n] * np.hanning(WIN)
    S = np.abs(np.fft.rfft(frames, axis=1))
    onset = np.r_[0, np.maximum(np.diff(np.log1p(10 * S), axis=0), 0).sum(1)]
    onset = np.maximum(onset - np.convolve(onset, np.ones(43) / 43, "same"), 0)
    onset /= onset.std() + 1e-9
    fps = SR / HOP
    ac = np.correlate(onset, onset, "full")[len(onset) - 1:]
    lags = np.arange(int(fps * 60 / 190), min(int(fps * 60 / 65), len(ac) - 1))
    # เอนไปทาง ~125 BPM กันจับได้ครึ่ง/สองเท่า
    score = ac[lags] * np.exp(-0.5 * (np.log2(60 * fps / lags / 125) / 0.7) ** 2)
    i = int(np.argmax(score))
    lag = float(lags[i])
    if 0 < i < len(lags) - 1:  # ประมาณระหว่างเฟรม
        a, b, c = score[i - 1:i + 2]
        lag += 0.5 * (a - c) / (a - 2 * b + c - 1e-9)
    # ไล่หาบีต: คะแนนสูงเมื่อเสียงเคาะแรงและระยะห่างใกล้คาบ
    best, back = onset.copy(), np.full(len(onset), -1)
    for t in range(len(onset)):
        lo, hi = max(t - int(lag * 2), 0), t - int(lag / 2)
        if hi > lo:
            p = np.arange(lo, hi)
            s = best[p] - 100 * np.log((t - p) / lag) ** 2
            k = int(np.argmax(s))
            if s[k] > 0:
                best[t] += s[k]
                back[t] = p[k]
    t = len(onset) - int(lag) + int(np.argmax(best[-int(lag):]))
    beats = []
    while t >= 0:
        beats.append(t)
        t = back[t]
    beats = [(f * HOP + WIN / 2) / SR for f in beats[::-1]]
    # ดรอป = บีตที่เสียงเบสหลังจากนั้นดังขึ้นจากก่อนหน้ามากที่สุด
    low = S[:, :int(150 * WIN / SR) + 1].sum(1)
    e = [low[int(a * fps):int(b * fps) + 1].mean() for a, b in zip(beats, beats[1:] + [len(x) / SR])]
    jump = [np.mean(e[k:k + 8]) - np.mean(e[max(k - 8, 0):k]) if k >= 4 else -1 for k in range(len(e))]
    drop = int(np.argmax(jump)) if jump and max(jump) > 0 else 0
    return 60 * fps / lag, [round(b, 3) for b in beats], drop


def cmd_beats(music, out="beats.json"):
    os.makedirs(JOB, exist_ok=True)
    bpm, beats, drop = analyze(load_audio(music))
    json.dump({"music": os.path.abspath(music), "bpm": round(bpm, 1), "beats": beats, "drop": drop},
              open(os.path.join(JOB, out), "w"))
    print(f"{os.path.basename(music)} → {out} · BPM {bpm:.1f} · {len(beats)} บีต · ดรอปที่บีต {drop} ({beats[drop]:.2f} วิ)")
    print("เวลาบีต:", " ".join(f"{i}:{b:.2f}" for i, b in enumerate(beats[:80])))


def behind_text(clip, layers, W, H):
    """ตัวหนังสือยักษ์อยู่ข้างหลังคน: พื้นหลัง → ข้อความทุกชั้น → คนที่ตัดออกมา
    layers = [{"text", "y" กึ่งกลาง (สัดส่วนความสูง), "width" เทียบจอ, "color"}] เช่น ชื่อเล็กบน + นามสกุลยักษ์"""
    import render as R
    matte, out = clip[:-4] + "_matte.mp4", clip[:-4] + "_t.mp4"
    subprocess.run([sys.executable, os.path.join(HERE, "matte.py"), clip, matte, "--quality", "fine"], check=True)
    d = os.path.dirname(clip)
    rel = os.path.relpath(os.path.join(HERE, "..", "fonts"), d).replace("\\", "/")

    def one_layer(k, L):
        ass = clip[:-4] + f"_{k}.ass"
        color = L.get("color", "#FFECBE")

        def write_ass(size, margin, col):
            R.make_ass([{"start": 0, "end": 600, "text": L["text"]}],
                       {"font": "Kanit", "weight": 900, "size": size, "position": "top", "margin": margin,
                        "animation": "none", "shadow_px": 0, "color": col}, W, H, ass)

        def measure():  # วาดข้อความบนพื้นดำ 1 เฟรม แล้ววัดกรอบจริง (ใช้ได้ทุกภาษา ทุกฟอนต์)
            r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=black:s={W}x{H}:d=0.1", "-vf",
                                f"ass={os.path.basename(ass)}:fontsdir={rel},format=gray", "-frames:v", "1",
                                "-f", "rawvideo", "-"], capture_output=True, check=True, cwd=d)
            ys, xs = np.nonzero(np.frombuffer(r.stdout, np.uint8).reshape(H, W) > 100)
            if not len(xs):
                sys.exit(f"วัดข้อความไม่ได้: {L['text']!r}")
            return (xs.max() - xs.min()) / W, (ys.min() + ys.max()) / 2 / H

        write_ass(0.1, 0.1, "#FFFFFF")
        size = 0.1 * float(L.get("width", 0.95)) / max(measure()[0], 0.01)
        write_ass(size, 0.1, "#FFFFFF")
        margin = max(float(L.get("y", 0.4)) - (measure()[1] - 0.1), 0.001)
        write_ass(size, margin, color)
        return os.path.basename(ass)

    draw = ",".join(f"ass={one_layer(k, L)}:fontsdir={rel}" for k, L in enumerate(layers))
    fc = (f"[0:v]split[bg][fg];[bg]eq=brightness=-0.1,{draw}[t];"
          f"[1:v]format=gray,scale={W}:{H},lut=y='clip((val-40)*3,0,255)'[m];[fg][m]alphamerge[cut];"
          f"[t][cut]overlay=0:0,format=yuv420p[v]")
    # ใช้ชื่อไฟล์สั้นๆ แล้วรันในโฟลเดอร์เดียวกัน เลี่ยงปัญหา escape path ในฟิลเตอร์ ffmpeg
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.basename(clip), "-i", os.path.basename(matte),
                    "-filter_complex", fc, "-map", "[v]", "-c:v", "libx264", "-crf", "15", os.path.basename(out)],
                   check=True, cwd=d)
    area = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", matte, "-frames:v", "1", "-vf",
                                         "scale=64:64,format=gray", "-f", "rawvideo", "-"],
                                        capture_output=True, check=True).stdout, np.uint8)
    if (area > 127).mean() < 0.05:
        print(f"⚠ ตัดคนออกได้น้อยมาก ({os.path.basename(clip)}) ข้อความอาจทับตัวคน ดูภาพแล้วเปลี่ยนช็อตถ้าจำเป็น")
    return out


def cmd_build(plan_path):
    import render as R
    P = json.load(open(plan_path, encoding="utf-8"))
    B = json.load(open(os.path.join(JOB, "beats.json")))
    base = os.path.dirname(os.path.abspath(plan_path))
    path = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    W, H = R.out_size(P.get("aspect", "9:16"), 1080)
    beats = B["beats"]
    step = float(np.median(np.diff(beats)))

    def at(b):  # บีตเป็นทศนิยมได้ (2.5 = ครึ่งบีต) เกินท้ายเพลงใช้คาบเฉลี่ยต่อ
        if b >= len(beats) - 1:
            return beats[-1] + (b - len(beats) + 1) * step
        i = int(b)
        return beats[i] + (b - i) * (beats[i + 1] - beats[i])

    shots = P["shots"]
    t0 = at(shots[0]["beats"][0])  # วิดีโอเริ่มตรงบีตแรกของช็อตแรก
    work = os.path.join(JOB, "shots")
    os.makedirs(work, exist_ok=True)
    parts, cuts, done = [], [], 0
    for i, s in enumerate(shots):
        a, b = s["beats"]
        if i and abs(a - shots[i - 1]["beats"][1]) > 1e-6:
            sys.exit(f"ช็อต {i}: บีตเริ่ม {a} ไม่ต่อกับช็อตก่อนหน้า (ห้ามเว้นช่องหรือซ้อน)")
        n = round((at(b) - t0) * FPS) - done  # นับเฟรมสะสม จังหวะไม่เลื่อน
        if n <= 0:
            sys.exit(f"ช็อต {i}: สั้นกว่า 1 เฟรม")
        speed = float(s.get("speed", 1.0))
        need = n / FPS * speed
        have = R.probe(path(s["src"]))["dur"] - float(s.get("at", 0))
        if not s.get("freeze") and have < need - 0.05:
            print(f"⚠ ช็อต {i}: ฟุตเทจเหลือ {have:.2f} วิ ต้องใช้ {need:.2f} วิ ท้ายช็อตจะค้างเฟรม")
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}:(iw-{W})*{s.get('x', 0.5)}:(ih-{H})*{s.get('y', 0.5)},setsar=1"
        if s.get("freeze"):
            vf += f",trim=end_frame=1,loop=loop={n}:size=1,setpts=N/{FPS}/TB,fps={FPS}"
        else:
            if abs(speed - 1) > 1e-3:
                vf += f",setpts=(PTS-STARTPTS)/{speed}"
            vf += f",minterpolate=fps={FPS}:mi_mode=blend" if speed < 1 else f",fps={FPS}"
        src = path(s["src"])
        key = hashlib.md5(json.dumps([s, n, W, H, os.path.getsize(src), os.path.getmtime(src)], sort_keys=True,
                                     default=str).encode()).hexdigest()[:10]
        out = os.path.join(work, f"s{i:03d}_{key}.mp4")
        final = out[:-4] + "_t.mp4" if s.get("behind_text") else out
        if os.path.exists(final):
            parts.append(final)
            cuts.append(round(done / FPS, 3))
            done += n
            continue
        ff("-ss", s.get("at", 0), "-i", path(s["src"]), "-an", "-vf", vf + ",tpad=stop_mode=clone:stop_duration=10",
           "-frames:v", n, "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-r", FPS, out)
        if s.get("behind_text"):
            bt = s["behind_text"]
            if isinstance(bt, str):
                bt = [{"text": bt, "y": s.get("text_y", 0.4), "width": s.get("text_width", 0.95),
                       "color": s.get("text_color", "#FFECBE")}]
            out = behind_text(out, bt, W, H)
        parts.append(out)
        cuts.append(round(done / FPS, 3))
        done += n
    dur = done / FPS
    lst = os.path.join(work, "list.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))

    # เสียง: เพลงเป็นหลัก เบาลงช่วงที่มีเสียงพูด
    inputs, fc, duck, voices = ["-ss", t0, "-i", B["music"]], [], [], []
    for k, v in enumerate(P.get("voice", [])):
        f = path(v["file"])
        st = at(v["beat"]) - t0
        d = len(load_audio(f)) / SR
        inputs += ["-i", f]
        fc.append(f"[{k + 2}:a]adelay={int(st * 1000)}:all=1,volume={v.get('volume', 1.6)}[q{k}]")
        duck.append(f"between(t,{max(st - 0.08, 0):.2f},{st + d:.2f})")
        voices.append([round(st, 3), round(st + d, 3)])
    mv = float(P.get("music_volume", 0.95))
    vol = f"'if(gt({'+'.join(duck)},0),{mv * 0.4:.2f},{mv})':eval=frame" if duck else str(mv)
    fc.insert(0, f"[1:a]volume={vol},afade=t=out:st={max(dur - 0.6, 0):.2f}:d=0.6[m]")
    fc.append("[m]" + "".join(f"[q{k}]" for k in range(len(voices))) +
              f"amix=inputs={len(voices) + 1}:normalize=0:duration=first,alimiter=limit=0.95,apad[a]")
    out = os.path.join(JOB, "base.mp4")
    ff("-f", "concat", "-safe", "0", "-i", lst, *inputs, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
       "-t", f"{dur:.3f}", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-b:a", "192k", out)

    for i, c in enumerate(cuts):  # เตือนช็อตที่มืดเกือบดำ (มักเป็นรอยตัดในฟุตเทจต้นฉบับ)
        end = cuts[i + 1] if i + 1 < len(cuts) else dur
        for t in (c + 0.02, (c + end) / 2, max(end - 0.05, c)):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", out, "-frames:v", "1",
                                "-vf", "scale=64:64,format=gray", "-f", "rawvideo", "-"], capture_output=True)
            if r.stdout and np.frombuffer(r.stdout, np.uint8).mean() < 12:
                print(f"⚠ ช็อต {i}: เฟรมมืดเกือบดำที่ {t:.2f} วิ ตรวจ `at` ของช็อตนี้")
                break
    edit = os.path.join(JOB, "edit.json")
    keep = {}
    if os.path.exists(edit):  # สั่ง build ใหม่ ไม่ทิ้ง sfx/สี/ซับที่ใส่ไว้แล้ว
        keep = {k: v for k, v in json.load(open(edit)).items() if k in ("sfx", "color", "subtitles", "music")}
    json.dump(dict(keep, aspect=P.get("aspect", "9:16"), fit="fit", free="free",
                   clips=[{"src": out.replace("\\", "/"), "in": 0, "out": round(dur, 3)}]), open(edit, "w"))
    snap = lambda v: round(round(v * FPS) / FPS, 3)  # ให้ตรงเฟรมเดียวกับจุดตัด
    inside = [snap(t - t0) for t in beats if 0 <= t - t0 < dur]
    drop = snap(beats[B["drop"]] - t0)
    json.dump({"dur": round(dur, 3), "cuts": cuts, "beats": inside, "drop": drop, "voice": voices},
              open(os.path.join(JOB, "montage.json"), "w"))
    state = os.path.join(JOB, "job.json")  # ให้ auto.py render ใช้ได้โดยไม่ต้องถอดเสียง
    if not os.path.exists(state):
        json.dump({"mode": "full", "clips": [], "step": "review", "started": time.time()}, open(state, "w"))
    print(f"เพลง: {os.path.basename(B['music'])}")
    print(f"ต่อแล้ว: {out} ({dur:.2f} วิ, {W}x{H}, {len(parts)} ช็อต) ดรอปที่ {drop} วิ")
    print("ต่อไป: free.py init → ออกแบบ free/index.html ตามเวลาใน montage.json → lint → snap → render")


def cmd_sheet(video, out=None, start=0, end=None, n=24):
    """แผ่นภาพพร้อมรายการเวลา สำหรับหาวินาทีท่าพีคและจุดครอป"""
    import render as R
    start, n = float(start), int(n)
    end = float(end) if end is not None else R.probe(video)["dur"]
    out = out or os.path.join(JOB, os.path.splitext(os.path.basename(video))[0] + "_sheet.jpg")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    step, rows = (end - start) / n, (n + 5) // 6
    ff("-ss", start, "-t", end - start, "-i", video, "-vf", f"fps=1/{step:.4f},scale=240:-2,tile=6x{rows}",
       "-frames:v", "1", out)
    print(out)
    for row in range(rows):
        print(f"แถว {row + 1}:", " ".join(f"{start + step * i:.2f}" for i in range(row * 6, min(row * 6 + 6, n))))


def cmd_selftest():
    for true in (90, 130, 160):
        x = np.zeros(SR * 20, np.float32)
        click = (np.random.default_rng(1).standard_normal(600) * np.exp(-np.arange(600) / 120)).astype(np.float32)
        times = np.arange(0.5, 19.5, 60 / true)
        for t in times:
            i = int(t * SR)
            x[i:i + 600] += click
        bpm, beats, _ = analyze(x)
        err = np.median([min(abs(times - b)) for b in beats])
        assert abs(bpm - true) < 2 and err < 0.04, (true, bpm, err)
        print(f"ok {true} BPM → {bpm:.1f} คลาดเฉลี่ย {err * 1000:.0f} ms")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"beats": cmd_beats, "build": cmd_build, "sheet": cmd_sheet, "selftest": cmd_selftest}
    if not a or a[0] not in cmds:
        sys.exit(__doc__)
    cmds[a[0]](*a[1:])
