"""Render the deployment-film script (script.json) into one self-contained HTML page.

    uv run python dev/demo_video/deploy/script_page.py --out <path>.html

script.json is the source of truth (scene id, act, duration, caption, voice line, footage). The
page is published as the "ANTS Deployment Video Script" artifact; the film builder reads the same
JSON, so the script and the film cannot drift apart.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    data = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
    page = (HERE / "script_page.html").read_text(encoding="utf-8")
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    a.out.write_text(page.replace("__DATA__", blob), encoding="utf-8")
    total = sum(s["duration"] for s in data["scenes"])
    print(f"{a.out}  {len(data['scenes'])} scenes, {total} s")


if __name__ == "__main__":
    main()
