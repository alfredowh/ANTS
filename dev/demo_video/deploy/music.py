"""Uplifting, royalty-free track for the deployment film (generated here, no samples).

124 bpm, D major, Bm-G-D-A. Bright pluck hook, side-chained supersaw pad, off-beat bass,
four-on-the-floor kick, claps, open hats, snare-roll builds; stereo. Sections follow
data/demo_video/clips/dfilm/film.json: light intro under the problem, first drop when the tree
appears, groove under the stations, breakdown at the failure, build through the twin, second drop
on the written recovery, light groove under the grid and gate, finale, final chord on the logo.

    uv run --with numpy python dev/demo_video/deploy/music.py   # -> clips/dfilm/music.wav
    uv run --with numpy python dev/demo_video/deploy/music.py \
        --film data/demo_video/clips/dfilm3/film.json   # v3 -> clips/dfilm3/music.wav
"""

from __future__ import annotations

import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
REPO = Path(__file__).resolve().parents[3]
FILM = REPO / "data" / "demo_video" / "clips" / "dfilm" / "film.json"
OUT = FILM.parent / "music.wav"
# section anchors per film version: drop1, break, build, drop2, light groove, finale, close, groove
SECTIONS = {
    "v2": (
        "d04-tree",
        "d07-failure",
        "d08-twin",
        "d09-writer",
        "d11-forms",
        "d13-library",
        "d14-close",
        "d05-stations",
    ),
    "v3": (
        "a04-job",
        "a06-studio",
        "a06-studio",
        "a09-newtree",
        "d11-forms",
        "d13-library",
        "d14-close",
        "a04-job",
    ),
    "b": (
        "b04-prompt",
        "b07-recover",
        "b07-recover",
        "b09-continue",
        "b10-newtree",
        "d12-gate",
        "d14-close",
        "b05-run",
    ),
}
SECTIONS["bme"] = SECTIONS["b"]  # version B in the cloned voice
RNG = np.random.default_rng(7)
BPM = 124

CHORDS = [[59, 62, 66], [55, 59, 62], [62, 66, 69], [57, 61, 64]]  # Bm G D A
ROOTS = [35, 31, 38, 33]
HOOK = [  # (eighth index, midi) per bar: a rising, singable figure
    [(0, 78), (2, 78), (3, 76), (4, 74), (6, 76)],
    [(0, 74), (2, 74), (3, 71), (4, 74), (6, 79)],
    [(0, 78), (2, 78), (3, 81), (4, 78), (6, 76)],
    [(0, 76), (2, 73), (3, 76), (4, 81), (6, 78)],
]


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def env(n: int, a: float, d: float) -> np.ndarray:
    t = np.arange(n) / SR
    return (1 - np.exp(-t / max(a, 1e-4))) * np.exp(-t * d)


def saw(f: float, t: np.ndarray, phase: float = 0.0) -> np.ndarray:
    x = (f * t + phase) % 1.0
    return 2 * x - 1


