#!/usr/bin/env python3
"""ทำกราฟิกเคลื่อนไหว (พาดหัว ป้าย ลูกศร สติกเกอร์ ฯลฯ) ด้วย HyperFrames เป็นวิดีโอพื้นใส

ใช้:  python3 graphics.py GRAPHICS.json OUT.webm --size 1080x1920 --fps 30 --duration 37.2 [--draft]
ปกติ render.py เรียกให้อัตโนมัติ  รูปแบบ GRAPHICS.json ดูใน reference/graphics-spec.md
"""
import argparse, glob, html, json, os, re, shutil, subprocess, sys, tempfile

import effects
import explainer
import studio
import studio2

# เครื่องมือที่ setup.sh ติดตั้งไว้ (ffmpeg/node/hyperframes) อยู่ใน ~/.easyedit
os.environ["PATH"] = os.pathsep.join([os.path.expanduser("~/.easyedit/bin"), os.path.expanduser("~/.easyedit/npm/bin"), os.environ.get("PATH", "")])
if os.path.exists(os.path.expanduser("~/.easyedit/bin/chromium-eeasset")):  # Chromium จาก npm (เน็ตจำกัด)
    os.environ.setdefault("HYPERFRAMES_BROWSER_PATH", os.path.expanduser("~/.easyedit/bin/chromium-eeasset"))

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIRS = [os.path.join(HERE, "..", "fonts"), os.path.expanduser("~/.easyedit/fonts")]
LOGO_DIR = os.path.join(HERE, "..", "logos")
GSAP = [os.path.expanduser("~/.easyedit/gsap.min.js"), os.path.join(HERE, "..", "vendor", "gsap.min.js")]

DEFAULTS = {
    "title": {"size": 0.065, "font": "Kanit", "weight": 700, "color": "#FFFFFF", "stroke": "#000000",
              "accent": "#FFD400", "anim_in": "pop", "anim_out": "fade", "y": 0.16},
    "label": {"size": 0.038, "font": "Kanit", "weight": 700, "color": "#FFFFFF", "bg": "#FF7A1A",
              "radius": 0.4, "anim_in": "slide_up", "anim_out": "fade", "y": 0.26},
    "callout": {"size": 0.034, "font": "Kanit", "weight": 700, "color": "#111111", "bg": "#FFFFFF",
                "radius": 0.3, "arrow": "down", "accent": "#FF3B30", "anim_in": "pop", "anim_out": "fade"},
    "lower_third": {"size": 0.034, "font": "Kanit", "weight": 700, "color": "#FFFFFF", "bg": "#111111",
                    "accent": "#FFD400", "anim_in": "slide_right", "anim_out": "slide_left",
                    "x": 0.06, "y": 0.72, "anchor": "left"},
    "sticker": {"size": 0.09, "font": "Kanit", "weight": 700, "color": "#FFFFFF", "anim_in": "bounce",
                "anim_out": "pop", "loop": "wiggle"},
    "number": {"size": 0.12, "font": "Kanit", "weight": 700, "color": "#FFFFFF", "stroke": "#000000",
               "accent": "#FFD400", "anim_in": "pop", "anim_out": "fade", "y": 0.5},
    "custom": {},
}

