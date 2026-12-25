"""Two upbeat, royalty-free tracks for the LinkedIn motion cut (generated here, no samples).

Synth voices come from music.py. Sections follow the Remotion composition `linkedin-recovery`
(src/linkedin/Recovery.tsx, frames @30): each section starts a fresh bar on its scene cut, so drops
land on the edits.

  A  "bright": 128 bpm, D major, four-on-the-floor pop house, rising pluck hook
  B  "bounce": 100 bpm, E major, half-time future bass, syncopated chord stabs, 16th arpeggio

    uv run --with numpy python dev/demo_video/deploy/linkedin_music.py
    # -> clips/linkedin/music_{a,b}.wav
"""

from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from music import SR, bass, kick, noise, pluck, supersaw  # noqa: E402

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "data" / "demo_video" / "clips" / "linkedin"
FPS = 30
# scene starts (frames) of linkedin-recovery; keep in sync with LI in Recovery.tsx
CUTS = {"task": 0, "unseen": 140, "idea": 270, "ask": 770, "run": 1325, "end": 1685, "total": 1805}
RNG = np.random.default_rng(11)

STYLES = {
    "a": {
        "bpm": 128,
        "chords": [[62, 66, 69], [59, 62, 66], [55, 59, 62], [57, 61, 64]],  # D Bm G A
        "roots": [38, 35, 31, 33],
        "hook": [
            [(0, 74), (2, 76), (3, 78), (4, 81), (6, 78)],
            [(0, 78), (2, 76), (3, 74), (4, 76), (6, 71)],
            [(0, 74), (2, 76), (3, 78), (4, 79), (6, 83)],
            [(0, 81), (2, 79), (3, 78), (4, 76), (6, 73)],
        ],
        "final": [50, 62, 66, 69, 74],
    },
    "b": {
        "bpm": 100,
        "chords": [[61, 64, 68], [57, 61, 64], [64, 68, 71], [59, 63, 66]],  # C#m A E B
        "roots": [37, 33, 40, 35],
        "hook": [
            [(0, 80), (3, 78), (6, 76), (10, 80), (12, 83)],
            [(0, 81), (3, 80), (6, 76), (10, 73), (12, 76)],
            [(0, 80), (3, 83), (6, 85), (10, 83), (12, 80)],
            [(0, 78), (3, 80), (6, 78), (10, 75), (12, 71)],
        ],
        "final": [40, 52, 56, 59, 64, 68],
    },
}


def sections() -> list[tuple[float, float, str]]:
    t = {k: v / FPS for k, v in CUTS.items()}
    return [
        (t["task"], t["unseen"], "intro"),  # the task: light, hopeful
        (t["unseen"], t["idea"], "tension"),  # unseen scene: thin, filtered, ticking
        (t["idea"], t["ask"], "groove"),  # the idea: steady groove
        (t["ask"], t["run"], "drop"),  # the real run: full
        (t["run"], t["end"], "lift"),  # robot + tree: full plus extra layer
    ]


