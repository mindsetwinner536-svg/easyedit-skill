"""ชุดเอฟเฟคสไตล์ "สตูดิโอ" (คลิปเรฟ 10 Effects): ของรอบตัวคน/หลังคน/UI แอป

ชิ้นที่อยู่ "หลังคน" ต้องใช้ระบบแยกคน (render.py ทำให้เองเมื่อมีชิ้นในชั้น behind)
ค่าเริ่มต้นชั้น: orbit = ทั้งสองชั้น (ครึ่งหลัง/ครึ่งหน้า) · thumb_wall, app_ui, headline_wall,
chart_grow, backdrop = หลังคน · ที่เหลือ = หน้าคน — เปลี่ยนได้ด้วย "layer"
ทุกช่องเวลาใช้ "@คำที่พูด" ได้ (anchors.py) · รูปใช้ path ไฟล์ หรือ "images": "auto" (ภาพจากคลิปเอง)
"""
import html, math

from effects import icon

THEME = {"accent": "#E0704A", "ink": "#1A1A1A", "paper": "#F4F1EA", "card": "#FFFFFF", "dark": "#141414",
         "glass": "rgba(28,28,30,0.82)", "muted": "#8C877F", "ok": "#2BB673", "font": "Kanit"}

TYPES = {"orbit", "thumb_wall", "app_ui", "headline_wall", "chart_grow", "backdrop", "phone_mockup",
         "task_list", "app_frame", "timer_pill", "bold_label", "follow_card"}


def esc(t):
    return html.escape(str(t)).replace("\n", "<br>")


def rich(t, accent):
    parts = str(t).split("*")
    return "".join(esc(p) if i % 2 == 0 else f"<span style='color:{accent}'>{esc(p)}</span>" for i, p in enumerate(parts))


def thumb(src, w, h, u, label=None, views=None, radius=1.6):
    img = (f"<img src='{src}' style='width:100%;height:100%;object-fit:cover;display:block'>" if src else
           f"<div style='width:100%;height:100%;background:linear-gradient(160deg,#5b5b66,#2a2a30)'></div>")
    lab = (f"<span style='position:absolute;left:{u * 0.8:.1f}px;top:{u * 0.8:.1f}px;background:rgba(0,0,0,.6);color:#fff;"
           f"font-size:{u * 1.8:.1f}px;padding:{u * 0.2:.1f}px {u * 0.7:.1f}px;border-radius:{u * 0.8:.1f}px'>{esc(label)}</span>") if label else ""
    vw = (f"<span style='position:absolute;left:{u * 0.8:.1f}px;bottom:{u * 0.6:.1f}px;color:#fff;font-size:{u * 2:.1f}px;"
          f"font-weight:700;text-shadow:0 1px 3px rgba(0,0,0,.8)'>▶ {esc(views)}</span>") if views else ""
    return (f"<div style='position:relative;width:{w:.1f}px;height:{h:.1f}px;border-radius:{u * radius:.1f}px;overflow:hidden;"
            f"border:{u * 0.35:.1f}px solid rgba(255,255,255,.85);box-shadow:0 {u * 0.6:.1f}px {u * 2:.1f}px rgba(0,0,0,.35)'>"
            f"{img}{lab}{vw}</div>")


def tile(src, size, u, bg="#FFFFFF"):
    """ไอคอนแอป/โลโก้: สี่เหลี่ยมมุมมน รูปอยู่ตรงกลางไม่โดนครอป (ใช้แทนปกคลิปเมื่อ "style": "logos")
    src เป็นชื่อไอคอนในคลังก็ได้ (เช่น "mic", "scissors") จะวาดเป็นไอคอนเส้น"""
    body = (f"<img src='{src}' style='width:84%;height:84%;object-fit:contain;display:block'>"
            if "/" in str(src) else icon(src, size * 0.55, "#1b2b4a"))
    return (f"<div style='width:{size:.1f}px;height:{size:.1f}px;border-radius:{size * 0.23:.1f}px;background:{bg};"
            f"display:flex;align-items:center;justify-content:center;overflow:hidden;"
            f"box-shadow:0 {u * 0.6:.1f}px {u * 2.2:.1f}px rgba(0,0,0,.28)'>{body}</div>")


def fade_out(sel, t):
    return f"tl.to('{sel}',{{opacity:0,duration:0.25}},{t});"


def full(W, H, extra=""):
    return f"position:relative;width:{W}px;height:{H}px;{extra}"


