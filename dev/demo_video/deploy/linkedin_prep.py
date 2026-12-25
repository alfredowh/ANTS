"""Cut the footage for the LinkedIn motion cut (Remotion composition `linkedin-recovery`).

The recovery comes from one logged live run, 20261125-095055_code_none_scene_s1000 (box on the
plate, answer = autonomous recovery):
  raw   data/demo_video/clips/deploy_studio_box_on_plate/raw.mp4 (4K Studio Deploy-tab recording)
  twin  data/g1_studio/runs/<run>/rehearsal_02.mp4 (twin rehearsal of the generated recovery_01.py)
The opening comes from HD runs recorded by linkedin_grid.py (data/demo_video/clips/linkedin_grid):
  grid  16 successful bowl-to-plate runs of the code main policy on different layout seeds
  fail  3 runs of the same policy with a box on the plate (no scene check, no recovery)

Writes data/demo_video/clips/linkedin/ (the Remotion public dir): grid/gNN.mp4 (4:5 crops) +
grid.json, fail/fN.mp4 + fail.json, run.mp4, twin.mp4 and the 4K UI still tree.png (the ask scene
is illustrated, not a screenshot).

Usage: python3 dev/demo_video/deploy/linkedin_prep.py
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = "20261125-095055_code_none_scene_s1000"
RAW = ROOT / "data/demo_video/clips/deploy_studio_box_on_plate/raw.mp4"
TWIN = ROOT / f"data/g1_studio/runs/{RUN}/rehearsal_02.mp4"
GRID = ROOT / "data/demo_video/clips/linkedin_grid"
OUT = ROOT / "data/demo_video/clips/linkedin"
# run.mp4 of a G1 run already plays at 2x robot time (one frame per 10 Hz tick at 20 fps)
GRID_SPEED = (
    1.0  # grid cells at 2x robot time, final frame held so late-starting cells never run out
)
FAIL_SPEED = 2.0  # fail runs at 4x robot time, so three tries fit the unseen scene
CELL = "480:600:350:80"  # 4:5 crop of the HD run (1280x720) around the robot and table (w:h:x:y)
BOX_PX = {
    "1000": (585, 401),
    "1001": (603, 401),
    "1002": (582, 406),
}  # box centre in the HD frame (red pixels on frame 5)

ROBOT = "2031:1524:831:219"  # live robot panel in the 4K recording (w:h:x:y)
STILLS = {  # name: (raw time s, 4K crop w:h:x:y)
    "tree": (322.5, "1500:1560:1800:255"),  # new tree v4 with the saved recovery node
}


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def clip(out: Path, src: Path, ss: float, dur: float, vf: str, speed: float = 1.0) -> None:
    ff(
        "-ss",
        str(ss),
        "-t",
        str(dur),
        "-i",
        str(src),
        "-an",
        "-vf",
        f"{vf},setpts=PTS/{speed},fps=30",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-pix_fmt",
        "yuv420p",
        str(out),
    )


def policy_end_s(run: Path, speed: float) -> float:
    """Video seconds (at speed) when the main policy ends, from the run's bt_log.json."""
    log = json.loads((run / "bt_log.json").read_text(encoding="utf-8"))
    t = next(e["t"] for e in log["events"] if e["kind"] == "end" and e["node"].startswith("policy"))
    dur = float(
        subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                str(run / "run.mp4"),
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    )
    return round(t / log["robot_seconds"] * dur / speed, 2)  # robot time -> video time


def grid_and_fail() -> None:
    summary = json.loads((GRID / "summary.json").read_text(encoding="utf-8"))
    ok = [r for r in summary["grid"].values() if r["success"]][:16]
    (OUT / "grid").mkdir(parents=True, exist_ok=True)
    cells = []
    for i, r in enumerate(ok):
        run = ROOT / r["run"]
        clip(
            OUT / "grid" / f"g{i:02d}.mp4",
            run / "run.mp4",
            0,
            60,
            f"crop={CELL},scale=576:720:flags=lanczos,tpad=stop_mode=clone:stop_duration=8",
            speed=GRID_SPEED,
        )
        cells.append(
            {
                "file": f"linkedin/grid/g{i:02d}.mp4",
                "done_s": policy_end_s(run, GRID_SPEED),
                "run": r["run"],
            }
        )
    (OUT / "grid.json").write_text(json.dumps({"cells": cells}, indent=1), encoding="utf-8")
    (OUT / "fail").mkdir(parents=True, exist_ok=True)
    runs = []
    for i, (seed, r) in enumerate(summary["fail"].items()):
        run = ROOT / r["run"]
        clip(
            OUT / "fail" / f"f{i}.mp4",
            run / "run.mp4",
            0,
            60,
            "scale=1280:720,tpad=stop_mode=clone:stop_duration=6",
            speed=FAIL_SPEED,
        )
        x, y = BOX_PX[seed]
        runs.append(
            {
                "file": f"linkedin/fail/f{i}.mp4",
                "fail_s": policy_end_s(run, FAIL_SPEED),
                "box": {"x": x, "y": y},
                "run": r["run"],
            }
        )
    (OUT / "fail.json").write_text(json.dumps({"runs": runs}, indent=1), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    robot = f"crop={ROBOT},scale=1600:1200:flags=lanczos"
    grid_and_fail()
    clip(OUT / "run.mp4", RAW, 180.0, 22.0, robot, speed=4.0)  # box off, bowl onto the plate
    clip(OUT / "twin.mp4", TWIN, 0.0, 11.6, "scale=1200:900:flags=lanczos", speed=2.0)
    for name, (t, crop) in STILLS.items():
        ff(
            "-ss",
            str(t),
            "-i",
            str(RAW),
            "-frames:v",
            "1",
            "-vf",
            f"crop={crop}",
            str(OUT / f"{name}.png"),
        )
    for p in sorted(OUT.iterdir()):
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    main()