def render(name: str) -> Path:
    sty = STYLES[name]
    beat = 60 / sty["bpm"]
    bar = 4 * beat
    total = CUTS["total"] / FPS
    close = CUTS["end"] / FPS
    n = int((total + 4) * SR)
    L, R = np.zeros(n), np.zeros(n)
    PL, PR = np.zeros(n), np.zeros(n)
    duck = np.ones(n)

    def add(at: float, sig, gain: float, pan: float = 0.0, until: float | None = None) -> None:
        s0 = int(at * SR)
        if s0 < 0 or s0 >= n:
            return
        lft, rgt = sig if isinstance(sig, tuple) else (sig, sig)
        e = min(n, s0 + len(lft))
        if until is not None:
            e = min(e, int(until * SR))
        if e <= s0:
            return
        L[s0:e] += gain * (1 - max(pan, 0)) * lft[: e - s0]
        R[s0:e] += gain * (1 + min(pan, 0)) * rgt[: e - s0]

    def kick_at(at: float, gain: float = 0.7) -> None:
        add(at, kick(), gain)
        k0 = int(at * SR)
        k1 = min(n, k0 + int(0.22 * SR))
        duck[k0:k1] = np.minimum(duck[k0:k1], np.linspace(0.3, 1.0, k1 - k0) ** 0.6)

    for s0, s1, mode in sections():
        t0, i = s0, 0
        while t0 < s1 - 0.05:
            c = i % 4
            chord, root = sty["chords"][c], sty["roots"][c]
            dur = min(bar, s1 - t0)
            # pad bed (chord stabs in B's louder sections)
            if name == "b" and mode in ("drop", "lift"):
                for k in (0, 3, 6, 10, 12):  # syncopated 16th stabs
                    at = t0 + k * beat / 4
                    if at < s1:
                        sl, sr = supersaw([m + 12 for m in chord], beat * 0.45)
                        add(at, (sl, sr), 0.30, until=s1)
            else:
                pl, pr = supersaw(chord if mode != "tension" else chord[:2], dur + 0.1)
                g = {"intro": 0.16, "tension": 0.11, "groove": 0.2, "drop": 0.24, "lift": 0.26}[
                    mode
                ]
                a0 = int(t0 * SR)
                e = min(n, a0 + len(pl))
                PL[a0:e] += g * pl[: e - a0]
                PR[a0:e] += g * pr[: e - a0]
            # drums
            if name == "a":
                if mode in ("groove", "drop", "lift"):
                    for b in range(4):
                        at = t0 + b * beat
                        if at >= s1:
                            break
                        kick_at(at)
                        if b in (1, 3):
                            add(at, noise(0.2, 18), 0.17, until=s1)  # clap
                        add(at + beat / 2, noise(0.16, 14), 0.06, pan=-0.2, until=s1)  # open hat
                        if mode != "groove":
                            for q in (1, 3):
                                add(at + q * beat / 4, noise(0.04, 80), 0.025, pan=0.3, until=s1)
                elif mode == "tension":
                    for q in range(16):
                        add(
                            t0 + q * beat / 4, noise(0.03, 90), 0.02 + 0.02 * (q % 4 == 0), until=s1
                        )
            else:  # half-time: kick 1 and the "and" of 2, snare on 3, rolling hats
                if mode in ("groove", "drop", "lift"):
                    for at in (t0, t0 + 1.5 * beat, t0 + 2.75 * beat):
                        if at < s1 and (mode != "groove" or at != t0 + 2.75 * beat):
                            kick_at(at, 0.75)
                    add(t0 + 2 * beat, noise(0.28, 12, hp=False), 0.2, until=s1)  # snare body
                    add(t0 + 2 * beat, noise(0.18, 16), 0.14, until=s1)
                    for q in range(16 if mode != "groove" else 8):
                        step = beat / 4 if mode != "groove" else beat / 2
                        add(
                            t0 + q * step,
                            noise(0.03, 90),
                            0.03 if q % 2 else 0.045,
                            pan=0.25,
                            until=s1,
                        )
                elif mode == "tension":
                    for q in range(8):
                        add(t0 + q * beat / 2, noise(0.03, 90), 0.025, until=s1)
            # bass
            if mode in ("groove", "drop", "lift"):
                if name == "a":
                    for b in range(8):
                        if b % 2:
                            add(t0 + b * beat / 2, bass(root + 12, beat / 2), 0.42, until=s1)
                else:
                    add(t0, bass(root, beat * 1.4), 0.55, until=s1)
                    add(t0 + 1.5 * beat, bass(root, beat * 1.0), 0.45, until=s1)
                    add(t0 + 2.75 * beat, bass(root + 12, beat * 0.9), 0.4, until=s1)
            # hook / arpeggio
            step = beat / 2 if name == "a" else beat / 4
            for k, m in sty["hook"][c]:
                at = t0 + k * step
                if at >= s1 or mode == "tension":
                    continue
                if mode == "intro" and k not in (0, 4, 6):
                    continue
                gain = {"intro": 0.13, "groove": 0.14, "drop": 0.2, "lift": 0.21}[mode]
                add(at, pluck(m, 0.55), gain, pan=0.2, until=s1 + 0.4)
                if mode in ("drop", "lift"):
                    add(at + 3 * beat / 4, pluck(m, 0.35), 0.06, pan=-0.35, until=s1)  # echo
            if name == "b" and mode in ("groove", "drop", "lift"):  # 16th arpeggio
                for q in range(16):
                    at = t0 + q * beat / 4
                    if at < s1:
                        m = chord[q % 3] + (12 if q % 6 >= 3 else 0)
                        add(
                            at,
                            pluck(m, 0.18),
                            0.05 if mode == "groove" else 0.07,
                            pan=-0.3,
                            until=s1,
                        )
            if mode == "lift" and name == "a":  # extra octave pluck layer
                for b in range(8):
                    add(t0 + b * beat / 2, pluck(chord[b % 3] + 24, 0.2), 0.045, pan=-0.3, until=s1)
            t0 += bar
            i += 1

    # risers + snare rolls into the groove, the real run and the robot shot; impact on each
    for key, bars in (("idea", 1), ("ask", 2), ("run", 1)):
        target = CUTS[key] / FPS
        a = target - bars * bar
        steps = 16 * bars
        for k in range(steps):
            add(a + k * bar / 16, noise(0.07, 30, hp=False), 0.03 + 0.12 * k / steps)
        rn = int(bars * bar * SR)
        tt = np.arange(rn) / SR
        add(a, np.diff(RNG.standard_normal(rn), prepend=0) * (tt / (bars * bar)) ** 2.5, 0.22)
        add(target, noise(1.6, 2.2, hp=False), 0.17)  # crash-like wash
    # unseen scene: a falling "uh-oh" pluck pair on the cut
    u = CUTS["unseen"] / FPS
    add(u, pluck(sty["chords"][0][2] + 12, 0.5), 0.2)
    add(u + beat / 2, pluck(sty["chords"][0][0] + 11, 0.8), 0.2)
    # end card: final chord and a last hook note
    fl, fr = supersaw(sty["final"], 3.8)
    add(close, (fl, fr), 0.4)
    add(close, pluck(sty["final"][-1] + 12, 2.5), 0.2)
    add(close, kick(), 0.7)

    L += PL * duck
    R += PR * duck
    m = int(total * SR)
    L, R = L[:m], R[:m]
    t = np.arange(m) / SR
    fade = np.minimum(1, t / 0.6) * np.where(t > total - 1.5, np.maximum(0, (total - t) / 1.5), 1)
    L, R = L * fade, R * fade
    peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
    mix = np.stack([L, R], axis=1) * (0.8 / peak)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"music_{name}.wav"
    tmp = out.with_suffix(".tmp.wav")
    with wave.open(str(tmp), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    fx = "highpass=f=30,lowpass=f=13000,aecho=0.8:0.4:80|160:0.14|0.07,loudnorm=I=-15:TP=-1.5"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp), "-af", fx, "-ar", str(SR), str(out)],  # noqa: E501
                   check=True)  # fmt: skip
    tmp.unlink()
    print(out.relative_to(REPO), f"{total:.1f} s at {sty['bpm']} bpm")
    return out


if __name__ == "__main__":
    for s in sys.argv[1:] or ["a", "b"]:
        render(s)
