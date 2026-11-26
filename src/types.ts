import type { Caption } from "@remotion/captions";

// Mirrors pipeline/schema.py after pipeline/build.py has added asset paths and timings.

export type MolLayout = {
  label: string;
  atoms: {
    x: number;
    y: number;
    symbol: string;
    label: boolean;
    hs: number;
    charge: number;
    highlight: number | null;
    /** Angles (radians) of lone-pair dot pairs. */
    lonePairs: number[];
  }[];
  bonds: {
    a: number;
    b: number;
    order: number;
    ringCentre: [number, number] | null;
    highlight: number | null;
    drawRank: number;
  }[];
};

export type MolProps = {
  smiles: string;
  label: string;
  highlight_smarts: string[];
  lone_pairs: boolean;
  layout: MolLayout;
};

type Timed = {
  narration: string;
  audio: string;
  audioSec: number;
  durationInFrames: number;
  /** Times relative to the scene start. */
  captions: Caption[];
};

export type QuestionSceneProps = Timed & { type: "question"; countdown: number };
export type MoleculeSceneProps = Timed & {
  type: "molecule";
  title: string;
  molecule: MolProps;
  note: string;
};
export type ReactionSceneProps = Timed & {
  type: "reaction";
  title: string;
  reactants: MolProps[];
  reagents: string;
  products: MolProps[];
};
export type EquationSceneProps = Timed & { type: "equation"; title: string; lines: string[] };
export type ManimSceneProps = Timed & {
  type: "manim";
  title: string;
  template: string;
  /** staticFile path of the rendered clip. */
  video: string;
};
export type AnswerSceneProps = Timed & { type: "answer"; answer: string };
export type CtaSceneProps = Timed & { type: "cta"; text: string };

export type SceneProps =
  | QuestionSceneProps
  | MoleculeSceneProps
  | ReactionSceneProps
  | EquationSceneProps
  | ManimSceneProps
  | AnswerSceneProps
  | CtaSceneProps;

export type QuestionData = {
  type: "MCQ" | "MCQ(multiple)" | "Integer" | "Numeric";
  /** staticFile path, or null for text questions. */
  image: string | null;
  text: string;
  options: string[];
};

export type JeeShortProps = {
  id: string;
  hook: string;
  tag: string;
  /** "JEE Main 2024 · 27 Jan, Shift 1"; empty when unknown. */
  source: string;
  question: QuestionData;
  answer: string;
  scenes: SceneProps[];
};
