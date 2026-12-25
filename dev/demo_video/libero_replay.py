"""Render a LIBERO human teleoperation demo (stored simulator states) to an mp4, no policy.

Used for the demo film's "new task" scene. Demo files come from the LIBERO datasets on Hugging
Face (yifengzhu-hf/LIBERO-datasets, Apache-2.0). Run with ASPIRE's LIBERO Python:

    cd ASPIRE && MUJOCO_GL=egl LIBERO_CONFIG_PATH=$PWD/.libero .venv-libero/bin/python \
        ../dev/demo_video/libero_replay.py ../data/libero_demos/<task>_demo.hdf5 --out clip.mp4
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import h5py


def _bddl_path(attr_bddl: str) -> str:
    try:
        from libero import get_libero_path
    except ImportError:
        from libero.libero import get_libero_path
    rel = attr_bddl.split("bddl_files/", 1)[1].replace("libero_100", "libero_90")
    return str(Path(get_libero_path("bddl_files")) / rel)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("h5", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--demo", default="demo_0")
    ap.add_argument("--camera", default="agentview")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--fps", type=int, default=20)
    a = ap.parse_args()
    try:
        from libero.envs import OffScreenRenderEnv
    except ImportError:
        from libero.libero.envs import OffScreenRenderEnv

    f = h5py.File(a.h5, "r")
    attrs = f["data"].attrs
    env = OffScreenRenderEnv(
        bddl_file_name=_bddl_path(attrs["bddl_file_name"]), camera_heights=128, camera_widths=128
    )
    env.reset()
    sim = env.sim
    states = f["data"][a.demo]["states"][()]
    print(json.loads(attrs["problem_info"])["language_instruction"], len(states), "steps")
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{a.width}x{a.height}",
            "-r",
            str(a.fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            str(a.out),
        ],
        stdin=subprocess.PIPE,
    )
    for s in states:
        sim.set_state_from_flattened(s)
        sim.forward()
        img = sim.render(camera_name=a.camera, width=a.width, height=a.height)[::-1]
        ff.stdin.write(img.tobytes())
    ff.stdin.close()
    ff.wait()
    env.close()
    print(a.out)


if __name__ == "__main__":
    main()
