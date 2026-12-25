"""Assemble the deployment film (part two) from script.json and the G1 studio takes.

    uv run python dev/demo_video/deploy/film.py lines   # -> data/demo_video/deploy_film/lines.json
    (tts)  env -u VIRTUAL_ENV uv run --project ../workbench/modules/tts-chatterbox \
             python dev/demo_video/tts_lines.py --film data/demo_video/deploy_film \
             --out dev/demo_video/remotion/public/dfilm/voice          # default voice, no --ref
    uv run python dev/demo_video/deploy/film.py build [--theme light|dark]   # -> dfilm/film.json
    uv run python dev/demo_video/deploy/film.py build --version v3   # script_v3.json -> dfilm3/

Versions: v2 (script.json, public/dfilm, data/demo_video/deploy_film) and v3 (script_v3.json,
public/dfilm3, data/demo_video/deploy_film_v3: mission card, two-station job with its live tree,
policy kinds, box-on-plate rehearsal). Voice per version: --out .../public/<dfilm|dfilm3>/voice.

Voice line and caption come from script.json (the "ANTS Deployment Video Script" artifact);
how each scene is shown is SCENES below. Same rules as the development film (film.py): each
scene lasts max(footage, voice + PAD), cuts snap to the 124 BPM beat grid, same sfx;
own music (deploy/music.py).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FILM = REPO / "data" / "demo_video" / "deploy_film"
CLIPS = REPO / "data" / "demo_video" / "clips"
PUBLIC = CLIPS  # remotion/public links here
PAD = 0.8
MAX_RATE = 2.0
BPM = 124  # deploy/music.py tempo
STEP = 2 * 60 / BPM
TONES = {"calm": (0.4, 0.5), "neutral": (0.5, 0.5), "warm": (0.6, 0.45)}

THEME = "light"  # studio takes: g1_<take>_light (record_g1.py --theme light) or g1_<take> (dark)
R26 = "g1_studio/runs/20261124-105454_bowl_cell_twin_v2_F26_s1000"  # grip D, wrist-spin fix
R26_V3 = "g1_studio/runs/20261124-221939_bowl_cell_twin_v2_F26_s1000"  # grip D start pose
VERSIONS = {
    "v2": {"script": "script.json", "public": "dfilm", "film": "deploy_film"},
    "v3": {"script": "script_v3.json", "public": "dfilm3", "film": "deploy_film_v3"},
    "b": {"script": "script_b.json", "public": "dfilmb", "film": "deploy_film_b"},
    # version B in the user's cloned voice (tts_lines.py --ref data/demo_video/tts/voice_ref.wav)
    "bme": {"script": "script_b.json", "public": "dfilmbme", "film": "deploy_film_bme"},
}
STUDIO = "deploy_studio_box_on_plate"  # record_deploy_studio.py: live run 20261125-095055 (SUCCESS)
VERSION = "v2"

SCENES: dict[str, dict] = {
    "d01-logo": {"kind": "card", "card": "deploy", "tone": "warm", "min": 5},
    "d02-recap": {"kind": "chips", "tone": "calm", "min": 6, "title": "Deployment phase",
                  "chips": ["Behavior trees", "Rehearse in a twin", "Autonomous recovery"]},
    "d03-problem": {"kind": "stills", "tone": "neutral", "min": 12, "stills": [
        ["dfilm/stills/slip.mp4", "Bowl slips"], ["dfilm/stills/box.mp4", "Box on the plate"],
        ["dfilm/stills/upside.mp4", "Bowl upside down"]]},
    "d04-tree": {"kind": "screen", "clip": "g1_tree", "tone": "calm", "segs": [[2.0, 14.5]],
                 "cam": [["tree_static", 1.45]]},
    "d05-stations": {"kind": "screen", "clip": "g1_stations", "tone": "calm",
                     "segs": [[49.5, 62.0]], "cam": [["t003_tree", 1.35]]},
    "d05b-robot": {"kind": "robot", "tone": "calm", "job": "dfilm/job"},
    "d06-leaves": {"kind": "screen", "clip": "g1_leaves", "tone": "calm", "segs": [[1.0, 18.0]],
                   "cam": [["builder", 2.3], ["tree_vla", 1.45]]},
    "d07-failure": {"kind": "screen", "clip": "g1_f26", "tone": "calm", "segs": [[1.5, 7.5]],
                    "cam": [["t004_live", 1.9]]},
    "d08-twin": {"kind": "screen", "clip": "g1_tree", "tone": "calm", "segs": [[10.8, 36.2]],
                 "cam": [["twin_appears", 1.9]]},
    "d09-writer": {"kind": "screen", "clip": "g1_f26", "tone": "calm", "segs": [[6.0, 31.3]],
                   "cam": [["twin_appears", 1.8], ["result_final", 1.9]],
                   "code": {"file": f"dfilm/code/{Path(R26).name}_recovery_01.py",
                            "title": "Written by the policy generator · passed in the twin",
                            "at": 3.0, "dur": 7.5}},
    "d10-decline": {"kind": "screen", "clip": "g1_f25", "tone": "calm", "segs": [[2.0, 21.0]],
                    "cam": [["twin_appears", 1.9]]},
    "d11-forms": {"kind": "grid", "tone": "calm", "min": 18},
    "d12-gate": {"kind": "gate", "tone": "calm", "min": 13},
    "d13-library": {"kind": "screen", "clip": "g1_library", "tone": "calm", "segs": [[1.0, 18.5]],
                    "cam": [["treelib", 2.3], ["lib_after_1", 2.3]]},
    "d14-close": {"kind": "card", "card": "close_deploy", "tone": "warm", "min": 5},
    # v3
    "a01-mission": {"kind": "card", "card": "logo", "tone": "warm", "min": 5},  # = dev film v01
    "a04-job": {"kind": "jobtree", "tone": "calm", "job": "dfilm/job2"},
    "a05-kinds": {"kind": "kinds", "tone": "calm", "min": 13},
    "a06-rehearse": {"kind": "rehearse", "tone": "calm", "min": 31},
    "a09-code": {"kind": "screen", "clip": "g1_f26", "tone": "calm", "segs": [[30.0, 41.5]],
                 "cam": [["result_final", 1.7]],
                 "code": {"file": f"dfilm/code/{Path(R26_V3).name}_recovery_01.py",
                          "title": "Written by the policy generator · passed in the twin",
                          "at": 0.6, "dur": 7.0}},
    # studio chat of the live Deploy-tab run (v3 scenes 6-7 and version B); "raw": no theme suffix
    "a06-studio": {"kind": "screen", "clip": STUDIO, "raw": True, "tone": "calm",
                   "segs": [[100.9, 131.5], [176.0, 212.0]],  # chat, then the recovery motion
                   "cam": [["flow_escalate", 1.2], ["ask_card", 1.9], ["rehearse", 1.25],
                           ["code_msg", 1.7], ["live_recover", 1.35]]},
    "a09-newtree": {"kind": "screen", "clip": STUDIO, "raw": True, "tone": "calm",
                    "segs": [[316.5, 343.0]],
                    "cam": [["tree_card", 1.8], ["new_tree", 1.25], ["palette", 1.3],
                            ["dropped", 1.3]]},
    "b02-handover": {"kind": "screen", "clip": "deploy", "raw": True, "tone": "calm",
                     "segs": [[3.5, 15.0]], "cam": [["typed_deploy", 1.8], ["deploy_reply", 1.8]]},
    "b04-prompt": {"kind": "screen", "clip": STUDIO, "raw": True, "tone": "calm",
                   "segs": [[3.0, 24.5]],
                   "cam": [["prompt", 1.7], ["popup", 1.45], ["odd_select", 1.9],
                           ["flow_plan", 1.1]]},
    # tasks at 3x, cut after the butter pack (ramp_job.py --task 3 --t1 60; retime_tree.py)
    "b05-run": {"kind": "jobflow", "tone": "calm", "job": "dfilm/job2_3x",
                "jobdone": False},
    # tree v4 (saved recovery gen_1dbb5b5d) on the same box-on-plate job: run 20261125-115807
    # tasks at 3x, cut before the walk to station 2 (ramp_job.py --task 3 --t1 30.8; retime_tree.py)
    "b09-continue": {"kind": "jobflow", "tone": "calm", "job": "dfilm/job3_3x",
                "jobdone": False},
}  # fmt: skip
# version B: the live recovery motion (second segment) plays at 3x; [a, b, rate] overrides the rate
SCENES["b07-recover"] = {**SCENES["a06-studio"], "segs": [[100.9, 131.5], [176.0, 212.0, 3.0]]}
SCENES["b10-newtree"] = SCENES["a09-newtree"]


def tree_camera(job: str, steps: list[dict]) -> dict:
    """Tree take synced to the ramped job clip: the take's start offset and the camera path.

    Each logged tip event has its take time and robot time; robot time maps to clip time through
    the spans of steps.json. The offset is the median of (take time - clip time); camera points
    are the highlighted block's centre at clip time, smoothed over 1 s.
    """
    tl = json.loads((PUBLIC / job / "tree" / "timeline.json").read_text("utf-8"))
    tips = [e for e in tl["events"] if e.get("kind") == "tip" and e.get("box")]

    def clip_t(rt: float) -> float | None:
        for st in steps:
            if st["r0"] - 1e-3 <= rt <= st["r1"] + 1e-3:
                return st["t0"] + (rt - st["r0"]) / st["speed"]
        return None

    pairs = [(e, clip_t(e["robot_t"])) for e in tips]
    pairs = [(e, c) for e, c in pairs if c is not None]
    diffs = sorted(e["t"] - c for e, c in pairs)
    offset = diffs[len(diffs) // 2]
    pts = [[round(c, 3), e["box"]["x"] + min(e["box"]["width"], 240) / 2,
            e["box"]["y"] + min(e["box"]["height"], 60) / 2] for e, c in pairs]  # fmt: skip
    cam = []
    for c, _x, _y in pts:
        near = [q for q in pts if abs(q[0] - c) <= 0.5]
        cam.append(
            [
                c,
                round(sum(q[1] for q in near) / len(near)),
                round(sum(q[2] for q in near) / len(near)),
            ]
        )
    return {
        "src": f"{job}/tree/raw.mp4",
        "offset": round(offset, 3),
        "cam": cam[::2],
        "page": [tl["width"], tl["height"]],
    }


def script() -> dict:
    return json.loads((HERE / VERSIONS[VERSION]["script"]).read_text(encoding="utf-8"))


def lines() -> None:
    out = []
    for s in script()["scenes"]:
        ex, cfg = TONES[SCENES[s["id"]]["tone"]]
        out.append(
            {"id": s["id"], "text": s["transcript"].strip(), "exaggeration": ex, "cfg_weight": cfg}
        )
    film_dir().mkdir(parents=True, exist_ok=True)
    (film_dir() / "lines.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(film_dir() / "lines.json", len(out), "lines")


def film_dir() -> Path:
    return REPO / "data" / "demo_video" / VERSIONS[VERSION]["film"]


def segments(spec: dict, timeline: dict, need: float) -> list[list[float]]:
    """'auto': the whole take minus the first second; 'twin': from just before the twin appears."""
    segs = spec["segs"]
    if isinstance(segs, list):
        return segs
    ev = {e["name"]: e["t"] for e in timeline["events"]}
    end = timeline["duration"] - 0.5
    if segs == "twin" and "twin_appears" in ev:
        a = max(1.0, ev["twin_appears"] - 4.0)
        return [[a, min(end, a + max(need * MAX_RATE, 12.0))]]
    return [[1.0, end]]


def build() -> None:
    sc = script()
    voice = {
        v["id"]: v for v in json.loads((film_dir() / "voice.json").read_text("utf-8"))["lines"]
    }
    scenes, t = [], 0.0
    for s in sc["scenes"]:
        spec = dict(SCENES[s["id"]])
        v = voice.get(s["id"])
        need = (v["seconds"] + PAD) if v else 0.0
        footage, rate = spec.get("min", 0.0), 1.0
        if spec["kind"] == "screen":
            if THEME != "dark" and not spec.get("raw"):
                spec["clip"] = f"{spec['clip']}_{THEME}"
            tl = json.loads((CLIPS / spec["clip"] / "timeline.json").read_text("utf-8"))
            spec["segs"] = segments(spec, tl, need)
            spec["timeline"] = tl
            footage = sum(sg[1] - sg[0] for sg in spec["segs"])
            rate = min(MAX_RATE, max(1.0, footage / (need + 1.5)))
            footage = sum((sg[1] - sg[0]) / (sg[2] if len(sg) > 2 else rate) for sg in spec["segs"])
            spec["rate"] = round(rate, 3)
        if spec["kind"] == "robot":
            meta = json.loads((PUBLIC / spec["job"] / "steps.json").read_text("utf-8"))
            spec["job"] = {"src": f"{spec['job']}/job.mp4", "steps": meta["steps"]}
            footage = meta["duration"] + 0.5
        if spec["kind"] in ("jobtree", "jobflow"):
            job = spec["job"]
            meta = json.loads((PUBLIC / job / "steps.json").read_text("utf-8"))
            spec["job"] = {"src": f"{job}/job.mp4", "steps": meta["steps"]}
            spec["tree"] = tree_camera(job, meta["steps"])
            footage = meta["duration"] + 0.5
        if "code" in spec:
            spec["code"] = {
                **spec["code"],
                "text": (PUBLIC / spec["code"]["file"]).read_text("utf-8"),
            }
        dur = max(footage, need)
        dur = math.ceil(dur / STEP - 1e-6) * STEP
        scenes.append({**spec, "id": s["id"], "start": round(t, 3), "duration": round(dur, 3),
                       "caption": s["caption"], "voice": v["file"] if v else None})  # fmt: skip
        t += dur
    pub = VERSIONS[VERSION]["public"]
    out = PUBLIC / pub
    out.mkdir(parents=True, exist_ok=True)
    film = {"theme": THEME, "version": VERSION, "fps": 30, "width": 1920, "height": 1080,
            "duration": round(t, 3), "scenes": scenes, "music": f"{pub}/music.wav",
            "bpm": BPM}  # fmt: skip
    (out / "film.json").write_text(json.dumps(film, indent=1), encoding="utf-8")
    print(f"{out / 'film.json'}  {t:.1f} s, {len(scenes)} scenes")
    for s in scenes:
        print(f"  {s['id']:14s} {s['start']:6.1f}  {s['duration']:5.1f} s  rate {s.get('rate', 1)}")


if __name__ == "__main__":
    if "--theme" in sys.argv:
        THEME = sys.argv[sys.argv.index("--theme") + 1]
    if "--version" in sys.argv:
        VERSION = sys.argv[sys.argv.index("--version") + 1]
    {"lines": lines, "build": build}[sys.argv[1]]()
