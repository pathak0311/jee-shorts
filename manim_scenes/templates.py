"""Reusable Manim templates for Shorts. One class per `template` name in the storyboard.

Each template documents its params and the steps its `cues` trigger, in order.
Cue times arrive in seconds (see pipeline/manim_render.py); missing cues fall
back to evenly spaced defaults.
"""

import random

from common import (
    CYAN, GOLD, GREEN, MUTED, PINK, TEXT, Formula, Label, TimedScene,
)
from manim import (
    DOWN, LEFT, RIGHT, UL, UP, Axes, Circle, Create, DashedLine, Dot, FadeIn,
    GrowFromEdge, Line, Rectangle, RoundedRectangle, SurroundingRectangle,
    VGroup, Write, linear, smooth,
)


class WeakElectrolyte(TimedScene):
    """Partial ionisation -> conductivity bar -> alpha = Λm/Λm°.

    params:
      molecule: mathtext for the undissociated species, e.g. "\\mathrm{HX}"
      cation, anion: mathtext, e.g. "\\mathrm{H}^+", "\\mathrm{X}^-"
      alpha: fraction drawn as ionised (0-1)
      part_label, full_label: mathtext for the bars, e.g. "\\Lambda_m", "\\Lambda_m^\\circ"
      result: mathtext shown last, e.g. "\\alpha = \\frac{\\Lambda_m}{\\Lambda_m^\\circ}"
    steps (cues): 0 molecules appear, 1 some ionise, 2 bars, 3 result
    """

    def construct(self):
        p, d = self.p, self.total
        alpha = float(p.get("alpha", 0.25))
        n_cols, n_rows = 4, 3
        n = n_cols * n_rows

        def molecule():
            box = RoundedRectangle(corner_radius=0.22, width=1.4, height=0.72, stroke_color=MUTED, stroke_width=3)
            box.set_fill("#1e2a4a", opacity=1)
            return VGroup(box, Formula(p.get("molecule", r"\mathrm{HX}"), TEXT, height=0.34).move_to(box))

        mols = VGroup(*[molecule() for _ in range(n)]).arrange_in_grid(n_rows, n_cols, buff=(0.45, 0.4))
        mols.move_to(UP * 2.3)

        self.wait_until(self.at(0, 0.2))
        self.play(FadeIn(mols, lag_ratio=0.06, scale=0.8), run_time=1.2)

        # Ionise a fixed, scattered subset.
        rng = random.Random(7)
        ionised = sorted(rng.sample(range(n), max(1, round(alpha * n))))
        self.wait_until(self.at(1, d * 0.25))
        anims = []
        ions = VGroup()
        for i in ionised:
            m = mols[i]
            cat = VGroup(Circle(0.3, color=CYAN, fill_opacity=0.25), Formula(p.get("cation", r"\mathrm{H}^+"), CYAN, height=0.3))
            an = VGroup(Circle(0.3, color=PINK, fill_opacity=0.25), Formula(p.get("anion", r"\mathrm{X}^-"), PINK, height=0.3))
            cat[1].move_to(cat[0])
            an[1].move_to(an[0])
            cat.move_to(m.get_center() + LEFT * 0.42)
            an.move_to(m.get_center() + RIGHT * 0.42)
            ions.add(cat, an)
            anims += [m.animate.set_opacity(0), FadeIn(cat, shift=LEFT * 0.3), FadeIn(an, shift=RIGHT * 0.3)]
        self.play(*anims, run_time=1.2)
        self.play(ions.animate.scale(1.08), rate_func=lambda t: smooth(1 - abs(2 * t - 1)), run_time=0.6)

        # Conductivity bars: what you measure vs the maximum if every molecule ionised.
        self.wait_until(self.at(2, d * 0.5))
        bar_w, bar_h = 6.0, 0.6
        full = Rectangle(width=bar_w, height=bar_h, stroke_color=MUTED, stroke_width=3).move_to(DOWN * 1.15 + RIGHT * 0.6)
        part = Rectangle(width=bar_w * alpha, height=bar_h, stroke_width=0, fill_color=GOLD, fill_opacity=1)
        part.align_to(full, LEFT).align_to(full, UP)
        full_lbl = Formula(p.get("full_label", r"\Lambda_m^\circ"), MUTED, height=0.5).next_to(full, LEFT, buff=0.3)
        part_lbl = Formula(p.get("part_label", r"\Lambda_m"), GOLD, height=0.42).next_to(part, UP, buff=0.15).align_to(part, LEFT)
        self.play(Create(full), FadeIn(full_lbl), run_time=0.8)
        self.play(GrowFromEdge(part, LEFT), FadeIn(part_lbl), run_time=1.0)

        self.wait_until(self.at(3, d * 0.72))
        result = Formula(p.get("result", r"\alpha = \frac{\Lambda_m}{\Lambda_m^\circ}"), GOLD, height=1.1).move_to(DOWN * 3.0)
        box = SurroundingRectangle(result, color=GOLD, buff=0.3, corner_radius=0.15)
        self.play(Write(result), Create(box), run_time=1.2)
        self.finish()


