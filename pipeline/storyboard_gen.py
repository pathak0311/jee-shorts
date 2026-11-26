"""Bank question -> storyboard JSON via the OpenClaw agent, validated by pipeline/schema.py.

The model only writes hook/tag/scenes. Question, source and answer key come from
the bank, so the explanation is anchored to the official answer. Invalid output
is sent back with the validation errors, up to MAX_ATTEMPTS times.

Usage:
    venv/bin/python -m pipeline.storyboard_gen <qid> [--model microsoft-foundry/gpt-5]
"""

import argparse
import json
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

from pydantic import ValidationError

from .bank import BANK_DIR, load_bank
from .schema import Storyboard

ROOT = Path(__file__).resolve().parent.parent
STORYBOARDS = ROOT / "storyboards"
# One organic (molecule/reaction) and one physical (manim/equation) worked example.
EXAMPLES = [STORYBOARDS / "diazo-coupling-dimethylanilines.json", STORYBOARDS / "jeeadv-2023-p1-39.json"]
MAX_ATTEMPTS = 3
# None = the OpenClaw agent's configured default model.
DEFAULT_MODEL = os.environ.get("SHORTS_LLM_MODEL")

PROMPT = """You write scripts for 50-second YouTube Shorts that solve one JEE chemistry question.
Output ONLY one JSON object, no prose, no code fences:

{{"hook": str, "tag": str, "scenes": [scene, ...]}}

- hook: <= 7 words, curiosity-driven, shown above the question (e.g. "Can you crack this JEE question?").
- tag: "<Physical|Organic|Inorganic> · <chapter>", e.g. "Physical · Electrochemistry".

Narration is shown as captions AND spoken by text-to-speech. Write it as captions should read,
and wrap anything symbolic as {{display|spoken}}: "{{Λₘ°|lambda m nought}}", "{{Kₐ|K a}}",
"{{H₂O|H two O}}", "{{P/S|P over S}}". Unicode sub/superscripts are fine in the display part.
Plain words Ka, pKa, pH, vs, α are handled automatically.

Scene types (every scene has "narration"):
- {{"type": "question", "countdown": 3, "narration": ...}}  ALWAYS first. Tease the question and say "pause and try". <= 15 words.
- {{"type": "molecule", "title": str, "note": str, "narration": ...,
   "molecule": {{"smiles": str, "label": str, "highlight_smarts": [str], "lone_pairs": bool}}}}
   Organic structures only. SMILES must be valid RDKit SMILES. Each highlight_smarts entry gets its own colour;
   atom maps restrict a highlight to single atoms, e.g. "[NX3]c1cc[cH:1]cc1" marks only the para carbon.
   "note" is a <= 8 word takeaway shown under the structure.
- {{"type": "reaction", "title": str, "reactants": [mol], "reagents": str, "products": [mol], "narration": ...}}
   mol = {{"smiles", "label", "highlight_smarts"}}. "reagents" is KaTeX shown above the arrow (\\ce{{}} allowed).
- {{"type": "equation", "title": str, "lines": [str], "narration": ...}}
   2-4 KaTeX lines revealed one by one; the LAST line is the key result. Use \\ce{{...}} for chemical equations.
   Best for physical chemistry derivations and numericals. Keep each line short (fits ~20 characters wide).
- {{"type": "manim", "title": str, "template": str, "params": {{...}}, "cues": [str], "narration": ...}}
   An animated explanation clip. "cues" are words from THIS scene's narration, one per template step,
   in order; each step starts when its cue word is spoken. Params marked (math) use matplotlib mathtext
   (like LaTeX: \\frac, \\Lambda_m^\\circ, \\mathrm{{H}}^+; no \\ce, no \\text).
   Templates:
   * "weak_electrolyte": partial ionisation of a weak electrolyte, a conductivity bar, then a result.
     params: molecule, cation, anion (math), alpha (0-1), part_label, full_label, result (math).
     steps: molecules appear, some ionise, bars, result.  (4 cues)
   * "linear_plot": a straight-line graph; intercept and slope pulled out; boxed result.
     params: x_label, y_label, intercept_name, slope_name, intercept_tex, slope_tex, result (math).
     steps: axes, line, intercept, slope, result.  (5 cues)
   Use a template whenever it fits: a picture of WHY beats a page of algebra.
- {{"type": "answer", "answer": str, "narration": ...}}  The answer EXACTLY as given below. <= 8 words.
- {{"type": "cta", "text": "Follow for a JEE question every day", "narration": "Follow for a JEE question every day."}}  ALWAYS last.

Rules:
- 3 to 5 explanation scenes between question and answer. One idea per scene.
  Build intuition first (what is physically happening and why), then the minimum algebra.
  The last explanation scene must show and say the final result that picks the answer.
- Every equation line must follow algebraically from the previous one. Re-derive each step
  before writing it; a wrong intermediate line is worse than a skipped one.
- Narration: full, natural sentences like a friendly teacher talking (not note fragments).
  <= 30 spoken words per scene, <= 130 total, for an Indian JEE student.
- The official answer is given. Explain WHY it is correct. Never contradict it. Be chemically rigorous.
- JSON strings need escaped backslashes: write "\\\\frac" for \\frac. Write powers of a
  superscripted symbol with brackets: (\\Lambda_m^0)^2, never \\Lambda_m^{{0,2}}.

Examples of good scripts (for different questions):
{example}

Now the question.
Type: {qtype}
{question}
Official answer: {answer}
"""

FIX_PROMPT = """That JSON failed validation:
{errors}
Return the corrected, complete JSON object only."""


