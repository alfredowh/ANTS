"""Record the behavior tree of a logged G1 job run, in sync with its speed-ramped video.

Replays the run in the G1 Cell Studio (through ANTS Studio's /g1/ proxy with focus=bt, so only the
tree and its timeline fill the page) and drives the replay video's playback rate from the spans in
steps.json (written by ramp_job.py): the tree changes at the same pace as job.mp4. Every 0.15 s it
logs the robot time and the box of the highlighted (running) block, for the zoom that follows it.
Replay only: no simulator, no model calls.

    nice -n 19 uv run python dev/demo_video/deploy/record_job_tree.py \\
        --steps data/demo_video/clips/dfilm/job2/steps.json
    -> data/demo_video/clips/dfilm/job2/tree/raw.mp4 + timeline.json (events: tip boxes, robot_t)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from record_repair import DSF, H, Recorder, W  # noqa: E402

HOOK = """() => {
  const o = S.ws.highlightBlock.bind(S.ws);
  window.__tip = null;
  S.ws.highlightBlock = (id, on) => {
    if (on) window.__tip = id; else if (id === null) window.__tip = null;
    return o(id, on);
  };
}"""
VID = "document.querySelector('#vidReplay')"
STATE = """() => {
  const v = document.querySelector('#vidReplay');
  let box = null;
  const b = window.__tip && S.ws.getBlockById(window.__tip);
  if (b) {
    const r = b.getSvgRoot().getBoundingClientRect();
    box = {x: r.x, y: r.y, width: r.width, height: r.height};
  }
  const name = (document.querySelector('#ovNode') || {}).textContent || '';
  return {rt: v.currentTime * 2, ended: v.ended, tip: window.__tip, name, box};
}"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=Path, required=True, help="steps.json from ramp_job.py")
    ap.add_argument("--url", default="http://localhost:8766/g1/", help="ANTS Studio /g1/ proxy")
    ap.add_argument("--theme", default="light")
    ap.add_argument("--out", type=Path, default=None, help="default: <steps dir>/tree")
    a = ap.parse_args()
    meta = json.loads(a.steps.read_text(encoding="utf-8"))
    spans = [(s["r0"], s["r1"], s["speed"]) for s in meta["steps"]]
    t0, t1, run = meta["t0"], meta["t1"], meta["source_run"]
    out = (a.out or a.steps.parent / "tree").resolve()
    out.mkdir(parents=True, exist_ok=True)

    def speed_at(rt: float) -> float:
        for r0, r1, sp in spans:
            if r0 - 1e-3 <= rt < r1:
                return sp
        return spans[-1][2]

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--autoplay-policy=no-user-gesture-required"],
        )
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=DSF)
        page.goto(f"{a.url}?theme={a.theme}&focus=bt")
        page.wait_for_timeout(3500)
        page.evaluate("() => { try { stopReplay(); } catch (e) {} }")
        page.evaluate(HOOK)
        page.evaluate("(n) => replayRun(n)", run)
        page.wait_for_function("() => !document.querySelector('#vidReplay').hidden", timeout=10000)
        page.evaluate("() => document.querySelector('#vidReplay').pause()")
        page.wait_for_timeout(800)
        page.evaluate("() => { S.ws.zoomToFit(); }")
        page.evaluate("(t) => { document.querySelector('#vidReplay').currentTime = t / 2; }", t0)
        page.wait_for_timeout(1500)  # the feed applies every row up to t0
        rec = Recorder(page, out)
        rec.begin()
        rec.wait(1.0)
        rec.mark("play")
        rate = speed_at(t0) / 2
        page.evaluate(f"(r) => {{ const v = {VID}; v.playbackRate = r; v.play(); }}", rate)
        while True:
            st = page.evaluate(STATE)
            want = speed_at(st["rt"]) / 2
            if abs(want - rate) > 1e-6:
                page.evaluate(f"(r) => {{ {VID}.playbackRate = r; }}", want)
                rate = want
            ev = {"name": "tip", "kind": "tip", "t": round(rec.now(), 3)}
            ev.update(robot_t=round(st["rt"], 3), node=st["name"], box=st["box"])
            rec.events.append(ev)
            if st["rt"] >= t1 or st["ended"]:
                break
            page.wait_for_timeout(150)
        page.evaluate("() => document.querySelector('#vidReplay').pause()")
        rec.mark("stop")
        rec.wait(1.0)
        rec.end(out)
        tl = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
        tl["source_run"] = f"G1 cell studio replay of {run} (tree only), synced to {a.steps}"
        (out / "timeline.json").write_text(json.dumps(tl, indent=1), encoding="utf-8")
        browser.close()


if __name__ == "__main__":
    main()
