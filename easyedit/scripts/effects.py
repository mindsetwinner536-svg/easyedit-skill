"""คลังเอฟเฟคสไตล์ "UI ลอย" สำหรับ graphics.py (ไอคอนเด้ง หน้าต่างโปรแกรม การ์ดกำลังฟัง แฟลช)

ทุกเอฟเฟคคืนค่า (html ข้างใน .clip, js ที่ใช้ tl, css) ตำแหน่ง x/y = จุดกึ่งกลาง (0–1)
ขนาดอ้างอิงความกว้างจอ (u = 1% ของด้านสั้น) จึงพอดีทุกขนาดภาพ
สี/ฟอนต์มาจาก theme ของ graphics.json — ค่าเริ่มต้นธีมฟ้าเข้ม
รูปที่ลูกค้าแนบ (โลโก้/ไอคอนแอป) ใส่เป็น path ไฟล์ได้ทุกช่องที่รับ icon/image
"""
import html, os

HERE = os.path.dirname(os.path.abspath(__file__))
ICON_DIR = os.path.join(HERE, "..", "icons")

THEME = {"accent": "#3DA5FF", "accent2": "#7CC4FF", "card": "rgba(12,20,44,0.88)", "text": "#FFFFFF",
         "muted": "rgba(255,255,255,0.62)", "danger": "#FF3B5C", "ok": "#2BD67B", "font": "Kanit"}

TYPES = {"icons_pop", "app_window", "listening", "flash"}


def esc(t):
    return html.escape(str(t)).replace("\n", "<br>")


def icon(spec, size, color):
    """ชื่อไอคอน (ในโฟลเดอร์ icons/) → SVG, path รูป → <img>, อื่นๆ → ตัวอักษร/อีโมจิ"""
    if not spec:
        return ""
    if str(spec).startswith("assets/"):
        return f"<img src='{spec}' style='width:{size}px;height:{size}px;object-fit:contain;border-radius:{size * 0.22}px'>"
    f = os.path.join(ICON_DIR, f"{spec}.svg")
    if os.path.exists(f):
        svg = open(f).read()
        svg = svg.replace('width="24"', f'width="{size}"').replace('height="24"', f'height="{size}"')
        return svg.replace('stroke="currentColor"', f'stroke="{color}"')
    return f"<span style='font-size:{size * 0.9}px;line-height:1'>{esc(spec)}</span>"


def glass(th, u, extra=""):
    return (f"background:{th['card']};border:{max(u * 0.18, 1):.1f}px solid rgba(140,190,255,0.28);"
            f"border-radius:{u * 2.4:.1f}px;box-shadow:0 {u * 0.8:.1f}px {u * 3:.1f}px rgba(0,0,0,.45),"
            f"0 0 {u * 2.5:.1f}px rgba(61,165,255,.25);backdrop-filter:blur(6px);{extra}")


def tile(th, u, ic, s=9.0):
    return (f"<div style='width:{u * s:.1f}px;height:{u * s:.1f}px;border-radius:{u * s * 0.26:.1f}px;flex:none;"
            f"background:linear-gradient(135deg,{th['accent2']},{th['accent']});display:flex;align-items:center;"
            f"justify-content:center;box-shadow:0 0 {u * 2:.1f}px {th['accent']}88'>{icon(ic, u * s * 0.55, '#fff')}</div>")


def pop_in(sel, t, scale=0.6):
    return (f"tl.fromTo('{sel}',{{scale:{scale},opacity:0,filter:'blur(8px)'}},"
            f"{{scale:1,opacity:1,filter:'blur(0px)',duration:0.38,ease:'back.out(1.8)'}},{t});")


def fade_out(sel, t):
    return f"tl.to('{sel}',{{opacity:0,scale:0.92,duration:0.25,ease:'power2.in'}},{t});"


