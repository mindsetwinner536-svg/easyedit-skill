#!/usr/bin/env bash
# ติดตั้งเครื่องมือตัดต่อในเครื่องของ Claude (เครื่องใหม่ทุกแชต จึงต้องรันทุกแชต)
#   bash setup.sh          เริ่มติดตั้งเบื้องหลังแล้วกลับทันที
#   bash setup.sh status   ดูความคืบหน้า (พิมพ์ READY เมื่อพร้อม)
#   bash setup.sh wait     รอจนเสร็จ (สูงสุด ~9 นาที)
# รันซ้ำได้ ถ้าติดตั้งแล้วจะข้าม
set -u
T="$HOME/.easyedit"; mkdir -p "$T/fonts" "$T/bin"
LOG="$T/setup.log"; STATE="$T/state"
HERE="$(cd "$(dirname "$0")" && pwd)"
MODEL="${EASYEDIT_MODEL:-large-v3-turbo}"
FALLBACK="pariya47/distill-whisper-th-large-v3-ct2"

case "${1:-start}" in
  status)
    cat "$STATE" 2>/dev/null || echo "NOT_STARTED"; exit 0 ;;
  wait)
    for _ in $(seq 1 270); do
      s=$(cat "$STATE" 2>/dev/null)
      case "$s" in READY*|FAILED*) echo "$s"; exit 0 ;; esac
      sleep 2
    done
    echo "STILL_RUNNING: $(cat "$STATE" 2>/dev/null)"; exit 0 ;;
  start)
    if grep -q '^READY' "$STATE" 2>/dev/null; then cat "$STATE"; exit 0; fi
    if [ -f "$T/pid" ] && kill -0 "$(cat "$T/pid")" 2>/dev/null; then cat "$STATE"; exit 0; fi
    nohup bash "$0" run >"$LOG" 2>&1 &
    echo $! >"$T/pid"; echo "STARTED (ดูความคืบหน้า: bash $0 status)"; exit 0 ;;
  run) ;;
  *) echo "usage: setup.sh [start|status|wait]"; exit 1 ;;
esac

step() { echo "$*" >"$STATE"; echo "== $*"; }
fail() { echo "FAILED: $*" >"$STATE"; echo "FAILED: $*"; exit 1; }
PIP="python3 -m pip install -q --disable-pip-version-check --retries 8 --timeout 90"
$PIP --help >/dev/null 2>&1 || fail "ไม่มี pip"
# บางเครื่องห้ามลงทับ Python ของระบบ
python3 -m pip install --help 2>/dev/null | grep -q break-system-packages && PIP="$PIP --break-system-packages"
export PATH="$T/bin:$HOME/.local/bin:$PATH"

# 1) ffmpeg ต้องมี libass (ซับ) และ libvpx (กราฟิกพื้นใส)
#    เครื่องที่เน็ตจำกัด (เข้าได้แค่ PyPI/npm) ใช้ ffmpeg จาก PyPI (imageio-ffmpeg) แทนการโหลดจาก johnvansickle.com
step "1/5 ตรวจ ffmpeg"
ff_ok() { command -v ffmpeg >/dev/null && ffmpeg -hide_banner -filters 2>/dev/null | grep -q ' ass ' \
          && ffmpeg -hide_banner -decoders 2>/dev/null | grep -q libvpx-vp9; }
if ! ff_ok; then
  step "1/5 ติดตั้ง ffmpeg"
  if $PIP "imageio-ffmpeg>=0.5,<1"; then
    FF=$(python3 -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())" 2>/dev/null)
    [ -x "$FF" ] && ln -sf "$FF" "$T/bin/ffmpeg"
  fi
  if ! ff_ok; then
    curl -fsSL -o "$T/ff.tar.xz" https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz \
      && tar xJf "$T/ff.tar.xz" -C "$T" && cp "$T"/ffmpeg-*-static/ffmpeg "$T"/ffmpeg-*-static/ffprobe "$T/bin/" \
      && rm -rf "$T/ff.tar.xz" "$T"/ffmpeg-*-static || fail "ติดตั้ง ffmpeg ไม่ได้ (เปิดเน็ตให้ pypi.org หรือยัง?)"
  fi
