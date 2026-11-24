# ANTS run book: every command and every flag

Generated from `docs/runbook/commands.json` on 2026-11-23 by `uv run python -m ants.evalkit.runbook build`. Do not edit by hand; edit the JSON.

Run from the ANTS repo root unless the command starts with `cd`. Services must be up (`setup` section) before any simulation. Commands marked **paid** spend Muse tokens: check `--token-budget` first. GitHub and VS Code show a copy button on every code block.

Interactive version: `docs/dev/runbook.html`. Essential commands only: [experiment-commands.md](../synthesizer/experiment-commands.md).

## Setup and health checks

*reference.* Is the environment ready to run anything?

- Docs: `docs/results.md`
- Inputs: uv; ASPIRE with venvs; GPU; META_API_KEY in .env
- Outputs: services up on 8114/8116 (+8118); tests green
- Result so far: ASPIRE example passes in 36 s on the RTX A5500 laptop (smoke §1).

### `setup.sync`: Install / sync the ANTS env

Installs exactly what uv.lock says. Run after every git pull.

```bash
uv sync
```

Frozen (CI-style, forbids lockfile changes):

```bash
uv sync --frozen
```

### `setup.check`: Lint and tests

Run before every commit. Report the real result.

```bash
uv run ruff check . && uv run pytest
```

Format:

```bash
uv run ruff format .
```

One test file:

```bash
uv run pytest tests/orchestrator/test_system2.py -q
```

### `services.start`: Start SAM 3 + PyRoki (+ cuRobo) services

Every experiment needs these up (about 4.5 GB GPU with SAM 3 + PyRoki). Keep it running in its own terminal. Do not run two simulators plus SAM 3 at once: contended EGL gives fake 'invalid depth' failures.

```bash
cd ASPIRE && CUDA_VISIBLE_DEVICES=0 TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 scripts/supervise_services.sh \
    --profile a5500 \
    --providers sam3,pyroki
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--profile` | `a5500` | yes | Hardware profile (default rtx5090; this laptop uses the local a5500). |
| `--providers` | `sam3,pyroki` | yes | Which services to start. Add curobo for dev/curobo and cuRobo-planned programs (first plan takes about 50 s). Choices: sam3,pyroki, sam3,pyroki,curobo, sam3, curobo. |
| `--log-dir` | `PATH` | no | Service log directory. |
| `--ready-timeout` | `300` | no | Max seconds to wait for readiness. |

Background, logging to ANTS/data/services.log:

```bash
cd ASPIRE && CUDA_VISIBLE_DEVICES=0 TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 nohup scripts/supervise_services.sh --profile a5500 --providers sam3,pyroki > ../data/services.log 2>&1 &
```

### `services.doctor`: ASPIRE doctor (install check)

Verifies the LIBERO/robosuite install and (optionally) the services. Writes environment.json in ASPIRE.

```bash
cd ASPIRE && .venv-libero/bin/python -m cap_harness.cli doctor \
    --providers sam3,pyroki \
    --unit
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--providers` | `sam3,pyroki` | yes | Providers to check. |
| `--unit` |  | yes | Unit mode: services reported unreachable are allowed (use without it when services are up). |
| `--check-curobo` |  | no | Also check cuRobo. |
| `--skip-services` |  | no | Do not probe services. |
| `--quiet` |  | no | Less output. |

### `services.stop-check`: Check what is on the GPU / ports

Quick check before starting a run, so two runs do not fight for the GPU.

```bash
nvidia-smi --query-gpu=memory.used,memory.total --format=csv && (ss -ltnp 2>/dev/null | grep -E ':(8114|8116|8118)' || echo 'no ASPIRE services listening')
```

## Make a DemoSpec from a demonstration

*reference.* Turn a human demo into the object-relative summary the generator reads.

- Docs: `docs/results.md` · run dir: `data/demospecs/`
- Inputs: hurobo clips + setup yaml, or LIBERO demo hdf5
- Outputs: data/demospecs/*.json
- Result so far: 4 of 26 hurobo clips usable at 6.0 cm marker (smoke §3); the measured marker is 5.75 cm, so re-extract with --marker-size-m 0.0575.

### `demo.hurobo-extract`: hurobo: extract demos from clips

hurobo is read-only for ANTS: outputs go to ANTS/data/. The exact invocation of the first extraction is reconstructed from smoke-2026-10-31.md (dev note, not in repo) §3; check hurobo's own README if a path differs.

```bash
cd hurobo && .venv/bin/python scripts/02_extract_demos.py data/raw/e1/clips/*.mp4 \
    --setup data/raw/setup_01/measurements.yaml \
    --intrinsics data/camera_intrinsics_s10e.npz \
    --cuts data/raw/e1/cuts.json \
    --marker-size-m 0.0575 \
    --out ../data/hurobo_e1/demos_marker_0.0575
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--setup` | `data/raw/setup_01/measurements.yaml` | yes | Board mode: table frame from the ChArUco board described here. |
| `--intrinsics` | `data/camera_intrinsics_s10e.npz` | yes | Camera intrinsics. |
| `--cuts` | `data/raw/e1/cuts.json` | yes | Skip rejected clips; extract inside each cut. |
| `--marker-size-m` | `0.0575` | yes | Measured printed marker edge. 5.75 cm is the measured value; smoke runs used 6.0 (4/26 usable) and 3.9 (0/26). Choices: 0.0575, 0.06, 0.039. |
| `--out` | `../data/hurobo_e1/demos_marker_0.0575` | yes | Output folder (never write into hurobo). |
| `--pad-offset-m` | `0.115` | no | Board mode: bowl centre offset along the pad marker x axis. |
| `--close-threshold-m` | `0.03` | no | Gripper closed below this aperture. |
| `--open-threshold-m` | `0.05` | no | Gripper open above this aperture. |

### `demo.hurobo`: hurobo demo (.npz) to DemoSpec JSON

Uses hurobo's Python (numpy); ANTS does not depend on numpy. Distances are given in metres and as fractions of object radius.

```bash
hurobo/.venv/bin/python -I tools/hurobo_demospec.py data/hurobo_e1/demos_marker_0.06/20261016_233832.npz \
    --setup hurobo/data/raw/setup_01/measurements.yaml \
    --out data/demospecs/hurobo_233832.json
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--setup` | `hurobo/data/raw/setup_01/measurements.yaml` | yes | measurements.yaml of the recording setup. |
| `--out` | `data/demospecs/hurobo_233832.json` | yes | DemoSpec JSON to write; also prints the summary block the prompt uses. |

Clip 233859:

```bash
hurobo/.venv/bin/python -I tools/hurobo_demospec.py data/hurobo_e1/demos_marker_0.06/20261016_233859.npz --setup hurobo/data/raw/setup_01/measurements.yaml --out data/demospecs/hurobo_233859.json
```

Clip 234314:

```bash
hurobo/.venv/bin/python -I tools/hurobo_demospec.py data/hurobo_e1/demos_marker_0.06/20261016_234314.npz --setup hurobo/data/raw/setup_01/measurements.yaml --out data/demospecs/hurobo_234314.json
```

Clip 234603:

```bash
hurobo/.venv/bin/python -I tools/hurobo_demospec.py data/hurobo_e1/demos_marker_0.06/20261016_234603.npz --setup hurobo/data/raw/setup_01/measurements.yaml --out data/demospecs/hurobo_234603.json
```

### `demo.libero`: LIBERO human demos to DemoSpec JSON

Replays stored simulator states (no rendering, no policy). Result: grasp at the book's edge, book tilted about 63 degrees.

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/libero_demospec.py ../data/libero_demos/book_under_shelf_demo.hdf5 \
    --object yellow_book_1 \
    --target wooden_two_layer_shelf_1 \
    --max-demos 50 \
    --out ../data/demospecs/libero_book_under_shelf.json
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--object` | `yellow_book_1` | yes | Manipulated object body name. |
| `--target` | `wooden_two_layer_shelf_1` | yes | Target fixture body name. |
| `--max-demos` | `50` | yes | How many demos to replay (median and 10-90th percentile over them). |
| `--out` | `../data/demospecs/libero_book_under_shelf.json` | yes | DemoSpec JSON to write. |

## Exp 01: does one demo help? (bowl on plate)

*done.* Arms differ only in the demo section. Does the demo arm write a working program?

- Docs: `docs/results.md` · run dir: `data/runs/demo_vs_nodemo_01`
- Inputs: data/demospecs/hurobo_233832.json; services up; Muse tokens
- Outputs: data/runs/demo_vs_nodemo_01/ (programs, diffs, feedback, record.json, summary.md); report.html
- Cost: 284,304 tokens in the original run (cap 600k)
- Result so far: demo 1/2 samples solved (5/5 eval); no demo 0/2 (0/10). n=2: a hint, not a result.

### `exp01.run`: Exp 01: demo vs no demo (as originally run) (paid)

The core System 1 loop: write a program, run it on the debug seed, repair from text feedback up to N times, then evaluate the final program unchanged on the acceptance seeds. Needs services up and META_API_KEY. SPENDS MUSE TOKENS: set --token-budget and ask before big runs.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo \
    --aspire ASPIRE \
    --demospec data/demospecs/hurobo_233832.json \
    --out data/runs/demo_vs_nodemo_01 \
    --temperatures 0.2,0.7 \
    --repairs 2 \
    --scenes stock
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--aspire` | `ASPIRE` | yes | ASPIRE checkout. |
| `--demospec` | `data/demospecs/hurobo_233832.json` | yes | Which hurobo clip's DemoSpec the demo arm sees. Choices: data/demospecs/hurobo_233832.json, data/demospecs/hurobo_233859.json, data/demospecs/hurobo_234314.json, data/demospecs/hurobo_234603.json. |
| `--out` | `data/runs/demo_vs_nodemo_01` | yes | Run directory. Re-running with the same --out keeps finished samples and redoes only the stopped one. |
| `--arms` | `nodemo,demo` | no | Arms to run. They differ only in the demo section of the prompt. Choices: nodemo,demo, demo, nodemo. |
| `--temperatures` | `0.2,0.7` | yes | One sample per temperature. Default 0.2,0.7,0.5,1.0; exp01 used 0.2,0.7. |
| `--repairs` | `2` | yes | Max repairs from text feedback. Default 4; exp01 used 2. |
| `--scenes` | `stock` | yes | Scenes each final program is evaluated in. Default stock,scaled. Choices: stock, stock,scaled, scaled. |
| `--debug-scene` | `stock` | no | Scene where programs are debugged and repaired (must be one of --scenes). Choices: stock, scaled. |
| `--eval-seeds` | `51,52,53,54,55` | no | Acceptance seeds for the final evaluation. Empty string skips evaluation. Never use held-out seeds here. |
| `--debug-seed` | `51` | no | Seed where programs are debugged. |
| `--explain` |  | no | Repair replies start with a WHY: rationale (the API returns no reasoning text). |
| `--model` | `muse-wonder-1.0` | no | Generator model on the Meta API. Choices: muse-wonder-1.0, muse-spark-1.3, muse-spark-1.2, muse-spark-1.1. |
| `--token-budget` | `600000` | no | HARD cap on NEW (uncached) tokens in this run. About $8 at $13.5 per M tokens. Cached calls are free. |
| `--usd-per-mtok` | `13.5` | no | Only for the cost estimate. |
| `--suite` | `libero_goal_swap` | no | LIBERO suite. |
| `--task-id` | `8` | no | Task id in the suite (8 = put the bowl on the plate). |
| `--task` | `put the bowl on the plate` | no | Task text given to the model. |
| `--scale-json` | `{"akita_black_bowl_1_main": 1.227, "plate_1_main": 1.855}` | no | Body name to scale factor for the scaled scene. |
| `--eval-only` |  | no | No generation: re-score the final programs of an existing --out in --scenes. |

Exact exp01 (n=2 per arm):

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --out data/runs/demo_vs_nodemo_01 --temperatures 0.2,0.7 --repairs 2 --scenes stock
```

Cheap smoke: one sample, one repair, one eval seed:

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --out data/runs/smoke --arms demo --temperatures 0.2 --repairs 1 --eval-seeds 51 --scenes stock --token-budget 80000
```

Next step from HANDOFF: more samples, 4 repairs, both scenes:

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --out data/runs/exp01c --temperatures 0.2,0.7,0.5,1.0 --repairs 4 --scenes stock,scaled --token-budget 600000
```

### `exp01b.run`: Exp 01b: defaults (4 temperatures, 4 repairs, stock + scaled) (paid)

What exp01b ran: all defaults of the runner. Evaluated in both scenes; debug scene stock.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --out data/runs/exp01b \
    --token-budget 600000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--token-budget` | `600000` | yes | Hard cap on new tokens. |
| `--temperatures` | `0.2,0.7,0.5,1.0` | no | One sample per temperature. |

### `exp01b.rescore`: Re-score finished programs (no model calls)

Used after the on-top tolerance rule for scaled scenes changed (3 cm x the target's scale factor). Costs no tokens; needs services and the simulator.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --eval-only \
    --out data/runs/exp01b \
    --scenes stock,scaled
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp01b` | yes | Existing run to re-score. |
| `--scenes` | `stock,scaled` | yes | Scenes to score in. |
| `--eval-seeds` | `51,52,53,54,55` | no | Acceptance seeds. |

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

### `perturb.run`: Run a program under a perturbation

The launcher applies the perturbation after every reset and on every step, then hands over to ASPIRE's normal CLI. Everything after `--` goes to `cap-harness run`. The program cannot see the perturbation. Edit the first argument to pick a spec.

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/aspire_launch.py ../data/runs/perturb_preview/friction04.json -- run \
    --benchmark libero-pro \
    --suite libero_goal_swap \
    --task-id 8 \
    --seed 51 \
    --init-mode seeded \
    --program PATH/program.py \
    --output-root ../data/runs/perturb_preview/out \
    --max-steps 2000 \
    --camera-width 800 \
    --camera-height 512
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--benchmark` | `libero-pro` | yes | cap-harness benchmark. |
| `--suite` | `libero_goal_swap` | yes | LIBERO suite. |
| `--task-id` | `8` | yes | 8 = put the bowl on the plate. |
| `--seed` | `51` | yes | Acceptance seeds 51-65, held-out 1-50. |
| `--init-mode` | `seeded` | yes | ALWAYS seeded: 'saved' maps seed to (seed-1) % 50, so seed 51 equals seed 1. Choices: seeded, saved. |
| `--program` | `PATH/program.py` | yes | The program under test, e.g. a program_attemptK.py from a run dir. |
| `--output-root` | `../data/runs/perturb_preview/out` | yes | Where the run dir goes. |
| `--max-steps` | `2000` | yes | Episode length in control ticks. |
| `--camera-width` | `800` | yes | Camera width. |
| `--camera-height` | `512` | yes | Camera height. |
| `--no-videos` |  | no | Skip mp4 capture (faster). |
| `--flat-run-dir` |  | no | Write <output-root>/<seed>/<run-id> instead of nesting. |

Friction x0.4 on the bowl (spec):

```bash
{"physics": {"friction_scale": 0.4, "bodies": ["bowl"]}}
```

Bowl shifted +4 cm x, -3 cm y (spec):

```bash
{"pose": {"offsets_m": {"akita_black_bowl_1_joint0": [0.04, -0.03]}}}
```

Actuation noise + 2-step latency (spec):

```bash
{"actuation": {"noise_std": 0.01, "latency_steps": 2, "seed": 0}}
```

Camera + lighting (spec):

```bash
{"camera": {"name": "agentview", "pos_offset_m": [0.0, 0.02, 0.0], "fovy_delta_deg": 2.0}, "lighting": {"diffuse_scale": 0.6}}
```

## Exp 02: debug in the scaled scene

*done.* Same arms, but programs are debugged and repaired in the real-size scene (bowl x1.227, plate x1.855).

- Docs: `docs/results.md` · run dir: `data/runs/exp02_scaled`
- Inputs: data/demospecs/hurobo_233832.json
- Outputs: data/runs/exp02_scaled/
- Cost: 866,299 tokens (about $11.7), first pass 600k then resumed with 320k
- Result so far: Each arm solved the debug seed in 1 of 3 samples. exp01's demo benefit was not reproduced.

### `exp02.run`: Exp 02: debug in the scaled scene (paid)

Same task and prompts as exp01, but programs are debugged and repaired in the real-size scene.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --out data/runs/exp02_scaled --debug-scene scaled --scenes stock,scaled \
    --temperatures 0.2,0.7,0.5 \
    --token-budget 600000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--temperatures` | `0.2,0.7,0.5` | yes | Exp 02 used three temperatures. |
| `--token-budget` | `600000` | yes | First pass was 600k and hit the cap. |
| `--repairs` | `4` | no | Default 4. |

### `exp02.resume`: Resume a budget-stopped run (paid)

Re-running with the same --out keeps finished samples and redoes the stopped one. This is how a session limit or a budget stop is survived.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --out data/runs/exp02_scaled --debug-scene scaled --scenes stock,scaled \
    --temperatures 0.2,0.7,0.5 \
    --token-budget 320000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--temperatures` | `0.2,0.7,0.5` | yes | Keep identical to the first pass. |
| `--token-budget` | `320000` | yes | A NEW budget for the resumed pass (the ledger total is not counted). |

### `exp01b.rescore`: Re-score finished programs (no model calls)

Used after the on-top tolerance rule for scaled scenes changed (3 cm x the target's scale factor). Costs no tokens; needs services and the simulator.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_233832.json --eval-only \
    --out data/runs/exp01b \
    --scenes stock,scaled
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp01b` | yes | Existing run to re-score. |
| `--scenes` | `stock,scaled` | yes | Scenes to score in. |
| `--eval-seeds` | `51,52,53,54,55` | no | Acceptance seeds. |

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

## Exp 03: explain-then-repair, one run per clip

*done (no write-up).* With a WHY: rationale in each repair, how do the 3 good hurobo clips fare? Clip 233859 attempt 2 stalls on the wine rack and motivates exp04 and dev/curobo.

- Docs: `docs/results.md` · run dir: `data/runs/exp03_explain/clip_<id>`
- Inputs: data/demospecs/hurobo_233832|233859|234314.json
- Outputs: data/runs/exp03_explain/clip_*/
- Result so far: Config only (see run dirs and data/exp03.log); no results doc yet. Reconstructed command, taken from config.json.