class LinearPlot(TimedScene):
    """A straight-line plot with its intercept and slope pulled out, then a result.

    params:
      x_label, y_label: mathtext axis labels
      intercept_name, slope_name: short names drawn on the graph, e.g. "P", "S"
      intercept_tex, slope_tex: mathtext identities shown under the graph
      result: mathtext shown last (boxed)
    steps (cues): 0 axes, 1 line, 2 intercept, 3 slope, 4 result
    """

    def construct(self):
        p, d = self.p, self.total
        axes = Axes(
            x_range=[0, 5, 1], y_range=[0, 4, 1], x_length=6.4, y_length=3.1,
            axis_config={"color": MUTED, "stroke_width": 3, "include_ticks": False},
            tips=True,
        ).move_to(UP * 2.45 + RIGHT * 0.3)
        x_lbl = Formula(p.get("x_label", "x"), TEXT, height=0.45).next_to(axes.x_axis.get_end(), DOWN, buff=0.2)
        y_lbl = Formula(p.get("y_label", "y"), TEXT, height=0.55).next_to(axes.y_axis.get_end(), LEFT, buff=0.2)

        self.wait_until(self.at(0, 0.2))
        self.play(Create(axes), FadeIn(x_lbl), FadeIn(y_lbl), run_time=1.2)

        c, m = 1.3, 0.48
        line = axes.plot(lambda x: c + m * x, x_range=[0, 4.8], color=CYAN, stroke_width=6)
        self.wait_until(self.at(1, d * 0.2))
        self.play(Create(line), run_time=1.4, rate_func=linear)

        # Intercept: where the line meets the y-axis.
        self.wait_until(self.at(2, d * 0.4))
        y0 = axes.c2p(0, c)
        dot = Dot(y0, radius=0.12, color=GOLD)
        i_name = Formula(p.get("intercept_name", "P"), GOLD, height=0.5).next_to(dot, LEFT, buff=0.25)
        i_tex = Formula(p.get("intercept_tex", "P"), GOLD, height=0.9, width=8).move_to(DOWN * 0.5)
        self.play(FadeIn(dot, scale=2), Write(i_name), run_time=0.7)
        self.play(FadeIn(i_tex, shift=UP * 0.2), run_time=0.8)

        # Slope: rise over run triangle on the line.
        self.wait_until(self.at(3, d * 0.6))
        x1, x2 = 2.0, 4.0
        a, b = axes.c2p(x1, c + m * x1), axes.c2p(x2, c + m * x1)
        top = axes.c2p(x2, c + m * x2)
        run_l = DashedLine(a, b, color=PINK, stroke_width=4)
        rise_l = DashedLine(b, top, color=PINK, stroke_width=4)
        s_name = Formula(p.get("slope_name", "S"), PINK, height=0.5).next_to(rise_l, RIGHT, buff=0.2)
        s_tex = Formula(p.get("slope_tex", "S"), PINK, height=1.0, width=8).move_to(DOWN * 1.7)
        self.play(Create(run_l), Create(rise_l), Write(s_name), run_time=0.9)
        self.play(FadeIn(s_tex, shift=UP * 0.2), run_time=0.8)

        self.wait_until(self.at(4, d * 0.8))
        result = Formula(p.get("result", ""), GREEN, height=0.95, width=8).move_to(DOWN * 3.0)
        box = SurroundingRectangle(result, color=GREEN, buff=0.3, corner_radius=0.15)
        self.play(Write(result), Create(box), run_time=1.0)
        self.finish()


TEMPLATES = {"weak_electrolyte": WeakElectrolyte, "linear_plot": LinearPlot}
