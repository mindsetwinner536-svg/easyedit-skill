"""ชุดเอฟเฟคสตูดิโอ 2 (คลิปเรฟ "20 Video Effects"): แถบหัวข้อซีรีส์, แชต, กรอบภาพ, พาดหัวพายุ,
ฉากสตูดิโอ, หน้าโปรแกรมตัดต่อ, ปกนิตยสาร, กระจกแตก, ช่องมองกล้อง, กรอบมือถือรอบวิดีโอ, การ์ดอัปโหลด

ใช้คู่กับเอฟเฟควิดีโอใน render.py (reframe / zoom_portal / person_outline / dolly / zoom_punch)
ทุกช่องเวลาใช้ "@คำที่พูด" ได้ · ชื่อแบรนด์/@ มาจาก "brand" ของ graphics.json
"""
import html, math

from effects import icon

THEME = {"accent": "#FF3B30", "ink": "#111111", "paper": "#F4F1EA", "dark": "#0E1118", "font": "Kanit"}

TYPES = {"series_header", "chat_window", "frame_escape", "check_pops", "headline_storm", "studio_set",
         "editor_frame", "magazine", "glass_break", "viewfinder", "device_frame", "upload_card", "handle_pill",
         "glass_lens"}
BEHIND = {"frame_escape", "studio_set"}
BOTH = {"headline_storm", "magazine"}


def esc(t):
    return html.escape(str(t)).replace("\n", "<br>")


def fade_out(sel, t):
    return f"tl.to('{sel}',{{opacity:0,duration:0.25}},{t});"


def full(W, H, extra=""):
    return f"position:relative;width:{W}px;height:{H}px;{extra}"


def hole(cw, ch, hx, hy, hw, hh):
    """เจาะช่องสี่เหลี่ยมในการ์ด ให้วิดีโอที่ reframe แล้วโผล่ออกมา (clip-path แบบ evenodd)"""
    # ใช้ " ใน path เพราะ style ของการ์ดครอบด้วย ' อยู่แล้ว
    return (f"clip-path:path(evenodd,\"M0 0 H{cw:.0f} V{ch:.0f} H0 Z M{hx:.0f} {hy:.0f} h{hw:.0f} v{hh:.0f} h{-hw:.0f} Z\");")