### `exp03.run`: Exp 03: explain-then-repair for one clip (paid)

Reconstructed from the run's config.json (arms demo, temperature 0.2, --explain, debug scene scaled, no evaluation seeds). Clip 233859 attempt 2 is the case that stalls on the wine rack.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --arms demo --temperatures 0.2 --explain --debug-scene scaled --scenes stock,scaled --eval-seeds "" \
    --demospec data/demospecs/hurobo_233859.json \
    --out data/runs/exp03_explain/clip_233859 \
    --token-budget 250000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--demospec` | `data/demospecs/hurobo_233859.json` | yes | Clip to use. Exp 03 ran 233832, 233859 and 234314. Choices: data/demospecs/hurobo_233832.json, data/demospecs/hurobo_233859.json, data/demospecs/hurobo_234314.json. |
| `--out` | `data/runs/exp03_explain/clip_233859` | yes | One run dir per clip. |
| `--token-budget` | `250000` | yes | Per-clip cap used in exp03. |
| `--repairs` | `4` | no | Default 4. |

All three clips:

```bash
for c in 233832 233859 234314; do uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --demospec data/demospecs/hurobo_$c.json --out data/runs/exp03_explain/clip_$c --arms demo --temperatures 0.2 --explain --debug-scene scaled --scenes stock,scaled --eval-seeds "" --token-budget 250000; done
```

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

## Exp 04: which scene description helps?

*done (see experiment-04-scene-context.md, dev note not in repo).* G: which scene section (S0-S4, SP placebo) in the first prompt helps, in levels L1-L3. E: which contact evidence (E0-E3, EP placebo) helps one repair.

- Docs: `docs/results.md` · run dir: `data/runs/exp04_scene`
- Inputs: data/demospecs/hurobo_233859.json; data/scenes/levels.json; exp03 program_attempt2.py (for E)
- Outputs: data/runs/exp04_scene/{G,E}-<variant>/; contacts.jsonl; overlay.json; scenes/
- Cost: default cap 900,000 new tokens
- Result so far: Results coming (experiment-04-scene-context.md, dev note not in repo).

### `exp04.prep`: Exp 04 step 1: settle and dump every scene level

Simulation only, no model call. Dumps the settled scene (poses, geoms, exact gaps) of each level, then stops.

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE --prep \
    --out data/runs/exp04_scene
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp04_scene` | yes | Run dir. |
| `--levels-file` | `data/scenes/levels.json` | no | Scene level definitions (L1-L3). |
| `--levels` | `L1,L2,L3` | no | Levels to prepare. |

### `exp04.dry`: Exp 04 step 2: write the prompts only

No model call and no simulation: prints the size of each changing prompt part. Do this to inspect what the model will read before spending tokens.

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE --dry-run \
    --out data/runs/exp04_scene
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp04_scene` | yes | Run dir; prompts go to <out>/prompts/. |
| `--groups` | `G,E` | no | G = first-program variants, E = repair-evidence variants. Choices: G,E, G, E. |
| `--g-variants` | `S0,S1,S2,S3,S4,SP` | no | Scene-description variants (SP is the placebo). |
| `--e-variants` | `E0,E1,E2,E3,EP` | no | Repair-evidence variants (EP is the placebo). |
| `--levels` | `L1,L2,L3` | no | Scene levels. |

### `exp04.run`: Exp 04 step 3: run the scene-context experiment (paid)

One run per cell, so differences can be luck. The scene given to the model is simulator truth (oracle). SPENDS MUSE TOKENS. The original run was done in chunks (see examples) so a limit never loses work.

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE \
    --out data/runs/exp04_scene \
    --token-budget 900000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp04_scene` | yes | Run dir. Finished cells are kept on re-run (sample-level resume); every call is cached. |
| `--groups` | `G,E` | no | G (first program) and/or E (one repair). Choices: G,E, G, E. |
| `--levels` | `L1,L2,L3` | no | Scene levels for group G. Choices: L1,L2,L3, L1, L2, L3, L1,L2. |
| `--g-variants` | `S0,S1,S2,S3,S4,SP` | no | Scene description in the first prompt: S0 none, S1 positions, S2 +extents, S3 +relations, S4 combined, SP placebo. |
| `--e-variants` | `E0,E1,E2,E3,EP` | no | Repair evidence: E0 none, E1 +contact log, E2 +scene, E3 +stall readings, EP placebo. |
| `--demospec` | `data/demospecs/hurobo_233859.json` | no | Clip used for the demo summary. |
| `--levels-file` | `data/scenes/levels.json` | no | Level definitions. |
| `--temperature` | `0.2` | no | Sampling temperature. |
| `--model` | `muse-wonder-1.0` | no | Generator. Choices: muse-wonder-1.0, muse-spark-1.3. |
| `--token-budget` | `900000` | yes | HARD cap on NEW tokens (about $12 at $13.5/M). |
| `--debug-seed` | `51` | no | Seed for the rollouts. |

First program, level 1 only:

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE --out data/runs/exp04_scene --groups G --levels L1
```

Repair-evidence group only:

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE --out data/runs/exp04_scene --groups E
```

Level 2 and 3 first-program variants:

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE --out data/runs/exp04_scene --groups G --levels L2,L3
```

Cheapest useful cell: placebo vs full scene, level 2:

```bash
uv run python -m ants.orchestrator.scene_context_exp --aspire ASPIRE --out data/runs/exp04_scene --groups G --levels L2 --g-variants S0,S4,SP --token-budget 200000
```

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

## Perturbation preview (System 2 hook)

*done.* Does a working program survive hand-picked perturbations? (friction x0.4, bowl shift, actuation noise + latency)

- Docs: `docs/results.md` · run dir: `data/runs/perturb_preview/`
- Inputs: a program.py; perturbation.json
- Outputs: run dir under --output-root
- Result so far: Winning exp01 program: 3/3 survived.

### `perturb.run`: Run a program under a perturbation

The launcher applies the perturbation after every reset and on every step, then hands over to ASPIRE's normal CLI. Everything after `--` goes to `cap-harness run`. The program cannot see the perturbation. Edit the first argument to pick a spec.

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/aspire_launch.py ../data/runs/perturb_preview/friction04.json -- run \
    --benchmark libero-pro \
    --suite libero_goal_swap \
    --task-id 8 \
    --seed 51 \
    --init-mode seeded \
    --program PATH/program.py \
    --output-root ../data/runs/perturb_preview/out \
    --max-steps 2000 \
    --camera-width 800 \
    --camera-height 512
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--benchmark` | `libero-pro` | yes | cap-harness benchmark. |
| `--suite` | `libero_goal_swap` | yes | LIBERO suite. |
| `--task-id` | `8` | yes | 8 = put the bowl on the plate. |
| `--seed` | `51` | yes | Acceptance seeds 51-65, held-out 1-50. |
| `--init-mode` | `seeded` | yes | ALWAYS seeded: 'saved' maps seed to (seed-1) % 50, so seed 51 equals seed 1. Choices: seeded, saved. |
| `--program` | `PATH/program.py` | yes | The program under test, e.g. a program_attemptK.py from a run dir. |
| `--output-root` | `../data/runs/perturb_preview/out` | yes | Where the run dir goes. |
| `--max-steps` | `2000` | yes | Episode length in control ticks. |
| `--camera-width` | `800` | yes | Camera width. |
| `--camera-height` | `512` | yes | Camera height. |
| `--no-videos` |  | no | Skip mp4 capture (faster). |
| `--flat-run-dir` |  | no | Write <output-root>/<seed>/<run-id> instead of nesting. |

Friction x0.4 on the bowl (spec):

```bash
{"physics": {"friction_scale": 0.4, "bodies": ["bowl"]}}
```

Bowl shifted +4 cm x, -3 cm y (spec):

```bash
{"pose": {"offsets_m": {"akita_black_bowl_1_joint0": [0.04, -0.03]}}}
```

Actuation noise + 2-step latency (spec):

```bash
{"actuation": {"noise_std": 0.01, "latency_steps": 2, "seed": 0}}
```

Camera + lighting (spec):

```bash
{"camera": {"name": "agentview", "pos_offset_m": [0.0, 0.02, 0.0], "fovy_delta_deg": 2.0}, "lighting": {"diffuse_scale": 0.6}}
```

### `perturb.scale`: Real-size scene (bowl x1.227, plate x1.855)

scale.json = {"scale": {"bodies": {"akita_black_bowl_1_main": 1.227, "plate_1_main": 1.855}}}. The scene is rebuilt after every reset and LIBERO's 0.03 m on-top tolerance grows with the target's factor. Placement overlap is NOT re-checked (experimental).

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/aspire_launch.py ../data/scaled_test/scale.json -- run \
    --suite libero_goal_swap \
    --task-id 8 \
    --seed 51 \
    --init-mode seeded \
    --program PATH/program.py \
    --output-root ../data/scaled_test/out
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--suite` | `libero_goal_swap` | yes | Suite. |
| `--task-id` | `8` | yes | Task. |
| `--seed` | `51` | yes | Seed 51-55 used. |
| `--init-mode` | `seeded` | yes | Always seeded. |
| `--program` | `PATH/program.py` | yes | Program. |
| `--output-root` | `../data/scaled_test/out` | yes | Output. |

Remove an object's collisions (diagnosis only):

```bash
{"ablate": {"bodies": ["wine_rack"]}}
```

### `perturb.contacts`: Log every MuJoCo contact of a run

