"""Smoke test for the humanoid simulator (DexMimicGen on robosuite 1.5, MuJoCo).

Builds the three GR1 humanoid tasks with dexterous hands headless, steps each 100 times with zero
actions, saves a frontview and agentview frame per task and prints action size, build time, step
time and the task success check. Runs in the separate DexMimicGen venv, not the ANTS env:

    MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/dexmimicgen_smoke.py data/humanoid_smoke

Run it from the ANTS repo root, not from inside sims/ (the source folders shadow the packages).
"""

import sys
import time
from pathlib import Path

import dexmimicgen  # noqa: F401  registers the TwoArm* envs
import imageio
import numpy as np
import robosuite
from robosuite.controllers import load_composite_controller_config

TASKS = {
    "TwoArmPouring": "GR1FixedLowerBody",
    "TwoArmCoffee": "GR1FixedLowerBody",
    "TwoArmCanSortRandom": "GR1ArmsOnly",
}
CAMERAS = ("frontview", "agentview")


def main(out: Path, steps: int = 100) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for env_name, robot in TASKS.items():
        t0 = time.time()
        env = robosuite.make(
            env_name=env_name,
            robots=[robot],
            controller_configs=load_composite_controller_config(robot=robot),
            has_renderer=False,
            has_offscreen_renderer=True,
            ignore_done=True,
            use_camera_obs=True,
            camera_names=list(CAMERAS),
            camera_heights=480,
            camera_widths=640,
            control_freq=20,
        )
        obs = env.reset()
        t1 = time.time()
        low, _ = env.action_spec
        for _ in range(steps):
            obs, _, _, _ = env.step(np.zeros_like(low))
        step_ms = (time.time() - t1) / steps * 1000
        for cam in CAMERAS:
            imageio.imwrite(out / f"{env_name}_{cam}.png", obs[f"{cam}_image"][::-1])
        print(
            f"{env_name}: robot={robot} action_dim={low.shape[0]} "
            f"build+reset={t1 - t0:.1f}s step={step_ms:.0f}ms success={env._check_success()}"
        )
        env.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/humanoid_smoke"))
