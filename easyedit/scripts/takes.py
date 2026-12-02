#!/usr/bin/env python3
"""ฟังทีละช่วงที่พูด หาเทคซ้ำ/เริ่มพูดผิด ที่ถอดเสียงปกติมองไม่เห็น

ทำไมต้องมี: ตัวถอดเสียงปกติรวมคำพูดหลายประโยคเป็นท่อนยาว และมักทิ้งประโยคที่พูดซ้ำหรือคำที่เริ่มพูดผิดไปเลย
ผลคือตัดช่วงเงียบแล้วยังเหลือเทคซ้ำที่ Claude มองไม่เห็นในข้อความ สคริปต์นี้แยกช่วงที่มีเสียงพูดตามจังหวะเงียบ
แล้วถอดเสียงทีละช่วง ช่วงที่ซ้ำกับช่วงถัดไปจะถูกติดธง

ใช้:  python3 takes.py VIDEO OUT.json [--from 0] [--to 99999] [--min-silence 0.3] [--db -32] [--lang th]
งานนาน (หลายสิบช่วง) ให้รันเบื้องหลัง: nohup python3 takes.py ... > takes.log 2>&1 &  แล้วอ่าน OUT.json.progress
ทำต่อจากจุดเดิมได้ (เก็บผลทุกช่วงลง OUT.json.jsonl)
ใช้ตรวจคลิปที่ตัดเสร็จได้เหมือนกัน: ถ้าไม่มีธงซ้ำเหลือ = ไม่มีเทคซ้ำหลงเหลือ
"""
import argparse, difflib, json, os, re, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze
import transcribe as tr
import numpy as np

MIN_BLOCK = 0.2   # สั้นกว่านี้ถือเป็นเสียงรบกวน
PAD = 0.1         # บริบทรอบช่วงตอนถอด (ไม่นับเป็นเวลาตัด)


def speech_blocks(path, lo, hi, min_sil, db):
    """ช่วงที่มีเสียง = ส่วนที่เหลือจากช่วงเงียบ"""
    dur = analyze.info(path)["duration"]
    hi = min(hi, dur)
    blocks, t = [], lo
    for s, e in analyze.silences(path, db, min_sil):
        e = dur if e is None else e
        if s > t and s - t >= MIN_BLOCK:
            blocks.append([max(t, lo), min(s, hi)])
        t = max(t, e)
    if hi - t >= MIN_BLOCK:
        blocks.append([t, hi])
    return [[a, b] for a, b in blocks if b > lo and a < hi]


def norm(text):
    return re.sub(r"[\s.,!?…\-\"']+", "", text).lower()


def similar(a, b):
    """a กับ b พูดเรื่องเดียวกันซ้ำไหม (รวมกรณี a เป็นแค่ต้นประโยคที่พูดไม่จบ)"""
    na, nb = norm(a), norm(b)
    if len(na) < 4 or len(nb) < 4:
        return 0.0
    full = difflib.SequenceMatcher(None, na, nb, autojunk=False).ratio()
    head = difflib.SequenceMatcher(None, na, nb[:len(na) + 3], autojunk=False).ratio()
    return max(full, head)


def flag_repeats(recs, window=6, thr=0.6):
    """ธงช่วงที่คล้ายช่วงที่ตามมา (เก็บอันหลัง ตัดอันก่อน)"""
    out = []
    for i, r in enumerate(recs):
        for j in range(i + 1, min(i + 1 + window, len(recs))):
            sc = similar(r["text"], recs[j]["text"])
            if sc >= thr:
                out.append({"drop": i, "keep": j, "score": round(sc, 2)})
                break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--from", dest="lo", type=float, default=0.0)
    ap.add_argument("--to", dest="hi", type=float, default=1e9)
    ap.add_argument("--min-silence", type=float, default=0.3)
    ap.add_argument("--db", type=float, default=-32)
    ap.add_argument("--lang", default=os.environ.get("EASYEDIT_LANG", ""))
    a = ap.parse_args()
    prog, ckpt = a.out + ".progress", a.out + ".jsonl"

    def say(msg):
        open(prog, "w").write(msg + "\n"); print(msg, flush=True)

    say("กำลังหาช่วงที่มีเสียงพูด")
    blocks = speech_blocks(a.src, a.lo, a.hi, a.min_silence, a.db)
    audio = tr.load_audio(a.src, tr.ASR_FILTER)
    done = {}
    if os.path.exists(ckpt):
        for line in open(ckpt, encoding="utf-8"):
            r = json.loads(line); done[r["i"]] = r

    from faster_whisper import WhisperModel
    model_path = os.path.expanduser("~/.easyedit/models/whisper-large-v3-turbo")
    model = WhisperModel(model_path if os.path.exists(os.path.join(model_path, "model.bin")) else tr.DEFAULT_MODEL,
                         device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    lang = a.lang
    if not lang:
        mid = blocks[len(blocks) // 2] if blocks else [0, 30]
        s = int(max(mid[0] - 5, 0) * tr.SR)
        info = model.transcribe(audio[s:s + 30 * tr.SR], language=None)[1]
        lang = tr.pick_language(info.language, info.language_probability)
    t0 = time.time()
    with open(ckpt, "a", encoding="utf-8") as fh:
        for i, (s, e) in enumerate(blocks):
            if i in done:
                continue
            piece = audio[int(max(s - PAD, 0) * tr.SR):int((e + PAD) * tr.SR)]
            best = None
            for temp in (0.0, 0.3):
                text, words, lp, cr = tr.transcribe_chunk(model, piece, "", temp, lang, int((e - s) * 20) + 30)  # เพดานกันวนซ้ำในช่วงเสียงรบกวน
                best = (text, lp)
                if not tr.looks_wrong(text, e - s, lp, cr, lang):
                    break
            rec = {"i": i, "start": round(s, 2), "end": round(e, 2), "text": best[0],
                   "suspect": tr.looks_wrong(best[0], e - s, best[1], cr, lang)}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
            done[i] = rec
            say(f"ฟังแล้ว {len(done)}/{len(blocks)} ช่วง ({time.time() - t0:.0f} วินาที)")
    recs = [done[i] for i in sorted(done)]
    reps = flag_repeats(recs)
    json.dump({"source": os.path.abspath(a.src), "language": lang, "blocks": recs, "repeats": reps},
              open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    dropped = {r["drop"]: r for r in reps}
    for r in recs:
        mark = f"  ← ซ้ำกับช่วง {dropped[r['i']]['keep']} (ตัดอันนี้)" if r["i"] in dropped else ""
        sus = " !สงสัย" if r["suspect"] else ""
        print(f"b{r['i']:<3}{r['start']:8.2f}-{r['end']:8.2f} ({r['end'] - r['start']:.1f}s){sus} {r['text']}{mark}")
    say(f"เสร็จ {len(recs)} ช่วง ธงซ้ำ {len(reps)} จุด")


if __name__ == "__main__":
    main()