Spec: {"scale": {...}, "contacts": {"path": "run/contacts.jsonl"}}. Read-only evidence: one JSON line per env step, plus <stem>_scene.json (every body pose, geom, exact gaps) after dump_at_step (default 6) and _scene_reset.json. Feeds ants.evalkit.contacts and the Scene tab.

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/aspire_launch.py ../data/evidence/contacts_spec.json -- run \
    --suite libero_goal_swap \
    --task-id 8 \
    --seed 51 \
    --init-mode seeded \
    --program PATH/program.py
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--suite` | `libero_goal_swap` | yes | Suite. |
| `--task-id` | `8` | yes | Task. |
| `--seed` | `51` | yes | Seed. |
| `--init-mode` | `seeded` | yes | Always seeded. |
| `--program` | `PATH/program.py` | yes | Program. |

Spec:

```bash
{"scale": {"bodies": {"akita_black_bowl_1_main": 1.227, "plate_1_main": 1.855}}, "contacts": {"path": "../data/evidence/run/contacts.jsonl"}}
```

## dev/curobo: why does the planner go through the rack?

*done (dev notes).* Tune cuRobo's robot carve, add a robot mask, validate no forbidden collisions.

- Docs: `dev/curobo/README.md` · run dir: `data/evidence/exp03_233859_a2*`
- Inputs: dumped planning clouds; trace calls dir; a program.py
- Outputs: contact logs; validator JSON
- Result so far: 6 configurations compared; only the scene-aware ones (5, 6) had 0 forbidden-contact steps. One scene, one seed.

### `curobo.service`: cuRobo service (dev): carve margin and attached held object

Stock service deletes every scene point within 5 cm of the robot spheres, so an obstacle next to the gripper is invisible. ANTS_CARVE_MARGIN_M replaces that (default here 0.02). Stop the supervised cuRobo first. Since 2026-11-02 it also uses dev/curobo/franka_attach.yml (64 sphere slots on the attached_object link) and reads the spheres to attach from $ANTS_ATTACH_FILE before every plan (written by tools/aspire_launch.py, planner.attach). Exp06 to 08 ran with ANTS_CARVE_MARGIN_M=0.0, which the service turns into max(voxel 0.01 m, 0.0) = 1 cm, not the 2 cm the doc first stated.

```bash
cd ASPIRE && ANTS_CARVE_MARGIN_M=0.0 ANTS_ATTACH_FILE=$PWD/../data/runs/curobo/attach.json .venv-curobo/bin/python ../dev/curobo/service_dev.py \
    --port 8118
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--port` | `8118` | yes | Service port (stock cuRobo port). |

Stock margin for comparison:

```bash
ANTS_CARVE_MARGIN_M=0.05 ASPIRE/.venv-curobo/bin/python dev/curobo/service_dev.py --port 8118
```

### `curobo.contact`: Run with per-step contact log + robot mask

tools/aspire_launch.py plus a per-step contact log. The env switches are prefixed to the command (set the ones you need). scene.json is a launcher spec such as scale.json. Programs under dev/curobo/programs/: exp3_a2_curobo_all.py (cuRobo on every move), exp3_a2_orbit.py (scene-aware transit + orbit skill). cuRobo service must be up for these.

```bash
cd ASPIRE && ANTS_CONTACT_LOG=../data/evidence/out.jsonl LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../dev/curobo/contact_launch.py scene.json -- run --benchmark libero-pro --suite libero_goal_swap --task-id 8 --seed 51 --init-mode seeded --program ../dev/curobo/programs/exp3_a2_orbit.py
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `ANTS_ROBOT_MASK=` | `sam3` | no | Env: build the planning cloud from non-robot pixels. 1 = simulator segmentation (privileged); sam3 = SAM3 prompts 'robot arm' and 'robot gripper'. Choices: 1, sam3. |
| `ANTS_EXCLUDE_RADIUS_M=` | `0.12` | no | Env: drop scene points within r of the manipulated object. |
| `ANTS_CLOUD_DIR=` | `../data/evidence/clouds` | no | Env: dump every planning cloud (input to carve_check, carve_curve, probe_goal). |
| `ANTS_PROBE_XYZ=` | `0.477,-0.175,0.237` | no | Env: print per scene body how close its points get to this goal. |
| `ANTS_ONTOP_TEST=` | `../data/evidence/ontop.json` | no | Env: drop the bowl on the plate and record what the on-top check sees. |

### `curobo.validate`: No-forbidden-collision validator

Second success validator: reads the contact log of each RUN_DIR and flags every step with a forbidden contact (robot with anything but the bowl; bowl with anything but plate, table or robot). Clean success = task check passed and nothing flagged. Pass several run dirs to compare.

```bash
python3 dev/curobo/collision_validator.py data/evidence/exp03_233859_a2
```

Several runs:

```bash
python3 dev/curobo/collision_validator.py RUN_A RUN_B RUN_C
```

### `curobo.carve-check`: Does the carve erase the obstacle?

Replays the robot carve on a dumped planning cloud (needs the GPU) and reports what survives near a contact point X Y Z (robot base frame).

```bash
cd ASPIRE && .venv-curobo/bin/python ../dev/curobo/carve_check.py CLOUD.npy TRACE_CALLS_DIR CALL_ID 0.477 -0.175 0.237
```

C0 re-run on the a4b rack run (2026-11-07; the original 92->4 inputs are not recorded, a4/clouds is empty):

```bash
cd ASPIRE && .venv-curobo/bin/python ../dev/curobo/carve_check.py ../data/runs/curobo_debug/a4b/clouds/cloud_025.npy ../data/runs/curobo_debug/a4b/run/libero-pro/libero_goal_swap/08-put-the-bowl-on-the-plate/0051/run-20261102T061728.596042Z-6501b000/trace/calls 201 0.477 -0.175 0.237
```

### `curobo.carve-curve`: Sweep the carve margin

Same replay as carve_check, over a range of margins (stock is 5 cm); prints JSON.

```bash
cd ASPIRE && .venv-curobo/bin/python ../dev/curobo/carve_curve.py CLOUD.npy TRACE_CALLS_DIR CALL_ID 0.477 -0.175 0.237
```

### `curobo.probe`: Which scene points make a goal infeasible?

Re-plans the last curobo_plan_to_joints call with parts of the cloud removed. Needs requests and numpy and the cuRobo service on 8118. Use ASPIRE's cuRobo python if numpy is missing.

```bash
python3 dev/curobo/probe_goal.py CLOUD.npy TRACE_CALLS_DIR 0.477 -0.175 0.237
```

### `curobo.ontop`: What does LIBERO's on-top check see?

ontop_test.py has no CLI of its own; set ANTS_ONTOP_TEST in curobo.contact.

```bash
echo 'run curobo.contact with ANTS_ONTOP_TEST=out.json (ontop_test.py is called by contact_launch.py)'
```

## Exp 05: perceived scene vs oracle

*done (see experiment-05-perceived-scene.md, dev note not in repo).* Can SAM 3 and depth build the exp04 collision world and S4 text without simulator state, and what is missing?

- Docs: `docs/results.md` · run dir: `data/runs/exp05_perceived_scene`
- Inputs: data/scenes/L1/contacts_scene.json; data/scenes/perception_probe2.py; data/scenes/perception_probe3.py
- Outputs: perception_start.json; perception_arm.json; analysis.json; s4_perceived.txt; s4_oracle.txt; report.html
- Cost: free (no model call)
- Result so far: See experiment-05-perceived-scene.md (dev note, not in repo) and data/runs/exp05_perceived_scene/report.html.

### `exp05.probe`: Exp 05 step 1: perceive the L1 start state (SAM 3, two arm poses)

Simulation and SAM 3 only, no model call. Writes perception_start.json and perception_arm.json (all masks of 13 prompts in both cameras). The committed results come from the same probes run by hand earlier (probe_L1 and probe_L1_arm/run2).

```bash
uv run python -m ants.orchestrator.perceived_scene --probe \
    --out data/runs/exp05_perceived_scene \
    --aspire ASPIRE
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp05_perceived_scene` | yes | Run dir. |
| `--aspire` | `ASPIRE` | yes | ASPIRE checkout (services sam3 and pyroki must run). |

Run it:

```bash
uv run python -m ants.orchestrator.perceived_scene --aspire ASPIRE --out data/runs/exp05_perceived_scene --probe
```

### `exp05.analyse`: Exp 05 step 2: build the perceived world and compare with the oracle

Offline, pure Python. Variants V0 to V5, relations, S4 text, robot check. Writes analysis.json, s4_perceived.txt, s4_oracle.txt.

```bash
uv run python -m ants.orchestrator.perceived_scene --analyse \
    --out data/runs/exp05_perceived_scene
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp05_perceived_scene` | yes | Run dir. |

Run it:

```bash
uv run python -m ants.orchestrator.perceived_scene --analyse --out data/runs/exp05_perceived_scene
```

### `exp05.report`: Exp 05 step 3: write the HTML report

Writes report.html (self-contained, light and dark) next to analysis.json.

```bash
uv run python -m ants.evalkit.perceived_report \
    --out data/runs/exp05_perceived_scene
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/runs/exp05_perceived_scene` | yes | Run dir. |

Run it:

```bash
uv run python -m ants.evalkit.perceived_report --out data/runs/exp05_perceived_scene
```

## Exp 06 to 08: cuRobo on perception, scene understanding off, perceived, privileged

*done (see experiment-06-08-curobo.md, dev note not in repo).* With cuRobo planning on the depth cloud (SAM 3 robot mask), does a scene description in the first prompt and contact evidence in repairs help, and how much does perception cost against a digital twin?

- Docs: `docs/results.md` · run dir: `data/runs/curobo/<exp>/<arm>`
- Inputs: data/demospecs/hurobo_233859.json; data/demospecs/hurobo_233832.json; data/runs/exp05_perceived_scene/s4_perceived.txt
- Outputs: data/runs/curobo/
- Result so far: 9 runs: solved 1 of 3 (06), 2 of 3 (07), 2 of 3 (08); no blocking contact in any rollout. See the doc.

### `curobo.exp`: Exp 06 to 08: cuRobo on perception, with and without scene understanding (paid)

Needs the ASPIRE services (SAM 3, PyRoki) and the dev cuRobo service (dev/curobo/service_dev.py, port 8118). Runs write to data/runs/curobo/<exp>/<arm>/. Success is the footprint rule (half of the bowl inside the plate); a clean success also has no blocking contact. Repeat the command to resume.

```bash
uv run python -m ants.orchestrator.exp_curobo \
    --exp exp06,exp08,exp07 \
    --token-budget 250000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--exp` | `exp06,exp08,exp07` | yes | exp06: no scene text, WHY only. exp07: S4 from perception + E3 evidence. exp08: S4 from the simulator + E3, simulator robot mask. exp09 to exp11 repeat exp06 to 08 with the held bowl attached to the hand (known bowl size) and save the planning clouds. Choices: exp06, exp07, exp08, exp09, exp10, exp11, exp09,exp10,exp11. |
| `--token-budget` | `250000` | yes | Per run (3 arms per experiment: clip 233859, clip 233832, no demo). Up to 9 runs, about 30 USD at the high end. |
| `--arms` | `clip_233859,clip_233832,nodemo` | no | Subset of arms. |
| `--total-token-budget` | `` | no | Stop starting new runs once this many NEW tokens were spent in this command (counted from data/llm_ledger.jsonl). Default: no total cap. |
| `--arm-major` |  | no | Loop arms outside and experiments inside, so a stop leaves comparable arms. |
| `--print` |  | no | Print the demo_vs_nodemo commands and stop. |

Overnight, all three:

```bash
uv run python -m ants.orchestrator.exp_curobo --exp exp06,exp08,exp07 --token-budget 250000
```

Show the commands only:

```bash
uv run python -m ants.orchestrator.exp_curobo --exp exp07 --print
```

Exp 09 to 11, attach the held bowl:

```bash
uv run python -m ants.orchestrator.exp_curobo --exp exp09,exp10,exp11 --token-budget 250000
```

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

## Exp 09 to 11: exp06 to 08 again, with the held bowl attached to the hand

*code ready, not run.* Do the cuRobo refusals disappear when the held bowl is an attached object of the known size instead of an obstacle in the cloud, and does that change the solved count?

- Docs: `docs/results.md` · run dir: `data/runs/curobo/<exp>/<arm>`
- Inputs: data/demospecs/hurobo_233859.json; data/demospecs/hurobo_233832.json; data/runs/exp05_perceived_scene/s4_perceived.txt; data/scenes/L1/contacts_scene.json
- Outputs: data/runs/curobo/exp09|exp10|exp11/
- Result so far: Not run yet.

### `curobo.service`: cuRobo service (dev): carve margin and attached held object

Stock service deletes every scene point within 5 cm of the robot spheres, so an obstacle next to the gripper is invisible. ANTS_CARVE_MARGIN_M replaces that (default here 0.02). Stop the supervised cuRobo first. Since 2026-11-02 it also uses dev/curobo/franka_attach.yml (64 sphere slots on the attached_object link) and reads the spheres to attach from $ANTS_ATTACH_FILE before every plan (written by tools/aspire_launch.py, planner.attach). Exp06 to 08 ran with ANTS_CARVE_MARGIN_M=0.0, which the service turns into max(voxel 0.01 m, 0.0) = 1 cm, not the 2 cm the doc first stated.

```bash
cd ASPIRE && ANTS_CARVE_MARGIN_M=0.0 ANTS_ATTACH_FILE=$PWD/../data/runs/curobo/attach.json .venv-curobo/bin/python ../dev/curobo/service_dev.py \
    --port 8118
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--port` | `8118` | yes | Service port (stock cuRobo port). |

Stock margin for comparison:

```bash
ANTS_CARVE_MARGIN_M=0.05 ASPIRE/.venv-curobo/bin/python dev/curobo/service_dev.py --port 8118
```

### `curobo.exp`: Exp 06 to 08: cuRobo on perception, with and without scene understanding (paid)

Needs the ASPIRE services (SAM 3, PyRoki) and the dev cuRobo service (dev/curobo/service_dev.py, port 8118). Runs write to data/runs/curobo/<exp>/<arm>/. Success is the footprint rule (half of the bowl inside the plate); a clean success also has no blocking contact. Repeat the command to resume.

```bash
uv run python -m ants.orchestrator.exp_curobo \
    --exp exp06,exp08,exp07 \
    --token-budget 250000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--exp` | `exp06,exp08,exp07` | yes | exp06: no scene text, WHY only. exp07: S4 from perception + E3 evidence. exp08: S4 from the simulator + E3, simulator robot mask. exp09 to exp11 repeat exp06 to 08 with the held bowl attached to the hand (known bowl size) and save the planning clouds. Choices: exp06, exp07, exp08, exp09, exp10, exp11, exp09,exp10,exp11. |
| `--token-budget` | `250000` | yes | Per run (3 arms per experiment: clip 233859, clip 233832, no demo). Up to 9 runs, about 30 USD at the high end. |
| `--arms` | `clip_233859,clip_233832,nodemo` | no | Subset of arms. |
| `--total-token-budget` | `` | no | Stop starting new runs once this many NEW tokens were spent in this command (counted from data/llm_ledger.jsonl). Default: no total cap. |
| `--arm-major` |  | no | Loop arms outside and experiments inside, so a stop leaves comparable arms. |
| `--print` |  | no | Print the demo_vs_nodemo commands and stop. |

Overnight, all three:

```bash
uv run python -m ants.orchestrator.exp_curobo --exp exp06,exp08,exp07 --token-budget 250000
```

Show the commands only:

```bash
uv run python -m ants.orchestrator.exp_curobo --exp exp07 --print
```

Exp 09 to 11, attach the held bowl:

```bash
uv run python -m ants.orchestrator.exp_curobo --exp exp09,exp10,exp11 --token-budget 250000
```

### `curobo.viewer`: Build the cuRobo plan viewer for one run attempt

Replays every cuRobo plan call of one attempt (cloud, robot spheres, straight vs planned path, before/after attaching the bowl by my own collision check) and writes <run>/plan_viewer/index.html and plans2d.html. View it in the run viewer's Doc tab: uv run python -m ants.evalkit.report data/runs/curobo --serve --open

