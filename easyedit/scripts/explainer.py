"""ชุดแผนภาพอธิบาย (explainer) โทนสว่าง สำหรับคลิปสอน/อธิบาย — ใช้คู่กับ layout แบบจอแบ่ง

แผนภาพต้องตรงกับคำพูด ณ ตอนนั้นเสมอ: ใช้เวลาแบบ "@คำที่พูด" (ดู anchors.py) ในทุกช่องเวลา
x/y = จุดกึ่งกลาง (0–1) ค่าเริ่มต้นวางในแผงด้านบน (y ≈ 0.05–0.38)
ขนาดอ้างอิงด้านสั้นของจอ ปรับทั้งชิ้นด้วย "scale"
"""
import html

from effects import icon

THEME = {"bg": "#F3EFE6", "ink": "#1E1E1E", "muted": "#8A857C", "accent": "#F07F1E", "card": "#FFFFFF",
         "line": "#DCD6CB", "dark": "#1E1E1E", "danger": "#E5484D", "font": "Kanit"}

TYPES = {"step_cards", "heading", "pill", "doc_card", "flow", "browser", "checklist", "icon_badge",
         "comment_input"}


def esc(t):
    return html.escape(str(t)).replace("\n", "<br>")


def rich(t, accent):
    """*คำ* = สีเน้น"""
    parts = str(t).split("*")
    return "".join(esc(p) if i % 2 == 0 else f"<span style='color:{accent}'>{esc(p)}</span>" for i, p in enumerate(parts))


def num(n, u, th, size=4.2):
    return (f"<span style='display:inline-flex;align-items:center;justify-content:center;width:{u * size:.1f}px;"
            f"height:{u * size:.1f}px;border-radius:50%;background:{th['accent']};color:#fff;font-size:{u * size * 0.6:.1f}px;"
            f"font-weight:700;flex:none'>{esc(n)}</span>")


def card(th, u, extra=""):
    return (f"background:{th['card']};border-radius:{u * 1.6:.1f}px;box-shadow:0 {u * 0.5:.1f}px {u * 1.6:.1f}px "
            f"rgba(0,0,0,.10);{extra}")


def pop(sel, t, d=0.35):
    return f"tl.fromTo('{sel}',{{scale:0.7,opacity:0}},{{scale:1,opacity:1,duration:{d},ease:'back.out(2)'}},{t});"


def fade_out(sel, t):
    return f"tl.to('{sel}',{{opacity:0,duration:0.2}},{t});"


def lines_html(n, u, th, w_pct=(92, 86, 94, 70, 90, 82, 88, 60, 84, 76)):
    return "".join(f"<i class='ln' style='display:block;height:{u * 0.9:.1f}px;border-radius:{u * 0.45:.1f}px;"
                   f"margin:{u * 0.9:.1f}px 0;width:{w_pct[k % len(w_pct)]}%;background:{th['line']}'></i>" for k in range(n))


