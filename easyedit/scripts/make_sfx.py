#!/usr/bin/env python3
"""สร้างคลังเสียงเอฟเฟค (SFX) ของ Easyedit ด้วยการสังเคราะห์เสียงล้วน — ไม่มีลิขสิทธิ์ของใคร ใช้ขายได้

ใช้:  python3 make_sfx.py OUT_DIR      (สกิลมีไฟล์ที่สร้างแล้วในโฟลเดอร์ sfx/ ไม่ต้องรันเอง)
"""
import os, sys, wave

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def t_(d):
    return np.arange(int(SR * d)) / SR


def env(n, a=0.005, r=None, curve=3.0):
    """เอนเวลอป เริ่มดังเร็ว แล้วค่อยๆ หาย"""
    x = np.ones(n)
    na = max(int(SR * a), 1)
    x[:na] = np.linspace(0, 1, na)
    rest = n - na
    if rest > 0:
        x[na:] = (1 - np.linspace(0, 1, rest)) ** curve if r is None else np.exp(-np.arange(rest) / (SR * r))
    return x


def sweep(f0, f1, d, kind="exp"):
    t = t_(d)
    f = f0 * (f1 / f0) ** (t / d) if kind == "exp" else f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def bandnoise(d, f0, f1, q=0.6):
    """เสียงซ่าที่ความถี่กลางเลื่อนจาก f0 → f1 (กรองแบบ STFT ง่ายๆ)"""
    n = int(SR * d)
    x = rng.standard_normal(n)
    hop, win = 256, 1024
    out = np.zeros(n + win)
    w = np.hanning(win)
    freqs = np.fft.rfftfreq(win, 1 / SR)
    for i in range(0, n, hop):
        seg = x[i:i + win]
        if len(seg) < win:
            seg = np.pad(seg, (0, win - len(seg)))
        p = min(i / max(n - 1, 1), 1)
        fc = f0 * (f1 / f0) ** p
        g = np.exp(-0.5 * (np.log(np.maximum(freqs, 1) / fc) / q) ** 2)
        out[i:i + win] += np.fft.irfft(np.fft.rfft(seg * w) * g) * w
    return out[:n]


def norm(x, peak=0.89):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def stereo_pan(x, p0=-0.6, p1=0.6):
    """เสียงเคลื่อนจากซ้ายไปขวา (ให้ whoosh มีมิติ)"""
    p = np.linspace(p0, p1, len(x))
    l, r = np.cos((p + 1) * np.pi / 4), np.sin((p + 1) * np.pi / 4)
    return np.stack([x * l, x * r], 1)


def bell(f, d, partials=((1, 1), (2.76, 0.4), (5.4, 0.2), (8.9, 0.1)), r=0.35):
    t = t_(d)
    return sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (r / k ** 0.5)) for k, a in partials)