def render(i, d, W, H, theme):
    th = dict(THEME); th.update(theme or {}); th.update(d.get("theme") or {})
    u = min(W, H) / 100 * float(d.get("scale", 1))
    t, s, e = d["type"], float(d["start"]), float(d["end"])
    g = f"#g{i}"
    out_t = max(e - 0.3, s + 0.3)
    font = f"font-family:\"{d.get('font', th['font'])}\",\"Kanit\",\"Noto Color Emoji\";color:{th['ink']};"
    js, css = [], ""
    imgs = d.get("images") if isinstance(d.get("images"), list) else []  # "auto:N" ที่ยังไม่ถูกแทน = ไม่มีรูป
    FILL = {"x": 0, "y": 0, "anchor": "fill"}

    if t == "orbit":
        # การ์ดหมุนวนรอบตัวคน: ครึ่งหลังอยู่หลังคน ครึ่งหน้าอยู่หน้าคน (render.py แยกชั้นให้)
        n = int(d.get("count", max(len(imgs), 6)))
        cx, cy = d.get("cx", 0.5) * W, d.get("cy", 0.55) * H
        rx, ry = d.get("rx", 0.42) * W, d.get("ry", 0.06) * H
        logos = d.get("style") == "logos" and imgs
        cw = u * d.get("card", 16 if logos else 18); chh = cw if logos else cw * 1.6
        turns = float(d.get("turns", 0.6))
        half = d.get("_half", "front")
        steps = 48
        cards = []
        for k in range(n):
            cards.append(f"<div class='oc oc{k}' style='position:absolute;left:0;top:0;opacity:0'>"
                         f"{tile(imgs[k % len(imgs)], cw, u, d.get('tile_bg', '#FFFFFF')) if logos else thumb(imgs[k % len(imgs)] if imgs else None, cw, chh, u, f'{k + 1:02d}/{n:02d}')}</div>")
            kf = []
            for j in range(steps + 1):
                a = 2 * math.pi * (k / n + turns * j / steps)
                depth = math.sin(a)  # >0 = ด้านหน้า
                sc = 0.72 + 0.28 * (depth + 1) / 2
                vis = 1 if (depth >= 0) == (half == "front") else 0
                kf.append(f"{{x:{cx + rx * math.cos(a) - cw / 2:.1f},y:{cy + ry * depth - chh / 2:.1f},scale:{sc:.3f},"
                          f"opacity:{vis},duration:{(e - s) / steps:.3f}}}")
            js.append(f"tl.set('{g} .oc{k}',{{x:{cx - cw / 2:.1f},y:{cy - chh / 2:.1f},scale:0.4}},{s});")
            js.append(f"tl.to('{g} .oc{k}',{{keyframes:[{','.join(kf)}],ease:'none'}},{s});")
        inner = f"<div class='in' style='{full(W, H)}'>{''.join(cards)}</div>"
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "thumb_wall":
        # กำแพงปกคลิป + ยอดวิว อยู่หลังคน (พื้นที่ด้านบนของจอ)
        cols, rows = int(d.get("cols", 3)), int(d.get("rows", 2))
        # ยอดวิว: ของจริงที่ลูกค้าบอก ถ้ายังไม่บอกใช้ตัวเลขสมมติไว้ก่อน ("views": [] = ไม่แสดง)
        views = d.get("views") if d.get("views") is not None else ["1.2M", "534K", "133K", "88K", "61K", "42K", "910K", "77K", "205K"]
        top, bottom = d.get("top", 0.01), d.get("bottom", 0.48)
        gap = u * 1.2
        cw = (W - gap * (cols + 1)) / cols
        ch = (H * (bottom - top) - gap * (rows + 1)) / rows
        logos = d.get("style") == "logos" and imgs
        cells = []
        for k in range(cols * rows):
            r, c = divmod(k, cols)
            x, y = gap + c * (cw + gap), H * top + gap + r * (ch + gap)
            if logos:
                sz = min(cw, ch) * 0.82
                body = tile(imgs[k % len(imgs)], sz, u, d.get("tile_bg", "#FFFFFF"))
                x, y = x + (cw - sz) / 2, y + (ch - sz) / 2
            else:
                body = thumb(imgs[k % len(imgs)] if imgs else None, cw, ch, u, views=views[k] if k < len(views) else None)
            cells.append(f"<div class='tw tw{k}' style='position:absolute;left:{x:.1f}px;top:{y:.1f}px'>{body}</div>")
        inner = f"<div class='in' style='{full(W, H)}'>{''.join(cells)}</div>"
        js.append(f"tl.fromTo('{g} .tw',{{scale:0.6,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:'back.out(1.6)',"
                  f"stagger:{{each:0.06,from:'random'}}}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "app_ui":
        # พื้นหลังเปลี่ยนเป็นหน้าแอปแชต AI (ทั่วไป ไม่ใช่แบรนด์จริง) + รูปคลิปหล่นลงช่องพิมพ์
        bw = W * 0.88
        drops = "".join(f"<div class='dp dp{k}' style='display:inline-block;margin-right:{u:.1f}px'>"
                        f"{thumb(src, u * 13, u * 16, u, radius=1.2)}</div>" for k, src in enumerate(imgs[:4]))
        inner = (f"<div class='in' style='{full(W, H)}background:radial-gradient(ellipse at 50% 40%,#ffffff 0%,{th['paper']} 70%);{font}'>"
                 # หัวแอปใช้โลโก้/ชื่อของลูกค้า (ไม่เลียนหน้าตาแอปแบรนด์อื่น)
                 f"<div style='position:absolute;left:0;right:0;top:{H * 0.025:.1f}px;display:flex;align-items:center;justify-content:center;"
                 f"gap:{u * 1.4:.1f}px;font-size:{u * 4.4:.1f}px;font-weight:700;color:#333'>"
                 + (f"<img src='{th['logo']}' style='height:{u * 5:.1f}px'>" if th.get("logo") else icon("sparkles", u * 4.6, th["accent"]))
                 + f"{esc(d.get('title', th.get('brand', 'Easyedit')))}</div>"
                 f"<div style='position:absolute;left:{(W - bw) / 2:.1f}px;top:{H * 0.085:.1f}px;width:{bw:.1f}px;height:{H * 0.2:.1f}px;"
                 f"background:#fff;border-radius:{u * 2.4:.1f}px;box-shadow:0 {u * 0.6:.1f}px {u * 3:.1f}px rgba(0,0,0,.08);"
                 f"border:1px solid #e6e1d8;padding:{u * 2.4:.1f}px'>"
                 f"<div style='font-size:{u * 2.6:.1f}px;color:#9a958c'>{esc(d.get('placeholder', 'สั่งงานได้เลย…'))}</div>"
                 f"<div style='margin-top:{u * 1.6:.1f}px'>{drops}</div></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.3}},{s});")
        for k in range(min(len(imgs), 4)):
            at = (d.get("drop_at") or [None] * 4)[k] if k < len(d.get("drop_at") or []) else None
            at = s + 0.6 + 0.35 * k if at is None else at
            js.append(f"tl.fromTo('{g} .dp{k}',{{y:-{u * 25:.1f},opacity:0,rotation:-8}},{{y:0,opacity:1,rotation:0,"
                      f"duration:0.45,ease:'bounce.out'}},{at});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "headline_wall":
        # กระดาษพาดหัวข่าวแปะผนังหลังคน
        notes = d.get("notes") or [{"text": "พาดหัวข่าว"}]
        spots = [(0.03, 0.03), (0.66, 0.06), (0.36, 0.01), (0.04, 0.24), (0.68, 0.24), (0.06, 0.42), (0.66, 0.42)]
        ns = []
        for k, nt in enumerate(notes[:len(spots)]):
            x, y = spots[k]
            rot = [-3, 4, -2, 3, -4, 2, -3][k]
            ns.append(f"<div class='nt nt{k}' style='position:absolute;left:{x * W:.1f}px;top:{y * H:.1f}px;width:{u * 30:.1f}px;"
                      f"background:#f7f3ea;padding:{u * 1.6:.1f}px {u * 1.8:.1f}px;box-shadow:0 {u * 0.6:.1f}px {u * 2:.1f}px rgba(0,0,0,.35);"
                      f"{font}'>"
                      f"<i style='position:absolute;top:-{u * 0.8:.1f}px;left:50%;width:{u * 1.8:.1f}px;height:{u * 1.8:.1f}px;"
                      f"border-radius:50%;background:#d9534f;display:block'></i>"
                      f"<div style='font-size:{u * 1.8:.1f}px;color:#c0392b;font-weight:700'>{esc(nt.get('label', 'พาดหัวข่าว'))}</div>"
                      f"<div style='font-size:{u * 3.4:.1f}px;font-weight:700;line-height:1.25;font-family:Georgia,\"Kanit\",serif'>"
                      f"{esc(nt.get('text', ''))}</div>"
                      f"<div style='font-size:{u * 1.6:.1f}px;color:#999;margin-top:{u * 0.8:.1f}px;border-top:1px solid #ddd;"
                      f"padding-top:{u * 0.5:.1f}px'>{esc(nt.get('meta', 'NEWS · %dh ago' % (k + 2)))}</div></div>")
            at = nt.get("at")
            at = s + 0.25 * k if at is None else at
            js.append(f"tl.fromTo('{g} .nt{k}',{{scale:1.6,opacity:0,rotation:{rot}}},{{scale:1,opacity:1,rotation:{rot},"
                      f"duration:0.3,ease:'power3.out'}},{at});")
        inner = f"<div class='in' style='{full(W, H)}'>{''.join(ns)}</div>"
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "chart_grow":
        # กราฟเส้นโตขึ้นทีละจุด + ป้ายเน้นตอนท้าย (หลังคน บริเวณด้านบน)
        labels = d.get("labels") or ["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"]
        vals = d.get("values") or [20, 24, 26, 34, 46, 40, 82]
        col = d.get("color", "#F5C518")
        top, bot = H * d.get("top", 0.04), H * d.get("bottom", 0.3)
        x0, x1 = W * 0.06, W * 0.94
        vmax = max(vals) or 1
        pts = [(x0 + (x1 - x0) * k / (len(vals) - 1), bot - (bot - top - u * 6) * v / vmax) for k, v in enumerate(vals)]
        path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        L = sum(math.dist(pts[k], pts[k + 1]) for k in range(len(pts) - 1))
        dots = "".join(f"<circle class='cd cd{k}' cx='{x:.1f}' cy='{y:.1f}' r='{u * 1.4:.1f}' fill='{col}' stroke='#222' "
                       f"stroke-width='{u * 0.4:.1f}' opacity='0'/>" for k, (x, y) in enumerate(pts))
        labs = "".join(f"<text x='{x:.1f}' y='{top:.1f}' text-anchor='middle' font-size='{u * 2.6:.1f}' fill='#fff' "
                       f"opacity='.75' font-family='Kanit'>{esc(lb)}</text>" for (x, _), lb in zip(pts, labels))
        hx, hy = pts[-1]
        badge = (f"<div class='hb' style='position:absolute;left:{hx - u * 22:.1f}px;top:{hy - u * 10:.1f}px;background:{col};"
                 f"color:#111;font-size:{u * 3.6:.1f}px;font-weight:700;padding:{u * 0.5:.1f}px {u * 2.2:.1f}px;border-radius:{u * 3:.1f}px;"
                 f"opacity:0;{font}color:#111'>{esc(d.get('highlight', ''))}</div>") if d.get("highlight") else ""
        inner = (f"<div class='in' style='{full(W, H)}'><svg width='{W}' height='{H}' style='position:absolute;left:0;top:0'>{labs}"
                 f"<path class='cl' d='{path}' fill='none' stroke='{col}' stroke-width='{u * 0.9:.1f}' stroke-linecap='round' "
                 f"stroke-linejoin='round' stroke-dasharray='{L:.0f}' stroke-dashoffset='{L:.0f}'/>{dots}</svg>{badge}</div>")
        grow = min(max(e - s - 1.0, 0.8), 2.2)
        js.append(f"tl.to('{g} .cl',{{strokeDashoffset:0,duration:{grow:.2f},ease:'power1.inOut'}},{s});")
        js.append(f"tl.to('{g} .cd',{{opacity:1,duration:0.1,stagger:{grow / len(pts):.3f}}},{s});")
        if badge:
            hat = d.get("highlight_at", s + grow)
            js.append(f"tl.fromTo('{g} .hb',{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:'back.out(3)'}},{hat});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "backdrop":
        # พื้นหลังแทนห้อง (Green Screen): สีเรียบ / ไล่สี / แบ่งสองสี / รูป — ตัวคนยังอยู่ด้านหน้า
        deco = ""
        if d.get("preset") == "popart":
            # ป๊อปอาร์ต (Paper Cutout): พื้นส้มแดง + วงกลมน้ำเงิน + ดาวดำ + จุดขาว
            bg = f"background:{d.get('color', '#F0532B')}"
            deco = (f"<div class='dc' style='position:absolute;right:{W * 0.06:.1f}px;top:{H * 0.06:.1f}px;width:{W * 0.32:.1f}px;height:{W * 0.32:.1f}px;"
                    f"border-radius:50%;background:#2B5BF0'></div>"
                    f"<div class='dc' style='position:absolute;left:{W * 0.08:.1f}px;top:{H * 0.04:.1f}px;font-size:{W * 0.22:.1f}px;color:#111;line-height:1'>★</div>"
                    + "".join(f"<div class='dc' style='position:absolute;left:{x * W:.1f}px;top:{y * H:.1f}px;width:{r * W:.1f}px;height:{r * W:.1f}px;"
                              f"border-radius:50%;background:#fff'></div>" for x, y, r in ((0.82, 0.32, 0.05), (0.12, 0.34, 0.03), (0.7, 0.05, 0.025)))
                    + f"<div style='position:absolute;left:-{W * 0.1:.1f}px;top:{H * 0.62:.1f}px;width:{W * 1.2:.1f}px;height:{H * 0.06:.1f}px;"
                    f"background:#fff;transform:rotate(-14deg)'></div>")
            js.append(f"tl.fromTo('{g} .dc',{{scale:0}},{{scale:1,duration:0.35,ease:'back.out(2)',stagger:0.08}},{s + 0.1});")
        elif d.get("preset") == "city":
            # เมืองยามเย็น (Green Screen): ฟ้าไล่สี + ตึกเงาดำ + หน้าต่างไฟ
            bg = "background:linear-gradient(180deg,#1b1f5e 0%,#5a3fa0 45%,#f06a5a 75%,#f9a65a 100%)"
            bl, x = [], 0.0
            k = 0
            while x < 1.0:
                bw = 0.07 + (k * 37 % 5) * 0.02
                bh = 0.18 + (k * 53 % 7) * 0.05
                bl.append(f"<i style='position:absolute;left:{x * W:.1f}px;bottom:0;width:{bw * W + 1:.1f}px;height:{bh * H:.1f}px;"
                          f"background:#0b0b14;display:block'></i>")
                x += bw; k += 1
            deco = "".join(bl)
        elif d.get("image"):
            bg = f"background:url('{d['image']}') center/cover"
        elif d.get("split"):
            c1, c2, at = d["split"]
            bg = f"background:linear-gradient(180deg,{c1} 0%,{c1} {at * 100:.0f}%,{c2} {at * 100:.0f}%,{c2} 100%)"
        elif d.get("gradient"):
            bg = f"background:linear-gradient(180deg,{d['gradient'][0]},{d['gradient'][1]})"
        else:
            bg = f"background:{d.get('color', th['paper'])}"
        vig = f"box-shadow:inset 0 0 {u * 25:.1f}px rgba(0,0,0,{d.get('vignette', 0.0)});" if d.get("vignette") else ""
        pat = ""
        if imgs:
            # พื้นหลังลายโลโก้/ไอคอนแอป เรียงสลับแถว ค่อยๆ เลื่อน
            sz = u * d.get("logo_size", 15)
            step = sz * 1.45
            cols_n = int(W / step) + 3
            rows_n = int(H / step) + 2
            tiles = []
            for r in range(rows_n):
                for c in range(cols_n):
                    k = r * cols_n + c
                    x = c * step - step + (step / 2 if r % 2 else 0)
                    tiles.append(f"<div style='position:absolute;left:{x:.1f}px;top:{r * step:.1f}px;opacity:{d.get('logo_opacity', 1)}'>"
                                 f"{tile(imgs[(k + r) % len(imgs)], sz, u, d.get('tile_bg', '#FFFFFF'))}</div>")
            pat = f"<div class='lp' style='position:absolute;left:0;top:0;width:{W + step:.1f}px;height:{H:.1f}px'>{''.join(tiles)}</div>"
            js.append(f"tl.to('{g} .lp',{{x:{step:.1f},duration:{max(e - s, 0.5):.2f},ease:'none'}},{s});")
        inner = f"<div class='in' style='{full(W, H)}{bg};{vig};overflow:hidden'>{deco}{pat}</div>"
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:{d.get('fade', 0.25)}}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "phone_mockup":
        # จอมือถือ: หัวข้อ + กล่องข้อความพิมพ์ทีละบรรทัด + ปุ่มที่ถูกกด (pressed_at)
        pw, ph = u * 46, u * 70
        lines = d.get("lines") or []
        ls = "".join(f"<div class='pl pl{k}' style='opacity:0;margin-top:{u * 1.2:.1f}px'>{esc(x)}</div>" for k, x in enumerate(lines))
        inner = (f"<div class='in' style='{font}width:{pw:.1f}px;height:{ph:.1f}px;border-radius:{u * 7:.1f}px;background:#1d1d1f;"
                 f"border:{u * 1:.1f}px solid #3a3a3c;box-shadow:0 {u:.1f}px {u * 4:.1f}px rgba(0,0,0,.6);padding:{u * 7:.1f}px {u * 4:.1f}px;"
                 f"color:#fff;text-align:left;position:relative'>"
                 f"<i style='position:absolute;top:{u * 1.6:.1f}px;left:50%;margin-left:-{u * 7:.1f}px;width:{u * 14:.1f}px;height:{u * 3.4:.1f}px;"
                 f"border-radius:{u * 2:.1f}px;background:#000;display:block'></i>"
                 f"<div style='display:flex;align-items:center;gap:{u * 1.6:.1f}px;font-size:{u * 3.4:.1f}px;font-weight:700'>"
                 f"<i style='width:{u * 3.6:.1f}px;height:{u * 3.6:.1f}px;border-radius:50%;background:{th['accent']};display:block'></i>"
                 f"{esc(d.get('title', ''))}</div>"
                 f"<div style='margin-top:{u * 3:.1f}px;background:#2c2c2e;border-radius:{u * 2.4:.1f}px;padding:{u * 2.4:.1f}px;"
                 f"min-height:{u * 24:.1f}px;font-size:{u * 2.9:.1f}px'><div style='font-size:{u * 2.2:.1f}px;letter-spacing:.15em;"
                 f"color:#9a9a9f'>{esc(d.get('label', 'FOUND FIXES'))}</div>{ls}</div>"
                 f"<div class='bt' style='position:absolute;left:{u * 7:.1f}px;right:{u * 7:.1f}px;bottom:{u * 6:.1f}px;text-align:center;"
                 f"background:{th['accent']};border-radius:{u * 5:.1f}px;padding:{u * 1.6:.1f}px;font-size:{u * 3.4:.1f}px;font-weight:700'>"
                 f"<span class='b1'>{esc(d.get('button', 'Approve'))}</span></div></div>")
        js.append(f"tl.fromTo('{g} .in',{{y:{u * 20:.1f},opacity:0}},{{y:0,opacity:1,duration:0.45,ease:'power3.out'}},{s});")
        for k in range(len(lines)):
            at = (d.get("lines_at") or [])[k] if k < len(d.get("lines_at") or []) else s + 0.6 + 0.5 * k
            js.append(f"tl.fromTo('{g} .pl{k}',{{x:-{u * 3:.1f},opacity:0}},{{x:0,opacity:1,duration:0.3}},{at});")
        if d.get("pressed_at") is not None:
            pa = d["pressed_at"]
            js.append(f"tl.to('{g} .bt',{{scale:0.9,duration:0.1,yoyo:true,repeat:1}},{pa});")
            js.append(f"tl.to('{g} .bt',{{backgroundColor:'{th['ok']}',duration:0.2}},{pa + 0.15});")
            if d.get("pressed_text"):
                js.append(f"tl.set('{g} .b1',{{opacity:0}},{pa + 0.15});")
                css += f"{g} .bt::after{{content:'{esc(d['pressed_text'])}';position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:var(--pt{i},0)}}"
                js.append(f"tl.to('{g} .bt',{{'--pt{i}':1,duration:0.15}},{pa + 0.15});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.26}

    if t == "task_list":
        # เช็กลิสต์กระจกดำ มีตัวนับ 0/N → N/N ติ๊กทีละข้อตามคำพูด
        items = d.get("items") or []
        n = len(items)
        css = (f"@property --c{i}{{syntax:'<integer>';inherits:false;initial-value:0}}"
               f"{g} .cnt{{counter-reset:c var(--c{i})}}{g} .cnt::before{{content:counter(c)}}")
        rows = "".join(
            f"<div class='tr tr{k}' style='display:flex;align-items:center;gap:{u * 1.6:.1f}px;padding:{u * 1.2:.1f}px {u * 1.6:.1f}px;"
            f"margin-top:{u * 1:.1f}px;border-radius:{u * 1.4:.1f}px;background:rgba(255,255,255,.05)'>"
            f"<span class='tc' style='width:{u * 3.4:.1f}px;height:{u * 3.4:.1f}px;border-radius:50%;border:{u * 0.35:.1f}px solid #666;"
            f"display:flex;align-items:center;justify-content:center;flex:none'><span class='tk' style='opacity:0;display:flex'>"
            f"{icon('check', u * 2.4, '#fff')}</span></span>"
            f"<span class='tt' style='flex:1;height:{u * 1.6:.1f}px;border-radius:{u:.1f}px;background:#3a3a3c;position:relative'>"
            f"<span class='tx' style='position:absolute;left:0;top:50%;transform:translateY(-50%);white-space:nowrap;opacity:0;"
            f"font-size:{u * 3:.1f}px;font-weight:700;color:#fff'>{esc(it.get('text', ''))}</span></span></div>"
            for k, it in enumerate(items))
        inner = (f"<div class='in' style='{font}width:{u * 82:.1f}px;background:{th['glass']};border-radius:{u * 2.6:.1f}px;"
                 f"padding:{u * 2.2:.1f}px;color:#fff;border:1px solid rgba(255,255,255,.08);box-shadow:0 {u:.1f}px {u * 4:.1f}px rgba(0,0,0,.45)'>"
                 f"<div style='display:flex;justify-content:space-between;font-size:{u * 2.6:.1f}px;color:#bbb'>"
                 f"<span><span style='color:{th['accent']}'>●</span> {esc(d.get('title', 'เช็กลิสต์'))}</span>"
                 f"<span style='background:rgba(255,255,255,.08);border-radius:{u:.1f}px;padding:0 {u * 1.2:.1f}px;font-weight:700;color:#fff'>"
                 f"<span class='cnt' style='--c{i}:0'></span> / {n}</span></div>"
                 f"<div class='pb' style='height:{u * 0.4:.1f}px;background:{th['accent']};margin-top:{u * 1.4:.1f}px;transform-origin:left'>"
                 f"</div>{rows}</div>")
        js.append(f"tl.set('{g} .pb',{{scaleX:0}},0);")
        js.append(f"tl.fromTo('{g} .in',{{y:-{u * 4:.1f},opacity:0}},{{y:0,opacity:1,duration:0.35,ease:'power3.out'}},{s});")
        for k, it in enumerate(items):
            at = it.get("at")
            at = s + 0.6 + 0.5 * k if at is None else at
            js.append(f"tl.set('{g} .tr{k} .tt',{{background:'transparent'}},{at});")
            js.append(f"tl.to('{g} .tr{k} .tx',{{opacity:1,duration:0.2}},{at});")
            js.append(f"tl.to('{g} .tr{k} .tc',{{backgroundColor:'{th['accent']}',borderColor:'{th['accent']}',duration:0.15}},{at});")
            js.append(f"tl.to('{g} .tr{k} .tk',{{opacity:1,duration:0.15}},{at});")
            js.append(f"tl.to('{g} .tr{k}',{{backgroundColor:'rgba(224,112,74,.18)',duration:0.2}},{at});")
            js.append(f"tl.to('{g} .cnt',{{'--c{i}':{k + 1},duration:0.01}},{at});")
            js.append(f"tl.to('{g} .pb',{{scaleX:{(k + 1) / max(n, 1):.3f},duration:0.3}},{at});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.15}

    if t == "app_frame":
        # กรอบหน้าต่างแอปรอบวิดีโอที่ย่อด้วย reframe: แถบชื่อ + รายการงานด้านข้าง + แถบ rendering
        X, Y, TW, TH = d.get("rect", [0.06, 0.12, 0.6, 0.62])
        items = d.get("items") or []
        total_n = int(d.get("total", 150))
        css = (f"@property --r{i}{{syntax:'<integer>';inherits:false;initial-value:0}}"
               f"{g} .rn{{counter-reset:r var(--r{i})}}{g} .rn::before{{content:counter(r)}}")
        side = "".join(
            f"<div class='af af{k}' style='display:flex;align-items:center;gap:{u * 1.2:.1f}px;background:#fff;border-radius:{u * 1.4:.1f}px;"
            f"padding:{u * 1:.1f}px {u * 1.4:.1f}px;margin-bottom:{u * 1.2:.1f}px;font-size:{u * 2.6:.1f}px;font-weight:600;opacity:0;"
            f"box-shadow:0 {u * 0.3:.1f}px {u:.1f}px rgba(0,0,0,.06)'><span class='ac' style='width:{u * 2.8:.1f}px;height:{u * 2.8:.1f}px;"
            f"border-radius:50%;border:{u * 0.3:.1f}px solid #bbb;display:block;flex:none'></span>{esc(it.get('text', ''))}</div>"
            for k, it in enumerate(items))
        sx = (X + TW) * W + u * 2
        inner = (f"<div class='in' style='{full(W, H)}{font}'>"
                 f"<div style='position:absolute;left:{u * 2:.1f}px;right:{u * 2:.1f}px;top:{H * 0.025:.1f}px;background:rgba(255,255,255,.7);"
                 f"border-radius:{u * 1.4:.1f}px;padding:{u * 1:.1f}px {u * 2:.1f}px;font-size:{u * 2.6:.1f}px;color:#555'>"
                 f"<span style='color:#bbb'>● ● ●</span>&nbsp; {esc(d.get('title', th.get('brand', 'Easyedit')))}</div>"
                 f"<div style='position:absolute;left:{X * W:.1f}px;top:{Y * H:.1f}px;width:{TW * W:.1f}px;height:{TH * H:.1f}px;"
                 f"border-radius:{u * 2:.1f}px;box-shadow:0 0 0 {u * 0.5:.1f}px #fff,0 {u:.1f}px {u * 4:.1f}px rgba(0,0,0,.18)'></div>"
                 f"<div style='position:absolute;left:{sx:.1f}px;right:{u * 2:.1f}px;top:{Y * H:.1f}px'>{side}</div>"
                 f"<div style='position:absolute;left:{u * 2:.1f}px;right:{u * 2:.1f}px;top:{(Y + TH) * H + u * 2:.1f}px;background:#fff;"
                 f"border-radius:{u * 1.6:.1f}px;padding:{u * 1.4:.1f}px {u * 2:.1f}px'>"
                 f"<div style='display:flex;justify-content:space-between;font-size:{u * 2.4:.1f}px;color:#777'>"
                 f"<span>{esc(d.get('progress_label', 'rendering'))}</span><span><span class='rn' style='--r{i}:0'></span> / {total_n}</span></div>"
                 f"<div style='height:{u * 1.4:.1f}px;background:#eee;border-radius:{u:.1f}px;margin-top:{u * 1:.1f}px;overflow:hidden'>"
                 f"<div class='rb' style='height:100%;background:{th['accent']};transform-origin:left'></div></div></div></div>")
        js.append(f"tl.set('{g} .rb',{{scaleX:0}},0);")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.35}},{s + 0.15});")
        for k, it in enumerate(items):
            at = it.get("at")
            at = s + 0.6 + 0.4 * k if at is None else at
            js.append(f"tl.fromTo('{g} .af{k}',{{x:{u * 4:.1f},opacity:0}},{{x:0,opacity:1,duration:0.25}},{at});")
            if it.get("done_at") is not None:
                js.append(f"tl.to('{g} .af{k} .ac',{{backgroundColor:'{th['accent']}',borderColor:'{th['accent']}',duration:0.15}},{it['done_at']});")
        ps = d.get("progress_at", s + 0.8)
        pd = max(e - ps - 0.5, 0.5)
        js.append(f"tl.to('{g} .rb',{{scaleX:1,duration:{pd:.2f},ease:'none'}},{ps});")
        js.append(f"tl.to('{g} .rn',{{'--r{i}':{total_n},duration:{pd:.2f},ease:'none'}},{ps});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, FILL

    if t == "timer_pill":
        # แถบจับเวลา (นับถอยหลัง/นับขึ้น) + ข้อความ
        mm, ss = (int(x) for x in str(d.get("time", "49:57")).split(":"))
        start_sec = mm * 60 + ss
        step = -1 if d.get("count", "down") == "down" else 1
        secs = int(e - s)
        css = (f"@property --m{i}{{syntax:'<integer>';inherits:false;initial-value:{start_sec // 60}}}"
               f"@property --s{i}{{syntax:'<integer>';inherits:false;initial-value:{start_sec % 60}}}"
               f"{g} .tm{{counter-reset:m var(--m{i}) s var(--s{i})}}{g} .tm::before{{content:counter(m,decimal-leading-zero) ':' counter(s,decimal-leading-zero)}}")
        inner = (f"<div class='in' style='{font}display:flex;align-items:center;gap:{u * 2:.1f}px;background:#1c1c1e;color:#fff;"
                 f"border-radius:{u * 2:.1f}px;padding:{u * 1.4:.1f}px {u * 3:.1f}px;min-width:{u * 88:.1f}px;"
                 f"box-shadow:0 {u * 0.6:.1f}px {u * 2:.1f}px rgba(0,0,0,.35)'>"
                 f"<i style='width:{u * 3:.1f}px;height:{u * 3:.1f}px;border-radius:50%;background:{th['accent']};display:block'></i>"
                 f"<span class='tm' style='font-size:{u * 5:.1f}px;font-weight:700;font-variant-numeric:tabular-nums'></span>"
                 f"<span style='font-size:{u * 2.8:.1f}px;color:#ccc'>{esc(d.get('text', ''))}</span></div>")
        js.append(f"tl.fromTo('{g} .in',{{y:-{u * 6:.1f},opacity:0}},{{y:0,opacity:1,duration:0.35}},{s});")
        for k in range(1, secs + 1):
            v = start_sec + step * k
            js.append(f"tl.set('{g} .tm',{{'--m{i}':{v // 60},'--s{i}':{v % 60}}},{s + k});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.04}

    if t == "bold_label":
        # ป้ายดำตัวใหญ่ + บรรทัดรองมีดอกจันสีเน้น (เช่น "ฉากโฟกัส" / "* ที่เหลือรอก่อน")
        sub = (f"<div class='bs' style='margin-top:{u * 1.2:.1f}px;font-size:{u * 6:.1f}px;font-weight:700;color:{th['ink']}'>"
               f"<span style='color:{th['accent']}'>✱</span> {rich(d['sub'], th['accent'])}</div>") if d.get("sub") else ""
        inner = (f"<div class='in' style='{font}text-align:left'><div class='bl' style='display:inline-block;background:{th['dark']};"
                 f"color:#fff;font-size:{u * 8.5:.1f}px;font-weight:700;padding:{u * 0.6:.1f}px {u * 2.2:.1f}px;border-radius:{u * 1.2:.1f}px'>"
                 f"{rich(d.get('text', ''), th['accent'])}</div>{sub}</div>")
        js.append(f"tl.fromTo('{g} .bl',{{scaleX:0,transformOrigin:'left center'}},{{scaleX:1,duration:0.3,ease:'power3.out'}},{s});")
        if sub:
            js.append(f"tl.fromTo('{g} .bs',{{y:{u * 3:.1f},opacity:0}},{{y:0,opacity:1,duration:0.3}},{d.get('sub_at', s + 0.5)});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"x": 0.04, "y": 0.11, "anchor": "left"}

    if t == "follow_card":
        # การ์ดปิดท้าย: ไอคอน/รูปโปรไฟล์ + ปุ่มติดตาม + ข้อความ (ใช้คู่กับ reframe ย่อวิดีโอลงครึ่งล่าง)
        ph = H * d.get("height", 0.5)
        img = d.get("image") or th.get("logo")
        avatar = (f"<img src='{img}' style='width:{u * 13:.1f}px;height:{u * 13:.1f}px;border-radius:50%;object-fit:cover'>"
                  if img else
                  f"<div style='width:{u * 13:.1f}px;height:{u * 13:.1f}px;border-radius:50%;border:{u * 0.5:.1f}px solid {th['accent']};"
                  f"display:inline-flex;align-items:center;justify-content:center'>{icon('user', u * 7, '#fff')}</div>")
        inner = (f"<div class='in' style='{full(W, ph)}background:radial-gradient(ellipse at 50% 0%,#2a2a2a,{th['dark']} 70%);"
                 f"{font}color:#fff;text-align:center;padding-top:{ph * 0.12:.1f}px'>"
                 f"<div class='fa'>{avatar}</div>"
                 f"<div class='fb' style='display:inline-block;margin-top:{u * 2.4:.1f}px;background:{th['accent']};color:#fff;"
                 f"font-size:{u * 4:.1f}px;font-weight:700;padding:{u * 1.4:.1f}px {u * 9:.1f}px;border-radius:{u * 5:.1f}px'>"
                 f"{esc(d.get('button', 'ติดตาม'))}</div>"
                 f"<div style='margin-top:{u * 3:.1f}px;font-size:{u * 7.4:.1f}px;font-weight:700'>{rich(d.get('text', ''), th['accent'])}</div>"
                 f"<div style='margin-top:{u * 1:.1f}px;font-size:{u * 3.4:.1f}px;color:#ccc'>{esc(d.get('subtext', ''))}</div>"
                 + (f"<div style='margin-top:{u * 1.4:.1f}px;font-size:{u * 3:.1f}px;color:{th['accent']}'>{esc(d.get('handle', th.get('handle')))}</div>"
                    if d.get("handle", th.get("handle")) else "") + "</div>")
        js.append(f"tl.fromTo('{g} .in',{{opacity:0}},{{opacity:1,duration:0.3}},{s});")
        js.append(f"tl.fromTo('{g} .fa',{{scale:0}},{{scale:1,duration:0.4,ease:'back.out(2)'}},{s + 0.15});")
        js.append(f"tl.fromTo('{g} .fb',{{scale:0}},{{scale:1,duration:0.35,ease:'back.out(2.5)'}},{s + 0.35});")
        js.append(f"tl.to('{g} .fb',{{scale:1.06,duration:0.5,yoyo:true,repeat:{max(int((e - s - 1) / 0.5), 1)}}},{s + 0.8});")
        return inner, js, css, FILL

    raise ValueError(f"ไม่รู้จักเอฟเฟค {t}")
