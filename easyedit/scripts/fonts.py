#!/usr/bin/env python3
"""โหลดฟอนต์จาก Google Fonts มาใช้ทั้งในซับ (ffmpeg) และกราฟิก (HyperFrames)

ใช้:  python3 fonts.py "Mitr" [500 700]      → ~/.easyedit/fonts/Mitr-500.ttf ...
      python3 fonts.py --list                 ฟอนต์ที่มีอยู่แล้ว
ไฟล์ฟอนต์ที่ลูกค้าแนบมา ให้ copy ไปไว้ใน ~/.easyedit/fonts ชื่อแบบ ชื่อฟอนต์-น้ำหนัก.ttf
(เช่น MyBrand-700.ttf) แล้วเรียกในสไตล์ว่า "font": "MyBrand"
"""
import glob, os, re, subprocess, sys, urllib.parse, urllib.request

DIRS = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts"), os.path.expanduser("~/.easyedit/fonts")]
OUT = DIRS[1]


def listing():
    for d in DIRS:
        for f in sorted(glob.glob(os.path.join(d, "*.[ot]tf"))):
            fam = subprocess.run(["fc-scan", "--format", "%{family[0]}", f], capture_output=True, text=True).stdout
            print(f"{os.path.basename(f):32s} family={fam or '?'}")


def fetch(family, weights):
    os.makedirs(OUT, exist_ok=True)
    spec = family if not weights else f"{family}:wght@{';'.join(weights)}"
    url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote(spec, safe=":@;")
    # User-Agent เก่าทำให้ Google ส่งไฟล์ .ttf (ffmpeg ใช้ woff2 ไม่ได้)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/4.0"})
    try:
        css = urllib.request.urlopen(req, timeout=30).read().decode()
    except Exception as e:
        sys.exit(f"ไม่พบฟอนต์ '{family}' ใน Google Fonts ({e})")
    got = []
    for w, u in re.findall(r"font-weight: (\d+);.*?url\((https://[^)]+\.ttf)\)", css, re.S):
        fn = os.path.join(OUT, f"{family.replace(' ', '')}-{w}.ttf")
        if not os.path.exists(fn):
            urllib.request.urlretrieve(u, fn)
        got.append(fn)
    if not got:
        sys.exit(f"ไม่พบไฟล์ฟอนต์ของ '{family}'")
    for g in got:
        print(g)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "--list":
        listing()
    else:
        fetch(a[0], a[1:])
