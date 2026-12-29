"""Multilingual locale registry, script/language detector and hook lookup.

Reads assets/locales.json. Standard library only.
"""
import argparse
import json
import os
import re
import sys


LOCALES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "locales.json")

SCRIPT_PATTERNS = [
    ("devanagari", re.compile(r"[\u0900-\u097F]")),
    ("bengali", re.compile(r"[\u0980-\u09FF]")),
    ("gurmukhi", re.compile(r"[\u0A00-\u0A7F]")),
    ("gujarati", re.compile(r"[\u0A80-\u0AFF]")),
    ("tamil", re.compile(r"[\u0B80-\u0BFF]")),
    ("telugu", re.compile(r"[\u0C00-\u0C7F]")),
    ("kannada", re.compile(r"[\u0C80-\u0CFF]")),
    ("malayalam", re.compile(r"[\u0D00-\u0D7F]")),
    ("arabic", re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")),
    ("hebrew", re.compile(r"[\u0590-\u05FF]")),
    ("hangul", re.compile(r"[\uAC00-\uD7AF]")),
    ("kana", re.compile(r"[\u3040-\u30FF]")),
    ("han", re.compile(r"[\u4E00-\u9FFF]")),
]

URDU_CHARS_RE = re.compile(r"[پچژٹڈڑںےھہ]")
HINGLISH_RE = re.compile(r"\b(karo|karein|karen|karne|karna|banao|bana|banaye|kaise|kya|kyun|nahi|nhi|pehle|baad|sasta|mehnga|zaroor|aur|mein|hai|hain|hota|hoti|apne|apna|sabhi|yahan|dekho|dekhein|samjho|batao|wala|wali|wale|ka|ki|ke|ko|se|par|bhi|abhi|ghar|kharch)\b", re.I)


def load_locales():
    with open(LOCALES_PATH, encoding="utf-8-sig") as f:
        return json.load(f)["locales"]


def get_locale(code):
    locales = load_locales()
    norm = (code or "en").strip().lower().replace("_", "-")
    if norm in locales:
        return norm, locales[norm]
    base = norm.split("-", 1)[0]
    if base in locales:
        return base, locales[base]
    raise ValueError(f"Unsupported locale: {code!r}")


def detect_locale(text):
    if not isinstance(text, str) or not text.strip():
        return "en"
    for script, rx in SCRIPT_PATTERNS:
        if rx.search(text):
            if script == "devanagari":
                return "hi"
            if script == "bengali":
                return "bn"
            if script == "gurmukhi":
                return "pa"
            if script == "gujarati":
                return "gu"
            if script == "tamil":
                return "ta"
            if script == "telugu":
                return "te"
            if script == "arabic":
                return "ur" if URDU_CHARS_RE.search(text) else "ar"
            if script == "hangul":
                return "ko"
            if script in ("kana", "han"):
                return "ja"
            return "hi"
    if len(HINGLISH_RE.findall(text)) >= 2:
        return "hinglish"
    return "en"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List all supported locales")

    p_info = sub.add_parser("info", help="Show config, fonts, labels and hooks for a locale")
    p_info.add_argument("code", help="Locale code (e.g. hi, hinglish, ur, ar, ta, es, ja)")

    p_det = sub.add_parser("detect", help="Detect probable locale from text")
    p_det.add_argument("text", help="Input text string")

    args = parser.parse_args()
    try:
        if args.cmd == "list":
            locs = load_locales()
            print(json.dumps({k: {"name": v["name"], "script": v["script"], "direction": v["direction"], "default_currency": v["default_currency"]} for k, v in locs.items()}, indent=2, ensure_ascii=False))
        elif args.cmd == "info":
            code, cfg = get_locale(args.code)
            print(json.dumps({"code": code, **cfg}, indent=2, ensure_ascii=False))
        else:
            code = detect_locale(args.text)
            _, cfg = get_locale(code)
            print(json.dumps({"detected": code, "name": cfg["name"], "script": cfg["script"], "direction": cfg["direction"]}, indent=2, ensure_ascii=False))
    except (OSError, ValueError, KeyError) as err:
        sys.exit("Locale error: " + str(err))


if __name__ == "__main__":
    main()
