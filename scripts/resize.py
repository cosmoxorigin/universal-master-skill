"""Multi-platform safe crop/pad variant exporter driven by assets/presets.json.

Never overwrites the source image. Requires Pillow.
"""
import argparse
import hashlib
import json
import os
import re
import sys


PRESETS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "presets.json")
ALL_FOUR = ["pinterest-pin", "instagram-carousel", "facebook-feed", "linkedin-square"]


def load_presets():
    with open(PRESETS_PATH, encoding="utf-8-sig") as f:
        return json.load(f)["presets"]


def parse_hex(color):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError("Expected #RRGGBB background color")
    return tuple(int(color[i:i+2], 16) for i in (1, 3, 5))


def parse_focus(text):
    parts = text.split(",")
    if len(parts) != 2:
        raise ValueError("Expected --focus x,y with values in [0,1]")
    fx, fy = float(parts[0]), float(parts[1])
    if not (0.0 <= fx <= 1.0 and 0.0 <= fy <= 1.0):
        raise ValueError("--focus values must be between 0 and 1")
    return fx, fy


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def render_variant(img, target_w, target_h, mode, bg_rgb, focus):
    from PIL import Image
    src_w, src_h = img.size
    upscaled = src_w < target_w or src_h < target_h
    if mode == "cover":
        scale = max(target_w / src_w, target_h / src_h)
        new_w = max(target_w, int(round(src_w * scale)))
        new_h = max(target_h, int(round(src_h * scale)))
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = int(round((new_w - target_w) * focus[0]))
        top = int(round((new_h - target_h) * focus[1]))
        left = max(0, min(new_w - target_w, left))
        top = max(0, min(new_h - target_h, top))
        canvas = resized.crop((left, top, left + target_w, top + target_h))
    else:
        scale = min(target_w / src_w, target_h / src_h)
        new_w = max(1, min(target_w, int(round(src_w * scale))))
        new_h = max(1, min(target_h, int(round(src_h * scale))))
        resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", (target_w, target_h), bg_rgb)
        left = (target_w - new_w) // 2
        top = (target_h - new_h) // 2
        if resized.mode == "RGBA":
            canvas.paste(resized, (left, top), mask=resized.split()[3])
        else:
            canvas.paste(resized.convert("RGB"), (left, top))
    return canvas, upscaled


def export_variants(source, targets, out_dir, mode="contain", bg="#FFFFFF", focus=(0.5, 0.5), fmt="png"):
    from PIL import Image, ImageOps
    presets = load_presets()
    resolved_targets = []
    for t in targets:
        if t == "all-four":
            resolved_targets.extend(ALL_FOUR)
        elif t in presets:
            resolved_targets.append(t)
        else:
            raise ValueError("Unknown target preset: " + t)
    resolved_targets = list(dict.fromkeys(resolved_targets))

    src_abs = os.path.abspath(source)
    out_abs = os.path.abspath(out_dir)
    os.makedirs(out_abs, exist_ok=True)
    stem = os.path.splitext(os.path.basename(src_abs))[0]
    bg_rgb = parse_hex(bg)

    with Image.open(src_abs) as raw:
        oriented = ImageOps.exif_transpose(raw)
        img = oriented.convert("RGBA" if oriented.mode in ("RGBA", "LA", "P") else "RGB")
        src_size = img.size

        outputs = []
        for name in resolved_targets:
            spec = presets[name]
            tw, th = spec["width"], spec["height"]
            out_path = os.path.join(out_abs, f"{stem}_{name}.{fmt}")
            if os.path.abspath(out_path) == src_abs:
                raise ValueError("Refusing to overwrite source file: " + out_path)
            variant, upscaled = render_variant(img, tw, th, mode, bg_rgb, focus)
            save_kwargs = {}
            if fmt == "jpeg":
                variant = variant.convert("RGB")
                save_kwargs = {"quality": 92, "optimize": True}
            elif fmt == "webp":
                save_kwargs = {"quality": 90}
            variant.save(out_path, format=fmt.upper(), **save_kwargs)
            warnings = []
            if upscaled:
                warnings.append("upscaled_from_smaller_source")
            if mode == "cover":
                warnings.append("verify_crop_and_text_edges")
            outputs.append({
                "preset": name,
                "path": out_path,
                "width": tw,
                "height": th,
                "format": fmt,
                "mode": mode,
                "safe": spec["safe"],
                "sha256": _sha256(out_path),
                "warnings": warnings,
            })

    return {
        "source": src_abs,
        "source_size": list(src_size),
        "outputs": outputs,
        "note": "Resizing does not reflow typography or verify mobile readability. Inspect each export before use.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="Authorized source image path")
    parser.add_argument("--targets", required=True, help="Comma-separated presets or all-four")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument("--mode", choices=("contain", "cover"), default="contain",
                        help="contain pads safely without cropping; cover crops toward --focus")
    parser.add_argument("--bg", default="#FFFFFF", help="Padding color #RRGGBB for contain mode")
    parser.add_argument("--focus", default="0.5,0.5", help="Focal point x,y in [0,1] for cover mode")
    parser.add_argument("--format", choices=("png", "jpeg", "webp"), default="png")
    args = parser.parse_args()
    try:
        targets = [t.strip() for t in args.targets.split(",") if t.strip()]
        if not targets:
            raise ValueError("Supply at least one target preset")
        manifest = export_variants(args.source, targets, args.out_dir,
                                   args.mode, args.bg, parse_focus(args.focus), args.format)
        print(json.dumps(manifest, indent=2, ensure_ascii=False))
    except (OSError, ValueError, ImportError) as err:
        sys.exit("Resize error: " + str(err))


if __name__ == "__main__":
    main()
