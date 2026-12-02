#!/usr/bin/env python3
"""แปลงผลถอดเสียงเป็นซับที่แบ่งช่วงสวย ตัดตามคำไทย และตรงจังหวะพูด

ใช้:  python3 subs.py TRANSCRIPT.json SUBS.json [--max-chars 18] [--lines 2]
                     [--max-dur 2.5] [--min-dur 0.8]

TRANSCRIPT.json คือผลจาก transcribe.py ที่แก้ข้อความใน segments[].text แล้วได้
(เวลาจะเลื่อนตามข้อความที่แก้เอง ไม่ต้องแก้ words)
"""
import argparse, difflib, json, re

from pythainlp.tokenize import word_tokenize

# สระบน/ล่างและวรรณยุกต์ ไม่กินความกว้างบรรทัด
COMBINING = re.compile(r"[ัิ-ฺ็-๎]")
# คำท้ายประโยค ตัดหลังคำเหล่านี้ได้ดี และห้ามขึ้นต้นบรรทัด
END_WORDS = {"ครับ", "ค่ะ", "คะ", "นะ", "นะคะ", "นะครับ", "จ้ะ", "จ้า", "เลย", "แล้ว", "ด้วย",
             "ไหม", "มั้ย", "หรอ", "เนอะ", "อะ", "เถอะ", "กัน", "นี้", "นั้น", "ได้"}
# คำเชื่อม ตัดก่อนคำเหล่านี้ได้ดี และไม่ควรค้างท้ายบรรทัด
START_WORDS = {"แต่", "และ", "หรือ", "ซึ่ง", "ที่", "เพราะ", "ถ้า", "ก็", "จึง", "แล้วก็",
               "เพื่อ", "โดย", "ส่วน", "หาก", "เมื่อ", "ตอน", "พอ", "จนกว่า", "ถึง", "กับ"}


# คำที่ต้องติดกับคำถัดไป ห้ามค้างท้ายซับ (การ|ระบาด, ความ|สุข, ของ|เรา)
BIND_NEXT = {"การ", "ความ", "ใน", "ของ", "จาก", "กับ", "แห่ง", "ให้", "เป็น", "ไป", "มา", "ได้รับ", "อย่าง",
             "นัก", "ผู้", "ที่", "ซึ่ง", "และ", "หรือ", "แต่", "เพราะ", "ถ้า", "โดย", "เพื่อ", "ตาม", "ทุก",
             "ทั้ง", "จะ", "ได้", "ไม่", "กำลัง", "ต้อง", "ควร", "อยาก", "ช่วย"}
# คำที่ต้องติดกับคำก่อนหน้า ห้ามขึ้นต้นซับ (เรียก|ว่า, บอก|ว่า)
BIND_PREV = {"ว่า", "ๆ", "กัน", "ด้วย", "อยู่", "แล้ว", "ไหม", "เลย", "ครับ", "ค่ะ", "คะ", "นะ", "จ้า", "ขึ้น", "ลง",
             "ออก", "ไว้", "ทันที"}
NUMBERING = re.compile(r"^\d+[.)]$")  # "1." "2)" = หัวข้อ ต้องติดกับคำถัดไป
NUMBER = re.compile(r"^[\d,.]+%?$")
# หน่วยที่ต้องติดกับตัวเลขข้างหน้า ("290 บาท", "1 วัน", "20 คน")
UNITS = {"บาท", "วัน", "คน", "เดือน", "ปี", "ชั่วโมง", "ชม.", "นาที", "วินาที", "ครั้ง", "ชิ้น", "อัน", "ข้อ", "ตัว",
         "แบบ", "เท่า", "กิโล", "กก.", "เมตร", "ซม.", "ล้าน", "พัน", "หมื่น", "แสน", "K", "M", "%", "ขวบ", "ที่", "อย่าง"}
CUSTOM_WORDS = set()  # ชื่อเฉพาะที่ห้ามตัดกลางคำ (ส่งมาทาง --words)


def width(s):
    return len(COMBINING.sub("", s))


