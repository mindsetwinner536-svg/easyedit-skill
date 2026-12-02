#!/usr/bin/env python3
"""ถอดเสียงเป็นข้อความพร้อมเวลาระดับคำ (ตรวจภาษาเอง ค่าเริ่มต้นเมื่อไม่แน่ใจ = ไทย)

แบ่งเสียงเป็นท่อนสั้นตามช่วงเงียบก่อนถอด (Whisper มักข้ามเสียงทั้งช่วงหรือแต่งคำเอง
เมื่อถอดไฟล์ยาวทีเดียว) บันทึกผลทุกท่อนลง .jsonl จึงทำต่อจากจุดเดิมได้ถ้าพังกลางทาง

ใช้:  python3 transcribe.py VIDEO_OR_AUDIO OUT.json [--model M] [--vocab "คำ1, คำ2"] [--lang th|en|...]
ระหว่างทำงานเขียนความคืบหน้าลง OUT.json.progress
"""
import argparse, json, os, re, subprocess, sys, time, wave

# เครื่องมือที่ setup.sh ติดตั้งไว้ (ffmpeg/node/hyperframes) อยู่ใน ~/.easyedit
os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.path.expanduser("~/.easyedit/npm/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))

import numpy as np

SR = 16000
DEFAULT_MODEL = "large-v3-turbo"
FALLBACK_MODEL = "pariya47/distill-whisper-th-large-v3-ct2"


def load_audio(path, af="anull"):
    wav = os.path.splitext(path)[0] + (".raw" if af == "anull" else ".asr") + ".16k.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", str(SR),
                    "-af", af, wav], check=True)
    w = wave.open(wav)
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


# ตัดเสียงทุ้ม/เสียงลม แล้วปรับความดังให้เท่ากัน ห้ามใช้ตัวลดเสียงรบกวนหนักๆ (afftdn)
# เพราะทำให้ VAD หาเสียงพูดไม่เจอ
ASR_FILTER = "highpass=f=80,loudnorm=I=-18:TP=-2"


def make_chunks(audio, max_len=14.0, min_gap=0.25):
    """รวมช่วงที่มีเสียงพูดเป็นท่อน ท่อนละไม่เกิน max_len วินาที ตัดที่ช่วงเงียบเท่านั้น"""
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    opts = VadOptions(threshold=0.45, min_silence_duration_ms=int(min_gap * 1000),
                      speech_pad_ms=150, max_speech_duration_s=max_len)
    speech = [(s["start"] / SR, s["end"] / SR) for s in get_speech_timestamps(audio, opts)]
    chunks = []
    for s, e in speech:
        if chunks and e - chunks[-1][0] <= max_len and s - chunks[-1][1] < 1.0:
            chunks[-1][1] = e
        else:
            chunks.append([s, e])
    return chunks


def pick_language(code, prob):
    """เปลี่ยนจากไทยเฉพาะตอนมั่นใจ คลิปไทยที่ปนคำอังกฤษหรือเสียงไม่ชัดจะได้ไม่หลุดเป็นภาษาอื่น"""
    return code if code and prob >= 0.7 else "th"


def looks_wrong(text, dur, avg_logprob, compression, lang="th"):
    """เดาว่าท่อนนี้ถอดผิดปกติไหม (ข้ามเสียง/แต่งคำ/วนซ้ำ)"""
    t = text.replace(" ", "")
    if not t:
        return dur > 1.0
    cps = len(t) / max(dur, 0.1)
    latin_junk = re.findall(r"[A-Za-z]{3,}", text)
    return (compression > 2.2 or avg_logprob < -0.9 or cps < 3 or cps > 30
            or (lang == "th" and latin_junk and len("".join(latin_junk)) > len(t) * 0.5))


# คำบรรยายเสียงที่ Whisper ชอบใส่เอง ไม่ใช่คำพูด: "เสียงดนตรี", "[Music]", "(หัวเราะ)", "♪"
ANNOTATION = re.compile(r"\[[^\]]*\]|\([^)]*\)|♪+|เสียง(?:ดนตรี|เพลง|หัวเราะ|ปรบมือ)(?:บรรเลง)?|ดนตรีบรรเลง")


