# cuRobo experiments: consolidated results, config and recommendation (2026-11-28)

One place for every cuRobo experiment run so far, the configuration
each used, the setup we recommend, and the best solutions with the reason. Numbers come from logged
runs; each row names its source. Where the raw run folder is no longer on disk, the row says so and
cites the note that recorded it.

Tools and the wine-rack study: [`dev/curobo/README.md`](../../dev/curobo/README.md). The working notes
behind this page (`curobo-notes-2026-11-05.md`, `experiment-06-08-curobo.md`,
`experiment-09-11-curobo-attach.md`, `handoff-curobo-debug.md`) are local dev notes, not in git. Machine-readable recommended setup: [`dev/curobo/recommended_config.json`](../../dev/curobo/recommended_config.json).

## Recommended setup (and why)

| Setting | Value | Why (evidence) |
|---|---|---|
| Planner | `curobo-sam3` (cloud from depth, robot pixels removed by SAM 3 "robot arm"/"robot gripper") | Matches the privileged simulator mask: dev study configs 5 and 6 are identical runs (0 rack contact, bowl-plate 0.040 m); exp07 (perceived) and exp08 (simulator) both solve 2 of 3. No simulator state needed. |
| Service | `dev/curobo/service_dev.py`, port 8118, `ANTS_CARVE_MARGIN_M=0.0` (= 1 cm effective) | Stock 5 cm robot carve erases the wine rack: points within 5 cm of the contact drop 92 → 4, and the gripper presses the rack for 410 to 478 steps (dev study configs 1 to 3). Set it explicitly: `service_dev.py` defaults to 0.02. |
| Robot config | `dev/curobo/franka_attach.yml` (64 `attached_object` slots instead of 4) | Room for the ~42 held-bowl spheres. |
| Held bowl | attached as spheres, known profile (rings 0/1.24/3.72/6.2 cm, radii 2.79/5.62/6.67/6.58 cm), `sphere_r` 0.015, sticky latch, in the `panda_hand` frame (`EE_IN_HAND_Z_M = 0.0965`) | C0 multi-seed: attach 9/15 successes, 29 refusals vs sparse 4/15, 39; 0 planned-colliding goals in both, so no new false positives. Before the frame fix the spheres sat 9.65 cm too high, inside the wrist, and caused `self_collision` refusals. |
| Manipulated object exclusion | `exclude_radius_m` 0.12 | Used in every run since exp06. |
| Voxel | 0.01 m | Logged in every plan call (`voxel_size_m`). Not swept (H3 untested). |
| Success rule | `ontop` area rule, `min_fraction` 0.5, plate-factor tolerance | Launcher scaled the tolerance by the bowl's factor (1.227) instead of the plate's (1.855); fixed before exp06. |
| Process | one simulator at a time, `--init-mode seeded`, tune on seeds 51 to 65 only | Parallel replays overwrite the shared `attach.json` and produce fake 0-step runs (happened twice). |

**Status:** best measured setup, not confirmed. It holds on seed 51 for all 5 replayed programs but
only 9 of 15 runs succeed across acceptance seeds 51 to 53. The labeler calls all 29 remaining
refusals free (false negatives).

## Best solutions

1. **Cleanest single run (dev study, config 6):** scene-aware transit with the SAM 3 robot mask plus
   the orbit skill (`dev/curobo/programs/exp3_a2_orbit.py`). 0 forbidden-contact steps, bowl-plate
   0.040 m, the only kind of run that passes the plate-scaled tolerance *and* is collision-free (config
   5 is identical with the privileged mask). Why: cuRobo correctly refuses the original release pose
   (rack) and accepts a pose orbited 90 degrees around the bowl.
2. **Best planner configuration across seeds:** attach mode with the frame fix (C0 table below), 9/15
   vs 4/15 for sparse.
3. **Most robust programs under attach (C0):** `exp10_clip233832_a2` (seeds 51 and 52 succeed, 0
   refusals each) and `exp10_nodemo_a3` (51 and 52 succeed, 0 refusals). `exp10_clip233859_a3`
   succeeds on 51 and 52.
4. **Same program, sparse vs attach (curobo_debug, seed 51):** the exp03 attempt-4 program fails on
   cuRobo with 15 of 26 plans refused (`a4b`) and succeeds with the held bowl attached, 6 of 24
   refused (`attach_sam2`). This was the first evidence for the attach.

## All experiments

### 1. Dev study: wine-rack contact (2026-11-01/02)

Exp 3 clip 233859 attempt 2, `libero_goal_swap` task 8, seed 51, bowl x1.227, plate x1.855. Source:
`dev/curobo/README.md` (contact log from `contact_launch.py`). Raw run folders not identified.

| # | Configuration | Steps | Rack contact steps | Bowl-plate xy (m) | Clean |
|---|---|---|---|---|---|
| 1 | Default planner, logged program | 886 | 477 | 0.060 | no |
| 2 | cuRobo stock service, every move | 1086 | 410 | 0.061 | no |
| 3 | cuRobo stock service + orbit skill | 959 | 478 | 0.056 | no |
| 4 | Tight carve, no robot mask | 192 (stopped) | 0 | 0.182 | never placed |
| 5 | Scene-aware, simulator robot mask | 696 | 0 | 0.040 | yes |
| 6 | Scene-aware, SAM 3 robot mask | 696 | 0 | 0.040 | yes |

### 2. `curobo_debug` runs (2026-11-02)