def char_times(words):
    """เวลาเริ่ม/จบของทุกตัวอักษรในข้อความเดิม (เฉลี่ยตามความยาวคำ)"""
    chars, times = [], []
    for w, s, e, _ in words:
        n = max(len(w), 1)
        for k, ch in enumerate(w):
            chars.append(ch)
            times.append((s + (e - s) * k / n, s + (e - s) * (k + 1) / n))
    return "".join(chars), times


def align(new_text, words, seg_start, seg_end):
    """ให้ทุกตัวอักษรของข้อความที่แก้แล้วมีเวลา โดยจับคู่กับข้อความเดิม"""
    old, ot = char_times(words)
    if not old:
        n = max(len(new_text), 1)
        d = (seg_end - seg_start) / n
        return [(seg_start + i * d, seg_start + (i + 1) * d) for i in range(len(new_text))]
    nt = [None] * len(new_text)
    sm = difflib.SequenceMatcher(None, old, new_text, autojunk=False)
    for a, b, size in sm.get_matching_blocks():
        for k in range(size):
            nt[b + k] = ot[a + k]
    # ตัวที่จับคู่ไม่ได้ (คำที่แก้) ให้เวลาเกลี่ยระหว่างเพื่อนบ้าน
    known = [i for i, t in enumerate(nt) if t]
    for i in range(len(nt)):
        if nt[i]:
            continue
        prev = max((k for k in known if k < i), default=None)
        nxt = min((k for k in known if k > i), default=None)
        lo = nt[prev][1] if prev is not None else seg_start
        hi = nt[nxt][0] if nxt is not None else seg_end
        span = (nxt if nxt is not None else len(nt)) - (prev if prev is not None else -1)
        pos = i - (prev if prev is not None else -1)
        t = lo + (hi - lo) * pos / span
        nt[i] = (t, t + (hi - lo) / span)
    return nt


def tokens_with_time(seg):
    text = seg["text"].strip()
    ct = align(text, seg.get("words", []), seg["start"], seg["end"])
    out, i = [], 0
    if CUSTOM_WORDS:
        from pythainlp.corpus import thai_words
        from pythainlp.util import Trie
        global _TRIE
        if "_TRIE" not in globals():
            _TRIE = Trie(set(thai_words()) | CUSTOM_WORDS)
        toks = word_tokenize(text, engine="newmm", keep_whitespace=True, custom_dict=_TRIE)
    else:
        toks = word_tokenize(text, engine="newmm", keep_whitespace=True)
    # "2" + "." → "2." (เลขหัวข้อเป็นคำเดียว)
    merged = []
    for tok in toks:
        if merged and tok in (".", ")") and merged[-1].isdigit():
            merged[-1] += tok
        else:
            merged.append(tok)
    for tok in merged:
        j = i + len(tok)
        if tok.strip():
            out.append({"w": tok, "start": ct[i][0], "end": ct[j - 1][1],
                        "space_before": i > 0 and text[i - 1] == " "})
        i = j
    return out