def render(i, d, W, H, theme):
    th = dict(THEME); th.update(theme or {}); th.update(d.get("theme") or {})
    # หน่วยขนาด: ค่าเริ่มต้นให้การ์ดกว้างราวครึ่งจอแบบในรีล ปรับทั้งชิ้นได้ด้วย "scale"
    u = min(W, H) / 100 * 1.6 * float(d.get("scale", 1))
    t, s, e = d["type"], float(d["start"]), float(d["end"])
    g = f"#g{i}"
    out_t = max(e - 0.3, s + 0.4)
    js, css = [], ""
    # ใช้ " ในชื่อฟอนต์เท่านั้น — html ข้างในใช้ style='...' ถ้ามี ' จะตัด style ขาดกลางคัน
    font = f"font-family:\"{d.get('font', th['font'])}\",\"Kanit\",\"Noto Color Emoji\";color:{th['text']};"

    if t == "icons_pop":
        # ไอคอนเด้งเรียงทีละตัว (+ ขีดฆ่าด้วยวงแดงที่เวลา cross_at)
        icons = d.get("icons") or ["film", "scissors", "sparkles", "bot"]
        sz = u * d.get("icon_size", 7.5)
        r = sz * 0.62
        items = []
        for k, ic in enumerate(icons):
            bg = "transparent" if str(ic).startswith("assets/") else "#fff"
            col = d.get("icon_color", "#1b2b4a")
            items.append(
                f"<div class='ic' style='position:relative;width:{sz:.1f}px;height:{sz:.1f}px;border-radius:{sz * 0.24:.1f}px;"
                f"background:{bg};display:flex;align-items:center;justify-content:center;box-shadow:0 {u * 0.6:.1f}px {u * 2:.1f}px rgba(0,0,0,.4)'>"
                f"{icon(ic, sz * (1 if bg == 'transparent' else 0.58), col)}"
                f"<svg class='x' viewBox='0 0 100 100' style='position:absolute;inset:-12%;width:124%;height:124%;overflow:visible'>"
                f"<circle cx='50' cy='50' r='44' fill='rgba(255,59,92,.25)' stroke='{th['danger']}' stroke-width='7' "
                f"stroke-dasharray='277' stroke-dashoffset='277'/><path d='M28 28 L72 72' stroke='{th['danger']}' "
                f"stroke-width='8' stroke-linecap='round' stroke-dasharray='63' stroke-dashoffset='63'/></svg></div>")
        inner = f"<div class='in' style='display:flex;gap:{u * 2.4:.1f}px'>{''.join(items)}</div>"
        js.append(f"tl.fromTo('{g} .ic',{{scale:0,rotation:-20}},{{scale:1,rotation:0,duration:0.35,ease:'back.out(2.5)',stagger:0.12}},{s});")
        if d.get("cross_at") is not None:
            ca = float(d["cross_at"])
            js.append(f"tl.to('{g} .x circle',{{strokeDashoffset:0,duration:0.3,stagger:0.1}},{ca});")
            js.append(f"tl.to('{g} .x path',{{strokeDashoffset:0,duration:0.18,stagger:0.1}},{ca + 0.2});")
            js.append(f"tl.to('{g} .ic',{{filter:'grayscale(1) brightness(.6)',duration:0.2,stagger:0.1}},{ca + 0.15});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.2}

    if t == "app_window":
        # หน้าต่างโปรแกรมลอย + แถบความคืบหน้าวิ่ง
        pct = int(d.get("progress", 87))
        inner = (f"<div class='in' style='{glass(th, u, 'background:rgba(245,248,255,.96);')}color:#14213d;"
                 f"font-family:\"{th['font']}\",\"Kanit\";width:{u * d.get('width', 32):.1f}px;overflow:hidden;text-align:left'>"
                 f"<div style='display:flex;align-items:center;gap:{u * 0.8:.1f}px;padding:{u * 1.2:.1f}px {u * 1.6:.1f}px;"
                 f"background:#e8eefb;font-size:{u * 2.4:.1f}px'>" +
                 "".join(f"<i style='width:{u * 1.3:.1f}px;height:{u * 1.3:.1f}px;border-radius:50%;background:{c};display:block'></i>"
                         for c in ("#ff5f57", "#febc2e", "#28c840")) +
                 f"<span style='margin-left:{u:.1f}px;opacity:.7'>{esc(d.get('title', th.get('brand', '')))}</span></div>"
                 f"<div style='padding:{u * 2:.1f}px'><div style='display:flex;align-items:center;gap:{u * 1.5:.1f}px'>"
                 f"{tile(th, u, d.get('icon', 'download'), 6)}<div style='flex:1'>"
                 f"<div style='font-size:{u * 2.8:.1f}px;font-weight:700'>{esc(d.get('text', 'Exporting...'))} <span class='pc'>{pct}%</span></div>"
                 f"<div style='height:{u * 1.2:.1f}px;border-radius:{u:.1f}px;background:#d7def0;margin-top:{u * 0.8:.1f}px;overflow:hidden'>"
                 f"<div class='bar' style='height:100%;width:{pct}%;background:linear-gradient(90deg,{th['accent2']},{th['accent']});"
                 f"transform-origin:left'></div></div></div></div></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{y:H*0.04,opacity:0,rotation:-4}},{{y:0,opacity:1,rotation:d_rot,duration:0.4,ease:'power3.out'}},{s});"
                  .replace("d_rot", str(d.get("rotate", -2))))
        js.append(f"tl.fromTo('{g} .bar',{{scaleX:0}},{{scaleX:1,duration:{max(min(e - s - 0.8, 2.5), 0.5):.2f},ease:'power1.inOut'}},{s + 0.3});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.2}

    if t == "listening":
        # การ์ด "กำลังฟัง..." + ไมค์เต้น + คลื่นเสียง
        bars = "".join(f"<i class='wb' style='width:{u * 0.55:.1f}px;height:{u * 4:.1f}px;border-radius:{u * 0.3:.1f}px;"
                       f"background:{th['accent2']};display:block'></i>" for _ in range(22))
        inner = (f"<div class='in' style='{glass(th, u)}{font}display:flex;align-items:center;gap:{u * 2.4:.1f}px;"
                 f"padding:{u * 2.2:.1f}px {u * 3.4:.1f}px'>"
                 f"<div class='mic' style='width:{u * 8:.1f}px;height:{u * 8:.1f}px;border-radius:50%;flex:none;"
                 f"background:{th['accent']};display:flex;align-items:center;justify-content:center;"
                 f"box-shadow:0 0 0 {u:.1f}px {th['accent']}55'>{icon(d.get('icon', 'mic'), u * 4.4, '#fff')}</div>"
                 f"<div style='text-align:left'><div style='font-size:{u * 2.4:.1f}px;color:{th['accent2']};letter-spacing:.15em'>"
                 f"{esc(d.get('label', ''))}</div><div style='font-size:{u * 3.6:.1f}px;font-weight:700'>{esc(d.get('text', 'กำลังฟัง...'))}</div>"
                 f"<div style='display:flex;align-items:center;gap:{u * 0.45:.1f}px;height:{u * 4:.1f}px;margin-top:{u * 0.4:.1f}px'>{bars}</div></div></div>")
        js.append(pop_in(f"{g} .in", s))
        rep = max(int((e - s) / 0.22), 2)
        js.append(f"tl.set('{g} .wb',{{scaleY:0.3}},0);")
        js.append(f"tl.to('{g} .wb',{{scaleY:(k)=>0.35+((k*37)%11)/16,duration:0.22,yoyo:true,repeat:{rep},"
                  f"stagger:{{each:0.03,from:'center'}},ease:'sine.inOut'}},{s + 0.2});")
        js.append(f"tl.to('{g} .mic',{{scale:1.1,duration:0.4,yoyo:true,repeat:{max(int((e - s) / 0.4), 1)}}},{s + 0.3});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.14}

    if t == "flash":
        # แฟลชสว่างเต็มจอ (ใช้เปลี่ยนช่วง/เน้นจังหวะ) start/end สั้นๆ ~0.4 วิ
        col = d.get("color", "#FFFFFF")
        inner = f"<div class='in' style='width:{W}px;height:{H}px;background:{col};opacity:0'></div>"
        js.append(f"tl.to('{g} .in',{{opacity:{d.get('strength', 0.85)},duration:0.08}},{s});")
        js.append(f"tl.to('{g} .in',{{opacity:0,duration:{max(e - s - 0.1, 0.15):.2f},ease:'power2.out'}},{s + 0.08});")
        return inner, js, css, {"x": 0, "y": 0, "anchor": "fill"}

    raise ValueError(f"ไม่รู้จักเอฟเฟค {t}")