fi

# 2) Python: Whisper, ตัดคำไทย, หาหน้าคน
step "2/5 ติดตั้ง faster-whisper / pythainlp / opencv"
$PIP "faster-whisper==1.2.1" "av>=14,<16" "pythainlp>=5,<6" "opencv-python-headless>=4.10,<5" "onnxruntime>=1.18,<2" \
  || fail "pip install ไม่สำเร็จ"
# ffmpeg จาก pip ไม่มี ffprobe → ใช้ตัวแทนที่ใช้ PyAV (ต้องสร้างหลังติดตั้ง av)
if ! command -v ffprobe >/dev/null; then
  printf '#!/bin/sh\nexec python3 "%s/ffprobe_shim.py" "$@"\n' "$HERE" >"$T/bin/ffprobe"; chmod +x "$T/bin/ffprobe"
fi

# 3) โหลดโมเดลถอดเสียงไว้ก่อน (ใหญ่สุด ใช้เวลานานสุด) — ทำคู่ขนานกับ Node/HyperFrames
step "3/5 โหลดโมเดลถอดเสียง + HyperFrames"
( python3 - "$MODEL" "$FALLBACK" "$HERE" <<'EOF'
import os, subprocess, sys
model, fallback, here = sys.argv[1:4]
# ทางที่ 1: ประกอบโมเดลตัวเดิมจากแพ็กเกจบน PyPI (ใช้ได้แม้เน็ตจำกัด)
ok = False
if model == "large-v3-turbo":
    r = subprocess.run([sys.executable, os.path.join(here, "fetch_assets.py"), "model"])
    if r.returncode == 0:
        print("model ok", model); ok = True
        os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "8"); os.environ.setdefault("HF_HUB_DOWNLOAD_TIMEOUT", "8")
        try:  # โมเดลสำรอง (ไม่บังคับ) ถ้าเข้า huggingface.co ไม่ได้ก็ข้าม
            from faster_whisper.utils import download_model
            download_model(fallback); print("model ok", fallback)
        except Exception as e:
            print("model fallback skipped", e)
# ทางที่ 2: วิธีเดิม โหลดจาก huggingface.co
if not ok:
    from faster_whisper.utils import download_model
    for m in (model, fallback):
        try:
            download_model(m); print("model ok", m)
        except Exception as e:
            print("model fail", m, e)
# โมเดลแยกคนออกจากพื้นหลัง (เอฟเฟคหลังคน) — ไม่บังคับ: PyPI ก่อน แล้วค่อย huggingface.co
try:
    import urllib.request
    d = os.path.expanduser("~/.easyedit/models"); os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "modnet-webnn.onnx")
    if not os.path.exists(p):
        if subprocess.run([sys.executable, os.path.join(here, "fetch_assets.py"), "modnet"]).returncode:
            urllib.request.urlretrieve("https://huggingface.co/onnx-community/modnet-webnn/resolve/main/onnx/model.onnx", p + ".part")
            os.replace(p + ".part", p)
    print("matte ok")
except Exception as e:
    print("matte fail", e)
EOF
) >"$T/model.log" 2>&1 &
MPID=$!

# 4) Node 22+ และ HyperFrames (+Chrome) สำหรับกราฟิกเคลื่อนไหว
NODE_OK=0
if command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ]; then NODE_OK=1; fi
if [ $NODE_OK = 0 ]; then
  $PIP "nodejs-wheel-binaries==22.*" && NB=$(python3 -c "import nodejs_wheel,os;print(os.path.dirname(nodejs_wheel.__file__))") \
    && ln -sf "$NB/bin/node" "$T/bin/node" && ln -sf "$NB/bin/npm" "$T/bin/npm" && ln -sf "$NB/bin/npx" "$T/bin/npx" \
    && NODE_OK=1