Archived (outcomes, run/manifest JSON, programs, stdout/stderr, every trace call's input/output,
contact logs, videos, and clouds 024/025 of `a4b`) under `data/runs/curobo/curobo_debug/`, same
layout as the original. Dropped: 1,055 keyframe PNGs and the other planning clouds. Seed 51, scaled
scene, providers: SAM 3, Contact-GraspNet, PyRoki + cuRobo IK, interpolation + cuRobo trajectories,
voxel 0.01 m. The service settings (carve margin) are not recorded in these folders.

| Run | Program | cuRobo plan calls | Refused (`scene_collision`) | Steps | Success |
|---|---|---|---|---|---|
| `a4` | exp03 attempt-4 params | 0 (no cuRobo trajectory calls) | 0 | 662 | yes |
| `a4b` | same program, cuRobo on every move | 26 | 15 | 755 | no |
| `ok` | a different program (`grasp_radial_bowl_radii` 1.24); origin not recorded | 20 | 9 | 593 | yes |
| `attach_sam` (2 runs) | exp03 attempt 4, first attach version (name implies attach) | 0: every `plan_motion` raised `RecursionError` (26 moves) | n/a | 0 | no |
| `attach_sam2` | exp03 attempt 4, attach after the fix (name implies attach) | 24 | 6 | 958 | yes |

Use: `carve_check.py` on `a4b` (clouds 024/025, calls 168/201) did not reproduce the README's
"92 to 4" carve case (`a4/clouds` was empty), so that comparison is not valid.

### 3. Exp 06 to 08: cuRobo on perception (2026-11-02)

Source: the local dev note `experiment-06-08-curobo.md`. Raw folders `data/runs/curobo/exp06..08` are no longer on disk.
Carve margin 0.0 (1 cm), seed 51, one run per cell, 250k token cap.

| Exp | Setup | Clip 233859 | Clip 233832 | No demo | Solved |
|---|---|---|---|---|---|
| 06 | SAM 3 robot mask, no scene text | no | no | yes (program 5) | 1/3 |
| 07 | SAM 3 mask, perceived S4 + E3 | no | yes (program 4) | yes (program 4) | 2/3 |
| 08 | simulator mask, simulator S4 + E3 | no | yes (program 5) | yes (program 5) | 2/3 |

142 of 182 failed `move_to_pose` calls were `scene_collision` refusals; 0 blocking contacts in 43
rollouts. 1.74M tokens, about 23.5 USD.

### 4. Exp 09 to 11: held bowl attached (2026-11-02, before the frame fix)

Source: `data/runs/curobo/exp10|exp11/<arm>/summary.md` and `config.json`; exp09's folder is no longer
on disk. Config: `planner curobo-sam3` (exp11: simulator masks), `attach_known`, `exclude_radius_m`
0.12, `save_clouds`, `ontop_area` 0.5, `muse-wonder-1.0`, T 0.2, 4 repairs, seed 51.

| Exp | Clip 233859 | Clip 233832 | No demo | Solved |
|---|---|---|---|---|
| 10 | yes (4 attempts, 154k tok) | yes (3, 36k) | no (5, 201k) | 2/3 |
| 11 | no (5, 228k) | yes (5, 190k) | yes (5, 133k) | 2/3 |

Affected by the frame bug: only the bowl's cloud removal worked as intended.

### 5. Frame fix, seed 51 (2026-11-04)

Source: `data/runs/curobo/replay_framefix/attach`. All 5 replays succeed: nodemo a1 SAM 3 (481 steps,
0 refused), a1 sim (481, 0), a2 SAM 3 (755, 3), a2 sim (756, 3), a3 SAM 3 (417, 0). Attempt 1 had
failed under every earlier setting.

### 6. C0 multi-seed check (2026-11-07)

Source: `data/runs/curobo/replay_seeds/{attach,sparse}`, logs `replay_seeds_*.c0.log`. Acceptance
seeds 51 to 53, service with carve 0.0 and the shared `attach.json`.

| Mode | Success | Refused plans | Plan calls | Planned colliding | Refused free (FN) |
|---|---|---|---|---|---|
| attach | 9/15 | 29 | 186 | 0 | 29 |
| sparse | 4/15 | 39 | 182 | 0 | 39 (+1 refused colliding, cabinet) |

Rack guard (`data/runs/mapper_probe/plan_rack_*_0.03.json`): all eight rows match 2026-11-04,
including the known carve bug at the near start.

### 7. Exp 12 (demo vs no demo on cuRobo)

Source: `data/runs/demo_e3_s4_sim`, `data/runs/nodemo_task_only_sim` (ran before the frame fix).
Refused plan calls: demo 0 of 110, no demo 19 of 430.

## Open issues

- Not confirmed across seeds: 6 of 10 seed-52/53 attach runs fail.
- The 29 remaining refusals are labeled free. Likely cause: rim points near the open fingers at the
  grasp descent (34 points within 1.5 cm in `replay_framefix/attach/exp10_nodemo_a2`). Untested fix:
  exclude the localized target from the cloud for grasp moves.
- The labeler scores the goal state only, not the path. No path-level false-positive measure.
- Exp 12 ran before the frame fix; a rerun (about 450k tokens, 2 h) is undecided.
- H3 (voxel/clearance) and H6 (optimizer retries) untested. The `verify_fix3/exp11_a0` execution
  timeout is a separate, unexplained issue.
