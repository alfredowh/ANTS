"""Record GRAFT Studio (../graft) doing one real deployment run (film version B).

Drives a running GRAFT Studio (graft.cell_studio on :8800, page / with the Cell Studio embedded
at /cell/): types the prompt, opens the cell pop-up, sets the unexpected
state under Advanced (default: box on the plate), builds the job tree and runs it, shows the tree
and the live view, answers the escalation with "Autonomous recovery", shows the twin rehearsal,
waits for the end of the run, then shows the new tree version and places the saved recovery into
the previous version by drag and drop. This is a LIVE run: the simulator runs, and the escalation
makes one capped Claude call through the G1 recovery writer (about $0.04 to $0.35 logged per
case). Marks for the edit go to timeline.json.

    nice -n 19 taskset -c 20-23 uv run python dev/demo_video/deploy/record_deploy_studio.py \\
        --url http://localhost:8800/
    -> data/demo_video/clips/deploy_studio[_<odd>]/raw.mp4 + timeline.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from record_repair import DSF, H, Recorder, W  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
PROMPT = (
    "Put the bowl on the plate at workstation 1, then pack butter and chocolate pudding "
    "into the tray at workstation 2."
)

ASKED = "!!document.querySelector('#d-msgs [data-a]:not([disabled])')"
REHEARSED = (
    "[...document.querySelectorAll('#d-msgs li')].some(l => /Rehearsal/.test(l.textContent))"
)
DROPPED = (
    "[...document.querySelectorAll('#d-msgs li')].some(l => /^Studio.?Dropped/.test(l.textContent))"
)
ENDED = (
    "['done','failure','failed','error'].includes(document.querySelector('#d-status').textContent)"
)


def wait_for(page, js: str, timeout_s: float, poll: float = 0.5) -> bool:
    end = time.time() + timeout_s
    while time.time() < end:
        if page.evaluate(js):
            return True
        page.wait_for_timeout(int(poll * 1000))
    return False


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8800/")
    ap.add_argument("--theme", default="light")
    ap.add_argument("--odd", default="box_on_plate", help="unexpected state ('' for none)")
    ap.add_argument("--answer", default="generate", choices=["generate", "placed", "give_up"])
    ap.add_argument("--max-run-s", type=float, default=900, help="wall-clock cap for the run")
    a = ap.parse_args()
    out = (
        REPO / "data/demo_video/clips" / ("deploy_studio" + (f"_{a.odd}" if a.odd else ""))
    ).resolve()
    out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path="/usr/bin/google-chrome",
            args=["--autoplay-policy=no-user-gesture-required"],
        )
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=DSF)
        page.goto(f"{a.url}?theme={a.theme}&follow=0")
        page.wait_for_timeout(2500)
        busy = page.evaluate("fetch('/api/state').then(r => r.json()).then(s => s.running)")
        if busy:
            raise SystemExit(f"the G1 studio is busy with {busy}; try again when it is idle")
        rec = Recorder(page, out)
        rec.begin()
        rec.mark("wide")
        rec.wait(2.0)
        rec.mark("flow_idle", "#d-flow")
        rec.wait(1.5)
        rec.click("prompt", "#d-prompt")
        page.locator("#d-prompt").type(PROMPT, delay=28)
        rec.wait(0.6)
        rec.click("send", "#d-form button[type=submit]")
        page.wait_for_selector("#d-scene:not([hidden])", timeout=10000)
        rec.wait(0.8)
        rec.mark("popup", "#d-scene .dialog")
        rec.wait(2.5)
        if a.odd:
            rec.click("advanced", ".adv summary")
            rec.wait(0.8)
            rec.mark("odd_select", "#f-odd")
            page.select_option("#f-odd", a.odd)
            rec.wait(1.2)
        rec.mark("popup_done", "#d-scene .dialog")
        rec.click("build_run", "#d-scene-form button[type=submit]")
        rec.wait(2.0)
        rec.mark("flow_plan", "#d-flow")
        ok = wait_for(page, "document.querySelector('#d-status').textContent === 'running'", 60)
        if not ok:
            rec.mark("no_run_start")
        rec.wait(1.5)
        rec.click("tab_bt", '.dtabs button[data-tab="bt"]')
        rec.wait(1.0)
        rec.mark("bt", "#p-g1")
        rec.wait(6.0)
        rec.click("tab_live", '.dtabs button[data-tab="live"]')
        rec.mark("live", "#p-g1")
        t_end = time.time() + a.max_run_s
        asked = wait_for(
            page, "!!document.querySelector('#d-msgs [data-a]:not([disabled])')", a.max_run_s
        )
        if asked:
            rec.wait(1.5)
            rec.click("tab_flow_esc", '.dtabs button[data-tab="flow"]')
            rec.wait(1.0)
            rec.mark("flow_escalate", "#d-flow")
            rec.wait(2.5)
            rec.mark("ask_card", "#d-msgs li.warn:last-child")
            rec.wait(1.5)
            rec.click("answer", f'#d-msgs [data-a="{a.answer}"]')
            rec.wait(2.0)
            rec.mark("flow_auto", "#d-flow")
            if a.answer == "generate":
                rehearsed = wait_for(
                    page, REHEARSED,
                    max(30, t_end - time.time()),
                )  # fmt: skip
                rec.mark("rehearsal_msg" if rehearsed else "no_rehearsal")
                rec.click("tab_rehearse", '.dtabs button[data-tab="rehearse"]')
                rec.wait(1.0)
                rec.mark("rehearse", "#p-g1")
                rec.wait(10.0)
                code = wait_for(page, "!!document.querySelector('#d-msgs pre')", 30)
                if code:
                    rec.mark("code_msg", "#d-msgs li:has(pre)")
                rec.click("tab_live2", '.dtabs button[data-tab="live"]')
                rec.mark("live2", "#p-g1")
        done = wait_for(
            page, ENDED,
            max(30, t_end - time.time()), poll=1.0,
        )  # fmt: skip
        rec.mark("run_end" if done else "timeout")
        rec.wait(2.0)
        if page.locator('#d-msgs [data-n="show"]').count():
            rec.mark("tree_card", '#d-msgs li:has([data-n="show"])')
            rec.wait(1.5)
            rec.click("show_tree", '#d-msgs [data-n="show"]')
            rec.wait(1.5)
            rec.mark("new_tree", "#p-g1")
            rec.wait(5.0)
            rec.click("place_by_hand", '#d-msgs [data-n="drop"]')
            rec.wait(1.5)
            rec.mark("palette", "#p-g1")
            dropped = wait_for(page, DROPPED, 30)
            rec.mark("dropped" if dropped else "drop_failed", "#p-g1")
            rec.wait(4.0)
        rec.click("tab_flow_end", '.dtabs button[data-tab="flow"]')
        rec.wait(1.0)
        rec.mark("flow_end", "#d-flow")
        rec.wait(3.0)
        rec.mark("chat_end", "#d-msgs")
        rec.wait(2.0)
        rec.end(out)
        tl = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
        tl["source_run"] = f"ANTS Studio Deploy tab, live G1 run (odd={a.odd!r}, answer={a.answer})"
        tl["g1_state"] = page.evaluate("fetch('/api/state').then(r => r.json())")
        (out / "timeline.json").write_text(json.dumps(tl, indent=1), encoding="utf-8")
        browser.close()


if __name__ == "__main__":
    main()