def render(i, d, W, H, theme):
    th = dict(THEME); th.update(theme or {}); th.update(d.get("theme") or {})
    u = min(W, H) / 100 * float(d.get("scale", 1))
    t, s, e = d["type"], float(d["start"]), float(d["end"])
    g = f"#g{i}"
    out_t = max(e - 0.25, s + 0.3)
    font = f"font-family:\"{d.get('font', th['font'])}\",\"Kanit\",\"Noto Color Emoji\";color:{th['ink']};"
    js, css = [], ""
    FILL = {"x": 0, "y": 0, "anchor": "fill"}
    half = d.get("_half")

    if t == "series_header":
        # หัวซีรีส์ค้างทั้งคลิป: ชื่อซีรีส์ + ป้ายเลขข้อ/ชื่อหัวข้อที่เปลี่ยนตามคำพูด + แถบความคืบหน้า
        secs = d.get("sections") or []
        n = int(d.get("total", len(secs)) or 1)
        tags = "".join(
            f"<div class='sh sh{k}' style='position:absolute;left:50%;top:{u * 7:.1f}px;opacity:0;"
            f"display:flex;align-items:center;gap:{u * 1:.1f}px;background:#fff;border-radius:{u * 1.2:.1f}px;padding:{u * 0.5:.1f}px {u * 1.6:.1f}px {u * 0.5:.1f}px {u * 0.6:.1f}px;"
            f"font-size:{u * 3:.1f}px;font-weight:700;box-shadow:0 {u * 0.4:.1f}px {u * 1.2:.1f}px rgba(0,0,0,.25);white-space:nowrap'>"
            f"<span style='background:{th['accent']};color:#fff;border-radius:{u * 0.8:.1f}px;padding:0 {u * 0.8:.1f}px'>{int(sc.get('n', k + 1)):02d}</span>"
            f"{esc(sc.get('title', ''))}</div>" for k, sc in enumerate(secs))
        inner = (f"<div class='in' style='{font}position:relative;width:{W * 0.9:.1f}px;height:{u * 13:.1f}px;text-align:center'>"
                 f"<div style='font-size:{u * 2.8:.1f}px;font-weight:700;line-height:1.15;color:#fff;text-shadow:0 1px 4px rgba(0,0,0,.6)'>"
                 f"{esc(d.get('title', ''))}</div>{tags}"
                 f"<div style='position:absolute;left:0;right:0;top:{u * 12:.1f}px;height:{u * 0.4:.1f}px;background:rgba(255,255,255,.35)'>"
                 f"<div class='pg' style='height:100%;background:{th['accent']};transform-origin:left'></div></div></div>")
        js.append(f"tl.set('{g} .pg',{{scaleX:0}},0);")
        js.append(f"tl.set('{g} .sh',{{xPercent:-50}},0);")
        js.append(f"tl.fromTo('{g} .in',{{y:-{u * 4:.1f},opacity:0}},{{y:0,opacity:1,duration:0.4}},{s});")
        for k, sc in enumerate(secs):
            at = sc.get("at")
            if at is None:
                continue
            end = secs[k + 1].get("at") if k + 1 < len(secs) and secs[k + 1].get("at") is not None else e
            js.append(f"tl.fromTo('{g} .sh{k}',{{opacity:0,y:-{u:.1f}}},{{opacity:1,y:0,duration:0.2}},{at});")
            js.append(f"tl.to('{g} .sh{k}',{{opacity:0,duration:0.1}},{max(end - 0.1, at + 0.2)});")
            js.append(f"tl.to('{g} .pg',{{scaleX:{int(sc.get('n', k + 1)) / n:.3f},duration:0.3}},{at});")
        return inner, js, css, {"y": 0.055}

    if t == "chat_window":
        # หน้าแชตเต็มจอ (Chat Takeover): ใช้คู่กับ reframe ที่ย่อวิดีโอเข้าไปเป็นไฟล์แนบในข้อความ
        X, Y, TW, TH = d.get("rect", [0.42, 0.33, 0.48, 0.42])
        inner = (f"<div class='in' style='{full(W, H)}{font}'>"
                 f"<div style='position:absolute;left:{u * 4:.1f}px;top:{H * 0.2:.1f}px;width:{W - u * 8:.1f}px;height:{H * 0.6:.1f}px;"
                 f"background:#fff;border-radius:{u * 3:.1f}px;"
                 + hole(W - u * 8, H * 0.6, X * W - u * 4, Y * H - H * 0.2, TW * W, TH * H) + "'>"
                 f"<div style='padding:{u * 2:.1f}px {u * 3:.1f}px;font-size:{u * 3:.1f}px;font-weight:700;border-bottom:1px solid #eee'>"
                 f"<span style='color:{th['accent']}'>●</span> {esc(d.get('title', th.get('brand', 'Easyedit')))}</div>"
                 f"<div class='msg' style='position:absolute;right:{u * 4:.1f}px;top:{H * 0.06:.1f}px;max-width:55%;background:#f1f1f3;"
                 f"border-radius:{u * 2:.1f}px;padding:{u * 1.6:.1f}px {u * 2:.1f}px;font-size:{u * 2.6:.1f}px;opacity:0'>{esc(d.get('message', ''))}</div>"
                 f"<div style='position:absolute;left:{u * 3:.1f}px;right:{u * 3:.1f}px;bottom:{u * 3:.1f}px;border:1px solid #ddd;border-radius:{u * 3:.1f}px;"
                 f"padding:{u * 1.4:.1f}px {u * 2:.1f}px;font-size:{u * 2.4:.1f}px;color:#aaa'>{esc(d.get('placeholder', 'พิมพ์ข้อความ…'))}</div></div>"
                 f"<div style='position:absolute;left:{X * W:.1f}px;top:{Y * H:.1f}px;width:{TW * W:.1f}px;height:{TH * H:.1f}px;"
                 f"border-radius:{u * 1.6:.1f}px;box-shadow:0 0 0 {u * 0.5:.1f}px #fff,0 {u * 0.6:.1f}px {u * 2:.1f}px rgba(0,0,0,.25)'></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.3}},{s});")
        js.append(f"tl.fromTo('{g} .msg',{{y:{u * 3:.1f},opacity:0}},{{y:0,opacity:1,duration:0.3}},{d.get('message_at', s + 0.3)});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "frame_escape":
        # รอบนอกมืด เหลือกรอบรูปเอียงตรงกลาง คน "หลุดออกจากกรอบ" (ชั้นหลังคน)
        fx, fy, fw, fh = d.get("frame", [0.12, 0.62, 0.76, 0.3])
        rot = d.get("rotate", -6)
        inner = (f"<div class='in' style='{full(W, H)}overflow:hidden'>"
                 f"<div class='fr' style='position:absolute;left:{fx * W:.1f}px;top:{fy * H:.1f}px;width:{fw * W:.1f}px;height:{fh * H:.1f}px;"
                 f"border:{u * 1.6:.1f}px solid #fff;box-shadow:0 0 0 {max(W, H) * 2:.0f}px {d.get('color', th['dark'])}'></div></div>")
        js.append(f"tl.fromTo('{g} .fr',{{rotation:0,scale:1.6}},{{rotation:{rot},scale:1,duration:0.45,ease:'power3.out'}},{s});")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.2}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "check_pops":
        # ป้ายติ๊กถูกเล็กๆ เด้งข้างหัวทีละอัน (Checklist Pop)
        rows = "".join(
            f"<div class='cp cp{k}' style='display:flex;align-items:center;gap:{u:.1f}px;background:#fff;border-radius:{u * 3:.1f}px;"
            f"padding:{u * 0.6:.1f}px {u * 1.8:.1f}px {u * 0.6:.1f}px {u * 0.7:.1f}px;margin-bottom:{u * 1.2:.1f}px;font-size:{u * 2.6:.1f}px;"
            f"font-weight:700;box-shadow:0 {u * 0.4:.1f}px {u * 1.4:.1f}px rgba(0,0,0,.25);opacity:0'>"
            f"<span style='width:{u * 3.2:.1f}px;height:{u * 3.2:.1f}px;border-radius:50%;background:{th['accent']};display:flex;"
            f"align-items:center;justify-content:center'>{icon('check', u * 2, '#fff')}</span>{esc(it.get('text', ''))}</div>"
            for k, it in enumerate(d.get("items") or []))
        inner = f"<div class='in' style='{font}text-align:left'>{rows}</div>"
        for k, it in enumerate(d.get("items") or []):
            at = it.get("at")
            at = s + 0.4 * k if at is None else at
            js.append(f"tl.fromTo('{g} .cp{k}',{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:'back.out(3)'}},{at});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"x": 0.8, "y": 0.4}

    if t == "headline_storm":
        # แถบพาดหัวเอียงพุ่งเข้ามาจากสองข้าง บางแถบอยู่หลังคน บางแถบอยู่หน้าคน
        lines = d.get("lines") or []
        bars = []
        for k, ln in enumerate(lines):
            if half and ((k % 2 == 0) != (half == "back")):
                continue
            y = 0.1 + 0.62 * (k / max(len(lines) - 1, 1))
            rot = [-7, 5, -4, 8, -6, 4, -8, 6][k % 8]
            side = -1 if k % 2 else 1
            tag = ln.get("tag", "BREAKING") if isinstance(ln, dict) else "BREAKING"
            txt = ln.get("text", "") if isinstance(ln, dict) else ln
            at = ln.get("at") if isinstance(ln, dict) else None
            at = s + 0.18 * k if at is None else at
            bars.append(f"<div class='hs hs{k}' style='position:absolute;left:{(0.04 if side > 0 else 0.22) * W:.1f}px;top:{y * H:.1f}px;"
                        f"display:flex;align-items:center;white-space:nowrap;box-shadow:0 {u * 0.5:.1f}px {u * 1.5:.1f}px rgba(0,0,0,.4)'>"
                        f"<span style='background:{th['accent']};color:#fff;font-size:{u * 1.8:.1f}px;font-weight:700;padding:{u * 0.6:.1f}px {u:.1f}px'>{esc(tag)}</span>"
                        f"<span style='background:#fff;color:#111;font-size:{u * 3.2:.1f}px;font-weight:700;padding:{u * 0.3:.1f}px {u * 1.6:.1f}px'>{esc(txt)}</span></div>")
            js.append(f"tl.fromTo('{g} .hs{k}',{{x:{side * -W:.0f},rotation:{rot},opacity:1}},{{x:0,rotation:{rot},duration:0.35,ease:'power3.out'}},{at});")
        inner = f"<div class='in' style='{full(W, H)}{font}'>{''.join(bars)}</div>"
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "studio_set":
        # ฉากสตูดิโอมืด + ไฟซอฟต์บ็อกซ์สองข้าง + ป้าย ON AIR กระพริบ (ชั้นหลังคน)
        sign = d.get("sign", "ON AIR")
        inner = (f"<div class='in' style='{full(W, H)}background:radial-gradient(ellipse at 50% 70%,#1b2433 0%,#06080c 70%);{font}overflow:hidden'>"
                 f"<div class='lt' style='position:absolute;left:-{u * 6:.1f}px;top:{H * 0.08:.1f}px;width:{u * 28:.1f}px;height:{H * 0.22:.1f}px;"
                 f"background:#f6f7fb;transform:perspective(600px) rotateY(35deg);box-shadow:0 0 {u * 12:.1f}px {u * 4:.1f}px rgba(255,255,255,.55)'></div>"
                 f"<div class='lt' style='position:absolute;right:-{u * 6:.1f}px;top:{H * 0.08:.1f}px;width:{u * 28:.1f}px;height:{H * 0.22:.1f}px;"
                 f"background:#f6f7fb;transform:perspective(600px) rotateY(-35deg);box-shadow:0 0 {u * 12:.1f}px {u * 4:.1f}px rgba(255,255,255,.55)'></div>"
                 f"<div class='oa' style='position:absolute;left:50%;top:{H * 0.14:.1f}px;margin-left:-{u * 11:.1f}px;width:{u * 22:.1f}px;text-align:center;"
                 f"background:{th['accent']};color:#fff;font-size:{u * 3.4:.1f}px;font-weight:700;letter-spacing:.15em;border-radius:{u:.1f}px;"
                 f"padding:{u * 0.6:.1f}px 0;box-shadow:0 0 {u * 4:.1f}px {th['accent']}'>{esc(sign)}</div></div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.35}},{s});")
        js.append(f"tl.fromTo('{g} .lt',{{opacity:0}},{{opacity:1,duration:0.08,stagger:0.25}},{s + 0.2});")
        js.append(f"tl.to('{g} .oa',{{opacity:0.45,duration:0.35,yoyo:true,repeat:{max(int((e - s) / 0.35), 1)}}},{s + 0.6});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "editor_frame":
        # หน้าโปรแกรมตัดต่อรอบวิดีโอที่ reframe แล้ว: แทร็กไทม์ไลน์ + หัวอ่านวิ่ง (B-roll Overlay)
        X, Y, TW, TH = d.get("rect", [0.08, 0.2, 0.84, 0.36])
        ty = (Y + TH) * H + u * 3
        tracks = "".join(
            f"<div style='display:flex;gap:{u * 0.5:.1f}px;margin-bottom:{u * 0.8:.1f}px;height:{u * 3:.1f}px'>" +
            "".join(f"<i style='display:block;flex:{w};background:{c};border-radius:{u * 0.5:.1f}px'></i>" for w, c in row) + "</div>"
            for row in ([(3, "#E8743B"), (2, "#E8743B"), (4, "#E8743B")], [(5, "#5b8def"), (4, "#5b8def")], [(2, "#666"), (1, "#666"), (3, "#666"), (2, "#666")]))
        inner = (f"<div class='in' style='{full(W, H)}{font}'>"
                 f"<div style='position:absolute;left:{X * W - u * 2:.1f}px;top:{Y * H - u * 5:.1f}px;width:{TW * W + u * 4:.1f}px;"
                 f"height:{(ty - Y * H) + u * 18:.1f}px;background:#1d1f24;border-radius:{u * 2:.1f}px;"
                 + hole(TW * W + u * 4, (ty - Y * H) + u * 18, u * 2, u * 5, TW * W, TH * H) + "'>"
                 f"<div style='padding:{u * 1.2:.1f}px {u * 2:.1f}px;color:#999;font-size:{u * 2:.1f}px'>● ● ● &nbsp; {esc(d.get('title', th.get('brand', 'Easyedit')))}</div></div>"
                 f"<div style='position:absolute;left:{X * W:.1f}px;top:{ty:.1f}px;width:{TW * W:.1f}px'>{tracks}"
                 f"<i class='ph' style='position:absolute;left:0;top:-{u:.1f}px;width:{u * 0.4:.1f}px;height:{u * 12:.1f}px;background:#fff;display:block'></i></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.3}},{s});")
        js.append(f"tl.fromTo('{g} .ph',{{x:0}},{{x:{TW * W:.1f},duration:{max(e - s - 0.3, 0.5):.2f},ease:'none'}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "magazine":
        # ปกนิตยสาร: ชื่อหัวใหญ่อยู่หลังคน (ครึ่งหลัง) + พาดหัวรอง บาร์โค้ด ป้ายวงกลม อยู่หน้าคน (ครึ่งหน้า)
        name = d.get("masthead") or th.get("brand", "Easyedit")
        if half == "back":
            inner = (f"<div class='in' style='{full(W, H)}background:{d.get('bg', th['paper'])};{font}overflow:hidden'>"
                     f"<div style='position:absolute;left:0;right:0;top:{H * 0.06:.1f}px;text-align:center;font-size:{u * d.get('masthead_size', 19):.1f}px;"
                     f"font-weight:800;color:{th['accent']};letter-spacing:-.02em;line-height:1'>{esc(name)}</div></div>")
            js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.3}},{s});")
        else:
            lines = "".join(f"<div style='font-size:{u * 3.2:.1f}px;font-weight:800;line-height:1.05;margin-bottom:{u * 1.4:.1f}px'>{esc(x)}</div>"
                            for x in d.get("lines") or [])
            badge = (f"<div class='mb' style='position:absolute;right:{u * 4:.1f}px;bottom:{H * 0.2:.1f}px;width:{u * 14:.1f}px;height:{u * 14:.1f}px;"
                     f"border-radius:50%;background:{th['accent']};color:#fff;display:flex;align-items:center;justify-content:center;"
                     f"font-size:{u * 4.4:.1f}px;font-weight:800;transform:rotate(-12deg)'>{esc(d['badge'])}</div>") if d.get("badge") else ""
            bars = "".join(f"<i style='display:inline-block;width:{u * (0.25 + (k * 7 % 3) * 0.25):.1f}px;height:{u * 7:.1f}px;background:#111;margin-right:{u * 0.25:.1f}px'></i>"
                           for k in range(26))
            inner = (f"<div class='in' style='{full(W, H)}{font}'>"
                     f"<div style='position:absolute;right:{u * 4:.1f}px;top:{H * 0.2:.1f}px;width:{u * 26:.1f}px;text-align:right'>{lines}</div>{badge}"
                     f"<div style='position:absolute;left:{u * 4:.1f}px;bottom:{H * 0.18:.1f}px;background:#fff;padding:{u * 0.8:.1f}px'>{bars}</div></div>")
            js.append(f"tl.fromTo('{g} .in',{{opacity:0,y:{u * 3:.1f}}},{{opacity:1,y:0,duration:0.35}},{s + 0.2});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "glass_break":
        # กระจกแตก: เส้นร้าวแผ่จากจุดกระทบ + แฟลชสั้นๆ (ชั้นหน้าคน)
        cx, cy = d.get("cx", 0.5) * W, d.get("cy", 0.42) * H
        paths = []
        for k in range(14):
            a = 2 * math.pi * k / 14 + (k % 3) * 0.13
            r1 = max(W, H) * (0.5 + (k * 37 % 10) / 20)
            mx, my = cx + math.cos(a + 0.12) * r1 * 0.45, cy + math.sin(a + 0.12) * r1 * 0.45
            ex, ey = cx + math.cos(a) * r1, cy + math.sin(a) * r1
            paths.append(f"M{cx:.0f} {cy:.0f} L{mx:.0f} {my:.0f} L{ex:.0f} {ey:.0f}")
        for ring in (0.12, 0.25):
            pts = [(cx + math.cos(2 * math.pi * k / 9) * max(W, H) * ring * (0.8 + (k % 3) * 0.15),
                    cy + math.sin(2 * math.pi * k / 9) * max(W, H) * ring * (0.8 + (k % 3) * 0.15)) for k in range(10)]
            paths.append("M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in pts))
        svg = "".join(f"<path class='ck' d='{p}' fill='none' stroke='#fff' stroke-width='{u * 0.35:.1f}' "
                      f"stroke-dasharray='3000' stroke-dashoffset='3000' opacity='.9'/>" for p in paths)
        inner = (f"<div class='in' style='{full(W, H)}'><svg width='{W}' height='{H}' style='position:absolute;left:0;top:0;"
                 f"filter:drop-shadow(0 0 {u * 0.6:.1f}px rgba(120,180,255,.9))'>{svg}</svg>"
                 f"<div class='fl' style='position:absolute;inset:0;background:#fff;opacity:0'></div></div>")
        js.append(f"tl.to('{g} .fl',{{opacity:0.8,duration:0.05}},{s});")
        js.append(f"tl.to('{g} .fl',{{opacity:0,duration:0.3}},{s + 0.05});")
        js.append(f"tl.to('{g} .ck',{{strokeDashoffset:0,duration:0.35,stagger:0.015,ease:'power2.out'}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "viewfinder":
        # ช่องมองกล้อง: มุมกรอบ + REC กระพริบ + ตัวเลขซูม (ใช้คู่กับ zoom_punch)
        c = u * 9
        corner = lambda pos: (f"<i style='position:absolute;{pos};width:{c:.1f}px;height:{c:.1f}px;display:block'></i>")
        bw = f"{u * 0.6:.1f}px solid #fff"
        inner = (f"<div class='in' style='{full(W, H)}{font}color:#fff'>"
                 + corner(f"left:{u * 4:.1f}px;top:{H * 0.12:.1f}px;border-left:{bw};border-top:{bw}")
                 + corner(f"right:{u * 4:.1f}px;top:{H * 0.12:.1f}px;border-right:{bw};border-top:{bw}")
                 + corner(f"left:{u * 4:.1f}px;bottom:{H * 0.12:.1f}px;border-left:{bw};border-bottom:{bw}")
                 + corner(f"right:{u * 4:.1f}px;bottom:{H * 0.12:.1f}px;border-right:{bw};border-bottom:{bw}")
                 + f"<div style='position:absolute;left:{u * 7:.1f}px;top:{H * 0.12 + u * 2:.1f}px;font-size:{u * 2.8:.1f}px;font-weight:700'>"
                 f"<span class='rd' style='color:{th['accent']}'>●</span> REC</div>"
                 f"<div style='position:absolute;left:50%;top:{H * 0.12 + u * 1.6:.1f}px;transform:translateX(-50%);background:rgba(0,0,0,.45);"
                 f"border-radius:{u * 2:.1f}px;padding:{u * 0.4:.1f}px {u * 2:.1f}px;font-size:{u * 2.8:.1f}px;font-weight:700'>"
                 f"{esc(d.get('zoom_text', '2.6×'))}</div></div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0,scale:1.08}},{{opacity:1,scale:1,duration:0.3}},{s});")
        js.append(f"tl.to('{g} .rd',{{opacity:0.2,duration:0.4,yoyo:true,repeat:{max(int((e - s) / 0.4), 1)}}},{s + 0.3});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "device_frame":
        # กรอบมือถือรอบวิดีโอที่ reframe แล้ว (Phone Mockup แบบมีวิดีโอในจอ)
        X, Y, TW, TH = d.get("rect", [0.25, 0.2, 0.5, 0.56])
        b = u * 2.2
        inner = (f"<div class='in' style='{full(W, H)}'>"
                 f"<div style='position:absolute;left:{X * W - b:.1f}px;top:{Y * H - b:.1f}px;width:{TW * W + 2 * b:.1f}px;height:{TH * H + 2 * b:.1f}px;"
                 f"border:{b:.1f}px solid #1c1c1e;border-radius:{u * 7:.1f}px;box-shadow:0 0 0 {u * 0.4:.1f}px #3a3a3c,0 {u:.1f}px {u * 5:.1f}px rgba(0,0,0,.6)'>"
                 f"<i style='position:absolute;left:50%;top:{u * 1.2:.1f}px;margin-left:-{u * 6:.1f}px;width:{u * 12:.1f}px;height:{u * 3:.1f}px;"
                 f"border-radius:{u * 2:.1f}px;background:#000;display:block'></i></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.35}},{s + 0.1});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "upload_card":
        # การ์ดเครื่องมือ: ชื่อ + แท็กความสามารถ → ช่องวางไฟล์ → ไฟล์หล่นลง → ช่องพิมพ์คำสั่ง
        tags = "".join(f"<span class='tg' style='display:inline-block;margin:{u * 0.4:.1f}px;font-size:{u * 2:.1f}px;color:#bbb;"
                       f"letter-spacing:.12em;opacity:0'>{esc(x)}</span>" for x in d.get("tags") or [])
        inner = (f"<div class='in' style='{font}width:{u * 76:.1f}px;background:#141821;border:1px solid #2a3140;border-radius:{u * 2.6:.1f}px;"
                 f"padding:{u * 3:.1f}px;color:#fff;text-align:left;box-shadow:0 {u:.1f}px {u * 6:.1f}px rgba(0,0,0,.5)'>"
                 f"<div style='display:flex;align-items:center;gap:{u * 1.4:.1f}px'>"
                 f"<span style='width:{u * 6:.1f}px;height:{u * 6:.1f}px;border-radius:{u * 1.4:.1f}px;background:{th['accent']};display:flex;"
                 f"align-items:center;justify-content:center'>{icon('sparkles', u * 3.6, '#fff')}</span>"
                 f"<span style='font-size:{u * 3.6:.1f}px;font-weight:700'>{esc(d.get('title', th.get('brand', 'Easyedit')))}</span></div>"
                 f"<div style='margin-top:{u * 2:.1f}px'>{tags}</div>"
                 f"<div class='dz' style='margin-top:{u * 2.4:.1f}px;border:{u * 0.3:.1f}px dashed #4a5366;border-radius:{u * 2:.1f}px;height:{u * 20:.1f}px;"
                 f"display:flex;align-items:center;justify-content:center;flex-direction:column;color:#8a93a6;font-size:{u * 2.4:.1f}px;position:relative'>"
                 f"{icon('upload', u * 4, '#8a93a6')}<span>{esc(d.get('drop_text', 'วางคลิปดิบที่นี่'))}</span>"
                 f"<div class='fp' style='position:absolute;display:flex;align-items:center;gap:{u:.1f}px;background:#fff;color:#111;"
                 f"border-radius:{u * 1.4:.1f}px;padding:{u * 1:.1f}px {u * 2:.1f}px;font-size:{u * 2.6:.1f}px;font-weight:700;opacity:0'>"
                 f"{icon('video', u * 3, th['accent'])}{esc(d.get('file', 'raw-video.mp4'))}</div></div>"
                 f"<div class='pr' style='margin-top:{u * 2.4:.1f}px;background:#fff;color:#111;border-radius:{u * 4:.1f}px;padding:{u * 1.2:.1f}px {u * 2.4:.1f}px;"
                 f"font-size:{u * 2.8:.1f}px;display:flex;justify-content:space-between;opacity:0'>"
                 f"<span>{esc(d.get('prompt', 'ตัดคลิปนี้ให้หน่อย'))}</span><span style='color:{th['accent']}'>➤</span></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{y:{u * 6:.1f},opacity:0}},{{y:0,opacity:1,duration:0.4,ease:'power3.out'}},{s});")
        js.append(f"tl.to('{g} .tg',{{opacity:1,duration:0.15,stagger:0.12}},{s + 0.3});")
        js.append(f"tl.fromTo('{g} .fp',{{y:-{u * 14:.1f},opacity:0}},{{y:0,opacity:1,duration:0.5,ease:'bounce.out'}},{d.get('file_at', s + 1.2)});")
        js.append(f"tl.fromTo('{g} .pr',{{y:{u * 2:.1f},opacity:0}},{{y:0,opacity:1,duration:0.3}},{d.get('prompt_at', s + 2.0)});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.48}

    if t == "handle_pill":
        # ป้ายโปรไฟล์ @ ของแบรนด์ (ท้ายคลิป)
        logo = th.get("logo")
        av = (f"<img src='{logo}' style='width:{u * 5:.1f}px;height:{u * 5:.1f}px;border-radius:50%;object-fit:cover'>" if logo else
              f"<span style='width:{u * 5:.1f}px;height:{u * 5:.1f}px;border-radius:50%;background:{th['accent']};display:flex;"
              f"align-items:center;justify-content:center'>{icon('user', u * 3, '#fff')}</span>")
        inner = (f"<div class='in' style='{font}display:flex;align-items:center;gap:{u * 1.4:.1f}px;background:rgba(20,20,22,.92);color:#fff;"
                 f"border-radius:{u * 5:.1f}px;padding:{u * 0.8:.1f}px {u * 3:.1f}px {u * 0.8:.1f}px {u * 0.8:.1f}px'>{av}"
                 f"<div><div style='font-size:{u * 2.8:.1f}px;font-weight:700'>{esc(d.get('handle', th.get('handle') or th.get('brand', '')))}</div>"
                 f"<div style='font-size:{u * 2:.1f}px;color:#aaa'>{esc(d.get('subtext', ''))}</div></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{scale:0.6,opacity:0}},{{scale:1,opacity:1,duration:0.35,ease:'back.out(2)'}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.07}

    if t == "glass_lens":
        # วงกลมกระจก (ใกล้เคียง Liquid Glass): ขอบเงา + ไฮไลต์ ใช้คู่กับ video fx "lens_blur" ตำแหน่งเดียวกัน
        cx, cy, r = d.get("cx", 0.5) * W, d.get("cy", 0.38) * H, d.get("r", 0.22) * W
        inner = (f"<div class='in' style='{full(W, H)}'><div class='gl' style='position:absolute;left:{cx - r:.1f}px;top:{cy - r:.1f}px;"
                 f"width:{2 * r:.1f}px;height:{2 * r:.1f}px;border-radius:50%;border:{u * 0.6:.1f}px solid rgba(255,255,255,.75);"
                 f"box-shadow:inset 0 {u * 2:.1f}px {u * 4:.1f}px rgba(255,255,255,.45),inset 0 -{u * 2:.1f}px {u * 4:.1f}px rgba(0,0,0,.25),"
                 f"0 {u:.1f}px {u * 4:.1f}px rgba(0,0,0,.3);background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.35),rgba(255,255,255,0) 45%)'></div></div>")
        js.append(f"tl.fromTo('{g} .gl',{{scale:0.2,opacity:0}},{{scale:1,opacity:1,duration:0.45,ease:'back.out(1.6)'}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    raise ValueError(f"ไม่รู้จักเอฟเฟค {t}")