def element(kind, spec, th, u, cls):
    """ชิ้นส่วนย่อยของ flow: doc / url / box / card / icon"""
    t = spec.get("text", "")
    if kind == "url":
        return (f"<div class='{cls}' style='display:flex;align-items:center;gap:{u:.1f}px;border:{u * 0.35:.1f}px solid {th['ink']};"
                f"border-radius:{u * 4:.1f}px;padding:{u * 0.9:.1f}px {u * 2:.1f}px;background:#fff;font-size:{u * 2.4:.1f}px;"
                f"color:{th['muted']}'>{icon(spec.get('icon', 'link'), u * 2.6, th['accent'])}{esc(t or 'https://...')}</div>")
    if kind == "box":
        return (f"<div class='{cls}' style='position:relative;width:{u * 13:.1f}px;height:{u * 13:.1f}px;border-radius:{u * 2.6:.1f}px;"
                f"background:{th['dark']};color:#fff;display:flex;align-items:center;justify-content:center;font-size:{u * 5.2:.1f}px;"
                f"font-weight:700;box-shadow:0 {u * 0.6:.1f}px {u * 1.6:.1f}px rgba(0,0,0,.25)'>{esc(t or 'AI')}"
                f"<span class='st' style='position:absolute;right:{-u * 1.6:.1f}px;top:{-u * 1.6:.1f}px;width:{u * 5:.1f}px;height:{u * 5:.1f}px;"
                f"border-radius:50%;display:flex;align-items:center;justify-content:center;opacity:0;"
                f"border:{u * 0.5:.1f}px solid {th['bg']}'>__ST__</span></div>")
    if kind == "card":
        return (f"<div class='{cls}' style='{card(th, u, 'border:%.1fpx solid %s;' % (u * 0.35, th['ink']))}width:{u * 24:.1f}px;"
                f"padding:{u * 1.4:.1f}px {u * 1.8:.1f}px;text-align:left'>"
                f"<div style='font-size:{u * 2:.1f}px;color:{th['accent']};font-weight:600'>{esc(t)}</div>"
                f"<i class='bar' style='display:block;height:{u * 1.3:.1f}px;border-radius:{u:.1f}px;background:{th['accent']};"
                f"margin-top:{u * 1.4:.1f}px;width:92%;transform-origin:left'></i>"
                f"<i class='bar' style='display:block;height:{u * 1.3:.1f}px;border-radius:{u:.1f}px;background:{th['accent']};"
                f"margin-top:{u * 1.2:.1f}px;width:60%;transform-origin:left'></i></div>")
    if kind == "icon":
        return (f"<div class='{cls}' style='width:{u * 13:.1f}px;height:{u * 13:.1f}px;border-radius:{u * 2.6:.1f}px;background:#fff;"
                f"display:flex;align-items:center;justify-content:center;box-shadow:0 {u * 0.5:.1f}px {u * 1.6:.1f}px rgba(0,0,0,.12)'>"
                f"{icon(spec.get('icon', 'sparkles'), u * 7, th['accent'])}</div>")
    # doc
    return (f"<div class='{cls}' style='{card(th, u)}width:{u * 22:.1f}px;padding:{u * 1.4:.1f}px {u * 1.8:.1f}px;text-align:left'>"
            f"<div style='font-size:{u * 1.9:.1f}px;color:{th['muted']}'>{esc(t)}</div>{lines_html(spec.get('lines', 7), u, th)}</div>")


