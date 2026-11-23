"""Replay a hurobo hand demonstration on the GR1 humanoid (DexMimicGen TwoArmPouring scene).

The hurobo extraction gives the human pinch point (TCP) path, the pinch aperture, grasp and release
frames and the bowl and plate poses, all in the table frame (x right, y toward the far edge, z up;
the person stands at the near edge). This script maps that path onto the GR1's right hand and
drives it with robosuite's whole-body IK controller, as an open-loop replay (no feedback, no model):

* Frame: demo (x, y) -> sim (y, -x), so "toward the person" becomes "toward the robot".
* Object-relative offsets: before the lift the path is shifted so the demo grasp point lands on the
  sim bowl's rim, on the same side of the bowl the person grasped; during the carry the shift blends
  so the bowl ends centred on the pad. Distances inside each phase stay as the person moved.
* Release: hurobo's release frame fires while the hand is still high above the plate (the pinch
  loosens mid-air), so the hand stays closed until the path's low point over the plate.
* Orientation: hurobo has no hand orientation, so a fixed C-grip on the rim is used (fingers down
  outside the wall, palm facing the bowl centre, thumb over the rim inside). The hand comes down
  4 cm outside the wall and moves in before it closes.
* Hand: the six Fourier hand targets are a fixed pre-shape blended to a fixed closed shape.

Runs in the DexMimicGen venv from the ANTS root:

    MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/hurobo_to_gr1.py \
        data/hurobo_e1/demos_marker_0.06/20261016_233859.npz --out data/humanoid_replay/233859

Writes replay.mp4 (robot: front, side and a close-up of bowl and pad), side_by_side.mp4 (human
clip next to the robot), steps.jsonl (per step: phase, demo frame, TCP target, reached site
position, hand command, bowl pose and tilt, contacts) and summary.json (mapping parameters and the
bowl-on-pad check).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import dexmimicgen  # noqa: F401  registers the TwoArm* envs
import imageio.v2 as imageio
import mujoco
import numpy as np
import robosuite
import robosuite.utils.transform_utils as tu
from robosuite.controllers import load_composite_controller_config
from robosuite.utils import placement_samplers

ROBOT = "GR1FixedLowerBody"
SITE = "gripper0_right_grip_site"
# Wall contact point in the grip-site frame (site at the palm; fingers along -y, palm normal +z).
# Forward kinematics of the hand: closed, thumb tip and finger tips meet near (-0.02, -0.09, 0.057);
# open, the yawed thumb tip is at (-0.05, -0.03, 0.11) and the finger pads at z 0.016. With the wall
# here (2 cm below the rim), the open thumb sits 4 cm above the rim and 6 cm inside it. The rim is
# only 6.6 cm above the table, so the open fingers are pre-curled (0.7 rad) to clear it by ~1.4 cm.
TCP_IN_SITE = np.array([-0.02, -0.09, 0.05])
STANDOFF = 0.04  # approach this far outside the wall, then move in
# Fourier hand targets in rad: [pinky, ring, middle, index, thumb bend, thumb yaw].
HAND_OPEN = np.array([0.7, 0.7, 0.7, 0.7, 0.0, 1.3])
HAND_CLOSED = np.array([1.74, 1.74, 1.74, 1.74, 1.23, 1.3])  # at the joint limits: max squeeze
CAMERAS = ("frontview", "sideview")


def seed_placement(seed: int) -> None:
    """Make object placement reproducible.

    DexMimicGen builds its UniformRandomSamplers without an rng, so each falls back to an unseeded
    np.random.default_rng() and the scene differs on every run even with robosuite's seed.
    """
    rng = np.random.default_rng(seed)
    init = placement_samplers.ObjectPositionSampler.__init__

    def seeded_init(self, *a, rng_=rng, **k):
        k["rng"] = k.get("rng") or rng_
        init(self, *a, **k)

    placement_samplers.ObjectPositionSampler.__init__ = seeded_init


def demo_to_sim(v: np.ndarray) -> np.ndarray:
    """Table frame (person at -y) to sim world axes (robot at -x)."""
    v = np.asarray(v, dtype=float)
    return np.stack([v[..., 1], -v[..., 0], v[..., 2]], axis=-1)


def smooth(x: np.ndarray, k: int = 7) -> np.ndarray:
    pad = np.pad(x, ((k // 2, k // 2), (0, 0)), mode="edge")
    return np.stack([np.convolve(pad[:, j], np.ones(k) / k, mode="valid") for j in range(3)], 1)


def smoothstep(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def body_geometry(env, body: str) -> dict:
    """World centre, max horizontal radius and top z of a body's mesh and primitive geoms."""
    m, d = env.sim.model._model, env.sim.data._data
    bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, body)
    c = d.xpos[bid].copy()
    pts = []
    for gi in range(m.ngeom):
        if m.geom_bodyid[gi] != bid:
            continue
        R, p = d.geom_xmat[gi].reshape(3, 3), d.geom_xpos[gi]
        if m.geom_type[gi] == mujoco.mjtGeom.mjGEOM_MESH:
            mid = m.geom_dataid[gi]
            v = m.mesh_vert[m.mesh_vertadr[mid] : m.mesh_vertadr[mid] + m.mesh_vertnum[mid]]
        else:
            h = m.geom_aabb[gi][3:]
            v = np.array([[sx, sy, sz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]) * h
        pts.append(v @ R.T + p)
    pts = np.concatenate(pts)
    radius = float(np.linalg.norm(pts[:, :2] - c[:2], axis=1).max())
    return {"centre": c, "radius": radius, "top": float(pts[:, 2].max())}


def rim_grasp_rotation(u: np.ndarray) -> np.ndarray:
    """Hand orientation for a C-grip on the rim at outward horizontal direction u."""
    y = np.array([0.0, 0.0, 1.0])  # fingers (-y) point down
    z = -np.array([u[0], u[1], 0.0]) / np.linalg.norm(u[:2])  # palm faces the bowl centre
    x = np.cross(y, z)
    return np.stack([x, y, z], axis=1)


def plan(
    demo: dict, scene: dict, slow: int, grasp_depth: float, grasp_side: str
) -> tuple[list[dict], dict]:  # noqa: C901
    """Per-control-step targets (site position, rotation, hand closure) and the mapping record."""
    tcp = smooth(demo_to_sim(demo["tcp_pos_table"]))
    bowl_d = demo_to_sim(demo["t_table_bowl"][:3, 3])
    plate_d = demo_to_sim(demo["t_table_plate"][:3, 3])
    g = int(demo["grasp_frame_idx"])
    r = int(demo["release_frame_idx"])
    n = len(tcp)

    # Lift: first frame after the grasp that is 3 cm above the grasp height.
    lift = next((i for i in range(g, n) if tcp[i, 2] > tcp[g, 2] + 0.03), g + 1)
    # Place: first frame after hurobo's release frame within 1 cm of the path's low point.
    low = tcp[r:, 2].min()
    place = min(r + int(np.argmax(tcp[r:, 2] < low + 0.01)), n - 2)

    bowl, pad = scene["bowl"], scene["pad"]
    # demo: the side the person grasped; right: the bowl's right side (-y), right-hand friendly.
    side = (tcp[g] - bowl_d)[:2] if grasp_side == "demo" else np.array([0.0, -1.0])
    u = np.append(side / np.linalg.norm(side), 0.0)
    grasp_tcp = bowl["centre"] + u * bowl["radius"]
    grasp_tcp[2] = bowl["top"] - grasp_depth
    bowl_place = np.array([pad["centre"][0], pad["centre"][1], 0.0])
    bowl_place[2] = bowl["centre"][2] + (pad["top"] - scene["table_z"]) + 0.005
    place_tcp = bowl_place + (grasp_tcp - bowl["centre"])

    off_pre = grasp_tcp - tcp[g]
    off_place = place_tcp - tcp[place]
    w = smoothstep((np.arange(n) - lift) / max(place - lift, 1))
    target = tcp + (1 - w)[:, None] * off_pre + w[:, None] * off_place
    # Pre-grasp: within 10 cm above the grasp height, come straight down onto the rim (the demo's
    # height profile is kept; only x, y are pulled onto the grasp point).
    for i in range(g + 1):
        b = smoothstep(np.array((0.15 - (target[i, 2] - grasp_tcp[2])) / 0.05)).item()
        target[i, :2] = (1 - b) * target[i, :2] + b * grasp_tcp[:2]

    target[: g + 1] += u * STANDOFF
    rot = rim_grasp_rotation(u)
    site_target = target - TCP_IN_SITE @ rot.T
    grasp_site = grasp_tcp - TCP_IN_SITE @ rot.T

    def closure(i: int) -> float:
        return 1.0 if g <= i <= place else 0.0

    steps: list[dict] = []

    # Carry tilt: 0 until the lift, up to 1 within 20 demo frames, back to 0 over the last 20
    # frames before the place, so the bowl is level when it is set down.
    def tilt(i: float) -> float:
        up = smoothstep(np.array((i - lift) / 20)).item()
        down = smoothstep(np.array((place - i) / 20)).item()
        return min(up, down)

    def add(
        phase: str, frame: int, pos: np.ndarray, c: float, alpha: float = 1.0, t: float = 0.0
    ) -> None:
        steps.append(
            {
                "phase": phase,
                "frame": frame,
                "pos": pos,
                "closure": c,
                "alpha": alpha,
                "tilt": t,
                "w": 1.0 if phase in ("open", "retreat") and frame >= place else 0.0,
            }
        )

    # Reach: 2 s from the start pose to above the first demo point, rotating into the grasp pose.
    for k in range(40):
        add("reach", 0, site_target[0], 0.0, alpha=smoothstep(np.array((k + 1) / 40)).item())
    for i in range(n - 1):
        phase = "approach" if i < g else "carry" if i < place else "retreat"
        if i == g:
            for k in range(15):
                a = smoothstep(np.array((k + 1) / 15)).item()
                add("move_in", g, (1 - a) * site_target[g] + a * grasp_site, 0.0)
            for _ in range(20):
                add("close", g, grasp_site, 1.0)
            site_target[g] = grasp_site  # carry starts from the grasp, not the standoff
        if i == place:
            for _ in range(15):
                add("open", place, site_target[place], 0.0)
        for s in range(slow):
            a = s / slow
            pos = (1 - a) * site_target[i] + a * site_target[i + 1]
            add(phase, i, pos, closure(i), t=tilt(i + a) if phase == "carry" else 0.0)
            steps[-1]["w"] = float(np.interp(i + a, np.arange(n), w)) if i >= g else 0.0
    for k in range(20):
        add("retreat", n - 1, site_target[-1] + np.array([0, 0, 0.12 * (k + 1) / 20]), 0.0)

    record = {
        "frame_map": "demo (x, y, z) -> sim (y, -x, z)",
        "grasp_frame": g,
        "hurobo_release_frame": r,
        "place_frame": place,
        "lift_frame": lift,
        "hurobo_release_height_above_plate_m": float(tcp[r, 2] - plate_d[2]),
        "place_height_above_plate_m": float(tcp[place, 2] - plate_d[2]),
        "grasp_side": grasp_side,
        "grasp_side_sim": u[:2].round(3).tolist(),
        "grasp_tcp_sim": grasp_tcp.round(4).tolist(),
        "place_tcp_sim": place_tcp.round(4).tolist(),
        "bowl_radius_sim_m": round(bowl["radius"], 4),
        "demo_bowl_to_plate_m": float(np.linalg.norm((plate_d - bowl_d)[:2])),
        "sim_bowl_to_pad_m": float(np.linalg.norm((pad["centre"] - bowl["centre"])[:2])),
        "hand_rotation": rot.round(3).tolist(),
        "slow": slow,
        "grasp_depth_m": grasp_depth,
    }
    return steps, {"rot": rot, "grasp_tcp": grasp_tcp, **record}


def read_clip(path: Path, start_s: float, times: np.ndarray, height: int) -> list[np.ndarray]:
    """Frames of the source clip at the demo timestamps, resized to `height`."""
    rd = imageio.get_reader(str(path))
    fps = rd.get_meta_data()["fps"]
    want = {int(round((start_s + t) * fps)): j for j, t in enumerate(times)}
    out: list[np.ndarray | None] = [None] * len(times)
    for idx, frame in enumerate(rd):
        if idx in want:
            out[want[idx]] = frame
        if idx > max(want):
            break
    rd.close()
    last = next(f for f in out if f is not None)
    frames = []
    for f in out:
        last = f if f is not None else last
        step = max(1, last.shape[0] // height)
        frames.append(last[::step, ::step])
    return frames


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("demo", type=Path, help="hurobo demo .npz")
    ap.add_argument("--out", type=Path, default=Path("data/humanoid_replay/run"))
    ap.add_argument("--seed", type=int, default=0, help="scene placement seed")
    ap.add_argument("--slow", type=int, default=2, help="control steps per demo frame (20 Hz)")
    ap.add_argument("--grasp-depth", type=float, default=0.02, help="TCP below the bowl rim (m)")
    ap.add_argument(
        "--grasp-side",
        choices=["demo", "right"],
        default="demo",
        help="rim side: where the person grasped, or the bowl's right side (right-hand friendly)",
    )
    ap.add_argument(
        "--carry-tilt",
        type=float,
        default=0.0,
        help="wrist roll about the rim tangent during the carry (deg, sign picks the direction)",
    )
    ap.add_argument(
        "--reobserve-after-grasp",
        action="store_true",
        help="measure the bowl in the hand once after closing (sim state = perfect perception) and "
        "shift the carry so the bowl, not the planned grasp, lands on the pad",
    )
    ap.add_argument("--clip", type=Path, default=None, help="source clip (default: from the npz)")
    ap.add_argument("--no-video", action="store_true")
    args = ap.parse_args()

    demo = dict(np.load(args.demo))
    args.out.mkdir(parents=True, exist_ok=True)
    seed_placement(args.seed)
    env = robosuite.make(
        seed=args.seed,
        env_name="TwoArmPouring",
        robots=[ROBOT],
        controller_configs=load_composite_controller_config(robot=ROBOT),
        has_renderer=False,
        has_offscreen_renderer=not args.no_video,
        use_camera_obs=not args.no_video,
        camera_names=list(CAMERAS),
        camera_heights=480,
        camera_widths=640,
        ignore_done=True,
        control_freq=20,
    )
    obs = env.reset()
    for _ in range(10):  # settle objects
        obs, *_ = env.step(np.zeros(env.action_spec[0].shape))

    scene = {
        "bowl": body_geometry(env, "bowl_main"),
        "pad": body_geometry(env, "pad_main"),
        "table_z": float(env.table_offset[2]),
    }
    steps, mapping = plan(demo, scene, args.slow, args.grasp_depth, args.grasp_side)
    rot = mapping.pop("rot")
    grasp_tcp = mapping.pop("grasp_tcp")
    correction = np.zeros(3)
    observed = None

    robot = env.robots[0]
    base = obs["robot0_base_pos"]
    sid = env.sim.model.site_name2id(SITE)
    start_q = tu.mat2quat(env.sim.data.site_xmat[sid].reshape(3, 3))
    goal_q = tu.mat2quat(rot)
    start_p = env.sim.data.site_xpos[sid].copy()
    left_pos = obs["robot0_base_to_left_eef_pos"].copy()
    lsid = env.sim.model.site_name2id("gripper0_left_grip_site")
    left_aa = tu.quat2axisangle(tu.mat2quat(env.sim.data.site_xmat[lsid].reshape(3, 3)))

    closeup = None
    if not args.no_video:
        closeup = mujoco.Renderer(env.sim.model._model, 480, 640)
        cam = mujoco.MjvCamera()
        cam.lookat[:] = (scene["bowl"]["centre"] + scene["pad"]["centre"]) / 2 + [0, 0, 0.05]
        cam.distance, cam.azimuth, cam.elevation = 0.7, 90.0, -25.0  # from the robot's right
        vopt = mujoco.MjvOption()
        vopt.geomgroup[0] = 0  # hide collision geoms
    frames: list[np.ndarray] = []
    demo_frames: list[int] = []
    log = (args.out / "steps.jsonl").open("w", encoding="utf-8")
    for k, s in enumerate(steps):
        a = s["alpha"]
        q = tu.quat_slerp(start_q, goal_q, a) if s["phase"] == "reach" else goal_q
        pos = (1 - a) * start_p + a * s["pos"] if s["phase"] == "reach" else s["pos"]
        if args.reobserve_after_grasp and s["phase"] == "carry" and observed is None:
            # One look at the bowl in the hand: where it sits vs. where the plan assumed it.
            bowl_now = env.sim.data.body_xpos[env.obj_body_id["bowl"]].copy()
            tcp_reached = env.sim.data.site_xpos[sid] + rot @ TCP_IN_SITE
            planned = grasp_tcp - scene["bowl"]["centre"]
            correction = (tcp_reached - bowl_now) - planned
            observed = {"step": k, "bowl_in_hand_error_m": np.round(correction, 4).tolist()}
        pos = pos + s["w"] * correction
        if s["tilt"] > 0:  # rotate the hand about the rim tangent, pivoting at the grasp point
            r_tilt = tu.quat2mat(
                tu.axisangle2quat(rot[:, 0] * np.radians(args.carry_tilt) * s["tilt"])
            )
            tcp_now = pos + rot @ TCP_IN_SITE
            pos = tcp_now - (r_tilt @ rot) @ TCP_IN_SITE
            q = tu.mat2quat(r_tilt @ rot)
        hand = (1 - s["closure"]) * HAND_OPEN + s["closure"] * HAND_CLOSED
        action = robot.create_action_vector(
            {
                "right": np.concatenate([pos - base, tu.quat2axisangle(q)]),
                "left": np.concatenate([left_pos, left_aa]),
                "right_gripper": hand,
                "left_gripper": np.zeros(6),
            }
        )
        obs, *_ = env.step(action)
        bowl_pos = env.sim.data.body_xpos[env.obj_body_id["bowl"]]
        bowl_z = env.sim.data.body_xmat[env.obj_body_id["bowl"]].reshape(3, 3)[:, 2]
        log.write(
            json.dumps(
                {
                    "step": k,
                    "phase": s["phase"],
                    "demo_frame": s["frame"],
                    "site_target": np.round(pos, 4).tolist(),
                    "site_reached": np.round(env.sim.data.site_xpos[sid], 4).tolist(),
                    "hand_cmd": np.round(hand, 3).tolist(),
                    "bowl_pos": np.round(bowl_pos, 4).tolist(),
                    "bowl_tilt_deg": round(
                        float(np.degrees(np.arccos(np.clip(bowl_z[2], -1, 1)))), 1
                    ),
                    "tilt_cmd": round(s["tilt"] * args.carry_tilt, 1),
                    "hand_bowl_contact": bool(env.check_contact(robot.gripper["right"], env.bowl)),
                    "bowl_pad_contact": bool(env.check_contact(env.pad, env.bowl)),
                }
            )
            + "\n"
        )
        if not args.no_video:
            closeup.update_scene(env.sim.data._data, camera=cam, scene_option=vopt)
            views = [obs[f"{c}_image"][::-1] for c in CAMERAS] + [closeup.render()]
            frames.append(np.concatenate(views, axis=1))
            demo_frames.append(s["frame"])
    log.close()

    bowl_pos = env.sim.data.body_xpos[env.obj_body_id["bowl"]].copy()
    z_axis = env.sim.data.body_xmat[env.obj_body_id["bowl"]].reshape(3, 3)[:, 2]
    pad_xy = env.sim.data.body_xpos[env.obj_body_id["pad"]][:2]
    lifted = max(json.loads(line)["bowl_pos"][2] for line in (args.out / "steps.jsonl").open())
    check = {
        "bowl_on_pad_contact": bool(env.check_contact(env.pad, env.bowl)),
        "bowl_upright": bool(1.0 - z_axis[2] < 0.05),
        "bowl_to_pad_xy_m": round(float(np.linalg.norm(bowl_pos[:2] - pad_xy)), 4),
        "bowl_max_lift_m": round(lifted - float(scene["bowl"]["centre"][2]), 4),
    }
    check["success"] = (
        check["bowl_on_pad_contact"] and check["bowl_upright"] and check["bowl_to_pad_xy_m"] < 0.06
    )
    summary = {
        "demo": str(args.demo),
        "seed": args.seed,
        "steps": len(steps),
        "carry_tilt_deg": args.carry_tilt,
        "reobserve_after_grasp": observed,
        **mapping,
        **check,
    }
    (args.out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(check))

    if not args.no_video:
        imageio.mimwrite(
            args.out / "replay.mp4", frames, fps=20 * 2 // args.slow, macro_block_size=8
        )
        clip = args.clip or Path("hurobo") / str(demo["source_video"])
        if clip.exists():
            human = read_clip(clip, float(demo["source_start_time_s"]), demo["timestamps_s"], 480)
            h = frames[0].shape[0]
            side = []
            for f, i in zip(frames, demo_frames, strict=True):
                hf = human[min(i, len(human) - 1)]
                hf = (
                    hf[:h]
                    if hf.shape[0] >= h
                    else np.pad(hf, ((0, h - hf.shape[0]), (0, 0), (0, 0)))
                )
                w = f.shape[1] // (len(CAMERAS) + 1)  # one view: frontview first, close-up last
                side.append(np.concatenate([hf, f[:, :w], f[:, -w:]], axis=1))
            imageio.mimwrite(
                args.out / "side_by_side.mp4", side, fps=20 * 2 // args.slow, macro_block_size=8
            )
    env.close()


if __name__ == "__main__":
    main()
