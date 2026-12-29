"""Brand-kit driven editable SVG + optional PNG graphic renderer.

Supports 4 templates: checklist, comparison, quote, carousel-slide.
Always emits a matching .brief.json with exact coordinates for scripts/check.py.
Uses Unicode NFC normalization and proper Devanagari font stacks & line-height.
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unicodedata


from locales import detect_locale, get_locale

PRESETS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "presets.json")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
INDIC_RE = re.compile(r"[\u0900-\u0D7F]")
RTL_RE = re.compile(r"[\u0590-\u05FF\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
CJK_RE = re.compile(r"[\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]")
DEFAULT_PALETTE = {
    "dominant": "#132B2B",
    "surface": "#FAF4E7",
    "accent": "#C85A32",
    "muted": "#5C6B6A",
}


def _nfc(text):
    return unicodedata.normalize("NFC", str(text))


def _detect_scripts(*texts):
    joined = " ".join(t for t in texts if t)
    found = []
    if DEVANAGARI_RE.search(joined):
        found.append("devanagari")
    if INDIC_RE.search(joined) and "devanagari" not in found:
        found.append("indic")
    if RTL_RE.search(joined):
        found.append("rtl")
    if CJK_RE.search(joined):
        found.append("cjk")
    if not found:
        found.append("latin")
    return found


def _has_devanagari(*texts):
    return any(DEVANAGARI_RE.search(t) for t in texts if t)


def _hex(c, fallback):
    if isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c):
        return c
    return fallback


def _luminance(color):
    def ch(i):
        v = int(color[i:i + 2], 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(1) + 0.7152 * ch(3) + 0.0722 * ch(5)


def _contrast_ratio(c1, c2):
    lo, hi = sorted((_luminance(c1), _luminance(c2)))
    return (hi + 0.05) / (lo + 0.05)


def _pick_on_color(bg):
    lum = _luminance(bg)
    return "#132B2B" if lum > 0.35 else "#FAF4E7"


def _pick_muted(bg, fg, preferred):
    if _contrast_ratio(preferred, bg) >= 4.5:
        return preferred
    return "#C7CFC9" if _luminance(bg) <= 0.35 else "#4A5554"


def _wrap(text, max_chars):
    lines = []
    for para in _nfc(text).split("\n"):
        para = para.strip()
        if not para:
            continue
        lines.extend(textwrap.wrap(para, width=max(8, int(max_chars)), break_long_words=False) or [para])
    return lines


def _load_preset(name):
    with open(PRESETS_PATH, encoding="utf-8-sig") as f:
        presets = json.load(f)["presets"]
    if name not in presets:
        raise ValueError("Unknown preset: " + name)
    return presets[name]


def _svg_text_block(lines, x, y, font_size, line_h, fill, weight=400, family="", anchor="start", extra=""):
    esc_family = html.escape(family, quote=True)
    parts = [
        f'<text x="{x}" y="{y}" font-family="{esc_family}" font-size="{font_size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}"{extra}>'
    ]
    for i, line in enumerate(lines):
        dy = "0" if i == 0 else f"{round(line_h, 1)}"
        parts.append(f'<tspan x="{x}" dy="{dy}">{html.escape(line)}</tspan>')
    parts.append("</text>")
    return "".join(parts)


def _render_svg(spec, palette, preset, brand_name):
    w, h = preset["width"], preset["height"]
    left, top, right, bottom = preset["safe"]
    inner_x = left
    inner_y = top
    inner_w = w - left - right
    inner_h = h - top - bottom

    dom = _hex(palette.get("dominant"), DEFAULT_PALETTE["dominant"])
    surf = _hex(palette.get("surface"), DEFAULT_PALETTE["surface"])
    acc = _hex(palette.get("accent"), DEFAULT_PALETTE["accent"])
    muted = _hex(palette.get("muted"), DEFAULT_PALETTE["muted"])
    on_dom = _pick_on_color(dom)
    on_acc = _pick_on_color(acc)

    theme = spec.get("theme", "light")
    bg = surf if theme == "light" else dom
    fg = dom if theme == "light" else surf
    muted_fg = _pick_muted(bg, fg, muted)
    card_bg = "#FFFFFF" if theme == "light" else "#1D3B3B"
    card_fg = dom if theme == "light" else surf

    template = spec.get("template", "checklist")
    eyebrow = _nfc(spec.get("eyebrow", ""))
    headline = _nfc(spec.get("headline", ""))
    cta = _nfc(spec.get("cta", ""))
    brand_label = _nfc(spec.get("brand_label", brand_name))

    all_text_blobs = [eyebrow, headline, cta, brand_label, _nfc(spec.get("body", "")), _nfc(spec.get("quote", ""))]
    for key in ("items", "left_items", "right_items"):
        all_text_blobs.extend(_nfc(x) for x in spec.get(key, []))
    scripts = _detect_scripts(*all_text_blobs)
    req_locale = spec.get("locale")
    if req_locale:
        loc_code, loc_cfg = get_locale(req_locale)
    else:
        loc_code = detect_locale(" ".join(t for t in all_text_blobs if t))
        _, loc_cfg = get_locale(loc_code)
    loc_labels = loc_cfg.get("labels", {})
    has_deva = "devanagari" in scripts
    has_indic = has_deva or ("indic" in scripts) or loc_cfg["script"] in ("devanagari", "indic")
    is_rtl = ("rtl" in scripts) or loc_cfg["direction"] == "rtl"
    has_cjk = ("cjk" in scripts) or loc_cfg["script"] == "cjk"
    needs_complex = has_indic or is_rtl or has_cjk
    direction = "rtl" if is_rtl else "ltr"
    lh_mult = max(loc_cfg.get("line_height_mult", 1.22), 1.38 if (has_indic or is_rtl) else (1.34 if has_cjk else 1.22))
    font_family = loc_cfg.get("font_stack", "Noto Sans, Inter, Segoe UI, sans-serif")
    # In SVG with direction="rtl", text-anchor="start" aligns to the right edge and flows leftward.
    text_anchor = "start"
    text_x = (inner_x + inner_w) if is_rtl else inner_x

    dir_attr = ' direction="rtl"' if is_rtl else ""
    elems = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"{dir_attr}>',
        f'<rect width="{w}" height="{h}" fill="{bg}"/>',
        f'<rect x="0" y="0" width="{w}" height="14" fill="{acc}"/>',
    ]
    blocks = [{"id": "canvas_bg", "box": [0, 0, w, h], "decorative": True}]

    cy = inner_y + 20
    # Eyebrow + optional slide counter
    if eyebrow:
        eb_size = max(22, int(round(w * 0.023)))
        eb_txt = eyebrow if (has_indic or is_rtl or has_cjk) else eyebrow.upper()
        eb_x = (inner_x + int(inner_w * 0.28)) if is_rtl else inner_x
        eb_tx = (inner_x + inner_w) if is_rtl else inner_x
        eb_extra = "" if (has_indic or is_rtl or has_cjk) else ' letter-spacing="1.5"'
        elems.append(_svg_text_block([eb_txt], eb_tx, cy + eb_size, eb_size, eb_size * 1.2, acc, 700, font_family, anchor=text_anchor, extra=eb_extra))
        blocks.append({
            "id": "eyebrow",
            "box": [eb_x, cy, int(inner_w * 0.72), int(eb_size * 1.6)],
            "fg": acc,
            "bg": bg,
            "min_contrast": 3.0,
            "intended_copy": eb_txt,
        })
    slide_badge = _nfc(spec.get("slide", ""))
    if template == "carousel-slide" and slide_badge:
        bx = inner_x if is_rtl else (inner_x + inner_w - 110)
        elems.append(f'<rect x="{bx}" y="{cy}" width="110" height="44" rx="22" fill="{acc}"/>')
        elems.append(_svg_text_block([slide_badge], bx + 55, cy + 31, 24, 28, on_acc, 700, font_family, anchor="middle"))
        blocks.append({"id": "slide_badge", "box": [bx, cy, 110, 44], "fg": on_acc, "bg": acc, "min_contrast": 3.0, "intended_copy": slide_badge})
    if eyebrow or slide_badge:
        cy += 64

    # Headline
    if headline:
        hl_size = max(44, int(round(w * (0.056 if template != "quote" else 0.044))))
        hl_chars = max(14, int(inner_w / (hl_size * (0.52 if not has_deva else 0.48))))
        hl_lines = _wrap(headline, hl_chars)[:4]
        hl_lh = hl_size * lh_mult
        hl_h = int(len(hl_lines) * hl_lh + 12)
        elems.append(_svg_text_block(hl_lines, text_x, cy + hl_size, hl_size, hl_lh, fg, 800, font_family, anchor=text_anchor))
        blocks.append({"id": "headline", "box": [inner_x, cy, inner_w, hl_h], "fg": fg, "bg": bg, "intended_copy": " ".join(hl_lines)})
        cy += hl_h + 26

    # Footer reservation
    footer_h = 84
    footer_y = inner_y + inner_h - footer_h
    body_max_h = max(120, footer_y - cy - 28)

    # Template body
    if template == "checklist":
        items = [_nfc(x) for x in spec.get("items", [])]
        if items:
            gap = 22
            item_h = min(168, max(88, (body_max_h - gap * (len(items) - 1)) // len(items)))
            item_font = max(24, min(34, int(item_h * 0.24)))
            item_chars = max(16, int((inner_w - 140) / (item_font * 0.58)))
            iy = cy
            for idx, item in enumerate(items, 1):
                if iy + item_h > footer_y - 16:
                    break
                elems.append(f'<rect x="{inner_x}" y="{iy}" width="{inner_w}" height="{item_h}" rx="18" fill="{card_bg}" stroke="{dom}" stroke-opacity="0.12" stroke-width="2"/>')
                circle_cx = (inner_x + inner_w - 48) if is_rtl else (inner_x + 48)
                circle_cy = iy + item_h // 2
                elems.append(f'<circle cx="{circle_cx}" cy="{circle_cy}" r="22" fill="{acc}"/>')
                elems.append(_svg_text_block([str(idx)], circle_cx, circle_cy + 8, 22, 24, on_acc, 700, font_family, anchor="middle"))
                lines = _wrap(item, item_chars)[:2]
                t_lh = item_font * lh_mult
                start_y = iy + (item_h - (len(lines) - 1) * t_lh) / 2 + item_font * 0.34
                item_tx = (inner_x + inner_w - 88) if is_rtl else (inner_x + 88)
                elems.append(_svg_text_block(lines, item_tx, round(start_y, 1), item_font, t_lh, card_fg, 600, font_family, anchor=text_anchor))
                blocks.append({"id": f"item_{idx}", "box": [inner_x, iy, inner_w, item_h], "fg": card_fg, "bg": card_bg, "intended_copy": " ".join(lines)})
                iy += item_h + gap

    elif template == "comparison":
        col_gap = 24
        col_w = (inner_w - col_gap) // 2
        col_h = min(body_max_h, 680)
        for side, title_k, items_k, hdr_bg in (
            ("left", "left_title", "left_items", muted),
            ("right", "right_title", "right_items", acc),
        ):
            cx = inner_x if side == "left" else inner_x + col_w + col_gap
            fallback_lbl = loc_labels.get("left_title" if side == "left" else "right_title", "Option A" if side == "left" else "Option B")
            c_title = _nfc(spec.get(title_k, fallback_lbl))
            c_items = [_nfc(x) for x in spec.get(items_k, [])]
            hdr_fg = _pick_on_color(hdr_bg)
            elems.append(f'<rect x="{cx}" y="{cy}" width="{col_w}" height="{col_h}" rx="20" fill="{card_bg}" stroke="{dom}" stroke-opacity="0.14" stroke-width="2"/>')
            elems.append(f'<rect x="{cx}" y="{cy}" width="{col_w}" height="68" rx="20" fill="{hdr_bg}"/>')
            elems.append(f'<rect x="{cx}" y="{cy + 40}" width="{col_w}" height="28" fill="{hdr_bg}"/>')
            col_tx = (cx + col_w - 28) if is_rtl else (cx + 28)
            elems.append(_svg_text_block([c_title], col_tx, cy + 44, 26, 30, hdr_fg, 700, font_family, anchor=text_anchor))
            blocks.append({"id": f"{side}_header", "box": [cx, cy, col_w, 68], "fg": hdr_fg, "bg": hdr_bg, "min_contrast": 3.0, "intended_copy": c_title})
            iy = cy + 98
            f_sz = max(22, min(28, int(col_w * 0.06)))
            chars = max(12, int((col_w - 56) / (f_sz * 0.52)))
            for j, it in enumerate(c_items, 1):
                if iy + 48 > cy + col_h - 18:
                    break
                lines = _wrap(f"• {it}", chars)[:3]
                l_lh = f_sz * lh_mult
                elems.append(_svg_text_block(lines, col_tx, iy + f_sz, f_sz, l_lh, card_fg, 500, font_family, anchor=text_anchor))
                iy += int(len(lines) * l_lh + 22)
            blocks.append({"id": f"{side}_panel", "box": [cx, cy + 68, col_w, col_h - 68], "fg": card_fg, "bg": card_bg})

    elif template == "quote":
        quote_txt = _nfc(spec.get("quote", ""))
        attr_txt = _nfc(spec.get("attribution", ""))
        attr_reserve = 72 if attr_txt else 0
        avail_h = max(80, body_max_h - attr_reserve)
        q_size = min(max(24, int(round(w * 0.044))), max(22, int(avail_h / (lh_mult * 2.4))))
        q_chars = max(14, int((inner_w - 48) / (q_size * 0.52)))
        q_lh = q_size * lh_mult
        max_q_lines = max(1, min(8, int((avail_h - 36) // q_lh)))
        q_lines = _wrap(f"“{quote_txt}”", q_chars)[:max_q_lines]
        bar_h = min(avail_h, int(len(q_lines) * q_lh + 28))
        bar_x = (inner_x + inner_w - 10) if is_rtl else inner_x
        q_tx = (inner_x + inner_w - 38) if is_rtl else (inner_x + 38)
        q_box_x = inner_x if is_rtl else (inner_x + 28)
        elems.append(f'<rect x="{bar_x}" y="{cy}" width="10" height="{bar_h}" rx="5" fill="{acc}"/>')
        elems.append(_svg_text_block(q_lines, q_tx, cy + q_size, q_size, q_lh, fg, 700, font_family, anchor=text_anchor))
        blocks.append({"id": "quote", "box": [q_box_x, cy, inner_w - 28, bar_h], "fg": fg, "bg": bg, "intended_copy": " ".join(q_lines)})
        if attr_txt:
            ay = cy + bar_h + 24
            elems.append(_svg_text_block([f"— {attr_txt}"], q_tx, ay + 24, 24, 30, muted_fg, 600, font_family, anchor=text_anchor))
            blocks.append({"id": "attribution", "box": [q_box_x, ay, inner_w - 38, 40], "fg": muted_fg, "bg": bg, "min_contrast": 4.5, "intended_copy": f"— {attr_txt}"})

    else:  # carousel-slide
        body_txt = _nfc(spec.get("body", ""))
        rule_x = (inner_x + inner_w - 120) if is_rtl else inner_x
        elems.append(f'<rect x="{rule_x}" y="{cy}" width="120" height="8" rx="4" fill="{acc}"/>')
        cy += 42
        avail_h = max(60, body_max_h - 42)
        b_size = min(max(22, int(round(w * 0.033))), max(22, int(avail_h / (lh_mult * 1.6))))
        b_chars = max(16, int(inner_w / (b_size * 0.52)))
        b_lh = b_size * lh_mult
        max_b_lines = max(1, min(10, int((avail_h - 16) // b_lh)))
        b_lines = _wrap(body_txt, b_chars)[:max_b_lines]
        b_h = min(avail_h, int(len(b_lines) * b_lh + 16))
        elems.append(_svg_text_block(b_lines, text_x, cy + b_size, b_size, b_lh, fg, 500, font_family, anchor=text_anchor))
        blocks.append({"id": "body", "box": [inner_x, cy, inner_w, b_h], "fg": fg, "bg": bg, "intended_copy": " ".join(b_lines)})

    # Footer pill + brand label
    elems.append(f'<line x1="{inner_x}" y1="{footer_y}" x2="{inner_x + inner_w}" y2="{footer_y}" stroke="{fg}" stroke-opacity="0.18" stroke-width="2"/>')
    if brand_label:
        bl_x = (inner_x + inner_w) if is_rtl else inner_x
        elems.append(_svg_text_block([brand_label], bl_x, footer_y + 52, 24, 28, muted_fg, 600, font_family, anchor=text_anchor))
    if cta:
        cta_bg = dom if theme == "light" else surf
        cta_fg = on_dom if theme == "light" else dom
        cta_w = min(int(inner_w * 0.62), max(220, len(cta) * 16 + 56))
        cta_x = inner_x if is_rtl else (inner_x + inner_w - cta_w)
        elems.append(f'<rect x="{cta_x}" y="{footer_y + 18}" width="{cta_w}" height="56" rx="28" fill="{cta_bg}"/>')
        elems.append(_svg_text_block([cta], cta_x + cta_w // 2, footer_y + 54, 22, 26, cta_fg, 700, font_family, anchor="middle"))
        blocks.append({"id": "cta", "box": [cta_x, footer_y + 18, cta_w, 56], "fg": cta_fg, "bg": cta_bg, "intended_copy": cta})

    elems.append("</svg>")
    svg = "\n".join(elems) + "\n"
    brief = {
        "brand": brand_name,
        "locale": loc_code,
        "placement": spec.get("preset", template),
        "width": w,
        "height": h,
        "safe": [left, top, right, bottom],
        "direction": direction,
        "scripts": scripts,
        "blocks": blocks,
    }
    return svg, brief, has_deva, needs_complex, scripts, direction, loc_code


def _find_browser():
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        shutil.which("chromium"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def _rasterize_browser(svg_path, png_path, width, height):
    browser = _find_browser()
    if not browser:
        raise RuntimeError("No headless Chromium/Edge/Chrome found for --engine browser")
    with open(svg_path, encoding="utf-8") as f:
        svg_raw = f.read()
    wrapper_html = (
        f"<!doctype html><html><head><meta charset='utf-8'>"
        f"<style>html,body{{margin:0;padding:0;overflow:hidden;width:{width}px;height:{height}px;background:transparent;}}</style>"
        f"</head><body>{svg_raw}</body></html>"
    )
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(wrapper_html)
        html_path = tf.name
    profile_dir = tempfile.mkdtemp(prefix="um_render_")
    try:
        file_url = "file:///" + html_path.replace("\\", "/")
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--disable-extensions",
            "--disable-background-networking",
            f"--user-data-dir={profile_dir}",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            f"--screenshot={os.path.abspath(png_path)}",
            file_url,
        ]
        if os.name != "nt":
            cmd.insert(1, "--no-sandbox")
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(f"Browser screenshot timed out after {exc.timeout}s")
        if proc.returncode != 0 or not os.path.isfile(png_path):
            raise RuntimeError(f"Browser screenshot failed: {proc.stderr.strip()}")
    finally:
        if os.path.isfile(html_path):
            os.unlink(html_path)
        shutil.rmtree(profile_dir, ignore_errors=True)


def _rasterize_pillow(spec, palette, preset, brand_name, png_path, has_deva, needs_complex=False):
    from PIL import Image, ImageDraw, ImageFont, features
    warnings = []
    if needs_complex and not features.check("raqm"):
        warnings.append("complex_script_shaping_unavailable_in_pillow_use_svg_or_browser")
    if has_deva and not features.check("raqm"):
        warnings.append("devanagari_shaping_unavailable_in_pillow_use_svg_or_browser")
    w, h = preset["width"], preset["height"]
    left, top, right, bottom = preset["safe"]
    dom = _hex(palette.get("dominant"), DEFAULT_PALETTE["dominant"])
    surf = _hex(palette.get("surface"), DEFAULT_PALETTE["surface"])
    acc = _hex(palette.get("accent"), DEFAULT_PALETTE["accent"])
    theme = spec.get("theme", "light")
    bg = surf if theme == "light" else dom
    fg = dom if theme == "light" else surf

    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, 14], fill=acc)

    font_paths = [
        r"C:\Windows\Fonts\NirmalaB.ttf" if has_deva else r"C:\Windows\Fonts\NotoSans-Bold.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    font_file = next((p for p in font_paths if os.path.isfile(p)), None)
    f_hl = ImageFont.truetype(font_file, max(44, int(w * 0.055))) if font_file else ImageFont.load_default()
    f_bd = ImageFont.truetype(font_file, max(24, int(w * 0.028))) if font_file else ImageFont.load_default()

    y = top + 30
    eyebrow = _nfc(spec.get("eyebrow", ""))
    if eyebrow:
        draw.text((left, y), eyebrow.upper(), fill=acc, font=f_bd)
        y += 56
    for line in _wrap(spec.get("headline", ""), 24)[:4]:
        draw.text((left, y), line, fill=fg, font=f_hl)
        y += int(w * 0.068)
    y += 24
    for idx, item in enumerate(spec.get("items", []), 1):
        draw.text((left, y), f"{idx}. {_nfc(item)}", fill=fg, font=f_bd)
        y += 54
    body = _nfc(spec.get("body") or spec.get("quote") or "")
    if body:
        for line in _wrap(body, 34)[:8]:
            draw.text((left, y), line, fill=fg, font=f_bd)
            y += 46
    cta = _nfc(spec.get("cta", ""))
    if cta:
        draw.text((left, h - bottom - 40), cta, fill=acc, font=f_bd)
    img.save(png_path, format="PNG")
    return warnings


def render(spec, out_prefix, brand_doc=None, preset_name=None, fmt="svg", engine="auto", locale=None):
    p_name = preset_name or spec.get("preset", "instagram-carousel")
    preset = _load_preset(p_name)
    palette = dict(DEFAULT_PALETTE)
    brand_name = spec.get("brand", "Draft")
    if brand_doc:
        palette.update(brand_doc.get("identity", {}).get("palette", {}))
        brand_name = brand_doc.get("display_name", brand_name)
    palette.update(spec.get("palette", {}))
    spec_copy = dict(spec, preset=p_name)
    if locale:
        spec_copy["locale"] = locale

    svg, brief, has_deva, needs_complex, scripts, direction, loc_code = _render_svg(spec_copy, palette, preset, brand_name)
    out_abs = os.path.abspath(out_prefix)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    svg_path = out_abs + ".svg"
    brief_path = out_abs + ".brief.json"
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    with open(brief_path, "w", encoding="utf-8") as f:
        json.dump(brief, f, indent=2, ensure_ascii=False)

    outputs = {"svg": svg_path, "brief": brief_path}
    warnings = []
    if fmt in ("png", "both"):
        png_path = out_abs + ".png"
        chosen = engine
        if chosen == "auto":
            chosen = "browser" if (needs_complex and _find_browser()) else "pillow"
        if chosen == "browser":
            try:
                _rasterize_browser(svg_path, png_path, preset["width"], preset["height"])
            except RuntimeError:
                if engine != "auto":
                    raise
                chosen = "pillow"
                warnings.append("browser_rasterize_fallback_to_pillow")
                warnings.extend(_rasterize_pillow(spec_copy, palette, preset, brand_name, png_path, has_deva, needs_complex))
        else:
            warnings.extend(_rasterize_pillow(spec_copy, palette, preset, brand_name, png_path, has_deva, needs_complex))
        outputs["png"] = png_path
        outputs["png_engine"] = chosen

    return {
        "ok": True,
        "template": spec.get("template", "checklist"),
        "preset": p_name,
        "locale": loc_code,
        "width": preset["width"],
        "height": preset["height"],
        "contains_devanagari": has_deva,
        "scripts_detected": scripts,
        "direction": direction,
        "outputs": outputs,
        "warnings": warnings,
    }


def _make_contact_sheet(png_paths, out_path, cols=2, pad=28, bg_color=(244, 242, 236)):
    from PIL import Image
    if not png_paths:
        return None
    imgs = []
    for p in png_paths:
        with Image.open(p) as im:
            cp = im.convert("RGB")
            cp.thumbnail((540, 680))
            imgs.append(cp)
    cell_w = max(im.width for im in imgs)
    cell_h = max(im.height for im in imgs)
    cols = max(1, min(cols, len(imgs)))
    rows = (len(imgs) + cols - 1) // cols
    sheet_w = pad + cols * (cell_w + pad)
    sheet_h = pad + rows * (cell_h + pad)
    sheet = Image.new("RGB", (sheet_w, sheet_h), bg_color)
    for idx, im in enumerate(imgs):
        r, c = divmod(idx, cols)
        x = pad + c * (cell_w + pad) + (cell_w - im.width) // 2
        y = pad + r * (cell_h + pad) + (cell_h - im.height) // 2
        sheet.paste(im, (x, y))
    sheet.save(out_path, format="PNG")
    return out_path


def _export_pdf(png_paths, pdf_path):
    from PIL import Image
    if not png_paths:
        return None
    pages = []
    for p in png_paths:
        with Image.open(p) as im:
            pages.append(im.convert("RGB"))
    pages[0].save(pdf_path, format="PDF", save_all=True, append_images=pages[1:], resolution=150.0)
    return pdf_path


def render_deck(deck_doc, out_dir, brand_doc=None, preset_override=None, locale_override=None,
                fmt="both", engine="auto", make_sheet=True, make_pdf=False):
    slides = deck_doc.get("slides", [])
    if not isinstance(slides, list) or not slides:
        raise ValueError("Deck must contain a non-empty slides array")
    os.makedirs(os.path.abspath(out_dir), exist_ok=True)
    default_preset = preset_override or deck_doc.get("preset", "instagram-carousel")
    default_locale = locale_override or deck_doc.get("locale")
    default_theme = deck_doc.get("theme", "light")
    total = len(slides)
    need_png = fmt in ("png", "both") or make_sheet or make_pdf
    slide_fmt = "both" if need_png else "svg"

    rendered_slides = []
    png_paths = []
    for i, raw_slide in enumerate(slides, 1):
        if not isinstance(raw_slide, dict):
            raise ValueError(f"Slide {i} must be an object")
        spec = dict(raw_slide)
        spec.setdefault("template", "carousel-slide")
        spec.setdefault("theme", default_theme)
        spec.setdefault("slide", f"{i}/{total}")
        if default_locale and "locale" not in spec:
            spec["locale"] = default_locale
        p_name = preset_override or spec.get("preset", default_preset)
        prefix = os.path.join(out_dir, f"slide_{i:02d}")
        res = render(spec, prefix, brand_doc=brand_doc, preset_name=p_name,
                     fmt=slide_fmt, engine=engine, locale=spec.get("locale"))
        rendered_slides.append(res)
        if "png" in res["outputs"]:
            png_paths.append(res["outputs"]["png"])

    deck_outputs = {}
    if make_sheet and png_paths:
        sheet_path = os.path.join(os.path.abspath(out_dir), "contact_sheet.png")
        _make_contact_sheet(png_paths, sheet_path, cols=min(4, max(2, (total + 1) // 2)))
        deck_outputs["contact_sheet"] = sheet_path
    if make_pdf and png_paths:
        pdf_path = os.path.join(os.path.abspath(out_dir), "carousel_deck.pdf")
        _export_pdf(png_paths, pdf_path)
        deck_outputs["pdf"] = pdf_path

    return {
        "ok": True,
        "title": deck_doc.get("title", "Carousel Deck"),
        "preset": default_preset,
        "slide_count": total,
        "outputs": deck_outputs,
        "slides": rendered_slides,
        "note": "Contact sheet is a preview only; upload individual slide exports or carousel_deck.pdf (for LinkedIn documents).",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--spec", help="Single card specification JSON path")
    src.add_argument("--deck", help="Multi-slide carousel deck JSON path")
    parser.add_argument("--brand", help="Optional Brand Kit JSON path")
    parser.add_argument("--preset", help="Override preset name from assets/presets.json")
    parser.add_argument("--locale", help="Override locale code (e.g. hi, hinglish, ur, ar, ta, es, ja)")
    parser.add_argument("--out-prefix", help="Output file prefix for --spec (writes .svg, .brief.json, optional .png)")
    parser.add_argument("--out-dir", help="Output directory for --deck")
    parser.add_argument("--format", choices=("svg", "png", "both"), default="svg")
    parser.add_argument("--engine", choices=("auto", "pillow", "browser"), default="auto")
    parser.add_argument("--pdf", action="store_true", help="Also build multi-page LinkedIn document PDF (with --deck)")
    parser.add_argument("--no-sheet", action="store_true", help="Skip contact_sheet.png generation (with --deck)")
    args = parser.parse_args()
    try:
        brand_doc = None
        if args.brand:
            with open(args.brand, encoding="utf-8-sig") as f:
                brand_doc = json.load(f)
        if args.deck:
            if not args.out_dir:
                parser.error("--deck requires --out-dir")
            with open(args.deck, encoding="utf-8-sig") as f:
                deck_doc = json.load(f)
            res = render_deck(
                deck_doc, args.out_dir, brand_doc, args.preset, args.locale,
                args.format, args.engine, make_sheet=not args.no_sheet, make_pdf=args.pdf,
            )
        else:
            if not args.out_prefix:
                parser.error("--spec requires --out-prefix")
            with open(args.spec, encoding="utf-8-sig") as f:
                spec = json.load(f)
            res = render(spec, args.out_prefix, brand_doc, args.preset, args.format, args.engine, args.locale)
        print(json.dumps(res, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError, RuntimeError, ImportError) as err:
        sys.exit("Render error: " + str(err))


if __name__ == "__main__":
    main()