def render(i, d, W, H, theme):
    th = dict(THEME); th.update(theme or {}); th.update(d.get("theme") or {})
    u = min(W, H) / 100 * 1.5 * float(d.get("scale", 1))  # ขนาดใกล้เคียงคลิปสอนทั่วไป
    t, s, e = d["type"], float(d["start"]), float(d["end"])
    g = f"#g{i}"
    out_t = max(e - 0.22, s + 0.3)
    font = f"font-family:\"{d.get('font', th['font'])}\",\"Kanit\",\"Noto Color Emoji\";color:{th['ink']};"
    js, css = [], ""

    if t == "heading":
        # หัวข้อแผง: (เลขกลม) + ข้อความ (*คำ* = สีเน้น)
        n = num(d["number"], u, th) if d.get("number") is not None else ""
        inner = (f"<div class='in' style='{font}display:flex;align-items:center;gap:{u * 1.4:.1f}px;"
                 f"font-size:{u * 4.4 * float(d.get('size', 1)):.1f}px;font-weight:700'>{n}<span>{rich(d.get('text', ''), th['accent'])}</span></div>")
        js.append(f"tl.fromTo('{g} .in',{{y:-{u * 2:.1f},opacity:0}},{{y:0,opacity:1,duration:0.3,ease:'power2.out'}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.045}

    if t == "step_cards":
        # การ์ดเลขเรียงกัน (1 2 3) การ์ดที่กำลังพูดถึงเป็นสีเน้น เปลี่ยนได้ด้วย changes
        n = int(d.get("count", 3))
        act = int(d.get("active", 1))
        cs = []
        for k in range(1, n + 1):
            on = k == act
            cs.append(f"<div class='sc sc{k}' style='width:{u * 15:.1f}px;height:{u * 15:.1f}px;border-radius:{u * 2.6:.1f}px;"
                      f"border:{u * 0.45:.1f}px solid {th['ink']};background:{th['accent'] if on else '#fff'};"
                      f"color:{'#fff' if on else th['ink']};display:flex;flex-direction:column;align-items:center;"
                      f"justify-content:center;font-size:{u * 6.5:.1f}px;font-weight:700;box-shadow:0 {u * 0.6:.1f}px 0 {th['ink']}'>"
                      f"{k}<i style='display:block;width:45%;height:{u * 0.7:.1f}px;border-radius:{u:.1f}px;margin-top:{u * 0.6:.1f}px;"
                      f"background:{'rgba(255,255,255,.6)' if on else th['line']}'></i></div>")
        inner = f"<div class='in' style='{font}display:flex;gap:{u * 2:.1f}px'>{''.join(cs)}</div>"
        js.append(f"tl.fromTo('{g} .sc',{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:'back.out(2)',stagger:0.18}},{s});")
        for ch in d.get("changes", []):
            if ch.get("at") is None:
                continue
            a = int(ch["active"])
            js.append(f"tl.to('{g} .sc',{{backgroundColor:'#fff',color:'{th['ink']}',duration:0.15}},{ch['at']});")
            js.append(f"tl.to('{g} .sc{a}',{{backgroundColor:'{th['accent']}',color:'#fff',duration:0.15}},{ch['at']});")
            js.append(f"tl.fromTo('{g} .sc{a}',{{scale:1.12}},{{scale:1,duration:0.3,ease:'back.out(3)'}},{ch['at']});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.13}

    if t == "pill":
        # ป้ายแคปซูลเล็ก: style = dark / accent / danger / light
        bgc = {"dark": th["dark"], "accent": th["accent"], "danger": th["danger"], "light": "#fff"}[d.get("style", "dark")]
        fg = th["ink"] if d.get("style") == "light" else "#fff"
        ic = icon(d["icon"], u * 2.4, th["accent"] if d.get("style", "dark") == "dark" else fg) if d.get("icon") else ""
        inner = (f"<div class='in' style='{font}display:inline-flex;align-items:center;gap:{u * 0.8:.1f}px;background:{bgc};color:{fg};"
                 f"border-radius:{u * 3:.1f}px;padding:{u * 0.7:.1f}px {u * 2:.1f}px;font-size:{u * 2.4:.1f}px;font-weight:700'>"
                 f"{ic}{esc(d.get('text', ''))}</div>")
        js.append(f"tl.fromTo('{g} .in',{{scale:0.7,opacity:0,rotation:{d.get('rotate', -2)}}},"
                  f"{{scale:1,opacity:1,rotation:{d.get('rotate', -2)},duration:0.3,ease:'back.out(2)'}},{s});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.27}

    if t == "doc_card":
        # เอกสาร: บรรทัดเทา → ไฮไลต์ส้มทีละบรรทัด (highlight_at) / แว่นขยายส่อง (magnifier_at)
        inner = (f"<div class='in' style='{font}position:relative'>" + element("doc", d, th, u, "dc") +
                 (f"<div class='mg' style='position:absolute;right:{-u * 3:.1f}px;bottom:{-u * 2:.1f}px;opacity:0'>"
                  f"{icon('search', u * 12, th['ink'])}</div>" if d.get("magnifier_at") is not None else "") + "</div>")
        js.append(pop(f"{g} .in", s))
        if d.get("highlight_at") is not None:
            js.append(f"tl.to('{g} .ln',{{backgroundColor:'{th['accent']}',duration:0.12,stagger:0.12}},{d['highlight_at']});")
        if d.get("magnifier_at") is not None:
            js.append(f"tl.fromTo('{g} .mg',{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.3}},{d['magnifier_at']});")
            js.append(f"tl.to('{g} .mg',{{x:-{u * 8:.1f},y:-{u * 10:.1f},duration:1.2,yoyo:true,repeat:1,ease:'sine.inOut'}},{d['magnifier_at'] + 0.3});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.16}

    if t == "flow":
        # A → B (เช่น ลิงก์ → AI, เอกสาร → สรุป) + สถานะ ✕/✓ ที่ปลายทาง (status_at)
        a, b = d.get("from", {"kind": "doc"}), d.get("to", {"kind": "box", "text": "AI"})
        arrow = (f"<svg class='ar' viewBox='0 0 60 24' style='width:{u * 6:.1f}px;height:{u * 2.6:.1f}px;flex:none'>"
                 f"<path d='M2 12 H52 M40 2 L54 12 L40 22' fill='none' stroke='{th['ink']}' stroke-width='4.5' "
                 f"stroke-linecap='round' stroke-linejoin='round' stroke-dasharray='90' stroke-dashoffset='90'/></svg>")
        inner = (f"<div class='in' style='{font}display:flex;align-items:center;gap:{u * 1.6:.1f}px'>"
                 f"{element(a.get('kind', 'doc'), a, th, u, 'fa')}{arrow}{element(b.get('kind', 'box'), b, th, u, 'fb')}</div>")
        b_at = d.get("to_at", s + 0.6)
        js.append(pop(f"{g} .fa", s))
        js.append(f"tl.to('{g} .ar path',{{strokeDashoffset:0,duration:0.35,ease:'power2.out'}},{max(b_at - 0.35, s + 0.2)});")
        js.append(pop(f"{g} .fb", b_at))
        if b.get("kind") == "card":
            js.append(f"tl.fromTo('{g} .fb .bar',{{scaleX:0}},{{scaleX:1,duration:0.4,stagger:0.15}},{b_at + 0.2});")
        if d.get("status") and d.get("status_at") is not None:
            ok = d["status"] in ("check", "ok", "✓")
            col = th["accent"] if ok else th["danger"]
            sym = icon("check" if ok else "x", u * 3, "#fff")
            css += f"{g} .st{{background:{col}}}"
            inner = inner.replace("__ST__", sym)
            js.append(f"tl.fromTo('{g} .st',{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:'back.out(3)'}},{d['status_at']});")
            if ok and d.get("success_fill", True):
                js.append(f"tl.to('{g} .fb',{{backgroundColor:'{th['accent']}',duration:0.25}},{d['status_at']});")
        inner = inner.replace("__ST__", "")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.15}

    if t == "browser":
        # หน้าเว็บโครงร่าง: แถบสแกน (scan_at) + จุดแดงชี้ (marker_at, marker_label)
        w = u * d.get("width", 30)
        inner = (f"<div class='in' style='{font}position:relative;width:{w:.1f}px'>"
                 f"<div style='{card(th, u, 'border:%.1fpx solid %s;overflow:hidden;' % (u * 0.4, th['ink']))}'>"
                 f"<div style='background:{th['dark']};padding:{u * 0.9:.1f}px {u * 1.2:.1f}px;display:flex;gap:{u * 0.6:.1f}px'>" +
                 "".join(f"<i style='width:{u:.1f}px;height:{u:.1f}px;border-radius:50%;background:{c};display:block'></i>"
                         for c in (th["accent"], th["accent"], "#fff")) + "</div>"
                 f"<div style='padding:{u * 1.6:.1f}px;position:relative'>"
                 f"<div style='height:{u * 5.5:.1f}px;border-radius:{u:.1f}px;background:{th['accent']}44'></div>"
                 f"<div style='display:flex;gap:{u * 1.4:.1f}px;margin-top:{u * 1.4:.1f}px'>"
                 f"<div style='flex:1;height:{u * 8:.1f}px;border-radius:{u:.1f}px;background:{th['line']}88'></div>"
                 f"<div style='flex:1;height:{u * 8:.1f}px;border-radius:{u:.1f}px;background:{th['line']}88'></div></div>"
                 f"<i class='scan' style='position:absolute;left:0;right:0;top:0;height:{u * 0.8:.1f}px;background:{th['accent']};"
                 f"box-shadow:0 0 {u * 2:.1f}px {th['accent']};opacity:0;display:block'></i>"
                 f"<div class='mk' style='position:absolute;left:62%;top:58%;width:{u * 7:.1f}px;height:{u * 7:.1f}px;margin:-{u * 3.5:.1f}px;"
                 f"border-radius:50%;background:{th['danger']}33;border:{u * 0.3:.1f}px solid {th['danger']}88;display:flex;"
                 f"align-items:center;justify-content:center;opacity:0'><i style='width:{u * 2.4:.1f}px;height:{u * 2.4:.1f}px;"
                 f"border-radius:50%;background:{th['danger']};display:block'></i></div></div></div>"
                 f"<div class='ml' style='position:absolute;left:52%;top:78%;background:{th['danger']};color:#fff;font-size:{u * 2.2:.1f}px;"
                 f"font-weight:700;border-radius:{u * 2:.1f}px;padding:{u * 0.4:.1f}px {u * 1.4:.1f}px;opacity:0;white-space:nowrap'>"
                 f"{esc(d.get('marker_label', ''))}</div></div>")
        js.append(pop(f"{g} .in", s))
        if d.get("scan_at") is not None:
            js.append(f"tl.set('{g} .scan',{{opacity:1}},{d['scan_at']});")
            js.append(f"tl.fromTo('{g} .scan',{{y:0}},{{y:{u * 17:.1f},duration:1.1,yoyo:true,repeat:1,ease:'sine.inOut'}},{d['scan_at']});")
            js.append(f"tl.to('{g} .scan',{{opacity:0,duration:0.2}},{d['scan_at'] + 2.2});")
        if d.get("marker_at") is not None:
            js.append(f"tl.fromTo('{g} .mk',{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:0.3,ease:'back.out(3)'}},{d['marker_at']});")
            js.append(f"tl.to('{g} .mk',{{scale:1.15,duration:0.4,yoyo:true,repeat:{max(int((e - d['marker_at']) / 0.4), 1)}}},{d['marker_at'] + 0.3});")
            if d.get("marker_label"):
                js.append(pop(f"{g} .ml", d["marker_at"] + 0.3, 0.25))
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"x": 0.27, "y": 0.17}

    if t == "checklist":
        # รายการติ๊ก ✓ ทีละข้อ ตอนพูดถึงแต่ละข้อ (items[].at = "@คำ")
        rows = []
        for k, it in enumerate(d.get("items", [])):
            rows.append(f"<div class='r r{k}' style='{card(th, u)}display:flex;align-items:center;justify-content:space-between;"
                        f"gap:{u * 2:.1f}px;padding:{u * 1:.1f}px {u * 1.2:.1f}px {u * 1:.1f}px {u * 2:.1f}px;margin-bottom:{u * 1.2:.1f}px;"
                        f"border-radius:{u * 3:.1f}px;font-size:{u * 2.3:.1f}px;min-width:{u * 24:.1f}px;opacity:0'>"
                        f"<span>{esc(it.get('text', ''))}</span><span class='ck' style='width:{u * 3.6:.1f}px;height:{u * 3.6:.1f}px;"
                        f"border-radius:50%;background:{th['accent']};display:flex;align-items:center;justify-content:center'>"
                        f"{icon('check', u * 2.2, '#fff')}</span></div>")
            at = it.get("at")
            at = s + 0.4 + 0.6 * k if at is None else at
            js.append(f"tl.fromTo('{g} .r{k}',{{x:{u * 4:.1f},opacity:0}},{{x:0,opacity:1,duration:0.25,ease:'power2.out'}},{at});")
            js.append(f"tl.fromTo('{g} .r{k} .ck',{{scale:0}},{{scale:1,duration:0.3,ease:'back.out(3)'}},{at + 0.25});")
        inner = f"<div class='in' style='{font}text-align:left'>{''.join(rows)}</div>"
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"x": 0.7, "y": 0.17}

    if t == "icon_badge":
        # ไอคอนใหญ่ (เช่น ป้ายเตือน) + ป้ายเล็กใต้ไอคอน
        ic = d.get("icon", "triangle-alert")
        lbl = (f"<div style='margin-top:{u * 1.2:.1f}px;display:inline-block;background:{th['dark']};color:#fff;"
               f"font-size:{u * 2.2:.1f}px;font-weight:700;border-radius:{u * 2:.1f}px;padding:{u * 0.5:.1f}px {u * 1.6:.1f}px'>"
               f"{esc(d['label'])}</div>") if d.get("label") else ""
        inner = (f"<div class='in' style='{font}text-align:center'><div class='bi' style='display:inline-block'>"
                 f"{icon(ic, u * float(d.get('size', 13)), d.get('color', th['accent']))}</div><br>{lbl}</div>")
        js.append(pop(f"{g} .in", s))
        if d.get("shake", True):
            js.append(f"tl.to('{g} .bi',{{rotation:8,duration:0.08,yoyo:true,repeat:5}},{s + 0.35});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"x": 0.72, "y": 0.15}

    if t == "comment_input":
        # ช่องคอมเมนต์โทนสว่าง: พิมพ์ข้อความทีละตัว (type_at) + ป้ายตอบกลับ (reply_at)
        txt = str(d.get("text", ""))
        type_at = d.get("type_at", s + 0.5)
        chars = "".join(f"<span class='ch' style='opacity:0'>{esc(c)}</span>" for c in txt)
        reply = ""
        if d.get("reply"):
            reply = (f"<div class='rp' style='display:inline-flex;align-items:center;gap:{u:.1f}px;margin-top:{u * 1.6:.1f}px;"
                     f"background:{th['dark']};color:#fff;border-radius:{u * 4:.1f}px;padding:{u * 0.7:.1f}px {u * 2:.1f}px {u * 0.7:.1f}px {u * 0.8:.1f}px;"
                     f"font-size:{u * 2.6:.1f}px;font-weight:700;opacity:0'><i style='width:{u * 3.6:.1f}px;height:{u * 3.6:.1f}px;"
                     f"border-radius:50%;background:{th['line']};display:block'></i>{rich(d['reply'], th['accent'])}</div>")
        inner = (f"<div class='in' style='{font}text-align:center;width:{u * 50:.1f}px'>"
                 f"<div style='display:flex;align-items:center;gap:{u * 1.2:.1f}px;background:#fff;border:{u * 0.4:.1f}px solid {th['ink']};"
                 f"border-radius:{u * 5:.1f}px;padding:{u * 0.8:.1f}px {u * 0.8:.1f}px {u * 0.8:.1f}px {u * 1.2:.1f}px;text-align:left'>"
                 f"<i style='width:{u * 4:.1f}px;height:{u * 4:.1f}px;border-radius:50%;background:{th['line']};display:block;flex:none'></i>"
                 f"<div style='flex:1;font-size:{u * 3:.1f}px;font-weight:700;white-space:nowrap'>"
                 f"<span class='ph' style='color:{th['muted']};font-weight:400;font-size:{u * 2.4:.1f}px'>{esc(d.get('placeholder', 'เพิ่มความคิดเห็น...'))}</span>{chars}</div>"
                 f"<div style='width:{u * 4.6:.1f}px;height:{u * 4.6:.1f}px;border-radius:50%;background:{th['accent']};display:flex;"
                 f"align-items:center;justify-content:center;flex:none'>{icon('arrow-up', u * 2.6, '#fff')}</div></div>{reply}</div>")
        js.append(pop(f"{g} .in", s))
        if txt:
            js.append(f"tl.set('{g} .ph',{{display:'none'}},{type_at});")
            js.append(f"tl.to('{g} .ch',{{opacity:1,duration:0.01,stagger:0.1}},{type_at});")
        if d.get("reply"):
            js.append(f"tl.fromTo('{g} .rp',{{y:{u * 2:.1f},opacity:0}},{{y:0,opacity:1,duration:0.3,ease:'back.out(2)'}},{d.get('reply_at', type_at + 1)});")
        js.append(fade_out(f"{g} .in", out_t))
        return inner, js, css, {"y": 0.14}

    raise ValueError(f"ไม่รู้จักแผนภาพ {t}")