def clean_segment(text, words, prompt):
    """ตัดคำบรรยายเสียง และข้อความคำใบ้ที่หลุดมา ออกจากท่อน (ตัดคำที่ตรงกันออกด้วย เวลาจะไม่เพี้ยน)"""
    bad = [m.span() for m in ANNOTATION.finditer(text)]
    if prompt and len(text.strip()) >= 4:
        # ท่อนที่เกือบทั้งท่อน (≥60%) ซ้ำกับข้อความคำใบ้ = Whisper พิมพ์คำใบ้ออกมาเอง ทิ้งทั้งท่อน
        # (คำเดี่ยวที่พูดจริงและบังเอิญอยู่ในคำใบ้ เช่น "Claude" จะไม่โดนลบ)
        covered = set()
        for k in range(len(text) - 3):
            if prompt.find(text[k:k + 4]) >= 0:
                covered.update(range(k, k + 4))
        if len(covered) >= 0.6 * len(text.strip()):
            return "", []
    if not bad:
        return text, words
    keep, pos = [], 0
    for w in words:
        a, b = pos, pos + len(w[0])
        pos = b
        if not any(a < y and b > x for x, y in bad):
            keep.append(w)
    return "".join(w[0] for w in keep).strip(), keep


def transcribe_chunk(model, audio, vocab, temperature, lang="th", max_tokens=None):
    segs, _ = model.transcribe(
        audio, language=lang, task="transcribe", beam_size=5, temperature=temperature,
        vad_filter=False, word_timestamps=True, condition_on_previous_text=False,
        initial_prompt=vocab or None, without_timestamps=False, max_new_tokens=max_tokens)
    segs = list(segs)
    text, words = "", []
    for sg in segs:
        sw = [[w.word, w.start, w.end, w.probability] for w in (sg.words or [])]
        t, sw = clean_segment("".join(w[0] for w in sw) if sw else sg.text, sw, vocab)
        # ภาษาที่เว้นวรรคระหว่างคำ ต้องไม่ต่อประโยคติดกัน (ไทยต่อติดเหมือนเดิม)
        text += t if lang == "th" or not text or t.startswith(" ") else " " + t
        words += sw
    text = text.strip()
    lp = float(np.mean([s.avg_logprob for s in segs])) if segs else -9
    cr = float(max([s.compression_ratio for s in segs], default=0))
    return text, words, lp, cr


