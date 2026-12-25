"""Retime a recorded behavior-tree take to a re-ramped job clip, without recording it again.

record_job_tree.py logs, for every tip event, the take time and the robot time. After ramp_job.py
writes a new steps.json (other speeds or another --t1), this maps each new span's robot interval
onto the old take through those events (take time interpolated over robot time), cuts that part of
the take and stretches it to the span's new length. Output: <new job>/tree/raw.mp4 that starts at
clip time 0, and a timeline.json whose tip times are the new clip times (offset 0 in film.py).
Replay footage only: no simulator, no model calls.

    uv run python dev/demo_video/deploy/retime_tree.py \\
        --take data/demo_video/clips/dfilm/job2/tree \\
        --steps data/demo_video/clips/dfilm/job2_3x/steps.json
"""

from __future__ import annotations

import argparse
import bisect
import json
import subprocess
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--take", type=Path, required=True, help="tree folder: raw.mp4, timeline.json")
    ap.add_argument("--steps", type=Path, required=True, help="new steps.json from ramp_job.py")
    a = ap.parse_args()
    tl = json.loads((a.take / "timeline.json").read_text(encoding="utf-8"))
    steps = json.loads(a.steps.read_text(encoding="utf-8"))["steps"]
    tips = sorted((e["robot_t"], e["t"]) for e in tl["events"] if e.get("kind") == "tip")
    rs, ts = [r for r, _ in tips], [t for _, t in tips]

    def take_t(r: float) -> float:
        i = bisect.bisect_left(rs, r)
        if i <= 0:
            return ts[0] - (rs[0] - r) * (ts[1] - ts[0]) / max(rs[1] - rs[0], 1e-6)
        if i >= len(rs):
            return ts[-1] + (r - rs[-1]) * (ts[-1] - ts[-2]) / max(rs[-1] - rs[-2], 1e-6)
        r0, r1, t0, t1 = rs[i - 1], rs[i], ts[i - 1], ts[i]
        return t0 + (r - r0) * (t1 - t0) / max(r1 - r0, 1e-6)

    def clip_t(r: float) -> float | None:
        for st in steps:
            if st["r0"] - 1e-3 <= r <= st["r1"] + 1e-3:
                return st["t0"] + (r - st["r0"]) / st["speed"]
        return None

    parts = []
    for i, st in enumerate(steps):
        a0, a1 = max(0.0, take_t(st["r0"])), take_t(st["r1"])
        a1 = max(a1, a0 + 1 / 30)
        k = (st["t1"] - st["t0"]) / (a1 - a0)
        parts.append(f"[0:v]trim={a0:.3f}:{a1:.3f},setpts={k:.4f}*(PTS-STARTPTS)[v{i}]")
    graph = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(len(steps)))
    graph += f"concat=n={len(steps)}:v=1:a=0,fps=30,tpad=stop_mode=clone:stop=120[o]"
    out = a.steps.parent / "tree"
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(a.take / "raw.mp4"), "-filter_complex", graph,
         "-map", "[o]", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
         str(out / "raw.mp4")],
        check=True,
    )  # fmt: skip
    events = []
    for e in tl["events"]:
        if e.get("kind") != "tip":
            continue
        c = clip_t(e["robot_t"])
        if c is not None:
            events.append({**e, "t": round(c, 3)})
    meta = {**{k: v for k, v in tl.items() if k != "events"}, "duration": steps[-1]["t1"],
            "source_run": f"{tl['source_run']}; retimed to {a.steps.as_posix()} by retime_tree.py",
            "events": events}  # fmt: skip
    (out / "timeline.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(out / "raw.mp4", f"{steps[-1]['t1']:.1f} s, {len(events)} tip events")


if __name__ == "__main__":
    main()