```bash
cd to the ANTS repo root && PYTHONPATH=src ASPIRE/.venv-libero/bin/python dev/curobo/make_viewer.py \
    data/runs/curobo/exp09/clip_233859 ''
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `data/runs/curobo/exp09/clip_233859` | `` | yes | Run folder (needs --save-clouds, on by default in exp09 to exp11). Passed as the first argument. |
| `--attempt` | `4` | no | Attempt to replay; default the last. |

All three arms of exp09, last attempt:

```bash
for a in clip_233859 clip_233832 nodemo; do PYTHONPATH=src ASPIRE/.venv-libero/bin/python dev/curobo/make_viewer.py data/runs/curobo/exp09/$a; done
```

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

### `curobo.replay`: Replay logged programs with the held-bowl attach or an oracle cloud (no tokens)

Costs no model tokens (GPU and simulator only). Needs the SAM 3 and PyRoki services and the dev cuRobo service on 8118 (services.start, curobo.service). Runs one program at a time and resets the global attach file before each run; never start two at once. Written 2026-11-04 for the cuRobo false-negative debugging (handoff-curobo-debug.md, dev note not in repo). Every plan's goal is labelled against the simulator (planner.label_goals); score with curobo.goal-confusion. Do not run while another simulator is running.

```bash
ASPIRE/.venv-libero/bin/python dev/curobo/replay_attach.py \
    --mode attach \
    --out data/runs/curobo/replay
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--mode` | `attach` | yes | sparse: no attach (single-frame carved cloud). attach: held bowl as spheres, written to the global data/runs/curobo/attach.json. oracle: bowl and plate pixels removed from the planning cloud with simulator segmentation (privileged upper bound). oracle-attach: both. Choices: sparse, attach, oracle, oracle-attach. |
| `--out` | `data/runs/curobo/replay` | yes | Output root; results go to <out>/<mode>/<label>/result.json. |
| `--only` | `exp10_nodemo_a1,exp10_nodemo_a2` | no | Comma-separated labels (see PROGRAMS in the script). Default: all seven. |
| `--seeds` | `51,52,53` | no | Comma-separated acceptance seeds (51 to 65 only; default 51). Output folders end in _s<seed>. |
| `--timeout-s` | `900` | no | Per-run wall clock. |

Two programs, attach on:

```bash
ASPIRE/.venv-libero/bin/python dev/curobo/replay_attach.py --mode attach --out data/runs/curobo/replay --only exp10_nodemo_a1,exp10_nodemo_a2
```

Oracle upper bound:

```bash
ASPIRE/.venv-libero/bin/python dev/curobo/replay_attach.py --mode oracle --out data/runs/curobo/replay_oracle --only exp10_nodemo_a1
```

### `curobo.goal-confusion`: Score cuRobo verdicts against the simulator (false negatives and positives)

Reads the goal labels from curobo.replay. A refused goal that has no forbidden contact in the simulator is a false negative. Goal state only, not the path. No tokens, no GPU.

```bash
uv run python dev/curobo/goal_confusion.py data/runs/curobo/replay_seeds/attach data/runs/curobo/replay_seeds/sparse
```

Attach against sparse:

```bash
uv run python dev/curobo/goal_confusion.py data/runs/curobo/replay_seeds/attach data/runs/curobo/replay_seeds/sparse
```

## Demo vs no demo on cuRobo (simulator robot mask, attached bowl)

*final (submission experiment, tag submission-experiment).* With cuRobo planning and the held bowl attached, does one human demonstration (plus S4 scene text and E3 repair evidence) beat task text only?

- Docs: `docs/synthesizer/show-once-vs-task-only/demo_vs_no_demo_analysis.ipynb` · run dir: `data/runs/demo_e3_s4_sim | data/runs/nodemo_task_only_sim`
- Inputs: data/demospecs/hurobo_233859.json; data/scene_text/S4_L1.txt
- Outputs: data/runs/demo_e3_s4_sim/; data/runs/nodemo_task_only_sim/
- Result so far: Held-out seeds 1 to 5, two samples (T 0.2, 0.7) per arm. Demo: debug seed solved in 2 and 2 attempts; scaled 5/5 and 2/5, stock 4/5 and 3/5. No-demo: solved in 5 (no) and 3 attempts; scaled 4/5 and 4/5, stock 0/5 and 0/5. The arms also differ in scene text and evidence. Source: events.jsonl of each run. Ran before the attach frame fix: spheres 9.65 cm too high.

### `exp12.demo`: Demo vs no demo, demo arm: demo + S4 + E3 on cuRobo (paid)

Needs the SAM 3 and PyRoki services and the dev cuRobo service on port 8118 (runbook entries services.start and curobo.service). Settings saved in docs/synthesizer/demo-vs-nodemo-config.json. Run the demo and no-demo commands one after the other, not in parallel.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo \
    --aspire ASPIRE \
    --out data/runs/demo_e3_s4_sim \
    --demospec data/demospecs/hurobo_233859.json \
    --arms demo \
    --temperatures 0.2,0.7 \
    --explain \
    --repairs 4 \
    --planner curobo-sim \
    --attach-known \
    --save-clouds \
    --debug-scene scaled \
    --scenes scaled \
    --eval-seeds 1,2,3,4,5 \
    --token-budget 300000 \
    --evidence e3 \
    --contacts \
    --scene-text-file data/scene_text/S4_L1.txt
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--aspire` | `ASPIRE` | yes | ASPIRE checkout. |
| `--out` | `data/runs/demo_e3_s4_sim` | yes | Run folder. Repeat the same --out to resume. |
| `--demospec` | `data/demospecs/hurobo_233859.json` | yes | DemoSpec of clip 233859 (the no-demo arm ignores its content but the flag is required). |
| `--arms` | `demo` | yes | demo or nodemo. |
| `--temperatures` | `0.2,0.7` | yes | One sample per temperature. |
| `--explain` |  | yes | Repair replies start with WHY. |
| `--repairs` | `4` | yes | Max repairs per sample (5 attempts). |
| `--planner` | `curobo-sim` | yes | cuRobo with the robot mask from the simulator (privileged). |
| `--attach-known` |  | yes | Attach the held bowl with its known size (privileged). Needs the dev cuRobo service with ANTS_ATTACH_FILE=data/runs/curobo/attach.json; do not run two such commands at once (one shared attach file). |
| `--save-clouds` |  | yes | Keep every planning cloud for dev/curobo/make_viewer.py. |
| `--debug-scene` | `scaled` | yes | Debug and repair in the scaled scene. |
| `--scenes` | `scaled` | yes | As run on 2026-11-04. The run also logged stock-scene evaluation. |
| `--eval-seeds` | `1,2,3,4,5` | yes | Held-out seeds, reporting only. |
| `--token-budget` | `300000` | yes | Hard cap on new tokens per command. Observed: demo 204,933, no-demo 247,243 (about 2.8 and 3.3 USD). |
| `--evidence` | `e3` | yes | Repair adds the contact log, the scene text and stall readings. |
| `--contacts` |  | yes | Log simulator contacts per attempt. |
| `--scene-text-file` | `data/scene_text/S4_L1.txt` | yes | S4 scene text (regenerate with g_scene_text('S4','L1') in ants.orchestrator.scene_context_exp). |

Demo vs no demo, demo arm: demo + S4 + E3 on cuRobo:

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --temperatures 0.2,0.7 --explain --repairs 4 --planner curobo-sim --attach-known --save-clouds --debug-scene scaled --scenes scaled --eval-seeds 1,2,3,4,5 --token-budget 300000 --demospec data/demospecs/hurobo_233859.json --out data/runs/demo_e3_s4_sim --arms demo --evidence e3 --contacts --scene-text-file data/scene_text/S4_L1.txt
```

### `exp12.nodemo`: Demo vs no demo, no-demo arm: task text only on cuRobo (paid)

Needs the SAM 3 and PyRoki services and the dev cuRobo service on port 8118 (runbook entries services.start and curobo.service). Settings saved in docs/synthesizer/demo-vs-nodemo-config.json. Run the demo and no-demo commands one after the other, not in parallel.

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo \
    --aspire ASPIRE \
    --out data/runs/nodemo_task_only_sim \
    --demospec data/demospecs/hurobo_233859.json \
    --arms nodemo \
    --temperatures 0.2,0.7 \
    --explain \
    --repairs 4 \
    --planner curobo-sim \
    --attach-known \
    --save-clouds \
    --debug-scene scaled \
    --scenes scaled \
    --eval-seeds 1,2,3,4,5 \
    --token-budget 300000
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--aspire` | `ASPIRE` | yes | ASPIRE checkout. |
| `--out` | `data/runs/nodemo_task_only_sim` | yes | Run folder. Repeat the same --out to resume. |
| `--demospec` | `data/demospecs/hurobo_233859.json` | yes | DemoSpec of clip 233859 (the no-demo arm ignores its content but the flag is required). |
| `--arms` | `nodemo` | yes | demo or nodemo. |
| `--temperatures` | `0.2,0.7` | yes | One sample per temperature. |
| `--explain` |  | yes | Repair replies start with WHY. |
| `--repairs` | `4` | yes | Max repairs per sample (5 attempts). |
| `--planner` | `curobo-sim` | yes | cuRobo with the robot mask from the simulator (privileged). |
| `--attach-known` |  | yes | Attach the held bowl with its known size (privileged). Needs the dev cuRobo service with ANTS_ATTACH_FILE=data/runs/curobo/attach.json; do not run two such commands at once (one shared attach file). |
| `--save-clouds` |  | yes | Keep every planning cloud for dev/curobo/make_viewer.py. |
| `--debug-scene` | `scaled` | yes | Debug and repair in the scaled scene. |
| `--scenes` | `scaled` | yes | As run on 2026-11-04. The run also logged stock-scene evaluation. |
| `--eval-seeds` | `1,2,3,4,5` | yes | Held-out seeds, reporting only. |
| `--token-budget` | `300000` | yes | Hard cap on new tokens per command. Observed: demo 204,933, no-demo 247,243 (about 2.8 and 3.3 USD). |

Demo vs no demo, no-demo arm: task text only on cuRobo:

```bash
uv run python -m ants.orchestrator.demo_vs_nodemo --aspire ASPIRE --temperatures 0.2,0.7 --explain --repairs 4 --planner curobo-sim --attach-known --save-clouds --debug-scene scaled --scenes scaled --eval-seeds 1,2,3,4,5 --token-budget 300000 --demospec data/demospecs/hurobo_233859.json --out data/runs/nodemo_task_only_sim --arms nodemo
```

### `report.run`: View a run (HTML trace UI)

Writes one self-contained report.html in the run dir: success rates with intervals, seed-by-sample heatmap, rollout explorer with video, compare, policies, System 2 and Scene tabs. Keep report.html in the folder (videos are linked by relative path). Works on any run dir and on data/runs itself.

```bash
uv run python -m ants.evalkit.report data/runs/exp04_scene \
    --open
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--open` |  | yes | Open report.html in the browser. |
| `--serve` |  | no | Serve the run directory over http so videos play (127.0.0.1). |
| `--port` | `8765` | no | Port for --serve. |

All runs, pick in the UI:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

Exp 02 over http:

```bash
uv run python -m ants.evalkit.report data/runs/exp02_scaled --serve --open
```

## System 2 v0: harden with the never-regress gate

*built, no live run.* Does the adversary + diagnoser + gate loop improve a working program without regressions?

- Docs: `src/ants/orchestrator/system2.py` · run dir: `data/runs/system2_mock_synthetic`
- Inputs: incumbent program; HardenConfig
- Outputs: system2.jsonl; Human gate request/answer JSON
- Result so far: Only a synthetic mock world so far (clearly marked); harden() has no CLI. A live run needs a thin driver script (not written).

### `system2.mock`: Write a synthetic System 2 run (no sim, no model)

Fake world: program v0 breaks on size and physics, v1 fixes size but breaks pose (the gate must reject it), v2 fixes both. Clearly marked synthetic in config.json. Use it to try the System 2 tab; it is not a result.

```bash
uv run python tools/system2_mock.py data/runs/system2_mock_synthetic
```

Then view:

```bash
uv run python -m ants.evalkit.report data/runs --open
```

### `report.all`: View all runs (incl. synthetic System 2 mock)

Opens the run selector.

```bash
uv run python -m ants.evalkit.report data/runs --open
```

### `test.system2`: Tests for the System 2 loop, gate, planner

harden() has no CLI; its behaviour is exercised here with fake run_case and generate callables.

```bash
uv run pytest tests/orchestrator tests/adversary -q
```

## Research radar maintenance

*tooling.* Keep the Robot Research Radar artifact in sync.

- Docs: `.claude/skills/robot-research-radar/SKILL.md`
- Inputs: JSON sources
- Outputs: documents for the artifact db
- Result so far: Usually driven by the robot-research-radar skill, not by hand.

### `radar.build`: Radar: merge JSON sources into documents

Merges research-radar JSON sources into documents for the artifact db. Normally driven by the robot-research-radar skill.

```bash
uv run python .claude/skills/robot-research-radar/scripts/radar.py build \
    --in scratch/orgs.json scratch/works.json \
    --out scratch/radar_docs.json
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--in` | `scratch/orgs.json scratch/works.json` | yes | One or more JSON sources to merge. |
| `--out` | `scratch/radar_docs.json` | yes | Documents for the radar artifact database. |

### `radar.pending`: Radar: dump works still pending

Lists queued/draft works so the skill can verify them from Claude Code.

```bash
uv run python .claude/skills/robot-research-radar/scripts/radar.py pending \
    --dump scratch/pending.json
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--dump` | `scratch/pending.json` | yes | Where to write the pending works. |

### `radar.metrics`: Radar: citations and GitHub stars

Semantic Scholar unauthenticated; the old gh lacks auth token.

```bash
uv run python .claude/skills/robot-research-radar/scripts/metrics.py \
    --arxiv 2609.30249
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--arxiv` | `2609.30249` | yes | arXiv ids (batch endpoint; single lookups get rate-limited). |
| `--github` | `owner/repo` | no | GitHub repos (stars via gh api graphql). |
| `--title` | `TITLE` | no | Titles. |
| `--file` | `works.json` | no | Batch file. |

## Agent skills (slash commands)

*reference.* Prompts that write into the ANTS To-do artifact.

- Docs: `None`
- Inputs: free text
- Outputs: artifact db documents
- Result so far: Claude Code slash commands. Another agent can follow the SKILL.md files as plain instructions.

### `skill.idea`: /idea-judge <idea>

