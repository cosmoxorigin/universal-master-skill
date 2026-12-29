"""Unified Command Center CLI for Universal Master Skill.

Routes every bundled tool through one clean entrypoint:
  python3 -B scripts/um.py <command> [args...]
"""
import argparse
import json
import os
import platform
import subprocess
import sys

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.abspath(os.path.join(SCRIPTS_DIR, ".."))

ROUTES = {
    "validate": ("validate_skill.py", []),
    "package": ("validate_skill.py", [SKILL_ROOT, "--package"]),
    "locales": ("locales.py", []),
    "ingest": ("ingest.py", []),
    "audit": ("growth.py", []),
    "budget": ("budget.py", []),
    "ledger": ("ledger.py", []),
    "recycle": ("recycle.py", []),
    "experiment": ("experiment.py", []),
    "plan": ("campaign.py", ["plan"]),
    "webhooks": ("campaign.py", ["export-webhooks"]),
    "pin-csv": ("pinterest_csv.py", []),
    "pin-intel": ("pinterest_intel.py", []),
    "learn": ("learner.py", []),
    "render": ("render.py", []),
    "deck": ("render.py", ["--deck"]),
    "resize": ("resize.py", []),
    "check": ("check.py", []),
    "seo": ("seo_audit.py", []),
    "report": ("report.py", []),
}


def run_doctor():
    sys.path.insert(0, SCRIPTS_DIR)
    import check
    import locales
    import render
    import validate_skill

    pillow_ver = None
    raqm = False
    try:
        import PIL
        from PIL import features
        pillow_ver = PIL.__version__
        raqm = bool(features.check("raqm"))
    except ImportError:
        pass

    browser = render._find_browser()
    val = validate_skill.validate(SKILL_ROOT)
    return {
        "ok": bool(val["ok"]),
        "python": platform.python_version(),
        "platform": platform.system(),
        "pillow": pillow_ver,
        "pillow_raqm": raqm,
        "headless_browser": bool(browser),
        "locales_loaded": len(locales.load_locales()),
        "presets_loaded": len(check.load_presets()),
        "scripts_available": len(ROUTES) + 1,
        "validation": val,
    }


def main():
    cmds = ["doctor"] + sorted(ROUTES.keys())
    parser = argparse.ArgumentParser(
        description="Unified Command Center CLI for Universal Master Skill.",
        epilog="Available commands: " + ", ".join(cmds),
    )
    parser.add_argument("command", choices=cmds, help="Subcommand to execute")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments forwarded to the target script")
    parsed = parser.parse_args()

    if parsed.command == "doctor":
        rep = run_doctor()
        print(json.dumps(rep, indent=2, ensure_ascii=False))
        sys.exit(0 if rep["ok"] else 1)

    script_name, prefix_args = ROUTES[parsed.command]
    target = os.path.join(SCRIPTS_DIR, script_name)
    cmd = [sys.executable, "-B", target, *prefix_args, *parsed.args]
    proc = subprocess.run(cmd)
    sys.exit(proc.returncode)


if __name__ == "__main__":
    main()
