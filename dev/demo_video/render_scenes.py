"""Render the film as one video file per scene, then join them with the full audio mix.

Each segment is the frame range of one scene in remotion/public/film/film.json, rendered from
the full composition (so transitions across a cut stay identical). After editing a scene, render
only that one again with --only and rejoin; the rest is reused.

    python3 dev/demo_video/render_scenes.py --name v3                 # all missing segments + join
    python3 dev/demo_video/render_scenes.py --name v3 --only v08-repair   # redo one scene + join
    python3 dev/demo_video/render_scenes.py --data dfilm --comp dfilm --name deploy --stems

Output: remotion/out/<name>_segments/<scene>.mp4 (muted), <name>_4k.mp4 (film with music) and
<name>_4k_voice_only.mp4 (same picture, voice and effects without music). The composition
<comp>-voice must exist (same film, withMusic false). --stems also writes, for editing:
<scene>.wav (that scene's voice and effects), music.wav (whole track), <name>_silent.mp4.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from render_chunks import NPX, REMOTION, render_range, run


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="film_v3")
    ap.add_argument("--only", nargs="*", default=[], help="scene ids to render again")
    ap.add_argument("--scale", default="2")
    ap.add_argument("--comp", default="film")
    ap.add_argument("--data", default="film", help="public/<data>/film.json")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--stems", action="store_true")
    a = ap.parse_args()
    film = json.loads((REMOTION / "public" / a.data / "film.json").read_text(encoding="utf-8"))
    fps = film.get("fps", 30)
    total = round(film["duration"] * fps)
    seg = REMOTION / "out" / f"{a.name}_segments"
    seg.mkdir(parents=True, exist_ok=True)
    files = []
    for i, sc in enumerate(film["scenes"]):
        s = round(sc["start"] * fps)
        nxt = film["scenes"][i + 1]["start"] if i + 1 < len(film["scenes"]) else None
        e = (round(nxt * fps) if nxt is not None else total) - 1
        f = seg / f"{i + 1:02d}_{sc['id']}.mp4"
        if sc["id"] in a.only:
            for old in seg.glob(f"{f.stem}*"):
                old.unlink()
        render_range(a, seg, s, e, f)
        files.append(f)
    for comp, wav_name, out_name in (
        (a.comp, "audio_music.wav", f"{a.name}_4k.mp4"),
        (f"{a.comp}-voice", "audio_voice.wav", f"{a.name}_4k_voice_only.mp4"),
    ):
        wav = seg / wav_name
        if a.only or not wav.is_file():
            print(f"audio {comp}", flush=True)
            if not run([*NPX, "render", comp, str(wav), "--codec=wav"], limit=1800):
                raise SystemExit("audio render failed")
        lst = seg / "list.txt"
        lst.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
        out = REMOTION / "out" / out_name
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
    if a.stems:
        stems(a, film, seg, files)


def stems(a: argparse.Namespace, film: dict, seg: Path, files: list[Path]) -> None:
    """Per-scene voice+sfx wavs, the music track and a silent join, for editing elsewhere."""
    voice = seg / "audio_voice.wav"
    for f, sc in zip(files, film["scenes"], strict=True):
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-ss",
                str(sc["start"]),
                "-t",
                str(sc["duration"]),
                "-i",
                str(voice),
                str(f.with_suffix(".wav")),
            ],
            check=True,
        )
    if film.get("music"):
        src = REMOTION / "public" / film["music"]
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), str(seg / "music.wav")],
            check=True,
        )
    out = REMOTION / "out" / f"{a.name}_silent.mp4"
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
            str(seg / "list.txt"),
            "-an",
            "-c:v",
            "copy",
            str(out),
        ],
        check=True,
    )
    print(out, "+ per-scene wavs + music.wav in", seg, flush=True)


if __name__ == "__main__":
    main()
