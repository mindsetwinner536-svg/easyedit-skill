#!/usr/bin/env python3
"""ตัวแทน ffprobe ที่ใช้ PyAV (มากับ faster-whisper) สำหรับเครื่องที่มีแต่ ffmpeg จาก pip ไม่มี ffprobe
รองรับเฉพาะรูปแบบคำสั่งที่สกิลเรียกใช้:
  ffprobe -v error -print_format json -show_streams -show_format FILE
  ffprobe -v error -show_entries format=duration -of csv=p=0 FILE
  ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate -of csv=p=0 FILE
"""
import json
import sys
from fractions import Fraction

import av


def frac(x):
    return "0/0" if x is None else f"{Fraction(x).numerator}/{Fraction(x).denominator}"


def stream_info(s, idx):
    d = {"index": idx, "codec_type": s.type}
    cc = s.codec_context
    d["codec_name"] = cc.name if cc else None
    if s.type == "video":
        d.update(width=cc.width, height=cc.height, r_frame_rate=frac(s.guessed_rate or s.average_rate),
                 avg_frame_rate=frac(s.average_rate or s.guessed_rate))
        rot = (s.metadata or {}).get("rotate")
        d["tags"] = {"rotate": rot} if rot else {}
        try:  # ค่าหมุนจากข้อมูลแนบของวิดีโอ (แบบใหม่)
            m = s.side_data.get("DISPLAYMATRIX") if hasattr(s, "side_data") else None
            if m is not None:
                d["side_data_list"] = [{"rotation": int(round(-float(m)))}]
        except Exception:  # noqa: BLE001
            pass
    if s.duration is not None and s.time_base is not None:
        d["duration"] = str(float(s.duration * s.time_base))
    return d


def main():
    a = sys.argv[1:]
    path = a[-1]
    c = av.open(path)
    streams = [stream_info(s, i) for i, s in enumerate(c.streams)]
    dur = (c.duration / 1_000_000) if c.duration else max([float(x.get("duration", 0) or 0) for x in streams] + [0])
    if "-print_format" in a:
        print(json.dumps({"streams": streams, "format": {"duration": str(dur), "filename": path}}))
    elif "stream=width,height,r_frame_rate" in a:
        v = next(s for s in streams if s["codec_type"] == "video")
        print(f"{v['width']},{v['height']},{v['r_frame_rate']}")
    elif "format=duration" in a:
        print(dur)
    else:
        sys.exit("ffprobe_shim: รูปแบบคำสั่งนี้ไม่รองรับ")


if __name__ == "__main__":
    main()