IN = {
    "pop": "{scale:0.3,opacity:0},{scale:1,opacity:1,duration:0.35,ease:'back.out(2.2)'}",
    "fade": "{opacity:0},{opacity:1,duration:0.3,ease:'power1.out'}",
    "slide_up": "{y:H*0.05,opacity:0},{y:0,opacity:1,duration:0.35,ease:'power3.out'}",
    "slide_down": "{y:-H*0.05,opacity:0},{y:0,opacity:1,duration:0.35,ease:'power3.out'}",
    "slide_left": "{x:W*0.25,opacity:0},{x:0,opacity:1,duration:0.4,ease:'power3.out'}",
    "slide_right": "{x:-W*0.25,opacity:0},{x:0,opacity:1,duration:0.4,ease:'power3.out'}",
    "bounce": "{y:-H*0.25,opacity:0},{y:0,opacity:1,duration:0.7,ease:'bounce.out'}",
    "zoom_blur": "{scale:1.8,opacity:0,filter:'blur(12px)'},{scale:1,opacity:1,filter:'blur(0px)',duration:0.35,ease:'power4.out'}",
    "drop": "{scale:2.2,opacity:0},{scale:1,opacity:1,duration:0.3,ease:'power4.in'}",
}
OUT = {
    "fade": "{opacity:0,duration:0.25}",
    "pop": "{scale:0,opacity:0,duration:0.25,ease:'back.in(2)'}",
    "slide_down": "{y:H*0.05,opacity:0,duration:0.25}",
    "slide_up": "{y:-H*0.05,opacity:0,duration:0.25}",
    "slide_left": "{x:-W*0.25,opacity:0,duration:0.3,ease:'power2.in'}",
    "slide_right": "{x:W*0.25,opacity:0,duration:0.3,ease:'power2.in'}",
    "none": None,
}
LOOP = {
    "pulse": "{scale:1.06,duration:0.45,yoyo:true,repeat:R,ease:'sine.inOut'}",
    "float": "{y:'-=H*0.008',duration:0.8,yoyo:true,repeat:R,ease:'sine.inOut'}",
    "wiggle": "{rotation:6,duration:0.18,yoyo:true,repeat:R,ease:'sine.inOut'}",
}


def font_faces():
    css, seen = [], set()
    for d in FONT_DIRS:
        for f in sorted(glob.glob(os.path.join(d, "*.[ot]tf"))):
            m = re.match(r"(.+?)-(\d{3})(italic)?\.[ot]tf$", os.path.basename(f))
            if not m:
                continue
            fam, w = m.group(1), m.group(2)
            if (fam, w) in seen:
                continue
            seen.add((fam, w))
            css.append(f"@font-face{{font-family:'{fam}';src:url('fonts/{os.path.basename(f)}');font-weight:{w}}}")
    emoji = [f for d in FONT_DIRS for f in glob.glob(os.path.join(d, "NotoColorEmoji*.ttf"))]
    if emoji:
        css.append(f"@font-face{{font-family:'Noto Color Emoji';src:url('fonts/{os.path.basename(emoji[0])}')}}")
    return "\n".join(css)


def rich(text, accent):
    """*คำ* = สีเน้น  ขึ้นบรรทัดด้วย \\n"""
    t = html.escape(text)
    t = re.sub(r"\*(.+?)\*", lambda m: f"<span style='color:{accent}'>{m.group(1)}</span>", t)
    return t.replace("\n", "<br>")


def effect_html(i, d, W, H, theme, mod=effects):
    """เอฟเฟคจาก effects.py / explainer.py ห่อด้วย .clip ที่มีเวลาและตำแหน่ง"""
    inner, js, css, pos = mod.render(i, d, W, H, theme)
    x, y = d.get("x", pos.get("x", 0.5)), d.get("y", pos.get("y", 0.5))
    anchor = d.get("anchor", pos.get("anchor", "center"))
    if anchor == "fill":
        place = "position:absolute;left:0;top:0;"
    else:
        tx = "-50%" if anchor == "center" else ("0" if anchor == "left" else "-100%")
        place = f"position:absolute;left:{x * 100}%;top:{y * 100}%;transform:translate({tx},-50%);"
    start, end = float(d["start"]), float(d["end"])
    el = (f"<div id='g{i}' class='clip' data-start='{start}' data-duration='{end - start}' data-track-index='{i}' "
          f"style=\"{place}white-space:nowrap;{d.get('style', '')}\">{inner}</div>")
    return el, "\n".join(js), css + d.get("css", "")