Reviews a raw idea with Judge A (supportive) and Judge B (strict) and writes it to the Ideas tab of the ANTS To-do artifact. Instructions: .claude/skills/idea-judge/SKILL.md.

```bash
/idea-judge  # then your raw idea text
```

### `skill.storyline`: /storyline-judge <storyline>

Reviews a hackathon storyline against the current code and runs. Writes to the Storyline tab. Instructions: .claude/skills/storyline-judge/SKILL.md.

```bash
/storyline-judge  # then the storyline text or a storyline_id
```

### `skill.radar`: /robot-research-radar (refresh, extend, sync)

Maintains the Robot Research Radar artifact. Instructions: .claude/skills/robot-research-radar/SKILL.md.

```bash
/robot-research-radar  # refresh | extend | sync | re-rank
```

## Scene reconstruction probe: cuRobo Mapper TSDF/ESDF on the LIBERO scene

*probe working, logged once.* Can ANTS fuse a multi-view camera scan of the LIBERO scene into a persistent 3D reconstruction (cuRobo's Mapper: TSDF to ESDF to mesh), as a step toward a policy planning against a reconstructed scene instead of a single-frame point cloud?

- Docs: `docs/perception/scene-reconstruction-probe.md` · run dir: `data/runs/mapper_probe`
- Inputs: LIBERO scene: libero_goal_swap task 8 seed 51
- Outputs: data/runs/mapper_probe/frames/*.npz; data/runs/mapper_probe/reconstructed_scene.ply; data/runs/mapper_probe/reconstructed_view_*.png
- Result so far: Logged run, 2026-11-03: 16 orbit frames fused into a mesh (23,441 vertices, 44,253 faces); rendered views match the real scene layout. Virtual orbiting camera, not yet the real arm; not wired into any owned package. See the doc for caveats and next steps.

### `scene_recon.scan`: Orbit-scan a LIBERO scene (RGB-D + camera pose per frame)

Teleports a LIBERO camera through N orbit waypoints around the scene and saves RGB-D + world-frame camera pose per frame, in the same convention cap_harness's LiberoAdapter uses for its own camera reads.

```bash
LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/mapper_probe/scan_orbit.py
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--suite` | `libero_goal_swap` | no | LIBERO suite name. |
| `--task-id` | `8` | no | Task index within the suite (8 = put-the-bowl-on-the-plate). |
| `--seed` | `51` | no | LIBERO seed (acceptance seeds 51-65; never a held-out seed 1-50 for anything other than reporting). |
| `--n-frames` | `16` | no | Number of orbit waypoints. |
| `--camera` | `robot0_eye_in_hand` | no | Default is the fixed 'agentview' camera (teleported each frame). 'robot0_eye_in_hand' needs real arm motion first -- it is parented to the moving gripper, not world, so teleporting it directly is not yet implemented. |
| `--out-dir` | `../data/runs/mapper_probe/frames` | no | Where per-frame .npz files and manifest.txt are written. |

Default bowl-on-plate orbit scan (what produced the 2026-11-03 result):

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero .venv-libero/bin/python ../tools/mapper_probe/scan_orbit.py
```

### `scene_recon.scan_arm`: Real arm-driven scan: sweep the Franka's wrist camera (not a teleport)

Closed-loop drives the Franka's shoulder-pan and shoulder-lift joints through a pan x lift waypoint grid using the exact delta-joint formula LiberoActionCodec.encode uses, then saves robot0_eye_in_hand RGB-D + world-frame camera pose per waypoint -- genuine robot motion, not a camera teleport.

```bash
LIBERO_CONFIG_PATH=$PWD/.libero TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl EGL_PLATFORM=device CUDA_VISIBLE_DEVICES=0 .venv-libero/bin/python ../tools/mapper_probe/scan_arm.py
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--pan-offsets` | `-0.5 -0.25 0.0 0.25 0.5` | no | Radians added to the reset shoulder-pan joint per waypoint. |
| `--lift-offsets` | `-0.15 0.0 0.15` | no | Radians added to the reset shoulder-lift joint per waypoint; waypoints are the pan x lift grid. |
| `--out-dir` | `../data/runs/mapper_probe/frames_arm_full` | no | Where per-frame .npz files and manifest.txt are written. |

Default 15-waypoint pan x tilt grid:

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero .venv-libero/bin/python ../tools/mapper_probe/scan_arm.py
```

### `scene_recon.fuse`: Fuse scan frames into a cuRobo Mapper mesh

Integrates every saved frame from one or more scan directories into curobo.perception.Mapper (Warp backend), computes the ESDF, extracts a surface mesh, and saves it plus a few shaded renders. Multiple --frames-dir values fuse all their frames into a single denser mesh.

```bash
.venv-curobo/bin/python ../tools/mapper_probe/fuse_mapper.py
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--frames-dir` | `../data/runs/mapper_probe/frames` | no | One or more frame directories (space-separated), each with its own manifest.txt, fused into one Mapper. Output of scene_recon.scan / .scan_arm / .scan_lookat. |
| `--voxel-size` | `0.01` | no | TSDF voxel size in meters; smaller is sharper and slower. |
| `--n-render-views` | `3` | no | How many shaded PNG renders to save from scan camera poses. |

Default fuse on the orbit scan above:

```bash
cd ASPIRE && .venv-curobo/bin/python ../tools/mapper_probe/fuse_mapper.py
```

Fuse all three scans (orbit + arm pan-tilt + IK look-at) at a finer voxel size (logged 2026-11-04: 44,180 verts / 82,957 faces, vs 23,441/44,253 for the orbit scan alone):

```bash
cd ASPIRE && .venv-curobo/bin/python ../tools/mapper_probe/fuse_mapper.py --frames-dir ../data/runs/mapper_probe/frames ../data/runs/mapper_probe/frames_arm_full ../data/runs/mapper_probe/frames_lookat --out-dir ../data/runs/mapper_probe/fused_combined --voxel-size 0.008 --n-render-views 4
```

Robot-free orbit-only mesh at 5 mm (input of plan_rack and the gate; logged 2026-11-04):

```bash
cd ASPIRE && .venv-curobo/bin/python ../tools/mapper_probe/fuse_mapper.py --frames-dir ../data/runs/mapper_probe/frames ../data/runs/mapper_probe/frames_orbit_r1 ../data/runs/mapper_probe/frames_orbit_r2 --out-dir ../data/runs/mapper_probe/fused_orbit_hires --voxel-size 0.005
```

Orbit rings used above:

```bash
cd ASPIRE && LIBERO_CONFIG_PATH=$PWD/.libero .venv-libero/bin/python ../tools/mapper_probe/scan_orbit.py --n-frames 32 --height 0.95 --out-dir ../data/runs/mapper_probe/frames_orbit_r1 && LIBERO_CONFIG_PATH=$PWD/.libero .venv-libero/bin/python ../tools/mapper_probe/scan_orbit.py --n-frames 32 --height 1.35 --radius 0.5 --out-dir ../data/runs/mapper_probe/frames_orbit_r2
```

## Studio demo videos (cursor, zoom, captions)

*clip 1 rendered.* Can we show how a user works with ANTS Studio in short, re-renderable clips?

- Docs: `dev/demo_video/record_repair.py` · run dir: `data/demo_video/clips`
- Inputs: a logged run
- Outputs: raw.mp4 + timeline.json; rendered MP4; captions.srt, narration.md
- Result so far: v1 rough cut 3:12 (film_rough.mp4); v2 4K with animated result, gate loop, flows, no captions (film_v2_4k.mp4); v3 4K dynamic: beat-synced cuts, 3D windows, whips, inserts, music with drop, sparse sfx (film_v3_4k.mp4). Music and voice-only stems for v2 and v3.

### `demo_video.record_repair`: Demo video: record the repair clip

Replays the logged run data/runs/exp03_explain/clip_233859 (5 attempts, 4 failures then a pass) in ANTS Studio, clicks through the attempts panel with Playwright (headless /usr/bin/google-chrome) and writes data/demo_video/clips/repair/raw.mp4 (1920x1080, 30 fps, no cursor) plus timeline.json (time and element box per action). No model calls; nothing is generated. Env HOLD stretches every pause (HOLD=2 for long raw takes) and CLIP names the output folder (default repair). Env DSF sets the device pixel ratio (default 2: 3840x2160 video, element boxes stay in 1920x1080 CSS pixels); the console and Adversary recorders use the same setting.

```bash
ANTS repo root && uv run python dev/demo_video/record_repair.py
```

Record:

```bash
uv run python dev/demo_video/record_repair.py
```

Long raw take (2x holds):

```bash
HOLD=2 CLIP=repair_long uv run python dev/demo_video/record_repair.py
```

### `demo_video.record_console`: Demo video: record the live console (prompt, settings, deploy)

Long raw takes of the live Studio console with no model calls: 'prompt' types the task, attaches the hurobo clip (the native file dialog is answered with the clip path, nothing opens on the desktop), opens the settings dialog, holds on every field and cancels (no run starts); 'deploy' sends /deploy, which copies the incumbent program to data/deploy/. Writes data/demo_video/clips/<take>/raw.mp4 and timeline.json.

```bash
ANTS repo root && uv run python dev/demo_video/record_console.py \
    <takes> 'prompt deploy'
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<takes>` | `prompt deploy` | yes | Takes to record (default: all). |

Record both takes:

```bash
uv run python dev/demo_video/record_console.py prompt deploy
```

### `demo_video.record_adversary`: Demo video: record the Adversary tab

Long raw take of the Adversary tab (light theme, inside the console) on a logged run: Harden (attacks, tiles, certification, log, usage), each attack in Replay with videos playing, then Versions. Default run: run-20261104T214055 (real LIBERO simulator, 2 attacks, Muse Spark off). No model calls.

```bash
ANTS repo root && uv run python dev/demo_video/record_adversary.py
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<run_dir>` | `data/console_sessions/sess-20261104-213329/runs/run-20261104T214055` | no | Run folder with run.json and attacks.jsonl. |

Record the default run:

```bash
uv run python dev/demo_video/record_adversary.py
```

### `demo_video.tts`: Demo video: narration in a cloned voice (Chatterbox)

Speaks each caption's 'say' line from src/shots/<clip>.json with Chatterbox (GPU, separate workbench env with torch; never the ANTS env), cloning the voice in --ref. Writes data/demo_video/clips/<clip>/voice/*.wav and voice.json; Remotion then holds each section until its line ends. Lines are cached by text, ref and settings. The reference data/demo_video/tts/voice_ref.wav is 12 s cut from data/demo_video/ants_demo_voice.mp4 (21.3 to 33.3 s, denoised, loudness-normalised). The workbench module needs setuptools<81 (Chatterbox's watermarker imports pkg_resources).

```bash
ANTS repo root && env -u VIRTUAL_ENV uv run --project ../workbench/modules/tts-chatterbox python dev/demo_video/tts_chatterbox.py \
    <clip> repair \
    --ref data/demo_video/tts/voice_ref.wav
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<clip>` | `repair` | yes | Clip name. |
| `--ref` | `data/demo_video/tts/voice_ref.wav` | yes | About 10 s wav of the voice to clone. |
| `--exaggeration` | `0.5` | no | Expressiveness, 0.25 flat to 1.0 dramatic. |
| `--cfg-weight` | `0.5` | no | Lower gives a slower, calmer pace. |
| `--seed` | `0` | no | Sampling seed. |

Narrate the repair clip:

```bash
env -u VIRTUAL_ENV uv run --project ../workbench/modules/tts-chatterbox python dev/demo_video/tts_chatterbox.py repair --ref data/demo_video/tts/voice_ref.wav
```

### `demo_video.render`: Demo video: render a clip with Remotion

Adds the cursor, click ripples, zooms and captions to raw.mp4 from src/shots/<clip>.json (editable) and timeline.json. First time: install packages with the npm ci example. Node comes from the nodejs-wheel PyPI package via uvx (no system Node). Studio (timeline preview, hot reload on shot-list edits) with the studio example. Compositions: repair (screen clip with cursor, zoom, captions, voice), logo and close (title cards), problem (five-beat problem illustration; beat times in src/scenes/Problem.tsx).

```bash
dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion render \
    <clip> repair \
    <out> out/repair.mp4
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<clip>` | `repair` | yes | Composition id (= clip folder name). |
| `<out>` | `out/repair.mp4` | yes | Output MP4. |

Install packages (once):

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npm ci
```

Render:

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion render repair out/repair.mp4
```

Open Remotion Studio:

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion studio
```

Render the title card and the problem scene:

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion render logo out/logo.mp4 && uvx --from nodejs-wheel npx remotion render problem out/problem.mp4
```

### `demo_video.text`: Demo video: captions and narration script

Writes captions.srt and a timed narration.md (with words per second, flags lines too fast to speak) from the same shot list Remotion renders.

```bash
ANTS repo root && uv run python dev/demo_video/export_text.py \
    <clip> repair
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<clip>` | `repair` | yes | Clip name. |

Export:

```bash
uv run python dev/demo_video/export_text.py repair
```

### `demo_video.film`: Demo video: assemble the film (lines, spec)

Builds the 17-scene demo film. 'lines' reads the scene planner export (data/demo_video/film/planner/, from the ANTS Demo Scene Planner artifact) and writes the voice lines with a tone per scene (calm, neutral, warm; no excited). 'build' reads voice.json and writes remotion/public/film/film.json: each scene lasts max(footage, line + 0.8 s); screen footage plays up to 2x faster to fit its line. Then render the 'film' composition. v3: scene lengths snap to 2-beat steps at 116 bpm so cuts land on the beat; screen scenes float in a tilted 3D window that flattens when zoomed, whip transitions between scenes, real simulator inserts (live rollout, 4-clip attack montage) and one big claim line in the repair scene.

```bash
ANTS repo root && uv run python dev/demo_video/film.py \
    <step> lines
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<step>` | `lines` | yes | lines or build. |

Voice lines from the planner:

```bash
uv run python dev/demo_video/film.py lines
```

Film spec after the voice:

```bash
uv run python dev/demo_video/film.py build
```

Render the film:

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion render film out/film_rough.mp4
```

Render 4K with music, voice only, and the music stem:

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion render film out/film_v2_4k.mp4 --scale=2 && uvx --from nodejs-wheel npx remotion render film-voice out/film_v2_4k_voice_only.mp4 --scale=2 && cp public/film/music.wav out/film_music.wav
```

Render v3 in 4K:

```bash
cd dev/demo_video/remotion && uvx --from nodejs-wheel npx remotion render film out/film_v3_4k.mp4 --scale=2
```

### `demo_video.tts_lines`: Demo video: narrate the film lines (Chatterbox)

Speaks every scene line of data/demo_video/film/lines.json in the cloned voice, sentence by sentence (cached), joined with short pauses. Writes remotion/public/film/voice/<scene>.wav and data/demo_video/film/voice.json. A '[pause 1s]' marker in a planner transcript adds that much silence at that point.

```bash
ANTS repo root && env -u VIRTUAL_ENV uv run --project ../workbench/modules/tts-chatterbox python dev/demo_video/tts_lines.py \
    --ref data/demo_video/tts/voice_ref.wav
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--ref` | `data/demo_video/tts/voice_ref.wav` | yes | Voice reference wav. |
| `--only` | `v08-repair` | no | Scene ids to regenerate (lines are cached anyway). |

Narrate all lines:

```bash
env -u VIRTUAL_ENV uv run --project ../workbench/modules/tts-chatterbox python dev/demo_video/tts_lines.py --ref data/demo_video/tts/voice_ref.wav
```

### `demo_video.music`: Demo video: generate the background music

Synthesizes an uplifting, royalty-free track (C-G-Am-F, eighth-note piano arpeggio, pad, bass, four-on-the-floor kick, claps, hats). With --film the sections follow film.json: calm intro under the problem, riser into a drop at the Studio (scene 4), breakdown at the gate (scene 13), build into the ending, one beat of silence before the closing card, held final chord. numpy via --with only. The film mixes it at volume 0.14; 'film-voice' renders without it; the wav is the separate music stem.

```bash
ANTS repo root && uv run python --with numpy dev/demo_video/music.py \
    <seconds> 194
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `<seconds>` | `194` | yes | Length in seconds (match film.json duration). |

Music synced to the film:

```bash
uv run --with numpy python dev/demo_video/music.py --film
```

Plain track (104 bpm):

```bash
uv run --with numpy python dev/demo_video/music.py 200
```

### `demo_video.sfx`: Demo video: generate the sound effects

Synthesizes the film's few sound effects (royalty-free): whoosh (scene-type changes), click (cursor clicks), tick (montage cuts, result dots), thud (gate rejects), chime (gate keeps, claim lines), sting (logo cards).

```bash
ANTS repo root && uv run python --with numpy dev/demo_video/sfx.py
```

Generate:

```bash
uv run --with numpy python dev/demo_video/sfx.py
```

## Humanoid simulator setup (DexMimicGen, GR1 with hands)

*built, replay logged; video of seed 4 rendered.* Does a LIBERO-like MuJoCo humanoid with dexterous hands run here, and can a hurobo hand demo drive it?

- Docs: `docs/architecture.md` · run dir: `data/humanoid_replay/{sweep01,reobs01,video_s4}`
- Inputs: uv; GPU with EGL; network to github.com
- Outputs: sims/.venv-dexmimicgen; data/humanoid_smoke/*.png
- Result so far: 2026-11-21, RTX A5500 laptop. Smoke: TwoArmPouring, TwoArmCoffee (GR1FixedLowerBody) and TwoArmCanSortRandom (GR1ArmsOnly) build and step headless; action size 24; build+reset 17-20 s; 37-52 ms per step with two cameras. MuJoCo 3.17 fails at reset, 3.3.0 works. Replay of hurobo clip 233859 on the GR1 (bowl onto pad, --grasp-side right --slow 3, seeds 0-5): open-loop 0/6 at carry tilt 0, 25, 40 and 55 deg (sweep01, 0/24); the bowl reaches the pad every time but lands 6.8-11.1 cm from its centre. With --reobserve-after-grasp (one look at the bowl in the hand, sim state as perfect perception): 5/6 (reobs01), 2.7-5.0 cm from the centre; seed 5 lands tilted. The measured in-hand slip is systematic: 5.9-8.4 cm along -x on every seed. Same tool on more seeds (skillwatch session, data/skillwatch/humanoid_replay): re-observe 47/60 on seeds 0-59, open loop 0/30 on seeds 0-29. Video: data/humanoid_replay/video_s4 (seed 4, re-observe, 2.67 cm; replay.mp4 front/side/close-up, side_by_side.mp4 human clip | front | close-up).

### `humanoid.setup`: Install the humanoid simulator (DexMimicGen) in its own venv

One-time setup, about 3 minutes. Python 3.10 because DexMimicGen pins numpy 1.23 and numba 0.56. MuJoCo must be pinned to 3.3.0: with 3.17 the GR1 reset fails on an assertion in robosuite's get_joint_qpos_addr. sims/ is local only (listed in .git/info/exclude). If git fails with 'Could not resolve proxy', the corporate proxy in ~/.gitconfig is unreachable: add -c http.proxy= -c https.proxy= after git.

```bash
ANTS repo root && mkdir -p sims && cd sims && git clone --depth 1 -b v1.5.2 https://github.com/ARISE-Initiative/robosuite.git && git clone --depth 1 https://github.com/NVlabs/dexmimicgen.git && uv venv --python 3.10 .venv-dexmimicgen && VIRTUAL_ENV=$PWD/.venv-dexmimicgen uv pip install -e ./robosuite -e ./dexmimicgen "mujoco==3.3.0"
```

Fresh install:

```bash
mkdir -p sims && cd sims && git clone --depth 1 -b v1.5.2 https://github.com/ARISE-Initiative/robosuite.git && git clone --depth 1 https://github.com/NVlabs/dexmimicgen.git && uv venv --python 3.10 .venv-dexmimicgen && VIRTUAL_ENV=$PWD/.venv-dexmimicgen uv pip install -e ./robosuite -e ./dexmimicgen "mujoco==3.3.0"
```

### `humanoid.smoke`: Humanoid simulator smoke test (GR1 frames and step time)

Output folder is the one positional argument (default data/humanoid_smoke). Builds TwoArmPouring, TwoArmCoffee and TwoArmCanSortRandom with the GR1 humanoid and dexterous hands headless (EGL), steps each 100 times with zero actions, saves frames and prints action size, build time, step time and the success check. No model, no tokens. About 1.5 minutes.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/dexmimicgen_smoke.py data/humanoid_smoke
```

Default:

```bash
MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/dexmimicgen_smoke.py data/humanoid_smoke
```

### `humanoid.replay`: Replay a hurobo demo on the GR1 humanoid (bowl onto pad)

Maps the hurobo hand path (TCP, aperture, grasp/release frames, bowl and plate poses) onto the GR1 right hand in DexMimicGen's TwoArmPouring scene and drives it with robosuite's whole-body IK (mink): frame map demo (x, y) -> sim (y, -x); object-relative offsets (bowl at the grasp, pad at the place); fixed C-grip on the rim (hurobo has no hand orientation); place at the path's low point because hurobo's release frame fires mid-air (about 26 cm above the plate for 233859). Success = bowl touching the pad, upright, within 6 cm of its centre. No model, no tokens. About 70 s without video, 3 min with.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/hurobo_to_gr1.py data/hurobo_e1/demos_marker_0.06/20261016_233859.npz \
    --out data/humanoid_replay/233859 \
    --grasp-side right \
    --slow 3
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/humanoid_replay/233859` | yes | Run folder: replay.mp4, side_by_side.mp4, steps.jsonl, summary.json. |
| `--grasp-side` | `right` | yes | Rim side to grasp. demo = where the person grasped (far right rim for 233859: at the GR1's reach limit, hand pushes the bowl over). right = the bowl's right side, right-hand friendly. Choices: right, demo. |
| `--slow` | `3` | yes | Control steps per demo frame at 20 Hz (3 = replay at one third of human speed so the IK keeps up). |
| `--seed` | `0` | no | Scene placement seed. The tool patches DexMimicGen's unseeded placement samplers so a seed reproduces the scene exactly. |
| `--grasp-depth` | `0.02` | no | Grip point below the bowl rim (m). |
| `--carry-tilt` | `0` | no | Open-loop wrist roll about the rim tangent during the carry (deg). Did not help in sweep01. |
| `--reobserve-after-grasp` |  | no | One measurement of the bowl in the hand after closing (sim state = perfect perception), then the carry is shifted so the bowl lands on the pad. Off = pure open-loop replay. |
| `--no-video` |  | no | Skip rendering (about 2x faster); logs and summary only. |

Open-loop replay with videos:

```bash
MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/hurobo_to_gr1.py data/hurobo_e1/demos_marker_0.06/20261016_233859.npz --grasp-side right --slow 3 --out data/humanoid_replay/233859_right
```

With one re-observation after the grasp:

```bash
MUJOCO_GL=egl sims/.venv-dexmimicgen/bin/python tools/hurobo_to_gr1.py data/hurobo_e1/demos_marker_0.06/20261016_233859.npz --grasp-side right --slow 3 --reobserve-after-grasp --out data/humanoid_replay/233859_reobs
```

## G1 humanoid: pretrained walking check and deterministic station-to-station walk

*RL walking check logged; deterministic station walk prototype logged.* Does a pretrained humanoid walking policy run here in plain MuJoCo, and how well does it track commands and take pushes?

- Docs: `docs/architecture.md` · run dir: `data/g1_walk/{check01,seed1..3,push50..300}, data/g1_stations/walk02`
- Inputs: uv; network to github.com and pytorch.org
- Outputs: sims/.venv-g1; data/g1_walk/
- Result so far: 2026-11-21, CPU, about 19 s per 24 s run. Unitree motion.pt on g1_12dof (legs only, no arms or hands): no fall in check01 or start-noise seeds 1-3 (6.0 m walked each). Velocity tracking, mean of each segment's second half (check01): 0.48 for 0.5 m/s, 0.76 for 0.8 m/s, yaw 0.43 for 0.5 rad/s, side 0.22 for 0.3 m/s, back -0.26 for -0.3 m/s; standing drift under 0.04 m/s. Lateral push 0.2 s at t = 8 s while walking 0.8 m/s: 50 N and 100 N recover, 150, 200 and 300 N fall (at 8.4-8.9 s). Not in our robosuite humanoid scene; a separate plain-MuJoCo setup. Deterministic station walk (g1.stations, 2026-11-22, walk02): G1 29-DoF + Dex3, 54 footsteps, 39.3 s, arrives 2.7 mm from station B, IK error 0, upper-body PD tracking within 0.05 rad, no robot-table contact, box on table A untouched; legs and base kinematic (no balance), arms and hands physical; byte-identical rerun.

### `g1.setup`: Install Unitree's G1 walking policy and a MuJoCo venv

One-time setup, about 3 minutes (unitree_rl_gym commit 276801e, 2025-07-25). Only torch, mujoco, pyyaml and imageio are needed; legged_gym and Isaac Gym are not installed. uv resolved torch 2.5.1+cu124 from PyPI despite the CPU index; it runs on CPU either way. If git fails with 'Could not resolve proxy', add -c http.proxy= -c https.proxy= after git. mink 0.0.13 and daqp are for tools/g1_stations.py (whole-body IK).

```bash
ANTS repo root && mkdir -p sims && cd sims && git clone --depth 1 https://github.com/unitreerobotics/unitree_rl_gym.git && uv venv --python 3.10 .venv-g1 && VIRTUAL_ENV=$PWD/.venv-g1 uv pip install --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple "torch==2.5.1" "mujoco==3.3.0" pyyaml numpy imageio imageio-ffmpeg mink daqp
```

Fresh install:

```bash
mkdir -p sims && cd sims && git clone --depth 1 https://github.com/unitreerobotics/unitree_rl_gym.git && uv venv --python 3.10 .venv-g1 && VIRTUAL_ENV=$PWD/.venv-g1 uv pip install --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple "torch==2.5.1" "mujoco==3.3.0" pyyaml numpy imageio imageio-ffmpeg mink daqp
```

### `g1.walk`: G1 walking check: pretrained motion.pt in MuJoCo, headless

Runs Unitree's pretrained G1 walking policy exactly like their deploy_mujoco.py (PD at 500 Hz, policy at 50 Hz) through a 24 s command schedule: stand, 0.5 and 0.8 m/s forward, turn at 0.5 rad/s, 0.3 m/s sideways, 0.3 m/s backward, stop. Logs per-segment velocity tracking and falls (pelvis below 0.5 m). CPU, about 20 s. No model tokens.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-g1/bin/python tools/g1_walk_mujoco.py \
    --out data/g1_walk/check01
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/g1_walk/check01` | yes | Run folder: walk.mp4, steps.jsonl, summary.json. |
| `--seed` | `0` | no | Initial leg-joint noise seed (sigma 0.03 rad); 0 = no noise. |
| `--push` | `100` | no | Lateral push on the pelvis in N at t = 8 s for 0.2 s (during the 0.8 m/s segment); 0 = none. |
| `--no-video` |  | no | Skip rendering (no EGL needed). |

Default with video:

```bash
MUJOCO_GL=egl sims/.venv-g1/bin/python tools/g1_walk_mujoco.py --out data/g1_walk/check01
```

Push test:

```bash
MUJOCO_GL=egl sims/.venv-g1/bin/python tools/g1_walk_mujoco.py --out data/g1_walk/push100 --push 100 --no-video
```

### `g1.stations`: G1 walks station A to station B (deterministic gait, no learning)

Visual-first humanoid showcase prototype. One MuJoCo room with two stations (table A with a box, table B with a bin) and the Unitree G1 29-DoF with Dex3 hands. Route: step back from A, detour around tables (inflated footprints), approach B, face, step in. Footsteps -> pelvis and swing-foot trajectories -> mink whole-body IK. Base and legs are kinematic (written from IK, cannot fall, balance not simulated); waist, arms and hands are PD-controlled physics, so contact with tables and objects stays physical. Fully deterministic (two runs give byte-identical steps.jsonl). CPU, about 75 s with video. Needs mink and daqp in sims/.venv-g1.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-g1/bin/python tools/g1_stations.py \
    --out data/g1_stations/walk02
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/g1_stations/walk02` | yes | Run folder: walk.mp4 (tracking view, 720p 25 fps), overview.png, steps.jsonl, summary.json. |
| `--no-video` |  | no | Skip rendering (no EGL needed). |

Default with video:

```bash
MUJOCO_GL=egl sims/.venv-g1/bin/python tools/g1_stations.py --out data/g1_stations/walk02
```

## G1 humanoid showcase: SmolVLA from human videos, behavior tree, scene2twin recovery, monitor

*done (overnight 2026-11-22).* Can one sim cover walk + manipulate with code and VLA skills in a behavior tree, recover from failures via a camera twin, and be monitored at deployment?

- Docs: `docs/humanoid/g1-cell.md` · run dir: `data/g1_vla, data/g1_bt, data/g1_monitor, data/g1_deploy, data/g1_report`
- Inputs: hurobo e1 demos; GPU
- Outputs: data/g1_vla/train/*/checkpoints; data/g1_bt/showcase_vla_hd; data/g1_monitor/*; data/g1_deploy/*/summary.json; data/g1_report/report_data.json
- Result so far: SmolVLA (10-D TCP space, 292 episodes retargeted from 15 human clips): 16/20 held-out layouts. Full behavior tree, 20 held-out layouts per cell, 0 false 'done' after the known-radius twin fit + 3 cm check: code 20/20 nominal, slip 20/20 (twin or reset), bump 19/20; VLA nominal 19/20, slip + twin code 20/20, slip + recovery VLA 18/20, slip + reset VLA 15/20. Monitor: code 58/58 caught, 1/32 false alarms; VLA v1 4/21, v2 7/21 (3/39 false alarms): trajectory envelopes suit programs, not VLAs. Report artifact https://claude.ai/artifact/BwQ9sZEVpdBk6o1nh8awdH

### `g1.vla_setup`: Install the G1 + SmolVLA venv (LeRobot 0.4.4)

One-time, about 5 minutes, 8.3 GB (torch 2.10 cu128 runs on driver 560). Hosts tools/g1/* (station, experts, VLA, behavior tree, twin, monitor).

```bash
ANTS repo root && cd sims && uv venv --python 3.10 .venv-lerobot && VIRTUAL_ENV=$PWD/.venv-lerobot uv pip install "lerobot[smolvla]" "mujoco==3.3.0" mink daqp imageio imageio-ffmpeg py_trees
```

Fresh install:

```bash
cd sims && uv venv --python 3.10 .venv-lerobot && VIRTUAL_ENV=$PWD/.venv-lerobot uv pip install "lerobot[smolvla]" "mujoco==3.3.0" mink daqp imageio imageio-ffmpeg py_trees
```

### `g1.collect`: Collect G1 bowl-to-plate episodes (human-demo retargeting, code policy, recovery)

10 Hz Cartesian TCP actions (pos + rot6d + closure), head + wrist camera 256x256. Legs kinematic, grasp assist (weld). CPU, about 11 minutes for 300 episodes with video.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.collect \
    --expert human \
    --clips data/hurobo_e1/demos_marker_0.06 \
    --seeds 0-19 \
    --out data/g1_vla/train_human \
    --workers 14
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--expert` | `human` | yes | human: retarget hurobo human-video demos (object-relative, path x0.6); code: scripted program; code_recovery: program from post-failure layouts and random arm starts. Choices: human, code, code_recovery. |
| `--clips` | `data/hurobo_e1/demos_marker_0.06` | yes | Folder of hurobo demo .npz (human expert). 10 of 25 are skipped as unusable (logged). |
| `--seeds` | `0-19` | yes | Layout seeds. Training 0-19; held-out evaluation uses 1000+, monitor calibration 2000+, monitor test 3000+. |
| `--out` | `data/g1_vla/train_human` | yes | Raw episode folder (npz + head/wrist mp4 + episodes.jsonl + summary.json). |
| `--workers` | `14` | yes | Parallel processes (each MuJoCo + EGL). |
| `--no-video` |  | no | Skip cameras (test runs). |

Human-demo training set (300 episodes):

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.collect --expert human --seeds 0-19 --out data/g1_vla/train_human --workers 14
```

Recovery set:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.collect --expert code_recovery --seeds 0-199 --out data/g1_vla/train_recovery --workers 14
```

### `g1.to_lerobot`: Convert G1 episodes to a LeRobot dataset (sharded, then merged)

H.264 streaming encoding (AV1 default was ~3 h for 292 episodes); 6 shards in parallel then aggregate_datasets.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.to_lerobot \
    --raw data/g1_vla/train_human \
    --out data/g1_vla/lerobot_shards/s0 \
    --repo-id local/g1_bowl_plate_tcp_0 \
    --shard 0/6
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--raw` | `data/g1_vla/train_human` | yes | Raw episode folder(s); successful episodes only. |
| `--out` | `data/g1_vla/lerobot_shards/s0` | yes | Dataset root. |
| `--repo-id` | `local/g1_bowl_plate_tcp_0` | yes | Local repo id. |
| `--shard` | `0/6` | yes | i/n: every n-th kept episode (run n in parallel). |
| `--merge` | `` | no | Shard roots to merge into --out. |

Shard 0 of 6:

```bash
sims/.venv-lerobot/bin/python -m tools.g1.to_lerobot --raw data/g1_vla/train_human --out data/g1_vla/lerobot_shards/s0 --repo-id local/g1_bowl_plate_tcp_0 --shard 0/6
```

Merge:

```bash
sims/.venv-lerobot/bin/python -m tools.g1.to_lerobot --out data/g1_vla/lerobot_human --repo-id local/g1_bowl_plate_tcp --merge data/g1_vla/lerobot_shards/s0 data/g1_vla/lerobot_shards/s1 data/g1_vla/lerobot_shards/s2 data/g1_vla/lerobot_shards/s3 data/g1_vla/lerobot_shards/s4 data/g1_vla/lerobot_shards/s5
```

### `g1.train`: Fine-tune SmolVLA on the G1 dataset (GPU)

Fine-tunes lerobot/smolvla_base (450M) on 10-D TCP actions. Base expects camera1..3 + 6-D state: head/wrist renamed, one empty camera, state/action padded to 32. GPU about 8-10 GB. Not the ANTS generator (nothing trained there); this is the VLA baseline leaf.

```bash
ANTS repo root && sims/.venv-lerobot/bin/lerobot-train --policy.path=lerobot/smolvla_base --dataset.repo_id=local/g1_bowl_plate_tcp --dataset.root=data/g1_vla/lerobot_human --rename_map='{"observation.images.head": "observation.images.camera1", "observation.images.wrist": "observation.images.camera2"}' --policy.empty_cameras=1 --policy.push_to_hub=false --batch_size=32 --steps=15000 --save_freq=5000 --wandb.enable=false --output_dir=data/g1_vla/train/smolvla_human
```

Main skill:

```bash
sims/.venv-lerobot/bin/lerobot-train --policy.path=lerobot/smolvla_base --dataset.repo_id=local/g1_bowl_plate_tcp --dataset.root=data/g1_vla/lerobot_human --rename_map='{"observation.images.head": "observation.images.camera1", "observation.images.wrist": "observation.images.camera2"}' --policy.empty_cameras=1 --policy.push_to_hub=false --batch_size=32 --steps=15000 --save_freq=5000 --wandb.enable=false --output_dir=data/g1_vla/train/smolvla_human
```

### `g1.eval_vla`: Evaluate a SmolVLA checkpoint on held-out layouts

Success = bowl on plate (xy < 4.5 cm), upright, released, held 10 steps.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.vla \
    --policy data/g1_vla/train/smolvla_human/checkpoints/last/pretrained_model \
    --seeds 1000-1029 \
    --out data/g1_vla/eval/smolvla_human \
    --max-steps 260 \
    --videos 6
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--policy` | `data/g1_vla/train/smolvla_human/checkpoints/last/pretrained_model` | yes | Checkpoint folder. |
| `--seeds` | `1000-1029` | yes | Held-out layout seeds (training used 0-19). |
| `--out` | `data/g1_vla/eval/smolvla_human` | yes | Results (episodes.jsonl, summary.json, seed*.mp4). |
| `--max-steps` | `260` | yes | Step budget per episode (10 Hz). |
| `--videos` | `6` | yes | Overview videos for the first N episodes. |

Last checkpoint:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.vla --policy data/g1_vla/train/smolvla_human/checkpoints/last/pretrained_model --seeds 1000-1029 --out data/g1_vla/eval/smolvla_human
```

### `g1.bt`: Run the G1 behavior tree (walk, skill, twin recovery, escalate, walk back)

py_trees runtime, one tick = 0.1 s. Check nodes use the camera twin (perceived), truth only logged. Twin: rendered RGB-D + sim masks (SAM 3 stand-in) + D435 noise, circle fit on the bowl rim, plate from the survey memory when occluded.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt \
    --main code \
    --recovery twin_code,reset_code \
    --seed 1003 \
    --out data/g1_bt/run
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--main` | `code` | yes | Main skill block: code program or SmolVLA. Choices: code, vla. |
| `--recovery` | `twin_code,reset_code` | yes | Recovery strategies in order: twin_code (program from the camera twin, rehearsed in a twin sim), reset_code / reset_vla (arm to home, roll the skill again), vla_recovery (VLA fine-tuned on recovery episodes). |
| `--vla` | `` | no | SmolVLA checkpoint for vla leaves. |
| `--disturb` | `slip@30` | no | Injected failure: slip@STEP (grasp lost) or bump@STEP (bowl pushed). |
| `--seed` | `1003` | yes | Layout seed (held-out range). |
| `--monitor` | `` | no | skillwatch model json: monitored main skill aborts on an alarm. |
| `--out` | `data/g1_bt/run` | yes | Run folder: run.mp4, head.mp4, bt_log.json, tree.xml (BT.CPP v4 / Groot2), tree.json, twin_* snapshots. |
| `--vla-recovery` | `` | no | Recovery SmolVLA checkpoint (for the vla_recovery strategy). |
| `--hd` |  | no | 1280 x 720 overview video. |
| `--no-video` |  | no | Skip rendering. |

Code skill, slip, twin recovery:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt --main code --recovery twin_code,reset_code --disturb slip@30 --seed 1003 --out data/g1_bt/code_slip
```

Monitored code skill, slip, HD video:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt --main code --recovery twin_code,reset_code --disturb slip@28 --seed 1007 --monitor data/g1_monitor/code/model.json --hd --out data/g1_bt/showcase_code_hd
```

### `g1.monitor`: skillwatch monitor for G1 skills: fit on nominal runs, score on held-out + injected failures

Uses skillwatch (sibling package, read-only) L2 envelope: per-call features + in-call gripper channel (grasp state as tactile signal). Calls cut at hand close/open commands. score runs each seed nominal, with a slip, and with a bump. The SmolVLA opens and closes its hand a varying number of times, so for the VLA keep only keys seen in at least 20 runs and calibrate on at least 29 runs.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.monitor \
    cmd fit \
    --policy code \
    --seeds 2000-2039 \
    --alpha 0.1 \
    --out data/g1_monitor/code
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `cmd` | `fit` | yes | fit or score (positional). Choices: fit, score. |
| `--policy` | `code` | yes | code or vla. Choices: code, vla. |
| `--vla` | `` | no | SmolVLA checkpoint (policy vla). |
| `--seeds` | `2000-2039` | yes | fit: calibration seeds 2000+; score: test seeds 3000+. |
| `--alpha` | `0.1` | yes | Conformal false-alarm level. |
| `--model` | `` | no | score: model.json from fit. |
| `--min-samples` | `5` | no | fit: drop call keys seen in fewer successful runs (VLA: 20, its gripper cycles vary). |
| `--reuse` | `` | no | fit: also use the recorded runs/ of earlier fit folders (no re-recording). |
| `--out` | `data/g1_monitor/code` | yes | Output folder. |

Fit (code policy):

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.monitor fit --policy code --seeds 2000-2039 --alpha 0.1 --out data/g1_monitor/code
```

Score:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.monitor score --policy code --model data/g1_monitor/code/model.json --seeds 3000-3029 --out data/g1_monitor/code_score
```

Fit v2 (VLA): 60 new + 60 reused runs, stable keys only:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.monitor fit --policy vla --vla data/g1_vla/train/smolvla_human/checkpoints/010000/pretrained_model --seeds 2060-2119 --alpha 0.2 --min-samples 20 --reuse data/g1_monitor/vla --out data/g1_monitor/vla_v2
```

### `g1.deploy_eval`: Deployment evaluation: main skill x recovery x injected failure (full tree, held-out seeds)

Runs the whole behavior tree per seed without video and reports task success by simulator truth, which check passed, escalations, check false positives and robot time.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.deploy_eval \
    --main code \
    --recoveries 'twin_code reset_code' \
    --disturb slip \
    --seeds 1000-1019 \
    --workers 6 \
    --out data/g1_deploy/code_slip_twin_code
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--main` | `code` | yes | code or vla. Choices: code, vla. |
| `--recoveries` | `twin_code reset_code` | yes | Space-separated recovery strategies, tried in order. |
| `--disturb` | `slip` | yes | none, slip (grasp lost mid-carry at a random step 24-35) or bump (bowl pushed 3-6 cm before the grasp). Choices: none, slip, bump. |
| `--vla` | `` | no | Main SmolVLA checkpoint. |
| `--vla-recovery` | `` | no | Recovery SmolVLA checkpoint. |
| `--monitor` | `` | no | skillwatch model for the main skill. |
| `--seeds` | `1000-1019` | yes | Held-out layout seeds. |
| `--workers` | `6` | yes | Parallel runs (forced to 1 when a VLA is used). |
| `--out` | `data/g1_deploy/code_slip_twin_code` | yes | Output (rows.jsonl, summary.json, seed*/bt_log.json). |