def break_score(toks, k, gap):
    """คะแนนการตัดซับหลังคำที่ k (ยิ่งสูงยิ่งเหมาะ)"""
    a, b = toks[k]["w"], toks[k + 1]["w"] if k + 1 < len(toks) else ""
    sc = 0.0
    # "แล้ว" ขึ้นต้นประโยคย่อย ("...AI | แล้วมันจะทำงาน") = คำเชื่อม ไม่ใช่คำท้าย ("ทำแล้วครับ")
    clause_start = b == "แล้ว" and k + 2 < len(toks) and toks[k + 2]["w"] not in END_WORDS | BIND_PREV
    if toks[k + 1]["space_before"] if k + 1 < len(toks) else True:
        sc += 3  # คนพิมพ์เว้นวรรคไว้ = จบวลี
    sc += min(gap, 0.6) * 8  # หยุดหายใจ
    if a in END_WORDS:
        sc += 2
    if b in START_WORDS or clause_start:
        sc += 1.5
    if b in END_WORDS and not clause_start:
        sc -= 4  # ห้ามให้ "ครับ/นะ" ขึ้นบรรทัดใหม่เดี่ยวๆ
    if a in START_WORDS:
        sc -= 3  # ห้ามค้าง "และ/ที่" ไว้ท้ายซับ
    if re.match(r"^[A-Za-z0-9]", b) and re.match(r"[A-Za-z0-9]$", a):
        sc -= 2  # คำอังกฤษ/ตัวเลขติดกันอย่าแยก
    if (a in BIND_NEXT or NUMBERING.match(a)) and b:
        sc -= 9  # "ใส่ให้ | AI" "ควร | ใส่" ตัดกลางวลีแม้พูดเว้นจังหวะ ก็ยังไม่ควรตัด
    if NUMBERING.match(b):
        sc += 3  # ขึ้นหัวข้อใหม่ = จุดตัดที่ดี
    if NUMBER.match(a) and b in UNITS:
        sc -= 8  # "290 | บาท" ห้ามแยก
    if b and NUMBER.match(b) and a in ("ราคา", "ใน", "แค่", "วันที่", "ที่", "อีก", "ครั้งที่"):
        sc -= 4  # "ราคา | 290" ห้ามแยก
    if b in BIND_PREV and not clause_start:
        sc -= 5
    rest = len(toks) - (k + 1)
    if rest == 1 and width(b) <= 5:
        sc -= 5  # คำเดียวสั้นๆ ค้างเป็นซับช่วงสุดท้าย (เช่น "แดง") ให้รวมไปกับช่วงก่อน
    nxt_space = toks[k + 1]["space_before"] if k + 1 < len(toks) else True
    if not nxt_space and gap < 0.15 and a not in END_WORDS and b not in START_WORDS:
        sc -= 2  # พูดต่อเนื่องกลางวลี (เช่น คำประสม "สาร|พันธุกรรม") อย่าตัด
    return sc


def split_lines(toks, max_chars):
    """แบ่ง 1 ช่วงซับเป็น 2 บรรทัดให้ยาวพอๆ กัน ตัดที่จุดที่เหมาะที่สุด"""
    text = "".join((" " if t["space_before"] and i else "") + t["w"] for i, t in enumerate(toks))
    if width(text) <= max_chars or len(toks) < 2:
        return [text]
    best, bk = None, 1
    for k in range(len(toks) - 1):
        l1 = "".join((" " if t["space_before"] and i else "") + t["w"] for i, t in enumerate(toks[:k + 1]))
        l2 = "".join((" " if t["space_before"] and i else "") + t["w"] for i, t in enumerate(toks[k + 1:]))
        over = max(0, width(l1) - max_chars) + max(0, width(l2) - max_chars)
        sc = -abs(width(l1) - width(l2)) * 0.3 - over * 5 + break_score(toks, k, 0)
        if best is None or sc > best:
            best, bk = sc, k + 1
    lines = []
    for part in (toks[:bk], toks[bk:]):
        lines.append("".join((" " if t["space_before"] and i else "") + t["w"] for i, t in enumerate(part)))
    return lines


