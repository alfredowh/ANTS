"""Square (1080x1080) LinkedIn cut of the deployment recovery story, from logged footage only.

Story: the main policy runs inside a behavior tree -> an unseen case (box on the plate) stops it ->
autonomous recovery writes a recovery policy -> rehearsed in the digital twin -> runs on the robot
-> saved into the behavior tree as a recovery case.

Sources (all from the live Deploy-tab run 20261125-095055_code_none_scene_s1000):
  raw   data/demo_video/clips/deploy_studio_box_on_plate/raw.mp4 (4K screen recording)
  twin  data/g1_studio/runs/20261125-095055_code_none_scene_s1000/rehearsal_02.mp4
        (twin rehearsal of the generated recovery_01.py)
  film  dev/demo_video/remotion/out/deploy_v3_4k.mp4 (main policy shot and logo card only;
        the main-policy shot is a different logged run of the same tree, job2)

Usage: python3 dev/demo_video/deploy/linkedin_cut.py [--out DIR]
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data/demo_video/clips/deploy_studio_box_on_plate/raw.mp4"
TWIN = ROOT / "data/g1_studio/runs/20261125-095055_code_none_scene_s1000/rehearsal_02.mp4"
FILM = ROOT / "dev/demo_video/remotion/out/deploy_v3_4k.mp4"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

W = H = 1080
BAND = 210  # caption band height
BG = "0xF4F6FA"
INK = "0x1B2330"
BLUE = "0x1F6FEB"


def esc(text: str) -> str:
    """Escape text for ffmpeg drawtext."""
    return text.replace("\\", "\\\\").replace("'", "’").replace(":", "\\:").replace("%", "\\%")


def caption(title: str, sub: str = "", step: str = "") -> str:
    parts = []
    if step:
        parts.append(
            f"drawtext=fontfile={BOLD}:text='{esc(step)}':fontcolor={BLUE}:fontsize=30:x=60:y=38"
        )
    parts.append(
        f"drawtext=fontfile={BOLD}:text='{esc(title)}':fontcolor={INK}:fontsize=50:x=60:y=82"
    )
    if sub:
        parts.append(
            f"drawtext=fontfile={REG}:text='{esc(sub)}':fontcolor=0x4A5568:fontsize=32:x=60:y=150"
        )
    return ",".join(parts)


def shot(
    out: Path,
    src: Path,
    ss: float,
    dur: float,
    crop: str,
    *,
    speed: float = 1.0,
    title: str = "",
    sub: str = "",
    step: str = "",
    fit_h: int = H - BAND - 40,
    label: str = "",
) -> None:
    """One shot: crop the source, fit it under the caption band on a light background."""
    ch = H - BAND
    vf = (
        f"[0:v]trim=start={ss}:duration={dur * speed},setpts=(PTS-STARTPTS)/{speed},"
        f"crop={crop},scale={W - 60}:{fit_h}:force_original_aspect_ratio=decrease:flags=lanczos,"
        f"fps=30[v];"
        f"color=c={BG}:s={W}x{H}:r=30:d={dur}[bg];"
        f"[bg][v]overlay=x=(W-w)/2:y={BAND}+({ch}-h)/2:shortest=1"
    )
    if label:
        vf += (
            f",drawtext=fontfile={BOLD}:text='{esc(label)}':fontcolor=white:fontsize=26:"
            f"box=1:boxcolor=0x0E7490@0.9:boxborderw=10:x=50:y={BAND + 30}"
        )
    if title:
        vf += "," + caption(title, sub, step)
    run(["-i", str(src), "-filter_complex", vf, "-t", str(dur)], out)


def card(out: Path, dur: float) -> None:
    """Two ways to recover, drawn as text (readable on a phone). This run took the right one."""
    box = "drawbox=x={x}:y={y}:w=450:h=300:color={c}:t={t}"
    txt = "drawtext=fontfile={f}:text='{s}':fontcolor={c}:fontsize={z}:x={x}:y={y}"
    vf = ",".join(
        [
            caption(
                "Autonomous recovery",
                "The generator writes the fix from the camera and the twin",
                "3",
            ),
            box.format(x=60, y=330, c="0xA0AEC0", t=4),
            box.format(x=570, y=330, c=BLUE, t=8),
            txt.format(f=BOLD, s=esc("Edit the"), c="0x4A5568", z=46, x=95, y=390),
            txt.format(f=BOLD, s=esc("main policy"), c="0x4A5568", z=46, x=95, y=450),
            txt.format(f=REG, s=esc("rewrite its program"), c="0x718096", z=30, x=95, y=540),
            txt.format(f=BOLD, s=esc("Add a"), c=INK, z=46, x=605, y=390),
            txt.format(f=BOLD, s=esc("recovery policy"), c=INK, z=46, x=605, y=450),
            txt.format(f=REG, s=esc("new program, this case"), c="0x4A5568", z=30, x=605, y=540),
            txt.format(f=BOLD, s=esc("this run"), c="white", z=28, x=605, y=588)
            + f":box=1:boxcolor={BLUE}:boxborderw=8",
            txt.format(
                f=REG,
                s=esc("Code or VLA, either way the same check follows."),
                c="0x4A5568",
                z=34,
                x=60,
                y=720,
            ),
            txt.format(
                f=REG,
                s=esc("Nothing touches the robot until it passes in the twin."),
                c="0x4A5568",
                z=34,
                x=60,
                y=775,
            ),
        ]
    )
    run(
        ["-f", "lavfi", "-i", f"color=c={BG}:s={W}x{H}:r=30:d={dur}", "-vf", vf, "-t", str(dur)],
        out,
    )


def run(args: list[str], out: Path) -> None:
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        *args,
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        str(out),
    ]
    subprocess.run(cmd, check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--out", type=Path, default=ROOT / "dev/demo_video/remotion/out/linkedin_drafts"
    )
    args = ap.parse_args()
    parts = args.out / "recovery_parts"
    parts.mkdir(parents=True, exist_ok=True)

    # 4K raw: robot live view, ask card, plan card, twin verdict card, new tree node.
    robot = "2031:1524:831:219"
    shots = [
        lambda p: shot(
            p,
            FILM,
            27.0,
            3.5,
            "1100:845:60:120",
            step="1",
            title="Main policy runs in a behavior tree",
            sub="A code program, written from one demo",
        ),
        lambda p: shot(
            p,
            RAW,
            66.0,
            2.5,
            robot,
            step="2",
            title="Unseen case: a box on the plate",
            sub="The tree’s own recovery fails in the twin",
        ),
        lambda p: shot(
            p,
            RAW,
            104.8,
            3.0,
            "740:400:30:1460",
            step="2",
            title="The robot stops and asks",
            sub="A person chooses autonomous recovery",
        ),
        lambda p: card(p, 4.0),
        lambda p: shot(
            p,
            RAW,
            131.0,
            3.5,
            "733:590:33:1229",
            step="3",
            title="It writes a recovery policy",
            sub="Plan + program from the camera image, $0.044",
        ),
        lambda p: shot(
            p,
            TWIN,
            0.0,
            5.0,
            "480:360:0:0",
            speed=2.3,
            step="4",
            title="Rehearsed in the digital twin",
            sub="The real robot waits",
            label="DIGITAL TWIN · 2.3x",
        ),
        lambda p: shot(
            p,
            RAW,
            177.8,
            2.5,
            "738:306:30:1515",
            step="4",
            title="Twin verdict: it works",
            sub="Only now does the robot move",
        ),
        lambda p: shot(
            p,
            RAW,
            178.0,
            7.0,
            robot,
            speed=4.5,
            step="5",
            title="The robot runs the recovery",
            sub="Box off the plate, bowl onto it",
            label="4.5x",
        ),
        lambda p: shot(
            p,
            RAW,
            322.0,
            4.0,
            "1281:760:1848:520",
            step="6",
            title="Saved into the behavior tree",
            sub="A new recovery case, before “ask a person”",
        ),
        lambda p: shot(p, FILM, 168.0, 2.5, "1400:640:260:220"),
    ]
    files = []
    for i, make in enumerate(shots, 1):
        p = parts / f"s{i:02d}.mp4"
        make(p)
        files.append(p)
    lst = parts / "list.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    final = args.out / "recovery_square.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(lst),
            "-c",
            "copy",
            str(final),
        ],
        check=True,
    )
    print(final)


if __name__ == "__main__":
    main()
