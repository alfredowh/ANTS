"""Render a Remotion composition in frame chunks, retrying any chunk that hangs, then join.

Long 4K renders can stall under memory pressure; a chunk that exceeds its time limit is killed
and rendered again. Video chunks are rendered muted, the audio once as wav, then muxed.

    python3 dev/demo_video/render_chunks.py film out/film_v3_4k.mp4 --frames 6114

--silent-out also writes the same video with no audio track (captions-only version).
Run it under nice / taskset on a shared machine; --concurrency caps Remotion's threads.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

REMOTION = Path(__file__).resolve().parent / "remotion"
NPX = ["uvx", "--from", "nodejs-wheel", "npx", "remotion"]


def run(cmd: list[str], limit: float, tries: int = 3) -> bool:
    for k in range(tries):
        try:
            subprocess.run(
                cmd,
                cwd=REMOTION,
                check=True,
                timeout=limit,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as e:
            print(f"  retry {k + 1}: {type(e).__name__}", flush=True)
    return False


def render_range(a: argparse.Namespace, parts: Path, s: int, e: int, f: Path) -> None:
    """Render frames s..e into f; a range that keeps hanging is split in half and joined."""
    if f.is_file():
        return
    tmp = f.with_suffix(".tmp.mp4")
    print(f"frames {s}-{e}", flush=True)
    limit = max(240, (e - s + 1) * 2.5)
    cmd = [
        *NPX,
        "render",
        a.comp,
        str(tmp),
        f"--frames={s}-{e}",
        f"--scale={a.scale}",
        "--muted",
        f"--concurrency={a.concurrency}",
        "--timeout=120000",
    ]
    if run(cmd, limit=limit, tries=1 if e - s > 30 else 3):
        tmp.rename(f)
        return
    if e - s < 2:
        raise SystemExit(f"frames {s}-{e} keep failing")
    m = (s + e) // 2
    halves = [f.with_name(f"{f.stem}_a.mp4"), f.with_name(f"{f.stem}_b.mp4")]
    render_range(a, parts, s, m, halves[0])
    render_range(a, parts, m + 1, e, halves[1])
    lst = f.with_suffix(".txt")
    lst.write_text("".join(f"file '{h.name}'\n" for h in halves), encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(lst),
            "-c",
            "copy",
            str(f),
        ],
        check=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("comp")
    ap.add_argument("out")
    ap.add_argument("--frames", type=int, required=True)
    ap.add_argument("--chunk", type=int, default=600)
    ap.add_argument("--scale", default="2")
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--silent-out", help="also write a copy without audio (path in remotion/)")
    a = ap.parse_args()
    out = REMOTION / a.out
    parts = out.parent / f".{out.stem}_parts"
    parts.mkdir(parents=True, exist_ok=True)
    files = []
    for s in range(0, a.frames, a.chunk):
        e = min(s + a.chunk, a.frames) - 1
        f = parts / f"{s:06d}.mp4"
        files.append(f)
        if f.is_file():
            continue
        render_range(a, parts, s, e, f)
    lst = parts / "list.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    if a.silent_out:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(lst),
                "-map",
                "0:v",
                "-c:v",
                "copy",
                "-an",
                str(REMOTION / a.silent_out),
            ],
            check=True,
        )
        print(REMOTION / a.silent_out, flush=True)
    wav = parts / "audio.wav"
    if not wav.is_file():
        print("audio", flush=True)
        if not run([*NPX, "render", a.comp, str(wav), "--codec=wav"], limit=1800):
            raise SystemExit("audio render failed")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(lst),
            "-i",
            str(wav),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-shortest",
            str(out),
        ],
        check=True,
    )
    print(out, flush=True)


if __name__ == "__main__":
    main()