def item_html(i, it, W, H, aspect=None, theme=None):
    d = dict(DEFAULTS.get(it.get("type", "title"), {}))
    d.update(it)
    d.update((it.get("by_aspect") or {}).get(aspect) or {})  # ตำแหน่ง/ขนาดเฉพาะบางขนาดภาพ
    t = d.get("type", "title")
    if t in effects.TYPES:
        return effect_html(i, d, W, H, theme)
    if t in explainer.TYPES:
        return effect_html(i, d, W, H, theme, explainer)
    if t in studio.TYPES:
        return effect_html(i, d, W, H, theme, studio)
    if t in studio2.TYPES:
        return effect_html(i, d, W, H, theme, studio2)
    fs = round(H * d.get("size", 0.05)) if W <= H else round(min(W, H) * d.get("size", 0.05) * 1.6)
    unit = min(W, H) / 1080  # ค่า *_px อ้างอิงจอ 1080
    x, y = d.get("x", 0.5), d.get("y", 0.5)
    anchor = d.get("anchor", "center")
    tx = "-50%" if anchor == "center" else ("0" if anchor == "left" else "-100%")
    base = (f"position:absolute;left:{x * 100}%;top:{y * 100}%;transform:translate({tx},-50%);"
            f"font-family:'{d.get('font', 'Kanit')}','Kanit','Noto Color Emoji';font-weight:{d.get('weight', 700)};font-size:{fs}px;"
            f"line-height:1.25;text-align:center;white-space:nowrap;color:{d.get('color', '#fff')};")
    stroke = ""
    if d.get("stroke"):
        # stroke_px = ความหนาขอบที่มองเห็น (พิกเซลที่จอ 1080) — CSS วาดขอบครึ่งในครึ่งนอก จึงต้องคูณ 2
        sw = fs * d["stroke_w"] if "stroke_w" in d else d.get("stroke_px", 10) * unit * 2
        stroke = f"-webkit-text-stroke:{max(round(sw), 1)}px {d['stroke']};paint-order:stroke fill;"
    sp, so = d.get("shadow_px", 4) * unit, d.get("shadow_opacity", 0.55)
    shadow = (f"filter:drop-shadow(0 {round(sp)}px {round(sp * 0.8)}px rgba(0,0,0,{so}));"
              if d.get("shadow", True) else "")
    txt = rich(d.get("text", ""), d.get("accent", "#FFD400"))
    pad = f"{round(fs * 0.25)}px {round(fs * 0.6)}px"
    if t == "label":
        inner = (f"<div class='in' style='background:{d['bg']};padding:{pad};border-radius:{round(fs * d['radius'])}px;"
                 f"{stroke}{shadow}'>{txt}</div>")
    elif t == "callout":
        ar = d.get("arrow", "down")
        a = round(fs * 0.55)
        arrow_css = {
            "down": f"left:50%;top:100%;transform:translateX(-50%);border-left:{a}px solid transparent;border-right:{a}px solid transparent;border-top:{a}px solid {d['bg']}",
            "up": f"left:50%;bottom:100%;transform:translateX(-50%);border-left:{a}px solid transparent;border-right:{a}px solid transparent;border-bottom:{a}px solid {d['bg']}",
            "left": f"right:100%;top:50%;transform:translateY(-50%);border-top:{a}px solid transparent;border-bottom:{a}px solid transparent;border-right:{a}px solid {d['bg']}",
            "right": f"left:100%;top:50%;transform:translateY(-50%);border-top:{a}px solid transparent;border-bottom:{a}px solid transparent;border-left:{a}px solid {d['bg']}",
        }[ar]
        inner = (f"<div class='in' style='position:relative;background:{d['bg']};padding:{pad};"
                 f"border-radius:{round(fs * d['radius'])}px;border:{max(round(fs * 0.08), 2)}px solid {d['accent']};{shadow}'>"
                 f"{txt}<div style='position:absolute;width:0;height:0;{arrow_css}'></div></div>")
    elif t == "lower_third":
        sub = rich(d.get("subtext", ""), d.get("accent"))
        inner = (f"<div class='in' style='text-align:left;{shadow}'><div style='display:inline-block;background:{d['bg']};"
                 f"padding:{pad};border-left:{round(fs * 0.25)}px solid {d['accent']}'>{txt}</div>"
                 + (f"<br><div style='display:inline-block;margin-top:{round(fs * 0.15)}px;background:{d['accent']};"
                    f"color:{d['bg']};font-size:{round(fs * 0.7)}px;padding:{round(fs * 0.12)}px {round(fs * 0.4)}px'>{sub}</div>" if sub else "")
                 + "</div>")
    elif t == "custom":
        inner = f"<div class='in'>{d.get('html', '')}</div>"
    else:  # title / sticker / number
        inner = f"<div class='in' style='{stroke}{shadow}'>{txt}</div>"
    start, end = float(d["start"]), float(d["end"])
    el = (f"<div id='g{i}' class='clip' data-start='{start}' data-duration='{end - start}' data-track-index='{i}' "
          f"style=\"{base}{d.get('style', '')}\">{inner}</div>")
    # แอนิเมชัน
    js = []
    sel = f"#g{i} .in"
    if d.get("anim_in", "fade") == "typewriter":
        js.append(f"typewriter('{sel}',{start},{min(0.06 * len(d.get('text', '')), (end - start) * 0.6):.2f});")
    elif d.get("anim_in") in IN:
        js.append(f"tl.fromTo('{sel}',{IN[d['anim_in']]},{start});")
    if d.get("loop") in LOOP:
        rep = max(int((end - start - 0.8) / 0.4), 1)
        js.append(f"tl.to('{sel}',{LOOP[d['loop']].replace('R', str(rep))},{start + 0.5});")
    out = OUT.get(d.get("anim_out", "fade"))
    if out:
        js.append(f"tl.to('{sel}',{out},{max(end - 0.3, start + 0.4)});")
    if d.get("js"):
        js.append(d["js"])
    css = d.get("css", "")
    return el, "\n".join(js), css