fi
HF_OK=0
if [ $NODE_OK = 1 ]; then
  export npm_config_prefix="$T/npm"; export PATH="$T/npm/bin:$PATH"
  command -v hyperframes >/dev/null || npm i -g hyperframes@0.8 --no-fund --no-audit >>"$T/hf.log" 2>&1
  [ -x "$T/npm/bin/hyperframes" ] && ln -sf "$T/npm/bin/hyperframes" "$T/bin/hyperframes"
  if [ ! -f "$T/gsap.min.js" ]; then
    (cd "$T" && npm pack gsap@3 >/dev/null 2>&1 && tar xzf gsap-3*.tgz \
      && cp package/dist/gsap.min.js "$T/gsap.min.js"; rm -rf package gsap-3*.tgz)
  fi
  # เน็ตจำกัด (เข้า storage.googleapis.com ไม่ได้) → ใช้ Chromium จาก npm แทนตัวที่ HyperFrames ปกติโหลด
  # เช็กจากไฟล์จริง (HEAD ต้องได้ 200) ไม่ใช่แค่ต่อติด เพราะเว็บที่ถูกบล็อกก็ตอบ 403 ได้ (EASYEDIT_FORCE_NPM_CHROMIUM=1 = บังคับใช้ทางสำรอง ไว้ทดสอบ)
  if { [ -n "${EASYEDIT_FORCE_NPM_CHROMIUM:-}" ] || ! curl -sfI -o /dev/null -m 8 https://storage.googleapis.com/chrome-for-testing-public/131.0.6778.204/linux64/chrome-linux64.zip; } && [ ! -x "$T/bin/chromium-eeasset" ]; then
    mkdir -p "$T/chromium" && (cd "$T/chromium" && { [ -f package.json ] || npm init -y >/dev/null 2>&1; } \
      && npm i @sparticuz/chromium@153.0.0 --no-fund --no-audit >>"$T/hf.log" 2>&1 \
      && node --input-type=module -e "import c from '@sparticuz/chromium'; console.log(await c.executablePath())" >"$T/chromium.path" 2>>"$T/hf.log")
    CHR=$(cat "$T/chromium.path" 2>/dev/null)
    if [ -n "$CHR" ] && [ -x "$CHR" ]; then
      printf '#!/bin/sh\nLD_LIBRARY_PATH=/tmp/al2023/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH} exec "%s" "$@"\n' "$CHR" >"$T/bin/chromium-eeasset"
      chmod +x "$T/bin/chromium-eeasset"
    fi
  fi
  [ -x "$T/bin/chromium-eeasset" ] && export HYPERFRAMES_BROWSER_PATH="$T/bin/chromium-eeasset"
  if command -v hyperframes >/dev/null && [ -f "$T/gsap.min.js" ]; then
    # ลองทำกราฟิกสั้นๆ 1 ครั้ง ให้ HyperFrames โหลด Chrome มาเก็บไว้
    mkdir -p "$T/hftest" && echo '{"items":[{"type":"title","text":"ทดสอบ","start":0,"end":0.5}]}' >"$T/hftest/g.json"
    python3 "$HERE/graphics.py" "$T/hftest/g.json" "$T/hftest/g.webm" --size 270x480 --fps 10 --duration 0.5 --draft \
      >>"$T/hf.log" 2>&1 && HF_OK=1
  fi
fi

# 5) ฟอนต์อีโมจิ (สติกเกอร์ 🔥 ✅) — ไม่บังคับ
step "4/5 ฟอนต์อีโมจิ"
[ -f "$T/fonts/NotoColorEmoji.ttf" ] || python3 "$HERE/fonts.py" "Noto Color Emoji" >/dev/null 2>&1 || true

step "5/5 รอโมเดลถอดเสียง"
wait $MPID
grep -q "model ok $MODEL" "$T/model.log" || fail "โหลดโมเดล $MODEL ไม่ได้ (เปิดเน็ตให้ pypi.org หรือ huggingface.co หรือยัง?) $(tail -2 "$T/model.log")"

GFX=$([ $HF_OK = 1 ] && echo "hyperframes" || echo "ass-only")
echo "READY graphics=$GFX model=$MODEL cpus=$(nproc) ram=$(free -g | awk '/Mem/{print $2}')G" >"$STATE"
cat "$STATE"