def build(segments, max_chars, n_lines, max_dur, min_dur, max_words=0):
    """แบ่งซับด้วย DP: เลือกจุดตัดทั้งประโยครวมกันให้คะแนนรวมสูงสุด (ไม่ใช่ตัดทีละช่วงแบบโลภ
    ที่ไปลงท้ายด้วยจุดตัดแย่ๆ) จำนวนคำสูงสุดเป็นเพดานแบบยืดหยุ่น +1 คำถ้าช่วยไม่ให้ตัดกลางวลี"""
    cues = []
    cap = max_chars * n_lines
    CUE_COST = 5.0  # ค่าปรับต่อ 1 ช่วง กันไม่ให้ตัดเป็นช่วงเล็กๆ ถี่เกินไป
    for seg in segments:
        toks = tokens_with_time(seg)
        n = len(toks)
        if not n:
            continue
        best = [0.0] * (n + 1)
        nxt = [n - 1] * (n + 1)
        for i in range(n - 1, -1, -1):
            w, cand, ck = 0, None, i
            for j in range(i, n):
                w += width(toks[j]["w"]) + (1 if toks[j]["space_before"] and j > i else 0)
                dur = toks[j]["end"] - toks[i]["start"]
                nw = j - i + 1
                if j > i and (w > cap or dur > max_dur or (max_words and nw > max_words + 1)):
                    break
                gap = (toks[j + 1]["start"] - toks[j]["end"]) if j + 1 < n else 1
                fill = max(min(w / cap, 1.0), min(nw / max_words, 1.0) if max_words else 0)
                sc = break_score(toks, j, gap) + fill * 6 - CUE_COST
                if fill < 0.35 and gap < 0.5 and j + 1 < n:
                    sc -= 4  # ซับสั้นจิ๋วกระพริบผ่านไป อ่านไม่ทัน
                if max_words and nw > max_words:
                    sc -= 3  # เกินเพดานคำ ยอมเฉพาะเมื่อช่วยไม่ให้ตัดกลางวลี
                tot = sc + best[j + 1]
                if cand is None or tot >= cand:
                    cand, ck = tot, j
            best[i], nxt[i] = cand, ck
        i = 0
        while i < n:
            bk = nxt[i]
            part = toks[i:bk + 1]
            cues.append({"start": part[0]["start"], "end": part[-1]["end"],
                         "lines": split_lines(part, max_chars) if n_lines > 1 else
                         ["".join((" " if t["space_before"] and k else "") + t["w"] for k, t in enumerate(part))],
                         "words": [{"w": t["w"], "start": round(t["start"], 3), "end": round(t["end"], 3)}
                                   for t in part]})
            i = bk + 1
    # เวลาแสดงขั้นต่ำ และไม่ให้ซ้อนกัน
    for k, c in enumerate(cues):
        nxt = cues[k + 1]["start"] if k + 1 < len(cues) else c["end"] + 5
        c["end"] = min(max(c["end"] + 0.15, c["start"] + min_dur), nxt)
        if nxt - c["end"] < 0.25:  # ช่องว่างสั้นๆ ให้ค้างไว้ ไม่กระพริบ
            c["end"] = nxt
        c["start"], c["end"] = round(c["start"], 3), round(c["end"], 3)
        c["text"] = "\n".join(c["lines"])
    return cues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcript"); ap.add_argument("out")
    # ค่าเริ่มต้น: ช่วงละไม่เกิน 4 คำ บรรทัดเดียว (สไตล์รีล/TikTok)
    ap.add_argument("--max-words", type=int, default=4, help="คำสูงสุดต่อช่วง (0 = ไม่จำกัด)")
    ap.add_argument("--max-chars", type=int, default=None, help="ตัวอักษรต่อบรรทัด (ไม่นับสระบน/ล่าง) ค่าเริ่มต้น ไทย 13 ภาษาอื่น 20 = พอดีจอ 9:16")
    ap.add_argument("--lines", type=int, default=1)
    ap.add_argument("--max-dur", type=float, default=2.5, help="วินาทีสูงสุดต่อช่วงซับ")
    ap.add_argument("--min-dur", type=float, default=0.6)
    ap.add_argument("--words", default="", help="ชื่อเฉพาะที่ห้ามตัดกลางคำ คั่นด้วยจุลภาค เช่น \"จาวิส, แพ็กเกจ\"")
    a = ap.parse_args()
    CUSTOM_WORDS.update(w.strip() for w in a.words.split(",") if w.strip())
    tr = json.load(open(a.transcript))
    if a.max_chars is None:
        a.max_chars = 13 if tr.get("language", "th") == "th" else 20
    cues = build(tr["segments"], a.max_chars, a.lines, a.max_dur, a.min_dur, a.max_words)
    json.dump({"timeline": "source", "source": tr.get("source"), "cues": cues},
              open(a.out, "w"), ensure_ascii=False, indent=1)
    for c in cues:
        print(f"{c['start']:7.2f}-{c['end']:7.2f}  " + " / ".join(c["lines"]))


if __name__ == "__main__":
    main()
