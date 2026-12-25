"""Speak the film's voice lines with Chatterbox in a cloned voice, one wav per scene.

Runs in the separate Chatterbox env (never the ANTS env):

    env -u VIRTUAL_ENV uv run --project ../workbench/modules/tts-chatterbox \
        python dev/demo_video/tts_lines.py --ref data/demo_video/tts/voice_ref.wav

Without --ref, Chatterbox's built-in default voice is used (the deployment film):

    ... python dev/demo_video/tts_lines.py --film data/demo_video/deploy_film \
        --out dev/demo_video/remotion/public/deploy/voice

Reads data/demo_video/film/lines.json (text, exaggeration, cfg_weight per scene; written by
film.py lines). Each sentence is generated alone (long inputs drift) and cached by its text and
settings, then joined with short pauses. Writes dev/demo_video/remotion/public/film/voice/<id>.wav
and data/demo_video/film/voice.json (file, seconds per scene).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FILM = REPO / "data" / "demo_video" / "film"
OUT = REPO / "dev" / "demo_video" / "remotion" / "public" / "film" / "voice"
GAP = 0.28  # seconds between sentences


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", type=Path, help="voice to clone; omit for the default voice")
    ap.add_argument("--film", type=Path, default=FILM, help="folder with lines.json, voice.json")
    ap.add_argument("--out", type=Path, default=OUT, help="wav folder inside remotion/public")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--only", nargs="*", help="scene ids to (re)generate")
    ap.add_argument(
        "--lines", type=Path, help="other lines file (variants); voice.json is then not written"
    )
    a = ap.parse_args()

    import torch
    import torchaudio as ta
    from chatterbox.tts import ChatterboxTTS

    film, out_dir = a.film, a.out
    lines = json.loads((a.lines or film / "lines.json").read_text(encoding="utf-8"))
    cache = film / "tts_cache"
    cache.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    ref_hash = hashlib.sha256(a.ref.read_bytes()).hexdigest()[:12] if a.ref else "default"
    public = REPO / "dev" / "demo_video" / "remotion" / "public"
    prefix = out_dir.resolve().relative_to(public.resolve()).as_posix()
    model = None
    rows = []
    for ln in lines:
        # "[pause 1s]" in the text adds that much silence (on top of the normal gap)
        chunks = re.split(r"\[pause\s*([\d.]+)\s*s?\]", ln["text"])
        items: list[str | float] = []
        for i, chunk in enumerate(chunks):
            if i % 2:
                items.append(float(chunk))
            else:
                items += [s for s in re.split(r"(?<=[.!?])\s+", chunk.strip()) if s.strip()]
        sentences = [x for x in items if isinstance(x, str)]
        parts: list[Path | float] = []
        for s in items:
            if isinstance(s, float):
                parts.append(s)
                continue
            key = f"{s}|{ref_hash}|{ln['exaggeration']}|{ln['cfg_weight']}|{a.seed}"
            f = cache / (hashlib.sha256(key.encode()).hexdigest()[:16] + ".wav")
            # Chatterbox sometimes adds babble after short sentences: a take far longer than its
            # words need is regenerated with new seeds, and the shortest valid take is kept
            limit = 0.45 * len(s.split()) + 0.9

            def seconds(path: Path) -> float:
                w, sr = ta.load(str(path))
                return w.shape[-1] / sr

            if not f.is_file() or seconds(f) > limit:
                if model is None:
                    model = ChatterboxTTS.from_pretrained(device="cuda")
                best = None
                for k in range(5):
                    torch.manual_seed(a.seed + k)
                    w = model.generate(
                        s,
                        audio_prompt_path=str(a.ref) if a.ref else None,
                        exaggeration=ln["exaggeration"],
                        cfg_weight=ln["cfg_weight"],
                    )
                    sec = w.shape[-1] / model.sr
                    if best is None or sec < best[0]:
                        best = (sec, w)
                    if sec <= limit:
                        break
                if best[0] > limit:
                    print(f"  warning: '{s[:40]}' still {best[0]:.1f} s (limit {limit:.1f} s)")
                ta.save(str(f), best[1].cpu(), model.sr)
            parts.append(f)
        sr = ta.load(str(next(p for p in parts if not isinstance(p, float))))[1]
        gap = torch.zeros(1, int(GAP * sr))
        pieces = []
        for p in parts:
            if isinstance(p, float):
                pieces.append(torch.zeros(1, int(p * sr)))
            else:
                pieces += [ta.load(str(p))[0][:1], gap]
        joined = torch.cat(pieces[:-1] if not isinstance(parts[-1], float) else pieces, dim=1)
        dst = out_dir / f"{ln['id']}.wav"
        ta.save(str(dst), joined, sr)
        sec = joined.shape[-1] / sr
        rows.append({"id": ln["id"], "file": f"{prefix}/{dst.name}", "seconds": round(sec, 3)})
        print(f"{ln['id']:18s} {sec:5.1f} s  {len(sentences)} sentences")
    if a.lines:
        return
    (film / "voice.json").write_text(
        json.dumps({"ref": str(a.ref) if a.ref else "default", "lines": rows}, indent=1), "utf-8"
    )


if __name__ == "__main__":
    main()
