"""Storyboard JSON -> assets + Remotion props -> MP4.

Usage:
    venv/bin/python -m pipeline.build storyboards/<id>.json [--no-render]
"""

import argparse
import asyncio
import json
import math
import shutil
import subprocess
from pathlib import Path

from .chem_assets import mol_layout
from .manim_render import render_clip
from .schema import Storyboard
from .speech import align, spoken_text
from .tts import synthesize

ROOT = Path(__file__).resolve().parent.parent
FPS = 30
PAD_SEC = 0.4
# Extra hold after narration, per scene type (question adds its countdown).
HOLD_SEC = {"answer": 1.2, "cta": 0.8}


async def build_assets(sb: Storyboard, sb_path: Path) -> Path:
    run_dir = ROOT / "public" / "runs" / sb.id
    run_dir.mkdir(parents=True, exist_ok=True)
    rel = f"runs/{sb.id}"

    question = {"type": sb.question.type, "image": None, "text": sb.question.text, "options": sb.question.options}
    if sb.question.image:
        q_img = (sb_path.parent / sb.question.image).resolve()
        shutil.copy(q_img, run_dir / f"question{q_img.suffix}")
        question["image"] = f"{rel}/question{q_img.suffix}"

    scenes_out = []
    start_frame = 0
    for i, scene in enumerate(sb.scenes):
        data = scene.model_dump()

        if scene.type == "molecule":
            data["molecule"]["layout"] = mol_layout(scene.molecule)
        elif scene.type == "reaction":
            for key in ("reactants", "products"):
                for m_spec, m_out in zip(getattr(scene, key), data[key]):
                    m_out["layout"] = mol_layout(m_spec)

        audio_name = f"scene_{i:02d}.mp3"
        print(f"[build] tts scene {i} ({scene.type})")
        audio_sec, words = await synthesize(spoken_text(scene.narration), sb.voice, sb.rate, run_dir / audio_name)

        hold = scene.countdown if scene.type == "question" else HOLD_SEC.get(scene.type, 0)
        frames = math.ceil((audio_sec + PAD_SEC + hold) * FPS)
        # Captions are per scene (times relative to the scene start) so a caption page never
        # spans two scenes. Leading spaces separate tokens when a page is joined.
        captions = [
            {**tok, "text": tok["text"] if j == 0 else f" {tok['text']}",
             "timestampMs": (tok["startMs"] + tok["endMs"]) / 2, "confidence": 1}
            for j, tok in enumerate(align(scene.narration, words))
        ]
        data.update(audio=f"{rel}/{audio_name}", audioSec=audio_sec, durationInFrames=frames, captions=captions)
        if scene.type == "manim":
            print(f"[build] manim scene {i} ({scene.template})")
            clip = render_clip(scene, frames / FPS, words, run_dir, f"scene_{i:02d}")
            data["video"] = f"{rel}/{clip.name}"
        scenes_out.append(data)
        start_frame += frames

    props = {
        "id": sb.id,
        "hook": sb.hook,
        "tag": sb.tag,
        "source": sb.source.label() if sb.source else "",
        "question": question,
        "answer": sb.answer,
        "scenes": scenes_out,
    }
    props_path = run_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False))
    print(f"[build] {len(scenes_out)} scenes, {start_frame / FPS:.1f}s -> {props_path.relative_to(ROOT)}")
    return props_path


def render(sb: Storyboard, props_path: Path, out: Path | None = None) -> Path:
    out = out or ROOT / "out" / f"{sb.id}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "npx", "remotion", "render", "src/index.tsx", "JeeShort", str(out),
            f"--props={props_path}", "--concurrency=2",
        ],
        cwd=ROOT,
        check=True,
    )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard", type=Path)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args()

    sb_path = args.storyboard.resolve()
    sb = Storyboard.model_validate_json(sb_path.read_text())
    if sb.source is None:
        print("[build] warning: no source (exam/year) set; header will show the topic tag only")
    props_path = asyncio.run(build_assets(sb, sb_path))
    if not args.no_render:
        print(f"[build] rendered {render(sb, props_path)}")


if __name__ == "__main__":
    main()