def pluck(m: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(m)
    x = saw(f, t) * 0.6 + saw(f * 1.006, t, 0.3) * 0.4 + 0.5 * np.sin(2 * np.pi * 2 * f * t)
    bright = np.exp(-t * 9)
    return (x * (0.35 + 0.65 * bright) + 0.4 * np.sin(2 * np.pi * f * t)) * env(n, 0.003, 4.5)


def supersaw(ms: list[int], dur: float) -> tuple[np.ndarray, np.ndarray]:
    n = int(dur * SR)
    t = np.arange(n) / SR
    left, right = np.zeros(n), np.zeros(n)
    for m in ms:
        for k, d in enumerate((-0.12, -0.05, 0.05, 0.12)):
            v = saw(hz(m + d), t, RNG.random())
            (left if k % 2 else right)[:] += v
    fade = np.minimum(1, t / 0.05) * np.minimum(1, (dur - t) / 0.2)
    g = fade / (2 * len(ms))
    return left * g, right * g


def bass(m: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = hz(m)
    return (np.sin(2 * np.pi * f * t) + 0.35 * saw(f, t)) * env(n, 0.005, 5.0)


def kick() -> np.ndarray:
    n = int(0.32 * SR)
    t = np.arange(n) / SR
    f = 140 * np.exp(-t * 30) + 48
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 8)


def noise(dur: float, decay: float, hp: bool = True) -> np.ndarray:
    n = int(dur * SR)
    x = RNG.standard_normal(n)
    if hp:
        x = np.diff(x, prepend=0)
    return x * env(n, 0.001, decay)


def main() -> None:
    global FILM, OUT
    if "--film" in sys.argv:  # e.g. data/demo_video/clips/dfilm3/film.json
        FILM = Path(sys.argv[sys.argv.index("--film") + 1]).resolve()
        OUT = FILM.parent / "music.wav"
    film = json.loads(FILM.read_text(encoding="utf-8"))
    st = {s["id"]: s["start"] for s in film["scenes"]}
    total = film["duration"]
    beat = 60 / BPM
    bar = 4 * beat
    ids = SECTIONS[film.get("version", "v2")]
    drop1, brk, build, drop2, light, fin, close, groove0 = (st[i] for i in ids)
    if build == brk:  # v3: the rehearsal scene is one shot; build through its second half
        build = brk + (drop2 - brk) / 2
    n = int((total + 6) * SR)
    L, R = np.zeros(n), np.zeros(n)
    duck = np.ones(n)  # side-chain envelope from the kick

    def add(at: float, sig, gain: float, pan: float = 0.0) -> None:
        s0 = int(at * SR)
        if s0 < 0 or s0 >= n:
            return
        if isinstance(sig, tuple):
            lft, rgt = sig
        else:
            lft = rgt = sig
        e = min(n, s0 + len(lft))
        L[s0:e] += gain * (1 - max(pan, 0)) * lft[: e - s0]
        R[s0:e] += gain * (1 + min(pan, 0)) * rgt[: e - s0]

    pads_l, pads_r = np.zeros(n), np.zeros(n)
    t0, i = 0.0, 0
    stop = close - beat
    while t0 < stop:
        c = i % 4
        full = drop1 <= t0 < brk or drop2 <= t0 < light or fin <= t0 < stop
        groove = (groove0 <= t0 < brk) or (light <= t0 < fin)
        intro = t0 < drop1
        tension = brk <= t0 < drop2
        # pad (always), ducked by the kick when the beat runs
        pl, pr = supersaw(CHORDS[c], bar + 0.1)
        s0 = int(t0 * SR)
        e = min(n, s0 + len(pl))
        g = 0.16 if intro or tension else 0.22
        pads_l[s0:e] += g * pl[: e - s0]
        pads_r[s0:e] += g * pr[: e - s0]
        if not intro and not (tension and t0 < build):
            for b in range(8):  # off-beat bass, eighth notes on the "and"
                if b % 2:
                    add(t0 + b * beat / 2, bass(ROOTS[c] + 12, beat / 2), 0.42)
        # hook: full in drops, thinner in grooves and the build, a soft hint in the intro
        if full or groove or (tension and t0 >= build) or intro:
            for k, m in HOOK[c]:
                if intro and k not in (0, 4):
                    continue
                gain = 0.2 if full else 0.13
                add(t0 + k * beat / 2, pluck(m, 0.6), gain, pan=0.25)
                if full:
                    add(t0 + k * beat / 2 + 3 * beat / 4, pluck(m, 0.4), 0.06, pan=-0.35)  # echo
        if full or groove:
            for b in range(4):
                at = t0 + b * beat
                add(at, kick(), 0.65)
                k0 = int(at * SR)
                k1 = min(n, k0 + int(0.25 * SR))
                ramp = np.linspace(0.35, 1.0, k1 - k0) ** 0.6
                duck[k0:k1] = np.minimum(duck[k0:k1], ramp)
                if b in (1, 3):
                    add(at, noise(0.2, 18), 0.16)  # clap
                add(at + beat / 2, noise(0.18, 14), 0.06 if full else 0.04, pan=-0.2)  # open hat
                if full:
                    add(at + beat / 4, noise(0.04, 80), 0.02, pan=0.3)
                    add(at + 3 * beat / 4, noise(0.04, 80), 0.02, pan=0.3)
        t0 += bar
        i += 1
    # snare rolls and risers into each drop and the finale
    for target, bars in ((drop1, 2), (drop2, 2), (fin, 1)):
        a = target - bars * bar
        steps = int(bars * 16)
        for k in range(steps):
            at = a + k * bar / 16
            add(at, noise(0.08, 30, hp=False), 0.04 + 0.12 * k / steps)
        rn = int(bars * bar * SR)
        tt = np.arange(rn) / SR
        add(a, np.diff(RNG.standard_normal(rn), prepend=0) * (tt / (bars * bar)) ** 2.5, 0.25)
        add(target, noise(1.6, 2.2, hp=False), 0.18)  # crash-like wash on the downbeat
    L += pads_l * duck
    R += pads_r * duck
    fl, fr = supersaw([50, 62, 66, 69, 74], 3.4)  # final D chord under the logo
    add(close, (fl, fr), 0.42)
    add(close, pluck(74, 2.5), 0.2)
    m = int(total * SR)
    L, R = L[:m], R[:m]
    t = np.arange(m) / SR
    fade = np.minimum(1, t / 1.2) * np.where(t > total - 1.2, np.maximum(0, (total - t) / 1.2), 1)
    L, R = L * fade, R * fade
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
    st_mix = np.stack([L, R], axis=1) * (0.8 / peak)
    tmp = OUT.with_suffix(".tmp.wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st_mix * 32767).astype(np.int16).tobytes())
    fx = "highpass=f=30,lowpass=f=12000,aecho=0.8:0.4:90|170:0.15|0.08,loudnorm=I=-17:TP=-1.5"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-af", fx, "-ar",
                    str(SR), str(OUT)], check=True)  # fmt: skip
    tmp.unlink()
    print(OUT, f"{total:.1f} s at {BPM} bpm")


if __name__ == "__main__":
    main()