def low_confidence_words(segs, thr=0.45):
    """คำ (ทั้งคำ ตัดด้วย PyThaiNLP) ที่ Whisper ไม่มั่นใจ — ความมั่นใจของคำ = ต่ำสุดของชิ้นที่ประกอบ"""
    try:
        from pythainlp.tokenize import word_tokenize
    except ImportError:
        word_tokenize = None
    out = []
    for sg in segs:
        chars, probs, times = [], [], []
        for w, ws, we, p in sg["words"]:
            for ch in w:
                chars.append(ch); probs.append(p); times.append(ws)
        text = "".join(chars)
        toks = word_tokenize(text, engine="newmm", keep_whitespace=True) if word_tokenize else text.split(" ")
        i = 0
        for tok in toks:
            j = i + len(tok)
            if tok.strip() and len(tok.strip()) >= 2 and min(probs[i:j], default=1) < thr:
                out.append({"t": round(times[i], 2), "word": tok.strip(), "p": round(min(probs[i:j]), 2)})
            i = j
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--model", default=os.environ.get("EASYEDIT_MODEL", DEFAULT_MODEL))
    ap.add_argument("--vocab", default="", help="ชื่อคน/แบรนด์/ศัพท์เฉพาะ คั่นด้วยจุลภาค")
    ap.add_argument("--lang", default=os.environ.get("EASYEDIT_LANG", ""), help="บังคับภาษา เช่น th, en (ว่าง = ตรวจเอง)")
    a = ap.parse_args()
    # โมเดลที่ประกอบไว้จาก PyPI (ตัวเดียวกับ large-v3-turbo เป๊ะ) ใช้ก่อน ไม่ต้องต่อเน็ตไป huggingface.co
    local = os.path.expanduser("~/.easyedit/models/whisper-large-v3-turbo")
    if a.model == DEFAULT_MODEL and os.path.exists(os.path.join(local, "model.bin")):
        a.model = local

    from faster_whisper import WhisperModel
    t0 = time.time()
    prog = a.out + ".progress"
    ckpt = a.out + ".jsonl"

    def say(msg):
        open(prog, "w").write(msg + "\n")
        print(msg, flush=True)

    say("กำลังเตรียมเสียง")
    chunks = make_chunks(load_audio(a.src))  # VAD ใช้เสียงดิบ
    audio = load_audio(a.src, ASR_FILTER)
    done = {}
    lang = a.lang
    if os.path.exists(ckpt):
        for line in open(ckpt):
            r = json.loads(line); done[r["i"]] = r

    say(f"โหลดโมเดล {a.model}")
    threads = os.cpu_count() or 4
    model = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=threads)
    fallback = None
    if not lang:
        # info คำนวณทันที ไม่ต้องวนอ่านผลถอดเสียง = ตรวจภาษาอย่างเดียว
        info = model.transcribe(audio[:30 * SR], language=None)[1]
        lang = pick_language(info.language, info.language_probability)
        say(f"ภาษาในคลิป: {lang} (ตรวจได้ {info.language} {info.language_probability:.2f})")
    # คำใบ้ใส่แค่คำศัพท์ล้วนๆ (ถ้าใส่ประโยคนำ Whisper มักพิมพ์ประโยคนั้นออกมาเป็นซับ)
    vocab = (a.vocab.strip().rstrip(".") + ".") if a.vocab else ""

    with open(ckpt, "a") as fh:
        for i, (s, e) in enumerate(chunks):
            if i in done:
                continue
            piece = audio[int(s * SR):int(e * SR)]
            best = None
            for temp in (0.0, 0.3):
                text, words, lp, cr = transcribe_chunk(model, piece, vocab, temp, lang)
                best = (text, words, lp, cr)
                if not looks_wrong(text, e - s, lp, cr, lang):
                    break
            else:
                if lang == "th":  # ตัวสำรองเป็นโมเดลภาษาไทยเท่านั้น
                    # ยังแปลกอยู่ ลองอีกโมเดลหนึ่ง แล้วเลือกตัวที่ดูดีกว่า
                    try:
                        fallback = fallback or WhisperModel(FALLBACK_MODEL, device="cpu",
                                                            compute_type="int8", cpu_threads=threads)
                        alt = transcribe_chunk(fallback, piece, vocab, 0.0)
                        alt_ok = not looks_wrong(alt[0], e - s, alt[2], alt[3])
                        if alt_ok or alt[2] > best[2]:
                            best = alt
                    except Exception as ex:  # โหลดตัวสำรองไม่ได้ก็ใช้ผลเดิม
                        print("fallback failed:", ex, file=sys.stderr)
            text, words, lp, cr = best
            rec = {"i": i, "start": round(s, 3), "end": round(e, 3), "text": text,
                   "avg_logprob": round(lp, 3), "suspect": looks_wrong(text, e - s, lp, cr, lang),
                   "words": [[w, round(ws + s, 3), round(we + s, 3), round(p, 3)]
                             for w, ws, we, p in words]}
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n"); fh.flush()
            done[i] = rec
            say(f"ถอดแล้ว {len(done)}/{len(chunks)} ท่อน ({time.time() - t0:.0f} วินาที)")

    segs = [done[i] for i in sorted(done)]
    low = low_confidence_words(segs)
    json.dump({"source": os.path.abspath(a.src), "model": a.model, "language": lang,
               "duration": round(len(audio) / SR, 3), "segments": segs,
               "low_confidence": low}, open(a.out, "w"), ensure_ascii=False, indent=1)
    say(f"เสร็จ {len(segs)} ท่อน ใช้เวลา {time.time() - t0:.0f} วินาที")


if __name__ == "__main__":
    main()
