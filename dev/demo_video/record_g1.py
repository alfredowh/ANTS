"""Raw takes of the G1 cell studio for the deployment film (replays of logged runs only).

No simulator runs and no model calls: every take replays a logged run folder in the studio
(tree colours, log, timeline and twin rehearsals in sync with run.mp4) or clicks through cards
that only change the page. The studio must already be running
(graft.cell_studio --port 8800 in ../graft).
One headless Chrome, one take at a time, so the recording stays light next to other GPU jobs.

    nice -n 10 uv run python dev/demo_video/record_g1.py [take ...] [--theme dark|light]
    -> data/demo_video/clips/g1_<take>[_light]/raw.mp4 + timeline.json

Takes: tree, stations, leaves, f26, f26saved, f25, catalog, library (default: all).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, str(Path(__file__).parent))
from record_repair import DSF, H, Recorder, W  # noqa: E402
from studio_replay import REPO  # noqa: E402

CLIPS = REPO / "data" / "demo_video" / "clips"
RUNS = REPO / "data" / "g1_studio" / "runs"
URL = "http://localhost:8800/cell/"  # GRAFT Cell Studio (../graft)

# Every bowl run uses grip D ("wall_normal", the best grip) with its start pose (72be4e4);
# the pack and drawer tasks do not use the bowl grip. RUN_SLIP is the newest grip-D F02 run
# (set by --slip-run).
RUN_SLIP = ""  # F02 slip: twin rehearsal of the code recovery, then the robot recovers
RUN_JOB = "20261124-000000_cli_job_pack_drawer"  # two workstations: pack + drawer (SUCCESS)
RUN_F26 = "20261124-221939_bowl_cell_twin_v2_F26_s1000"  # recovery written, rehearsed -> tree v4
RUN_F26_SAVED = "20261124-105750_bowl_cell_twin_v3_F26_s1000"  # saved recovery reused, no model
RUN_F25 = "20261124-222222_bowl_cell_twin_v2_F25_s1000"  # main skipped, flips fail in the twin

PANELS = {  # zoom targets logged in every replay take
    "tree": "#blockly",
    "live": "#vidReplay",
    "twin_panel": "#twinView",
    "timeline": "#timeline",
    "result": "#result",
    "log": "#log",
    "headcam": "#vidHead",
    "twinmap": "#twinMap",
}


def video_seconds(run: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
         str(RUNS / run / "run.mp4")],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return float(out.stdout.strip())


def marks(rec: Recorder, prefix: str) -> None:
    for name, sel in PANELS.items():
        loc = rec.page.locator(sel).first
        if loc.count() and loc.is_visible():
            rec.mark(f"{prefix}_{name}", sel)


def replay(rec: Recorder, run: str, every: float = 3.0) -> None:
    """Start a replay and hold until its video ends, logging panel boxes along the way."""
    page = rec.page
    rec.mark(f"replay_start:{run}")
    page.evaluate("(n) => replayRun(n)", run)
    page.wait_for_selector("#vidReplay:not([hidden])", timeout=10000)
    total = video_seconds(run) + 2.5
    t = 0.0
    twin_seen = False
    while t < total:
        rec.wait(every)
        t += every
        marks(rec, f"t{int(t):03d}")
        if not twin_seen and page.locator("#twinView").is_visible():
            twin_seen = True
            rec.mark("twin_appears", "#twinView")
        if page.evaluate("document.querySelector('#vidReplay').ended"):
            break
    rec.mark("replay_end")
    rec.wait(3)
    rec.mark("result_final", "#result")
    rec.wait(2)


def scroll_left(rec: Recorder, sel: str) -> None:
    rec.page.locator(sel).first.evaluate(
        "e => e.scrollIntoView({behavior: 'smooth', block: 'start'})"
    )
    rec.wait(1.2)


def show_grip_d(rec: Recorder) -> None:
    """Select grip D (wall normal) in card 2, visibly."""
    rec.page.locator("#grip").first.scroll_into_view_if_needed()
    rec.wait(0.8)
    rec.mark("grip_d", "#grip")
    rec.page.select_option("#grip", "wall_normal")
    rec.wait(1.5)


def back_to_live(page: Page) -> None:
    page.evaluate("() => { try { stopReplay(); } catch (e) {} }")


# ---------------------------------------------------------------------------- takes
def take_tree(rec: Recorder) -> None:
    rec.begin()
    rec.mark("wide")
    rec.wait(2.5)
    rec.mark("tree_static", "#blockly")
    rec.wait(2.5)
    replay(rec, RUN_SLIP)


def take_stations(rec: Recorder) -> None:
    page = rec.page
    rec.begin()
    rec.mark("wide")
    scroll_left(rec, "#cellPick")
    rec.mark("cellpick", "#cellPick")
    rec.wait(1.5)
    rec.click("n2", "#cellPick button[data-n='2']")
    rec.wait(1.5)
    sels = page.locator("#cellPick select")
    tasks = ["Pack an order", "Load a drawer"]  # what RUN_JOB ran
    for i in range(min(sels.count(), 2)):
        rec.mark(f"ws{i + 1}_select", f"#cellPick select >> nth={i}")
        rec.wait(0.8)
        try:
            sels.nth(i).select_option(label=tasks[i])
        except Exception as exc:  # labels may differ; keep the take going
            print("select", i, exc)
        rec.wait(1.2)
    rec.mark("cellpick_done", "#cellPick")
    rec.wait(1.5)
    rec.click("build_job", "#btnJob")
    rec.wait(2.5)
    rec.mark("job_tree", "#blockly")
    rec.wait(4)
    replay(rec, RUN_JOB)


def take_leaves(rec: Recorder) -> None:
    page = rec.page
    rec.begin()
    rec.mark("wide")
    scroll_left(rec, "#builder")
    rec.mark("builder", "#builder")
    rec.wait(2)
    rec.click("main_vla", "#builder button[data-main='smolvla']")
    rec.wait(2)
    rec.mark("builder_vla", "#builder")
    rec.wait(1.5)
    for label in ("recovery SmolVLA", "Claude-written code"):
        box = page.locator("#builder label", has_text=label).first
        if box.count():
            box.scroll_into_view_if_needed()
            rec.mark(f"rec_{label.split()[0].lower()}", f"#builder label:has-text('{label}')")
            rec.wait(0.9)
            box.locator("input[type=checkbox]").first.check()
            rec.wait(1.2)
    show_grip_d(rec)
    rec.click("build_tree", "#btnBuild")
    rec.wait(2.5)
    rec.mark("tree_vla", "#blockly")
    rec.wait(4)
    rec.click("main_code", "#builder button[data-main='code']")
    rec.wait(1.5)
    rec.click("build_tree_code", "#btnBuild")
    rec.wait(2.5)
    rec.mark("tree_code", "#blockly")
    rec.wait(3)


def take_f26(rec: Recorder) -> None:
    rec.begin()
    rec.mark("wide")
    rec.wait(2)
    replay(rec, RUN_F26, every=2.0)


def take_f25(rec: Recorder) -> None:
    rec.begin()
    rec.mark("wide")
    rec.wait(2)
    replay(rec, RUN_F25, every=2.0)
    rec.mark("hold_twin", "#twinView")  # the run is short (2.6 s): hold on the twin verdict
    rec.wait(7)
    rec.mark("hold_log", "#log")
    rec.wait(4)


def take_catalog(rec: Recorder) -> None:
    page = rec.page
    rec.begin()
    rec.mark("wide")
    scroll_left(rec, "#fcases")
    rec.mark("catalog_top", "#fcases")
    rec.wait(3)
    for case in ("F06", "F26"):
        row = page.locator(f"#fcases button.fid[data-case='{case}']").first
        if row.count():
            row.evaluate("e => e.scrollIntoView({behavior: 'smooth', block: 'center'})")
            rec.wait(1.5)
            rec.mark(f"case_{case}", f"#fcases button.fid[data-case='{case}']")
            rec.wait(3)
    rec.mark("catalog_end", "#fcases")
    rec.wait(2)


def take_library(rec: Recorder) -> None:
    page = rec.page
    rec.begin()
    rec.mark("wide")
    scroll_left(rec, "#treeLib")
    rec.mark("treelib", "#treeLib")
    rec.wait(3)
    items = page.locator("#treeLib button, #treeLib a")
    for i in range(min(items.count(), 2)):
        it = items.nth(i)
        if not it.is_visible():
            continue
        it.scroll_into_view_if_needed()
        rec.mark(f"lib_item_{i}", f"#treeLib button, #treeLib a >> nth={i}", kind="click")
        rec.wait(0.9)
        it.click()
        rec.wait(3)
        rec.mark(f"lib_after_{i}", "#treeLib")
        rec.wait(1.5)
    rec.mark("tree_loaded", "#blockly")
    rec.wait(3)


def take_f26saved(rec: Recorder) -> None:
    rec.begin()
    rec.mark("wide")
    rec.wait(2)
    replay(rec, RUN_F26_SAVED, every=2.0)


TAKES = {
    "f26saved": take_f26saved,
    "tree": take_tree,
    "stations": take_stations,
    "leaves": take_leaves,
    "f26": take_f26,
    "f25": take_f25,
    "catalog": take_catalog,
    "library": take_library,
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("takes", nargs="*", default=list(TAKES))
    ap.add_argument("--theme", choices=["dark", "light"], default="dark")
    ap.add_argument("--slip-run", default="", help="grip-D F02 run folder for the tree take")
    a = ap.parse_args()
    global RUN_SLIP
    RUN_SLIP = a.slip_run or RUN_SLIP
    if "tree" in a.takes and not RUN_SLIP:
        raise SystemExit("the tree take needs --slip-run <grip-D F02 run folder>")
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--autoplay-policy=no-user-gesture-required"],
        )
        for name in a.takes:
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=DSF)
            page.goto(f"{URL}?theme={a.theme}")
            page.wait_for_timeout(3500)
            back_to_live(page)
            out = CLIPS / (f"g1_{name}" + ("" if a.theme == "dark" else f"_{a.theme}"))
            out.mkdir(parents=True, exist_ok=True)
            rec = Recorder(page, out)
            TAKES[name](rec)
            rec.end(out)
            tl = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
            tl["source_run"] = f"G1 cell studio ({a.theme}), replay-only take '{name}'"
            (out / "timeline.json").write_text(json.dumps(tl, indent=1), encoding="utf-8")
            back_to_live(page)
            page.close()
        browser.close()


if __name__ == "__main__":
    main()
