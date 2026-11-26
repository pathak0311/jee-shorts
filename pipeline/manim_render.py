"""Render a `manim` storyboard scene to an MP4 clip with the micromamba `manim` env.

Manim lives in its own conda env (cairo/pango/ffmpeg from conda-forge, no sudo):
    MAMBA_ROOT_PREFIX=~/.local/share/mamba ~/.local/bin/micromamba create -n manim -c conda-forge python=3.12 manim matplotlib
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from .schema import MANIM_TEMPLATES, ManimScene

ROOT = Path(__file__).resolve().parent.parent
SCENES_DIR = ROOT / "manim_scenes"
MICROMAMBA = Path.home() / ".local" / "bin" / "micromamba"
MAMBA_ROOT = Path.home() / ".local" / "share" / "mamba"
# Start an animation step slightly before its cue word is heard.
CUE_LEAD_SEC = 0.15


def _norm(s: str) -> list[str]:
    return re.sub(r"[^a-z0-9 ]", " ", s.lower()).split()


def cue_times(cues: list[str], words: list[dict]) -> list[float | None]:
    """Seconds (from scene start) at which each cue phrase is spoken, searching in order."""
    spoken = [_norm(w["text"]) for w in words]
    flat = [(tok, w["startMs"]) for toks, w in zip(spoken, words) for tok in toks]
    out, pos = [], 0
    for cue in cues:
        target = _norm(cue)
        hit = None
        for i in range(pos, len(flat) - len(target) + 1):
            if [t for t, _ in flat[i : i + len(target)]] == target:
                hit = i
                break
        if hit is None:
            out.append(None)
            continue
        out.append(max(0.0, flat[hit][1] / 1000 - CUE_LEAD_SEC))
        pos = hit + len(target)
    return out


def render_clip(scene: ManimScene, duration: float, words: list[dict], out_dir: Path, name: str) -> Path:
    cues = cue_times(scene.cues, words)
    job = {"params": scene.params, "duration": round(duration, 3), "cues": cues}
    # Template source is part of the key so editing a template re-renders its clips.
    code = "".join(f.read_text() for f in sorted(SCENES_DIR.glob("*.py")))
    key = hashlib.sha1(json.dumps([scene.template, job, code], sort_keys=True).encode()).hexdigest()[:10]
    out = out_dir / f"{name}_{key}.mp4"
    if out.exists():
        return out

    with tempfile.TemporaryDirectory() as tmp:
        job_path = Path(tmp) / "job.json"
        job_path.write_text(json.dumps(job))
        env = {
            **os.environ,
            "MAMBA_ROOT_PREFIX": str(MAMBA_ROOT),
            "MANIM_JOB": str(job_path),
            "MANIM_TEX_CACHE": str(ROOT / ".cache"),
        }
        cmd = [
            str(MICROMAMBA), "run", "-n", "manim", "manim", "render",
            "--media_dir", tmp, "--disable_caching", "--progress_bar", "none",
            "-r", "1080,1080", "--fps", "30", "-o", "clip.mp4",
            "templates.py", MANIM_TEMPLATES[scene.template],
        ]
        res = subprocess.run(cmd, cwd=SCENES_DIR, env=env, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"manim {scene.template} failed:\n{(res.stdout + res.stderr)[-1500:]}")
        clip = next(Path(tmp).rglob("clip.mp4"))
        shutil.move(clip, out)
    return out
