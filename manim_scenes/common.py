"""Shared Manim setup for Short scene templates.

Runs inside the `manim` micromamba env (see pipeline/manim_render.py). Each
template reads MANIM_JOB (a JSON file) for its params, total duration and cue
times, so animations land on the narrator's words.
"""

import hashlib
import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from manim import *  # noqa: E402,F403
from manim import config  # noqa: E402

HERE = Path(__file__).resolve().parent
FONT_DIR = HERE / "fonts"

# Square clip that sits in the Remotion content card. Colours match src/theme.ts.
config.pixel_width = 1080
config.pixel_height = 1080
config.frame_width = 9
config.frame_height = 9
config.frame_rate = 30
config.background_color = "#141c35"

GOLD = "#ffc83d"
PINK = "#ff5a99"
CYAN = "#4dd9ff"
GREEN = "#22c55e"
TEXT = "#f1f5f9"
MUTED = "#94a3b8"
FONT = "Poppins"

plt.rcParams.update({"svg.fonttype": "path", "mathtext.fontset": "cm"})
_TEX_CACHE = Path(os.environ.get("MANIM_TEX_CACHE", "/tmp")) / "mathtext-svg"


def load_job() -> dict:
    job = json.loads(Path(os.environ["MANIM_JOB"]).read_text())
    job.setdefault("params", {})
    job.setdefault("cues", [])
    return job


def Formula(tex: str, color: str = TEXT, height: float | None = None, width: float | None = None) -> VMobject:
    """Math via matplotlib mathtext -> SVG paths (no LaTeX install needed).

    Supports \\frac, Greek, sub/superscripts, \\circ, \\propto, \\left( \\right) etc.
    """
    _TEX_CACHE.mkdir(parents=True, exist_ok=True)
    path = _TEX_CACHE / f"{hashlib.sha1(tex.encode()).hexdigest()[:16]}.svg"
    if not path.exists():
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${tex}$", fontsize=48, color="white")
        fig.savefig(path, transparent=True, bbox_inches="tight", pad_inches=0.02)
        plt.close(fig)
    mob = SVGMobject(str(path)).set_color(color)
    if height:
        mob.set_height(height)
    if width and mob.width > width:
        mob.set_width(width)
    return mob


def Label(text: str, color: str = TEXT, size: float = 0.42, weight: str = BOLD) -> Text:
    with register_font(str(FONT_DIR / "Poppins-Bold.ttf")):
        return Text(text, font=FONT, weight=weight, color=color).scale_to_fit_height(size)


class TimedScene(Scene):
    """Plays steps at cue times (seconds from scene start) and pads to the full duration."""

    def setup(self):
        self.job = load_job()
        self.p = self.job["params"]
        # Not `self.duration`: Scene.play overwrites that attribute.
        self.total = float(self.job["duration"])
        self.cues = list(self.job["cues"])

    def at(self, i: int, default: float) -> float:
        return self.cues[i] if i < len(self.cues) and self.cues[i] is not None else default

    def wait_until(self, t: float):
        gap = t - self.renderer.time
        if gap > 1 / config.frame_rate:
            self.wait(gap)

    def finish(self):
        self.wait_until(self.total)
