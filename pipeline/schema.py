"""Storyboard schema: the contract between the LLM (or a human) and the renderer.

A storyboard is a list of typed scenes. Each scene type maps 1:1 to a React
component in src/scenes/. The LLM never writes video code, only this JSON.
"""

import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, field_validator, model_validator
from rdkit import Chem

from .speech import spoken_text


def _check_smiles(smiles: str) -> str:
    if Chem.MolFromSmiles(smiles) is None:
        raise ValueError(f"invalid SMILES: {smiles!r}")
    return smiles


def _check_smarts(smarts: str) -> str:
    if Chem.MolFromSmarts(smarts) is None:
        raise ValueError(f"invalid SMARTS: {smarts!r}")
    return smarts


class Mol(BaseModel):
    smiles: str
    label: str = ""
    # Each SMARTS pattern is highlighted in its own colour. Atom maps ([cH:1])
    # restrict the highlight to just the mapped atoms.
    highlight_smarts: list[str] = []
    # Draw lone-pair dots on N/O/S/halogens.
    lone_pairs: bool = False

    @field_validator("smiles")
    @classmethod
    def _v_smiles(cls, v: str) -> str:
        return _check_smiles(v)

    @field_validator("highlight_smarts")
    @classmethod
    def _v_smarts(cls, v: list[str]) -> list[str]:
        return [_check_smarts(s) for s in v]


class SceneBase(BaseModel):
    narration: str = Field(min_length=1)


class QuestionScene(SceneBase):
    type: Literal["question"]
    countdown: int = Field(default=5, ge=0, le=10)


class MoleculeScene(SceneBase):
    type: Literal["molecule"]
    title: str = ""
    molecule: Mol
    note: str = ""


class ReactionScene(SceneBase):
    type: Literal["reaction"]
    title: str = ""
    reactants: list[Mol] = Field(min_length=1)
    # KaTeX (mhchem allowed) shown above the arrow.
    reagents: str = ""
    products: list[Mol] = Field(min_length=1)


class EquationScene(SceneBase):
    type: Literal["equation"]
    title: str = ""
    # KaTeX lines, revealed one after another. mhchem's \ce{} is available.
    lines: list[str] = Field(min_length=1)


# Storyboard template name -> class in manim_scenes/templates.py.
MANIM_TEMPLATES = {"weak_electrolyte": "WeakElectrolyte", "linear_plot": "LinearPlot"}


class ManimScene(SceneBase):
    """A Manim clip from a reusable template; `cues` are words in the narration
    that trigger the template's steps in order (see manim_scenes/templates.py)."""

    type: Literal["manim"]
    title: str = ""
    template: Literal["weak_electrolyte", "linear_plot"]
    params: dict = {}
    cues: list[str] = []

    @model_validator(mode="after")
    def _cues_spoken(self) -> "ManimScene":
        spoken = " " + re.sub(r"[^a-z0-9 ]", " ", spoken_text(self.narration).lower()) + " "
        for cue in self.cues:
            norm = " " + re.sub(r"[^a-z0-9 ]", " ", cue.lower()).strip() + " "
            if norm.strip() and norm not in re.sub(r" +", " ", spoken):
                raise ValueError(f"cue {cue!r} is not a word/phrase in the spoken narration")
        return self


class AnswerScene(SceneBase):
    type: Literal["answer"]
    # Option letter(s) ("A", "ACD") or the numeric value, matching the answer key.
    answer: str


class CtaScene(SceneBase):
    type: Literal["cta"]
    text: str = "Follow for daily JEE questions"


Scene = Annotated[
    Union[QuestionScene, MoleculeScene, ReactionScene, EquationScene, ManimScene, AnswerScene, CtaScene],
    Field(discriminator="type"),
]


class Source(BaseModel):
    exam: Literal["JEE Main", "JEE Advanced"]
    year: int = Field(ge=2002, le=2100)
    # e.g. "27 Jan, Shift 1" (Main) or "Paper 2" (Advanced)
    session: str = ""
    question_no: int | None = None

    def label(self) -> str:
        return " · ".join(p for p in (f"{self.exam} {self.year}", self.session) if p)


QuestionType = Literal["MCQ", "MCQ(multiple)", "Integer", "Numeric"]


def option_letter(option: str) -> str:
    """'(A) P > Q > R' -> 'A'."""
    return option.split(")")[0].strip("( ").upper()


def answers_match(qtype: QuestionType, given: str, key: str) -> bool:
    if qtype in ("MCQ", "MCQ(multiple)"):
        return set(given.upper().replace(",", "").replace(" ", "")) == set(key.upper())
    try:
        g, k = float(given), float(key)
    except ValueError:
        return False
    # JEE numeric answers are graded to two decimal places.
    return abs(g - k) <= max(0.011, abs(k) * 0.005)


class Question(BaseModel):
    type: QuestionType = "MCQ"
    # Either a screenshot (path relative to the storyboard file) or text with $...$ LaTeX.
    image: str | None = None
    text: str = ""
    # "(A) ..." strings; empty for Integer/Numeric questions.
    options: list[str] = []

    @model_validator(mode="after")
    def _shape(self) -> "Question":
        if not self.image and not self.text:
            raise ValueError("question needs an image or text")
        is_mcq = self.type.startswith("MCQ")
        if is_mcq and len(self.options) < 2:
            raise ValueError(f"{self.type} question needs options")
        if not is_mcq and self.options:
            raise ValueError(f"{self.type} question should not have options")
        return self


class Storyboard(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$")
    hook: str
    tag: str = ""
    # Exam + year shown in the header. Optional until questions come from the PYQ bank.
    source: Source | None = None
    question: Question
    # From the official answer key: "A", "ACD", or a number for Integer/Numeric.
    answer: str
    voice: str = "en-IN-PrabhatNeural"
    rate: str = "+5%"
    scenes: list[Scene] = Field(min_length=2)

    @model_validator(mode="after")
    def _consistency(self) -> "Storyboard":
        if self.scenes[0].type != "question":
            raise ValueError("first scene must be the question")
        qtype = self.question.type
        if qtype.startswith("MCQ"):
            letters = {option_letter(o) for o in self.question.options}
            if not set(self.answer.upper()) <= letters:
                raise ValueError(f"answer {self.answer!r} not among options {sorted(letters)}")
        if not any(s.type == "answer" for s in self.scenes):
            raise ValueError("storyboard needs an answer scene")
        for s in self.scenes:
            if s.type == "answer" and not answers_match(qtype, s.answer, self.answer):
                raise ValueError(
                    f"answer scene says {s.answer!r} but answer key is {self.answer!r}"
                )
        words = sum(len(spoken_text(s.narration).split()) for s in self.scenes)
        if words > 160:
            raise ValueError(f"narration is {words} words; keep it under 160 for a <60s Short")
        return self
