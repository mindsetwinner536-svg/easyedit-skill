#!/usr/bin/env python3
"""แยกคนออกจากพื้นหลัง → วิดีโอ matte (ขาว = คน) ใช้วางกราฟิกไว้ "ข้างหลังคน"

ใช้:  python3 matte.py IN.mp4 OUT_matte.mp4 [--quality fast|fine]
  fast = MODNet ที่ความละเอียด 320 (เร็ว) ใช้ทำตัวอย่าง
  fine = MODNet ที่ความละเอียด 512 (ขอบเนียน) ใช้ทำไฟล์จริง
(MediaPipe เร็วกว่ามากแต่ชอบจับของข้างหลังหัว เช่น ต้นไม้ มาเป็นคน จึงไม่ใช้)
โมเดลโหลดจาก huggingface.co ครั้งแรก เก็บไว้ที่ ~/.easyedit/models
"""
import argparse, os, subprocess, sys, urllib.request

import numpy as np

os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))

MODELS = {"fast": ("modnet-webnn", 320), "fine": ("modnet-webnn", 512)}
MDIR = os.path.expanduser("~/.easyedit/models")


def model_path(name):
    os.makedirs(MDIR, exist_ok=True)
    p = os.path.join(MDIR, f"{name}.onnx")
    if not os.path.exists(p):
        try:  # แพ็กเกจจาก PyPI ก่อน (เน็ตจำกัดก็โหลดได้) ไม่ได้ค่อยไป huggingface.co
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import fetch_assets
            if name == "modnet-webnn" and os.path.exists(fetch_assets.fetch_modnet()):
                return p
        except Exception:  # noqa: BLE001
            pass
        url = f"https://huggingface.co/onnx-community/{name}/resolve/main/onnx/model.onnx"
        urllib.request.urlretrieve(url, p + ".part")
        os.replace(p + ".part", p)
    return p


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip().split(",")
    n, d = out[2].split("/")
    return int(out[0]), int(out[1]), int(n) / int(d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--quality", choices=["fast", "fine"], default="fast")
    a = ap.parse_args()
    import onnxruntime as ort
    name, long_side = MODELS[a.quality]
    sess = ort.InferenceSession(model_path(name), providers=["CPUExecutionProvider"])
    iname = sess.get_inputs()[0].name
    W, H, fps = probe(a.src)
    # ขนาดที่ป้อนโมเดล: ด้านยาวตามคุณภาพ หาร 32 ลงตัว
    sc = long_side / max(W, H)
    iw, ih = max(32, int(W * sc) // 32 * 32), max(32, int(H * sc) // 32 * 32)
    import cv2
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, iw // 14) | 1,) * 2)
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-vf", f"scale={iw}:{ih}", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{iw}x{ih}",
                            "-r", f"{fps}", "-i", "-", "-vf", f"scale={W}:{H}:flags=bicubic,gblur=sigma=1.2",
                            "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", a.out],
                           stdin=subprocess.PIPE)
    prev = None
    n = 0
    fsz = iw * ih * 3
    while True:
        buf = dec.stdout.read(fsz)
        if len(buf) < fsz:
            break
        x = np.frombuffer(buf, np.uint8).reshape(ih, iw, 3).astype(np.float32) / 255.0
        x = (x - 0.5) / 0.5
        m = sess.run(None, {iname: x.transpose(2, 0, 1)[None]})[0][0, 0]
        m = np.clip(m, 0, 1)
        # อุดรูในตัวคน (เช่น ช่วงมือ/เสื้อสีเข้ม) ไม่ให้กราฟิกข้างหลังทะลุออกมา
        solid = (m > 0.5).astype(np.uint8)
        solid = cv2.morphologyEx(solid, cv2.MORPH_CLOSE, kern)
        ff = solid.copy()
        ff[-1, :] = np.maximum(ff[-1, :], solid.max())  # ตัวคนชนขอบล่างเสมอ: รูที่เปิดลงขอบล่างก็นับเป็นรู
        if ff[0, 0] == 0:
            cv2.floodFill(ff, np.zeros((ih + 2, iw + 2), np.uint8), (0, 0), 2)
            m = np.maximum(m, (ff != 2).astype(np.float32) * (ff != 0) + (ff == 0))
        m = np.maximum(m, cv2.erode(solid, kern).astype(np.float32))
        # กันขอบกระพริบ: เฉลี่ยกับเฟรมก่อนหน้าเล็กน้อย แล้วดันค่ากลางๆ ให้ชัดขึ้น
        if prev is not None:
            m = 0.65 * m + 0.35 * prev
        prev = m
        m = np.clip((m - 0.15) / 0.7, 0, 1)
        enc.stdin.write((m * 255).astype(np.uint8).tobytes())
        n += 1
    enc.stdin.close()
    enc.wait(); dec.wait()
    if enc.returncode or n == 0:
        sys.exit("ทำ matte ไม่สำเร็จ")
    print(f"matte {n} เฟรม → {a.out}")


if __name__ == "__main__":
    main()
