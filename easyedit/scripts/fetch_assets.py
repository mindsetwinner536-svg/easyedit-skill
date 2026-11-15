#!/usr/bin/env python3
"""โหลดไฟล์ใหญ่ที่สกิลต้องใช้จาก PyPI (เว็บที่บัญชีเน็ตจำกัดเข้าได้) แทน huggingface.co

ใช้:
  fetch_assets.py model    ประกอบโมเดล Whisper large-v3-turbo (ตัวเดิม ไม่ลดคุณภาพ) ไว้ที่ ~/.easyedit/models/whisper-large-v3-turbo
  fetch_assets.py modnet   วางโมเดลแยกคนไว้ที่ ~/.easyedit/models/modnet-webnn.onnx

โมเดลถูกแบ่งเป็นชิ้นละไม่เกิน ~98MB เก็บเป็นไฟล์บน PyPI (รายการอยู่ใน manifest.json ของ eeasset-model) โหลดทีละชิ้นแล้วต่อเข้าไฟล์เดียว ลบชิ้นทิ้งทันที
จึงใช้ดิสก์สูงสุดประมาณขนาดโมเดล + ไม่กี่ร้อย MB ถ้าโหลดไม่ได้ (ไม่มีแพ็กเกจ/เน็ตปิด) จะออกด้วย exit 1 ให้ผู้เรียกถอยไปวิธีเดิม
"""
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

MODELS = os.path.expanduser("~/.easyedit/models")
WHISPER_DIR = os.path.join(MODELS, "whisper-large-v3-turbo")
MODNET_FILE = os.path.join(MODELS, "modnet-webnn.onnx")
META_SPEC = "eeasset-model==1.0.1"      # รายการชิ้นส่วน + ไฟล์ตั้งค่าโมเดล
MODNET_SPEC = "eeasset-model-03==1.0.18"  # โมเดลแยกคน


def pip_download(spec, dest):
    r = subprocess.run([sys.executable, "-m", "pip", "download", "--no-deps", "--no-cache-dir", "-q",
                        "--disable-pip-version-check", "-d", dest, spec], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"pip download {spec} ไม่สำเร็จ: {(r.stderr or r.stdout)[-300:]}")
    files = [os.path.join(dest, f) for f in os.listdir(dest) if f.endswith(".whl")]
    return max(files, key=os.path.getmtime)


def http_wheel(spec, dest):
    """โหลดไฟล์ wheel ตรงๆ จาก PyPI (เร็วกว่า pip download มากบนเครื่องของ Claude) ตรวจ checksum และลองซ้ำถ้าสะดุด"""
    name, ver = spec.split("==")
    meta = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{ver}/json", timeout=30))
    f = next(u for u in meta["urls"] if u["filename"].endswith(".whl"))
    path = os.path.join(dest, f["filename"])
    last = None
    for attempt in range(4):
        try:
            h = hashlib.sha256()
            with urllib.request.urlopen(f["url"], timeout=30) as r, open(path + ".part", "wb") as w:
                while True:
                    b = r.read(1 << 20)
                    if not b:
                        break
                    h.update(b); w.write(b)
            if h.hexdigest() != f["digests"]["sha256"]:
                raise RuntimeError("checksum ของไฟล์ที่โหลดไม่ตรง")
            os.replace(path + ".part", path)
            return path
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise last


def fetch_wheel(spec, dest):
    if os.environ.get("PIP_NO_INDEX"):  # โหมดทดสอบกับไฟล์ในเครื่อง
        return pip_download(spec, dest)
    try:
        return http_wheel(spec, dest)
    except Exception as e:  # noqa: BLE001 ถ้าโหลดตรงไม่ได้ ถอยไปใช้ pip
        print("โหลดตรงไม่สำเร็จ ใช้ pip แทน:", str(e)[:120], file=sys.stderr)
        return pip_download(spec, dest)


def wheel_member(whl, suffix):
    z = zipfile.ZipFile(whl)
    name = next(n for n in z.namelist() if n.endswith(suffix))
    return z, name


def fetch_model():
    marker = os.path.join(WHISPER_DIR, ".ok")
    if os.path.exists(marker) and os.path.exists(os.path.join(WHISPER_DIR, "model.bin")):
        return WHISPER_DIR
    tmp = tempfile.mkdtemp(prefix="eeasset_", dir=MODELS if os.path.isdir(MODELS) else None)
    try:
        os.makedirs(MODELS, exist_ok=True)
        meta_dir = os.path.join(tmp, "meta"); os.makedirs(meta_dir)
        z, name = wheel_member(fetch_wheel(META_SPEC, meta_dir), "manifest.json")
        manifest = json.loads(z.read(name))
        prefix = name[: -len("manifest.json")]
        os.makedirs(WHISPER_DIR, exist_ok=True)
        for f in manifest["files"]:
            open(os.path.join(WHISPER_DIR, f), "wb").write(z.read(prefix + f))
        parts = manifest["parts"]

        def get(i):
            d = os.path.join(tmp, f"p{i}"); os.makedirs(d)
            return fetch_wheel(parts[i]["spec"], d)

        out = os.path.join(WHISPER_DIR, "model.bin")
        h = hashlib.sha256()
        t0 = time.time(); done_bytes = 0
        with open(out + ".part", "wb") as w, cf.ThreadPoolExecutor(max_workers=4) as ex:
            futures = [ex.submit(get, i) for i in range(len(parts))]
            for i, fut in enumerate(futures):  # ต่อตามลำดับชิ้น
                whl = fut.result()
                pz, pn = wheel_member(whl, parts[i]["member"])
                ph = hashlib.sha256()
                with pz.open(pn) as r:
                    while True:
                        b = r.read(1 << 24)
                        if not b:
                            break
                        ph.update(b); h.update(b); w.write(b)
                if ph.hexdigest() != parts[i]["sha256"]:
                    raise RuntimeError(f"ชิ้นที่ {i + 1} ไม่ตรง checksum")
                pz.close(); shutil.rmtree(os.path.dirname(whl), ignore_errors=True)
                done_bytes += parts[i]["bytes"]
                el = max(time.time() - t0, 0.1)
                print(f"โหลดชิ้นที่ {i + 1}/{len(parts)}  ({done_bytes / 1e6:.0f} MB, {done_bytes / 1e6 / el:.1f} MB/s)", flush=True)
        if h.hexdigest() != manifest["model_bin_sha256"]:
            raise RuntimeError("โมเดลรวมไม่ตรง checksum")
        os.replace(out + ".part", out)
        open(marker, "w").write(manifest["model_bin_sha256"])
        return WHISPER_DIR
    except Exception:
        shutil.rmtree(WHISPER_DIR, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def fetch_modnet():
    if os.path.exists(MODNET_FILE):
        return MODNET_FILE
    os.makedirs(MODELS, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="eeasset_", dir=MODELS)
    try:
        z, name = wheel_member(fetch_wheel(MODNET_SPEC, tmp), "modnet-webnn.onnx")
        with z.open(name) as r, open(MODNET_FILE + ".part", "wb") as w:
            shutil.copyfileobj(r, w)
        os.replace(MODNET_FILE + ".part", MODNET_FILE)
        return MODNET_FILE
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        print({"model": fetch_model, "modnet": fetch_modnet}[what]())
    except KeyError:
        sys.exit(__doc__)
    except Exception as e:  # noqa: BLE001
        print("fetch_assets ล้มเหลว:", e, file=sys.stderr)
        sys.exit(1)
