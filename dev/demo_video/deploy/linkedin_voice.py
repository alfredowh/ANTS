"""Mux the LinkedIn voice-over onto the silent motion cut (composition `linkedin-recovery`).

Reads the voice lines written by dev/demo_video/tts_lines.py (vo/voice.json) and the scene table
`lens` in src/linkedin/Recovery.tsx; each line starts --lead frames into its scene. Prints, per
line, the start, the voice length and the room left in the scene (OVERRUN if it does not fit).

    python3 dev/demo_video/deploy/linkedin_voice.py --check   # fit only
    python3 dev/demo_video/deploy/linkedin_voice.py           # -> recovery_motion_voice.mp4
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REMOTION = ROOT / "dev" / "demo_video" / "remotion"
CLIPS = ROOT / "data" / "demo_video" / "clips"
FPS, OVERLAP = 30, 10  # Recovery.tsx chains the scenes with 10-frame overlaps


def scenes() -> dict[str, tuple[int, int]]:
    tsx = (REMOTION / "src" / "linkedin" / "Recovery.tsx").read_text(encoding="utf-8")
    at = tsx.index("const lens")
    li, t = {}, 0
    for name, n in re.findall(r'\["(\w+)", (\d+)\]', tsx[at : at + 300]):
        li[name] = (t, t + int(n))
        t += int(n) - OVERLAP
    return li


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--video", type=Path, default=REMOTION / "out/linkedin_drafts/recovery_motion.mp4"
    )
    ap.add_argument("--voice", type=Path, default=CLIPS / "linkedin" / "vo" / "voice.json")
    ap.add_argument("--lead", type=int, default=8, help="frames into each scene (VO_LEAD)")
    ap.add_argument("--check", action="store_true", help="print the fit table only")
    a = ap.parse_args()
    li = scenes()
    lines = json.loads(a.voice.read_text(encoding="utf-8"))["lines"]
    args, flt = ["ffmpeg", "-v", "error", "-y", "-i", str(a.video)], []
    for i, v in enumerate(lines):
        lo, hi = li[v["id"]]
        start, room = (lo + a.lead) / FPS, (hi - lo - a.lead) / FPS
        fit = "OVERRUN" if v["seconds"] > room else "ok"
        sec = v["seconds"]
        print(f"{v['id']:7s} start {start:5.2f}s  voice {sec:4.1f}s  room {room:4.1f}s  {fit}")
        args += ["-i", str(CLIPS / v["file"])]
        ms = int(start * 1000)
        flt.append(
            f"[{i + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{i}]"
        )
    if a.check:
        return
    mix = "".join(f"[a{i}]" for i in range(len(lines)))
    mix += f"amix=inputs={len(lines)}:normalize=0,loudnorm=I=-16:TP=-1.5[a]"
    out = a.video.with_name(a.video.stem + "_voice.mp4")
    args += ["-filter_complex", ";".join([*flt, mix]), "-map", "0:v", "-map", "[a]"]
    args += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    subprocess.run(args, check=True)
    print(out)


if __name__ == "__main__":
    main()
