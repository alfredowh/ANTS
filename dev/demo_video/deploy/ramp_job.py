"""Speed-ramped clip of a logged G1 job run: tasks at robot real time, walking and setup faster.

Speeds come from the run's own event log (bt_log.json): manipulation nodes (pick_place, drawer,
policy, saved_recovery) play at --task (default 1x robot time), look/check nodes at --ready,
walk_to at --walk. The run video plays at 2x robot time (run.mp4 lasts robot_seconds / 2), so 1x
means half video speed; the result is motion-interpolated to 30 fps. Also writes steps.json
(output-time spans, node label, station, speed) for the on-screen step list and speed badge.

    nice -n 19 uv run python dev/demo_video/deploy/ramp_job.py
    -> data/demo_video/clips/dfilm/job/job.mp4 + steps.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
RUN = REPO / "data" / "g1_studio" / "runs" / "20261124-000000_cli_job_pack_drawer"
OUT = REPO / "data" / "demo_video" / "clips" / "dfilm" / "job"

LABELS = {
    "walk_to(workstation)": "Walk to station 1",
    "walk_to(workstation_2)": "Walk to station 2",
    "walk_to(dock)": "Walk back to the dock",
    "pick_place(butter, tray)": "Pack the butter",
    "pick_place(chocolate_pudding, tray)": "Pack the chocolate pudding",
    "drawer(open)": "Open the drawer",
    "pick_place(cookies, drawer)": "Load the cookies",
    "drawer(close)": "Close the drawer",
    "survey()": "Survey the cell",
    "policy(code, survey)": "Bowl to plate (code policy)",
    "look()": "Look at the table",
    "on_top_of(bowl, plate, 0.03)": "Check: bowl on the plate",
    "scene_nominal()": "Check: scene as expected",
    "rehearse_in_twin(code)": "Rehearse the tree recovery in the twin",
    "saved_recovery()": "Saved recovery: box aside, bowl on the plate",
    "is_visible(bowl, 30)": "Check: bowl visible",
    "is_upright(bowl)": "Check: bowl upright",
}


def speed_of(node: str, a: argparse.Namespace) -> float:
    if node.startswith("walk_to"):
        return a.walk
    if node.startswith(("pick_place", "drawer(", "policy(", "saved_recovery(")):
        return a.task
    return a.ready


def label_of(node: str) -> str:
    if node in LABELS:
        return LABELS[node]
    if node.startswith("task_look"):
        return "Look at the table"
    return "Check: " + node.split("(")[0].replace("_", " ") + " (" + node.split("(")[1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=RUN)
    ap.add_argument("--walk", type=float, default=8.0, help="robot-time speed while walking")
    ap.add_argument("--task", type=float, default=1.0, help="speed for manipulation nodes")
    ap.add_argument("--ready", type=float, default=4.0, help="speed for look and check nodes")
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--t0", type=float, default=0.0, help="robot time to start at (s)")
    ap.add_argument("--t1", type=float, default=None, help="robot time to end at (s)")
    ap.add_argument(
        "--stations",
        nargs=3,
        default=["Station 1 · pack an order", "Station 2 · load a drawer", "Back to the dock"],
        help="labels: first station, second station, way home",
    )
    a = ap.parse_args()
    log = json.loads((a.run / "bt_log.json").read_text(encoding="utf-8"))
    vscale = 2.0  # robot seconds per video second (run.mp4 = robot_seconds / 2)
    station = a.stations[0]
    spans, starts = [], {}
    for e in log["events"]:
        if e.get("kind") == "start":
            starts[e["node"]] = e["t"]
        elif e.get("kind") == "end" and e["node"] in starts:
            t0, t1, node = starts.pop(e["node"]), e["t"], e["node"]
            if node == "walk_to(workstation_2)":
                station = a.stations[1]
            if node == "walk_to(dock)":
                station = a.stations[2]
            if t1 > t0:
                spans.append({"node": node, "r0": t0, "r1": t1, "speed": speed_of(node, a),
                              "label": label_of(node), "station": station})  # fmt: skip
    # fill gaps between nodes at the ready speed so nothing is skipped
    full, t = [], 0.0
    for s in spans:
        if s["r0"] > t + 1e-3:
            full.append({**s, "node": "", "r0": t, "r1": s["r0"], "speed": a.ready})
        full.append(s)
        t = s["r1"]
    t1 = a.t1 if a.t1 is not None else log["robot_seconds"]
    full = [{**s, "r0": max(s["r0"], a.t0), "r1": min(s["r1"], t1)} for s in full]
    full = [s for s in full if s["r1"] - s["r0"] > 1e-3]
    a.out.mkdir(parents=True, exist_ok=True)
    parts, steps, out_t = [], [], 0.0
    for i, s in enumerate(full):
        v0, v1 = s["r0"] / vscale, s["r1"] / vscale
        k = vscale / s["speed"]  # output seconds per video second
        parts.append(f"[0:v]trim={v0:.3f}:{v1:.3f},setpts={k:.4f}*(PTS-STARTPTS)[v{i}]")
        dur = (s["r1"] - s["r0"]) / s["speed"]
        steps.append({"t0": round(out_t, 3), "t1": round(out_t + dur, 3), "label": s["label"],
                      "station": s["station"], "speed": s["speed"], "node": s["node"]})  # fmt: skip
        out_t += dur
    graph = ";".join(parts) + ";" + "".join(f"[v{i}]" for i in range(len(full)))
    graph += f"concat=n={len(full)}:v=1:a=0,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc[o]"
    mp4 = a.out / "job.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(a.run / "run.mp4"), "-filter_complex", graph,
         "-map", "[o]", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(mp4)],
        check=True,
    )  # fmt: skip
    # hold the last frame 4 s past the end, so a scene longer than the clip never shows frame 0
    tmp = mp4.with_name("job_unpadded.mp4")
    mp4.replace(tmp)
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-vf", "tpad=stop_mode=clone:stop=120",
         "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(mp4)],
        check=True,
    )  # fmt: skip
    tmp.unlink()
    meta = {"source_run": a.run.name, "robot_seconds": log["robot_seconds"],
            "status": log["status"], "duration": round(out_t, 3), "walk": a.walk,
            "ready": a.ready, "t0": a.t0, "t1": t1, "vscale": vscale,
            "steps": [{**st, "r0": round(f["r0"], 3), "r1": round(f["r1"], 3)}
                      for st, f in zip(steps, full, strict=True)]}  # fmt: skip
    (a.out / "steps.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(mp4, f"{out_t:.1f} s from {log['robot_seconds']} robot s, {len(steps)} spans")


if __name__ == "__main__":
    main()