# แบรนด์ที่โชว์ในหน้าแอป/หน้าต่าง/การ์ดติดตาม: ของลูกค้า (ใส่ใน graphics.json "brand") ไม่มีใช้ Easyedit
DEFAULT_BRAND = {"name": "Easyedit", "handle": "", "logo": ""}


def build(spec, W, H, dur, aspect=None):
    brand = dict(DEFAULT_BRAND, **(spec.get("brand") or {}))
    theme = dict(spec.get("theme") or {}, brand=brand["name"], handle=brand["handle"], logo=brand["logo"])
    els, js, css = [], [], []
    for i, it in enumerate(spec.get("items", [])):
        e, j, c = item_html(i, it, W, H, aspect, theme)
        els.append(e); js.append(j); css.append(c)
    z = spec.get("zoom")  # ย้าย/ขยายกราฟิกทั้งชุดพร้อมกัน เช่น {"y": 0.06} เลื่อนลง 6% ของจอ, {"scale": 1.2, "origin": [0.5, 0]}
    if z:
        ox, oy = z.get("origin", [0.5, 0.0])
        els = [f'<div class="zoomwrap" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px;'
               f'transform:translate({float(z.get("x", 0)) * W:.1f}px,{float(z.get("y", 0)) * H:.1f}px) scale({float(z.get("scale", 1))});'
               f'transform-origin:{ox * W:.1f}px {oy * H:.1f}px">'] + els + ["</div>"]
    return f"""<!doctype html>
<html lang="th"><head><meta charset="UTF-8"/><meta name="viewport" content="width={W}, height={H}"/>
<script src="assets/gsap.min.js"></script>
<style>
{font_faces()}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:{W}px;height:{H}px;overflow:hidden;background:transparent}}
#root{{width:100%;height:100%;position:relative}}
{chr(10).join(css)}
{spec.get('css', '')}
</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}" data-height="{H}">
{chr(10).join(els)}
</div>
<script>
const W={W},H={H};
const tl = gsap.timeline({{ paused: true }});
function typewriter(sel,start,d){{
  const el=document.querySelector(sel); const txt=el.textContent;
  const seg=[...new Intl.Segmenter('th',{{granularity:'grapheme'}}).segment(txt)].map(s=>s.segment);
  el.innerHTML=seg.map(s=>'<span style="opacity:0">'+s+'</span>').join('');
  tl.to(el.children,{{opacity:1,duration:0.01,stagger:d/seg.length}},start);
}}
{chr(10).join(js)}
{spec.get('js', '')}
tl.set({{}},{{}},{dur});
window.__timelines["main"] = tl; tl.seek(0);
</script></body></html>"""


