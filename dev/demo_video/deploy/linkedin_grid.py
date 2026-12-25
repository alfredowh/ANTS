"""Record the G1 runs for the opening of the LinkedIn motion cut (composition `linkedin-recovery`).

Two sets, both HD (1280x720 run.mp4), the robot starting at the workstation (no walk):
  grid  the bowl-to-plate code main policy on many layout seeds (bowl and plate placed by the seed),
        for the "in production" 4x4 wall; the first 16 successful seeds are kept.
  fail  the same main policy with a box left on the plate (no scene check, no recovery), so it
        tries and fails; three seeds, for the "it can't do it" shot.

Tree: survey -> policy(code, bowl onto plate) -> look -> on_top_of(bowl, plate). Local MuJoCo only,
no model calls. Logged under the tree name `linkedin_grid` in the G1 tree library.

    MUJOCO_GL=egl nice -n 19 taskset -c 20-23 uv run --project ../graft python \\
        -m dev.demo_video.deploy.linkedin_grid --set grid fail

The G1 code lives in the GRAFT repo (../graft); run from the ANTS root with its env as above.
(data/g1_studio is a symlink to graft/data/g1_studio.)
    -> data/demo_video/clips/linkedin_grid/{grid,fail}/s<seed>/{run.mp4,bt_log.json}, summary.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data" / "demo_video" / "clips" / "linkedin_grid"
BOX = {"size_m": [0.06, 0.045, 0.035]}  # the box of the deploy run 20261125-095055 (env.json)

SPEC = {
    "type": "sequence",
    "name": "bowl on plate",
    "children": [
        {"type": "tool", "tool": "survey", "params": {}},
        {
            "type": "tool",
            "tool": "policy",
            "params": {
                "impl": "code",
                "pick": "bowl",
                "place_on": "plate",
                "objects_from": "survey",
                "monitor": False,
            },
        },
        {
            "type": "tool",
            "tool": "look",
            "params": {"release_first": False, "plate_memory": "footprint"},
        },
        {
            "type": "tool",
            "tool": "on_top_of",
            "params": {"object": "bowl", "target": "plate", "max_dist_m": 0.03},
        },
    ],
}


def env_for(seed: int, box: bool) -> dict:
    import numpy as np
    from graft import sim as S

    env = {
        "cell": [{"id": "workstation", "task": "bowl_to_plate"}],
        "seed": seed,
        "start": "workstation",
        "grip": "wall_normal",
        "escalation": "ask",
        "tree_name": "linkedin_grid",
        "hd": True,
        "render": True,
        "record": True,
        "monitors": {"code": "", "smolvla": ""},
        "max_robot_s": 120,
    }
    if box:  # the seed's own layout plus a box on the plate
        lay = S.Layout.sample(np.random.default_rng(seed))
        env["scene"] = {
            "bowl_xy": list(lay.bowl_xy),
            "plate_xy": list(lay.plate_xy),
            "obstacles": [],
            "plate_items": [BOX],
        }
        env["case"] = "box on the plate"
    return env


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--set", nargs="+", default=["grid", "fail"], choices=["grid", "fail"])
    ap.add_argument("--grid-seeds", default="1100-1121", help="tried in order until --keep succeed")
    ap.add_argument("--keep", type=int, default=16, help="successful grid runs to keep")
    ap.add_argument("--fail-seeds", default="1000,1001,1002")
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()
    from graft.bt_spec import run_spec

    def seeds(s: str) -> list[int]:
        if "-" in s:
            lo, hi = map(int, s.split("-"))
            return list(range(lo, hi + 1))
        return [int(x) for x in s.split(",")]

    summary_path = a.out / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else {}
    for name in a.set:
        rows = summary.setdefault(name, {})
        todo = seeds(a.grid_seeds if name == "grid" else a.fail_seeds)
        for seed in todo:
            if name == "grid" and sum(r["success"] for r in rows.values()) >= a.keep:
                break
            out = a.out / name / f"s{seed}"
            if str(seed) not in rows or not (out / "run.mp4").exists():  # resume: skip done runs
                res = run_spec(SPEC, env_for(seed, box=name == "fail"), out)
                ok = bool((res.get("truth_final") or {}).get("success"))
                rows[str(seed)] = {
                    "status": res["status"],
                    "success": ok,
                    "robot_s": res["robot_seconds"],
                    "run": str(out.relative_to(ROOT)),
                }
                summary_path.parent.mkdir(parents=True, exist_ok=True)
                summary_path.write_text(json.dumps(summary, indent=1), encoding="utf-8")
            print(name, seed, rows[str(seed)])


if __name__ == "__main__":
    main()