def make():
    S = {}
    # ปัด/เปลี่ยนฉาก
    d = 0.55
    S["whoosh"] = stereo_pan(norm(bandnoise(d, 300, 2400, 0.5) * np.sin(np.pi * np.linspace(0, 1, int(SR * d))) ** 1.5))
    d = 0.32
    S["swoosh"] = stereo_pan(norm(bandnoise(d, 1200, 5000, 0.4) * np.sin(np.pi * np.linspace(0, 1, int(SR * d))) ** 2), 0.6, -0.6)
    d = 0.9
    S["whoosh_long"] = stereo_pan(norm(bandnoise(d, 200, 3000, 0.5) * np.sin(np.pi * np.linspace(0, 1, int(SR * d)) ** 0.7) ** 2))
    # เด้ง/คลิก
    d = 0.12
    S["pop"] = norm(sweep(900, 260, d) * env(int(SR * d), 0.002, curve=2.5))
    d = 0.05
    S["click"] = norm((sweep(3200, 1800, d) * 0.6 + rng.standard_normal(int(SR * d)) * 0.4) * env(int(SR * d), 0.0005, curve=6))
    d = 0.25
    S["bubble"] = norm(sweep(300, 1100, d) * env(int(SR * d), 0.003, curve=2))
    # เสียงระฆัง/แจ้งเตือน
    S["ding"] = norm(bell(1318, 1.2))
    a, b = bell(1046, 0.5, r=0.25), bell(1568, 0.9, r=0.3)
    x = np.zeros(int(SR * 1.05)); x[:len(a)] += a; x[int(SR * 0.13):int(SR * 0.13) + len(b)] += b
    S["notification"] = norm(x)
    a, b = bell(2093, 0.25, r=0.08), bell(2637, 0.7, r=0.25)
    x = np.zeros(int(SR * 0.85)); x[:len(a)] += a * 0.7; x[int(SR * 0.08):int(SR * 0.08) + len(b)] += b
    S["success"] = norm(x)
    d = 0.35
    S["beep"] = norm(np.sin(2 * np.pi * 1000 * t_(d)) * env(int(SR * d), 0.005, curve=0.3))
    d = 0.4
    t = t_(d)
    S["error"] = norm(np.sign(np.sin(2 * np.pi * 180 * t)) * 0.5 * env(int(SR * d), 0.005, curve=0.5))
    # กระแทก/บูม
    d = 1.2
    body = sweep(110, 38, d) * env(int(SR * d), 0.002, r=0.28)
    crack = bandnoise(d, 2500, 400, 0.8) * env(int(SR * d), 0.001, r=0.05)
    S["impact"] = norm(body + crack * 0.6)
    d = 0.5
    S["thud"] = norm(sweep(140, 50, d) * env(int(SR * d), 0.001, r=0.09))
    # ไต่ขึ้นก่อนเปิดตัว
    d = 2.0
    t = t_(d)
    rise = bandnoise(d, 300, 6000, 0.35) * (t / d) ** 2
    tone = sweep(200, 900, d) * 0.3 * (t / d) ** 2
    S["riser"] = stereo_pan(norm(rise + tone), 0, 0)
    # พิมพ์ดีด / ชัตเตอร์ / กล้อง
    x = np.zeros(int(SR * 1.0))
    for k in range(9):
        p = int(SR * (0.03 + k * 0.1 + rng.uniform(-0.02, 0.02)))
        c = (rng.standard_normal(int(SR * 0.03)) * env(int(SR * 0.03), 0.0005, curve=8))
        x[p:p + len(c)] += c * rng.uniform(0.6, 1.0)
    S["typing"] = norm(x)
    x = np.zeros(int(SR * 0.35))
    for p, g in ((0, 1.0), (int(SR * 0.09), 0.7)):
        c = bandnoise(0.06, 2500, 1200, 0.7) * env(int(SR * 0.06), 0.0005, curve=5)
        x[p:p + len(c)] += c * g
    S["shutter"] = norm(x)
    # กลิตช์
    x = np.zeros(int(SR * 0.45))
    for k in range(6):
        p = int(SR * k * 0.07)
        n = int(SR * rng.uniform(0.02, 0.05))
        tt = np.arange(n) / SR
        seg = np.round(rng.standard_normal(n) * 3) / 3 * np.sign(np.sin(2 * np.pi * rng.uniform(80, 800) * tt))
        x[p:p + n] += seg[:len(x) - p]
    S["glitch"] = norm(x)
    # เสียงเงิน (กริ๊งๆ)
    x = np.zeros(int(SR * 0.9))
    for k, f in enumerate((2637, 3136, 3520, 2960)):
        b = bell(f, 0.5, partials=((1, 1), (2.4, 0.3)), r=0.12)
        p = int(SR * k * 0.06)
        x[p:p + len(b)] += b * (1 - k * 0.15)
    S["coins"] = norm(x)
    # ป๊อปเด้ง (การ์ด/ข้อความขึ้น)
    d = 0.18
    S["pop_up"] = norm(sweep(400, 1400, d) * env(int(SR * d), 0.002, curve=3))
    # ขยับลง/ปิด
    S["pop_down"] = norm(sweep(1200, 300, d) * env(int(SR * d), 0.002, curve=3))
    # ตีกลองเน้นคำ (kick)
    d = 0.45
    S["kick"] = norm(sweep(160, 45, d, "exp") * env(int(SR * d), 0.001, r=0.12))
    # ขีดเขียน/มาร์กเกอร์
    d = 0.5
    S["scribble"] = norm(bandnoise(d, 2200, 3400, 0.3) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t_(d))) * env(int(SR * d), 0.01, curve=0.6))
    return S


def write(path, x):
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    fade = min(256, len(x))
    x[-fade:] *= np.linspace(1, 0, fade)[:, None]
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sfx")
    os.makedirs(out, exist_ok=True)
    for k, x in make().items():
        write(os.path.join(out, k + ".wav"), x)
        print(k)