def copy_images(spec, base, assets):
    """รูปที่ลูกค้าแนบ (path ไฟล์ในช่อง image/icon/icons) → copy เข้าโปรเจกต์ แล้วเปลี่ยนเป็น assets/…"""
    n = [0]

    def fix(v):
        if not isinstance(v, str) or v.startswith("assets/"):
            return v
        if v.startswith("logo:"):  # โลโก้แอปในสกิล เช่น "logo:capcut"
            v = os.path.join(LOGO_DIR, v[5:] + ".png")
        p = v if os.path.isabs(v) else os.path.join(base, v)
        if not os.path.isfile(p):
            return v  # ชื่อไอคอนในคลัง หรืออีโมจิ
        n[0] += 1
        name = f"img{n[0]}{os.path.splitext(p)[1].lower() or '.png'}"
        shutil.copy(p, os.path.join(assets, name))
        return "assets/" + name

    if (spec.get("brand") or {}).get("logo"):
        spec["brand"]["logo"] = fix(spec["brand"]["logo"])
    for it in spec.get("items", []):
        for k in ("image", "icon"):
            if k in it:
                it[k] = fix(it[k])
        for k in ("icons", "images"):
            if it.get(k) == "logos:all":  # ทุกโลโก้ในสกิล
                it[k] = ["logo:" + os.path.splitext(f)[0] for f in sorted(os.listdir(LOGO_DIR)) if f.endswith(".png")]
            if isinstance(it.get(k), list):
                it[k] = [fix(v) for v in it[k]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("out")
    ap.add_argument("--size", required=True); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--duration", type=float, required=True)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--aspect", help="เช่น 9:16 ใช้เลือกค่า by_aspect")
    ap.add_argument("--keep", help="เก็บโปรเจกต์ HyperFrames ไว้ที่โฟลเดอร์นี้ (ไว้แก้/ดูโค้ด)")
    a = ap.parse_args()
    W, H = (int(v) for v in a.size.split("x"))
    spec = json.load(open(a.spec))
    proj = a.keep or tempfile.mkdtemp(prefix="easyedit_hf_")
    os.makedirs(os.path.join(proj, "assets"), exist_ok=True)
    os.makedirs(os.path.join(proj, "fonts"), exist_ok=True)
    gsap = next((g for g in GSAP if os.path.exists(g)), None)
    if not gsap:
        sys.exit("ไม่พบ gsap.min.js — รัน setup.sh ก่อน")
    shutil.copy(gsap, os.path.join(proj, "assets", "gsap.min.js"))
    for d in FONT_DIRS:
        for f in glob.glob(os.path.join(d, "*.[ot]tf")):
            shutil.copy(f, os.path.join(proj, "fonts"))
    copy_images(spec, os.path.dirname(os.path.abspath(a.spec)), os.path.join(proj, "assets"))
    open(os.path.join(proj, "index.html"), "w").write(build(spec, W, H, round(a.duration, 3), a.aspect))
    open(os.path.join(proj, "hyperframes.json"), "w").write("{}")
    lint = subprocess.run(["hyperframes", "lint", proj, "--json"], capture_output=True, text=True)
    try:
        if json.loads(lint.stdout or "{}").get("errorCount", 0):
            print(lint.stdout, file=sys.stderr)
    except ValueError:
        pass
    cmd = ["hyperframes", "render", "--format", "webm", "-f", str(a.fps), "-q", "draft" if a.draft else "standard",
           "--quiet", "-o", os.path.abspath(a.out)]
    r = subprocess.run(cmd, cwd=proj, capture_output=True, text=True)
    if r.returncode or not os.path.exists(a.out):
        sys.stderr.write((r.stdout + r.stderr)[-4000:])
        sys.exit("HyperFrames ทำกราฟิกไม่สำเร็จ")
    if not a.keep:
        shutil.rmtree(proj, ignore_errors=True)
    print(a.out)


if __name__ == "__main__":
    main()