Code skill, slip, twin recovery:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.deploy_eval --main code --recoveries twin_code --disturb slip --seeds 1000-1019 --workers 6 --out data/g1_deploy/code_slip_twin_code
```

### `g1.report`: Collect G1 showcase results into report_data.json + assets

Reads logged runs only (collection, datasets, training logs, VLA evals, monitor, deployment matrix, one showcase run) and writes the JSON + images/videos the report page loads.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.report \
    --out data/g1_report \
    --showcase data/g1_bt/showcase
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--out` | `data/g1_report` | yes | Output folder. |
| `--showcase` | `data/g1_bt/showcase` | yes | Behavior-tree run shown in the report. |

Default:

```bash
sims/.venv-lerobot/bin/python -m tools.g1.report --out data/g1_report --showcase data/g1_bt/showcase_code_hd
```

## G1 Cell Studio: graphical behavior-tree design and live runs

*built 2026-11-22.* Can a person define task, environment and monitor, compose code/VLA main policies with recoveries and parameterised conditions as blocks, and watch the tree run live? Can the same page build scenes (object placement, obstacles) and inject faults, scheduled or live? Which failure modes does each tree version handle (FMEA-style failure-case catalog)? Can one cell hold two workstations with different tasks (bowl to plate, order picking into a tray, drawer loading) that the user picks in the studio?