def _example(skip_id: str) -> str:
    out = []
    for path in EXAMPLES:
        sb = json.loads(path.read_text())
        if sb["id"] != skip_id:
            out.append(json.dumps({k: sb[k] for k in ("hook", "tag", "scenes")}, ensure_ascii=False))
    return "\n\n".join(out)


def _question_block(q: dict) -> str:
    if q["text"]:
        lines = [f"Question: {q['text']}"]
    else:
        lines = [f"Question: (image) {q['image']}. Describe nothing; options below are what the viewer sees."]
    lines += q["options"]
    return "\n".join(lines)


def _call_agent(message: str, session_id: str, model: str | None) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write(message)
        msg_path = f.name
    cmd = [
        "openclaw", "agent", "--agent", "main", "--session-id", session_id,
        "--json", "--thinking", "medium", "--message-file", msg_path,
    ]
    if model:
        cmd += ["--model", model]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    finally:
        os.unlink(msg_path)
    if res.returncode != 0:
        raise RuntimeError(f"openclaw agent failed ({res.returncode}): {res.stderr[-500:]}")
    out = json.loads(res.stdout)
    meta = out.get("result", {}).get("meta", {})
    text = meta.get("finalAssistantVisibleText") or out["result"]["payloads"][0]["text"]
    return text


def _extract_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.M)
    start = text.index("{")
    obj, _ = json.JSONDecoder().raw_decode(text[start:])
    return obj


def _fix_escapes(latex: str) -> str:
    """Models often double-escape: '\\\\frac' -> '\\frac' (a real '\\\\' line break is never followed by a letter or spacing command)."""
    return re.sub(r"\\\\(?=[A-Za-z;,!:])", r"\\", latex)


def _latex_strings(draft: dict) -> list[str]:
    out = []
    for s in draft.get("scenes", []):
        if s.get("type") == "equation":
            s["lines"] = [_fix_escapes(line) for line in s.get("lines", [])]
            out += s["lines"]
        elif s.get("type") == "reaction" and s.get("reagents"):
            s["reagents"] = _fix_escapes(s["reagents"])
            out.append(s["reagents"])
    return out


def _check_latex(lines: list[str]) -> None:
    """Render every LaTeX string with the same KaTeX the video uses; raise on errors."""
    problems = [f"{line!r}: comma inside a superscript; write (X^0)^2" for line in lines if re.search(r"\^\{[^}]*,", line)]
    res = subprocess.run(
        ["node", str(ROOT / "scripts" / "check_tex.cjs")],
        input=json.dumps(lines), capture_output=True, text=True, cwd=ROOT, check=True,
    )
    problems += [f"{e['latex']!r}: {e['error']}" for e in json.loads(res.stdout)]
    if problems:
        raise ValueError("LaTeX problems:\n" + "\n".join(problems))


MATH_PARAM_KEYS = re.compile(r"label|tex|result|molecule|cation|anion|name")


def _check_mathtext(draft: dict) -> None:
    """Parse manim math params with matplotlib (in the manim env) before rendering."""
    from .manim_render import MAMBA_ROOT, MICROMAMBA

    strings = [
        v for s in draft.get("scenes", []) if s.get("type") == "manim"
        for k, v in (s.get("params") or {}).items() if isinstance(v, str) and MATH_PARAM_KEYS.search(k)
    ]
    if not strings:
        return
    res = subprocess.run(
        [str(MICROMAMBA), "run", "-n", "manim", "python", str(ROOT / "scripts" / "check_mathtext.py")],
        input=json.dumps(strings), capture_output=True, text=True, check=True,
        env={**os.environ, "MAMBA_ROOT_PREFIX": str(MAMBA_ROOT)},
    )
    errors = json.loads(res.stdout)
    if errors:
        raise ValueError("manim mathtext problems:\n" + "\n".join(f"{e['latex']!r}: {e['error']}" for e in errors))


def _assemble(q: dict, draft: dict) -> dict:
    image = None
    if q["image"]:
        image = os.path.relpath(BANK_DIR / q["image"], STORYBOARDS)
    return {
        "id": q["qid"],
        "hook": draft.get("hook", ""),
        "tag": draft.get("tag", ""),
        "source": q["source"],
        "question": {"type": q["type"], "image": image, "text": q["text"], "options": q["options"]},
        "answer": q["answer"],
        "rate": "+15%",
        "scenes": draft.get("scenes", []),
    }


def generate(q: dict, model: str | None = DEFAULT_MODEL) -> Path:
    session_id = f"shorts-{q['qid']}-{uuid.uuid4().hex[:6]}"
    message = PROMPT.format(
        example=_example(q["qid"]), qtype=q["type"], question=_question_block(q), answer=q["answer"]
    )
    for attempt in range(1, MAX_ATTEMPTS + 1):
        print(f"[gen] {q['qid']} attempt {attempt} (session {session_id})")
        reply = _call_agent(message, session_id, model)
        try:
            draft = _extract_json(reply)
            _check_latex(_latex_strings(draft))
            _check_mathtext(draft)
            data = _assemble(q, draft)
            sb = Storyboard.model_validate(data)
        except (ValueError, ValidationError) as e:
            errors = str(e)[:1500]
            print(f"[gen] invalid: {errors.splitlines()[0]}")
            message = FIX_PROMPT.format(errors=errors)
            continue
        path = STORYBOARDS / f"{sb.id}.json"
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        print(f"[gen] wrote {path.relative_to(ROOT)}")
        return path
    raise RuntimeError(f"no valid storyboard for {q['qid']} after {MAX_ATTEMPTS} attempts")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("qid")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args()
    q = next((q for q in load_bank() if q["qid"] == args.qid), None)
    if q is None:
        raise SystemExit(f"unknown qid {args.qid}")
    generate(q, args.model)


if __name__ == "__main__":
    main()