- Docs: `docs/humanoid/g1-cell.md` · run dir: `data/g1_studio`
- Inputs: G1 checkpoints and monitor models from g1_showcase; GPU for SmolVLA blocks
- Outputs: data/g1_studio/runs/*; data/g1_studio/trees/*.json; data/g1_studio/catalog/*
- Result so far: Built. Spec runtime matches tools.g1.bt on code + slip (seed 1000: same outcome, 56.2 s, 1.74 cm). Live smoke runs in the studio (seed 1000, one run each, not statistics): code + slip recovered by the twin program; SmolVLA + slip, monitor v2 alarmed 0.6 s after the slip, twin program recovered (1.6 cm); custom tree with ask-a-person answered 'placed by hand'; stop works. Scene builder + faults added 2026-11-22: drag objects/obstacles, slip/push/move faults, live faults; replay via bt_spec --env. It found a false 'done' when the plate is moved (the look leaf trusted its stale plate memory); fixed with a footprint test (47 logged looks: moved >3 cm -> >=26 % of points outside, static -> <=9.4 %); same case then recovers (2.0 cm). Also fixed: fault events never reached the browser log. One live run (bowl moved during the code grasp) knocked the plate and escalated: a real weakness, single run. Failure-case catalog 2026-11-22 (data/g1_studio/catalog/v1_v2, 12 cases x 3 tree versions, 90 runs): code_v1 (old plate memory) 5 false 'done' (F06 3/3, F08 2/3); code_v2 none; smolvla_v2 none. Open: F05 (bowl shoved towards the plate after the survey) escalates on seed 1000 in every tree; 5 false rejects at 2.8-4.4 cm (3 cm check vs 4.5 cm truth); SmolVLA tipped the bowl in F12 (no recovery for a tipped bowl). Workstations 2026-11-22: card 2 picks 1-2 workstations and a task per station (bowl to plate, pack an order, load a drawer; order items selectable); 'Build job tree' loads the default tree. Live studio run pack (workstation 1) + drawer (workstation 2), seed 1000: SUCCESS, both done by truth, 102.3 s robot time. Headless smoke: every task combination SUCCESS once (seeds 1000-1004). Bowl-tree verdicts unchanged after the simulator refactor (F01/F06/F08 rerun = logged table). Pack/drawer catalog (data/g1_studio/catalog/tasks_v1_v2, 72 runs): v1 said done with an unordered item in the tray 3/3 (F17); v2 escalates instead, 0 false done. Escalations F14-F16 come from tilted boxes (top-face grasp assist), F23 v2 re-opens but the part ends under the handle. Claude-written recovery (claude-opus-5-5, gated by a twin rehearsal): F26 box on the plate SUCCESS on seed 1000 ($0.078 for the program; data/g1_studio/claude_runs/F26_s1000), saved as recovery 'clear_plate'. Gate run data/g1_studio/catalog/saved_clear_plate (48 runs): code v2 + saved recovery clear_plate identical to code v2 on 9 cases, F26 escalated -> recovered; clear_plate admitted (same layout as written, not a generalisation test). F25 bowl upside down: Claude's flips failed in the twin rehearsal, nothing ran on the robot, escalated. Tree library run bowl_cell_twin (grip D, escalation generate, one run per case): v1 solved none of F26/F25/E1/E2; v2 (precondition before the main program) solved F26 by a Claude-written recovery rehearsed in the twin, and the library auto-added v3 with it; F25/E2 flips fail in the twin (wrist reach); E1 shows the twin-reality gap. Claude ledger total $3.21.

### `g1.studio`: G1 Cell Studio: task, environment, monitor, drag-and-drop behavior tree, live run

Local web app (stdlib server, Blockly 10.4.3 from jsdelivr). Left: task, environment (layout seed, start at dock/workstation, pace), scene building (drag bowl, plate and up to 4 box obstacles on the top-down map, bowl yaw; validated) and a fault list (slip, push bowl/plate, move bowl/plate to a point dragged on the map; trigger = step of the first policy block), main policy x recoveries quick builder with logged evidence, monitor models. Centre: Blockly editor built from tools/g1/bt_catalog.py (skills = grouped tool blocks, conditions with parameters, unbuilt items greyed out). Right: live overview + head camera (MJPEG), live faults during a run (slip now, push bowl, push plate, or drag an object on the map), camera-twin map, result, event log. One worker thread owns MuJoCo and the SmolVLA models (cached across runs). Every run is logged to data/g1_studio/runs/<time>_<policy>_<faults>_s<seed>/ (spec.json, env.json with scene and faults, tree.xml, bt_log.json, run.mp4, head.mp4, twin_* snapshots); saved trees go to data/g1_studio/trees/. Prior work behind the design: local dev note docs/dev/humanoid/bt-studio-prior-work.md. Twin rehearsals are rendered (studio runs only, not headless catalog runs) to rehearsal_NN.mp4 in the run folder and played in a cyan 'DIGITAL TWIN · rehearsal' panel under the live view; the live view is framed orange as 'ROBOT · simulated (stands in for the real cell)'. The twin view hides the decor (it only holds what the camera measured) and is tinted cyan with scan lines. Run the server with nice -n 19 while other GPU/CPU jobs have priority. Card 2 has Grip (production or D wall normal), On escalation (ask, ask then Claude, Claude without a person) and Tree name; the ask dialog has 'Generate a recovery'. Card 6 is the tree library (versions, diffs, runs, load a version). Logged runs have 'replay': tree states, log, timeline and twin rehearsals in sync with the run video.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.cell_studio \
    --port 8800
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--port` | `8800` | yes | HTTP port; open http://localhost:PORT (VS Code forwards it over SSH). |
| `--host` | `127.0.0.1` | no | Bind address (keep local; the page can start robot runs). |

Start the studio:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.cell_studio --port 8800
```

### `g1.bt_spec`: Run a studio behavior-tree spec headless (same runtime as the studio)

Builds py_trees from the JSON spec (format in tools/g1/bt_catalog.py) with leaves reusing tools/g1/bt.py. Parity check 2026-11-22: deliver_code + slip@30, seed 1000 gives the same result as tools.g1.bt --main code --recovery twin_code,reset_code (SUCCESS, 56.2 s robot time, bowl 1.74 cm from the plate centre). Scene + faults (2026-11-22): an env JSON with 'scene' (bowl_xy, plate_xy, bowl_yaw_deg, obstacles) and 'faults' (slip | push | move, object, at) reruns a studio run headless. Plate moved mid-carry (scene_plate_move_code_v3): SUCCESS, 2.0 cm after the look-leaf footprint fix (before the fix: false 'done', bowl 10 cm off). Workstation tasks (2026-11-22): a cell of up to two workstations (second table 1.6 m to the robot's left), each with bowl_to_plate, pack_order (pick the ordered boxes into a kitting tray) or load_drawer (open a cabinet drawer, put the part in, close it). Pack and drawer steps are code programs on the head-camera estimate (tools/g1/tasks.py). Smoke runs, one run each, held-out seeds 1000-1004, robot from the dock: all six cells tried (pack+drawer, bowl+pack, drawer+bowl, pack+bowl, bowl+drawer, pack alone, drawer alone) ended SUCCESS and done by truth; pack+drawer 102 s robot time.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec \
    --template deliver_code \
    --seed 1000 \
    --out data/g1_studio/cli
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--spec` | `` | no | Tree spec JSON (the 'spec' field of a tree saved in the studio, or bt_log's spec.json). |
| `--template` | `deliver_code` | yes | Catalog template when no --spec is given. job_* templates carry their own cell (two workstations with tasks) and pass it to the run. Choices: deliver_code, deliver_smolvla, go_to_workstation, job_bowl_pack, job_bowl_drawer, job_pack_drawer. |
| `--seed` | `1000` | yes | Layout seed (held-out range 1000+). |
| `--disturb` | `slip@30` | no | Injected failure for the first policy block: slip@STEP or bump@STEP. |
| `--start` | `dock` | no | Where the robot starts. Choices: dock, workstation. |
| `--cell` | `` | no | Workstation tasks in visiting order, comma-separated: bowl_to_plate, pack_order, load_drawer (at most 2, each once). Without --spec it builds the default job tree for that cell (walk, task with retries, ask a person, dock). |
| `--monitor-code` | `` | no | Monitor model for code policy blocks marked monitored. |
| `--monitor-smolvla` | `` | no | Monitor model for SmolVLA policy blocks marked monitored. |
| `--vla` | `data/g1_vla/train/smolvla_human/checkpoints/010000/pretrained_model` | no | Main SmolVLA checkpoint. |
| `--vla-recovery` | `data/g1_vla/train/smolvla_recovery/checkpoints/last/pretrained_model` | no | Recovery SmolVLA checkpoint. |
| `--env` | `` | no | Env JSON (a studio run's env.json: seed, start, scene, faults, monitors); replaces --seed/--disturb/--start/--monitor-*. Live faults are logged in bt_log.json but not replayed. |
| `--no-video` |  | no | Skip rendering and videos. |
| `--out` | `data/g1_studio/cli` | yes | Run folder (spec.json, env.json, tree.xml, tree.json, bt_log.json, videos, twin_* snapshots). |

Parity check against tools.g1.bt (code, slip):

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec --template deliver_code --disturb slip@30 --seed 1000 --no-video --out data/g1_studio/parity_spec_code_slip
```

A tree saved in the studio:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec --spec data/g1_studio/trees/my_tree.spec.json --seed 1003 --out data/g1_studio/cli_my_tree
```

Replay a studio run headless (same tree, scene, faults):

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec --spec data/g1_studio/runs/<run>/spec.json --env data/g1_studio/runs/<run>/env.json --no-video --out data/g1_studio/replay_<run>
```

Plate moved mid-carry, edited scene with an obstacle:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec --template deliver_code --env ENV.json --no-video --out data/g1_studio/scene_plate_move_code_v3
```

Two workstations: pack an order, then load a drawer:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec --template job_pack_drawer --seed 1000 --start dock --out data/g1_studio/cli_job_pack_drawer
```

Any cell from the command line (bowl at station 1, drawer at station 2):

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.bt_spec --cell bowl_to_plate,load_drawer --seed 1002 --no-video --out data/g1_studio/cli_bowl_drawer
```

### `g1.failure_catalog`: Run the G1 failure-case catalog (FMEA-style) against tree versions

Each case (failure mode, cause, effect, detection, reaction, origin) is run on held-out seeds 1000-1002 (scene cases once on seed 1000) with the studio runtime, headless, robot starting at the workstation. Verdict per run, worst first: false_done (tree said done, truth not), error, escalated, false_reject, recovered, main. Pack and drawer cases run on a one-workstation cell of that task; their verdict counts pick and drawer blocks beyond the nominal number as a recovery. Drawer faults: jam (opening limited to max_open_m) and shut. The studio's 'Failure cases' card merges every logged results.json (newest wins per case and tree), columns v1 / v2 / VLA v2 and loads a case + tree into the editor. No model tokens.

```bash
ANTS repo root && MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.failure_catalog \
    --trees 'code_v1 code_v2 smolvla_v2' \
    --out data/g1_studio/catalog/run
```

| Flag | Default | On | Meaning |
|---|---|---|---|
| `--trees` | `code_v1 code_v2 smolvla_v2` | yes | Tree versions from tools/g1/failure_cases.py TREES. Bowl: code_v1 (look trusts the plate memory, before the fix), code_v2 (plate footprint test), smolvla_v2. Pack an order: pack_v1 (default job tree), pack_v2 (+ check that unordered items are not in the tray). Load a drawer: drawer_v1 (default job tree), drawer_v2 (re-open the drawer if a look finds it shut before loading). A tree only runs the cases of its own task. code_gen = code v2 with the Claude-written recovery (paid, Anthropic API; not in the default set). |
| `--cases` | `` | no | Case ids to run (default: all). Bowl F01-F12, pack an order F13-F18, load a drawer F19-F24, states that need new code F25 (bowl upside down) and F26 (box on the plate). Each case is a scene or cell + faults in tools/g1/failure_cases.py; faults can name the block they hit with 'during' (e.g. pick_place:chocolate_pudding, drawer:open). |
| `--workers` | `4` | no | Parallel runs for code trees; SmolVLA trees always run one at a time (GPU). |
| `--out` | `data/g1_studio/catalog/run` | yes | Output folder: rows.jsonl, results.json (case x tree cells), catalog.md, one studio-format run folder per cell. Re-running with the same --out resumes (skips logged cells). |
| `--add-saved` | `clear_plate` | no | Also run code v2 with these saved recovery programs inserted after the twin recovery (tree saved_<ID>). No model calls: this is the experiment with an edited tree and the gate for admitting a saved recovery. |
| `--tree-file` | `data/g1_studio/trees/my_tree.json` | no | Also run trees saved from the studio (Save button); tree name = file stem, bowl task. |
| `--video` |  | no | Record run.mp4, head.mp4 and twin rehearsal videos for every cell (slower). |
| `G1_CLAUDE_MAX_USD=` | `5` | no | Hard dollar cap over the whole Claude ledger (data/g1_studio/claude/ledger.jsonl) for the code_gen tree; requests are refused once spent. |
| `G1_CLAUDE_MAX_TOKENS=` | `300000` | no | Hard token cap over the whole Claude ledger (input + output tokens). |
| `--rescore` |  | no | Recompute the verdict of every logged row from its run folder (bt_log.json) with the current scoring, then rebuild results.json and catalog.md. No new runs. Runs fixed by a saved or Claude-written recovery count as recovered. |

Full catalog, three tree versions:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.failure_catalog --trees code_v1 code_v2 smolvla_v2 --workers 4 --out data/g1_studio/catalog/v1_v2
```

Smoke test: plate pushed mid-carry, before vs after the fix:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.failure_catalog --trees code_v1 code_v2 --cases F06 F07 --out data/g1_studio/catalog/smoke
```

Pack and drawer cases, default vs hardened job trees:

```bash
MUJOCO_GL=egl sims/.venv-lerobot/bin/python -m tools.g1.failure_catalog --trees pack_v1 pack_v2 drawer_v1 drawer_v2 --workers 4 --out data/g1_studio/catalog/tasks_v1_v2
```

Experiment: code v2 vs code v2 + saved recovery clear_plate (no tokens):

```bash
MUJOCO_GL=egl nice -n 19 sims/.venv-lerobot/bin/python -m tools.g1.failure_catalog --trees code_v2 --add-saved clear_plate --cases F01 F02 F03 F05 F06 F08 F09 F10 F11 F26 --workers 1 --out data/g1_studio/catalog/saved_clear_plate
```

Claude-written recovery on the new-code cases (paid, budget-capped):

```bash
MUJOCO_GL=egl G1_CLAUDE_MAX_USD=5 G1_CLAUDE_MAX_TOKENS=300000 nice -n 19 sims/.venv-lerobot/bin/python -m tools.g1.failure_catalog --trees code_gen --cases F25 F26 --workers 1 --video --out data/g1_studio/catalog/claude_gen
```
