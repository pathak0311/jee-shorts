"""One automated run: next bank question -> storyboard -> video in out/pending/ for review.

Usage (cron runs the first form):
    venv/bin/python -m pipeline.daily
    venv/bin/python -m pipeline.daily --qid jeeadv-2023-p1-39 [--model microsoft-foundry/gpt-5]
"""

import argparse
import asyncio
import fcntl
import json
import os
import sys
import traceback
from pathlib import Path

from .bank import BANK_DIR, load_bank, next_question, set_status
from .build import build_assets, render
from . import youtube
from .notify import send_published, send_review
from .review import publish
from .schema import Storyboard
from .storyboard_gen import DEFAULT_MODEL, generate

ROOT = Path(__file__).resolve().parent.parent
PENDING = ROOT / "out" / "pending"
AUTO_UPLOAD = os.environ.get("SHORTS_AUTO_UPLOAD", "1") == "1"  # 0 = old manual review gate


def _review_note(sb: Storyboard, video: Path) -> str:
    lines = [
        f"# {sb.id}",
        "",
        f"- Source: {sb.source.label() if sb.source else 'unknown'}",
        f"- Type: {sb.question.type}   Answer key: {sb.answer}",
        f"- Video: {video.relative_to(ROOT)}",
        "",
        "## Question",
        sb.question.text or f"(image) {sb.question.image}",
        *sb.question.options,
        "",
        "## Script",
    ]
    for i, s in enumerate(sb.scenes):
        extra = ""
        if s.type == "equation":
            extra = "  \n  `" + "` · `".join(s.lines) + "`"
        elif s.type == "molecule":
            extra = f"  \n  `{s.molecule.smiles}`"
        elif s.type == "manim":
            extra = f"  \n  template `{s.template}`, cues {s.cues}"
        lines.append(f"{i}. **{s.type}**: {s.narration}{extra}")
    lines += ["", f"Approve: `venv/bin/python -m pipeline.review approve {sb.id}`",
              f"Reject:  `venv/bin/python -m pipeline.review reject {sb.id} --reason \"...\"`"]
    return "\n".join(lines) + "\n"


def run(q: dict, model: str | None) -> Path:
    qid = q["qid"]
    set_status(qid, "generating")
    try:
        sb_path = generate(q, model)
        sb = Storyboard.model_validate_json(sb_path.read_text())
        props_path = asyncio.run(build_assets(sb, sb_path))
        video = render(sb, props_path, PENDING / f"{qid}.mp4")
        (PENDING / f"{qid}.md").write_text(_review_note(sb, video))
    except Exception as e:
        set_status(qid, "failed", error=f"{type(e).__name__}: {e}"[:500])
        raise
    set_status(qid, "pending_review", storyboard=str(sb_path.relative_to(ROOT)), video=str(video.relative_to(ROOT)))
    print(f"[daily] {qid} rendered: {video.relative_to(ROOT)}")
    if AUTO_UPLOAD and youtube.configured():
        try:
            url = publish(qid)
            print(f"[daily] uploaded: {url}")
            try:
                send_published(qid, url)
            except Exception as e:
                print(f"[daily] Telegram notify failed: {e}")
            return video
        except Exception as e:
            # Video stays in out/approved with upload_error; pipeline.backlog retries it on the next run.
            print(f"[daily] auto-upload failed ({e}); will retry next run")
            return video
    try:
        send_review(qid)
        print("[daily] review sent to Telegram")
    except Exception as e:  # the video is still in out/pending; don't fail the run
        print(f"[daily] Telegram notify failed: {e}")
    return video


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--qid")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    args = ap.parse_args()

    # One run at a time (cron + manual runs share the Pi's 4 cores).
    lock = open(BANK_DIR / ".daily.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("[daily] another run is in progress; exiting")
        return 0

    if args.qid:
        q = next((q for q in load_bank() if q["qid"] == args.qid), None)
        if q is None:
            print(f"[daily] unknown qid {args.qid}")
            return 1
    else:
        q = next_question()
        if q is None:
            print("[daily] bank exhausted: no unprocessed Shorts-suitable questions")
            return 0
    print(f"[daily] {q['qid']} ({q['type']}, {json.dumps(q['source'])})")
    rc = 0
    try:
        run(q, args.model)
    except Exception:
        traceback.print_exc()
        rc = 1
    if AUTO_UPLOAD:
        try:
            from .backlog import run as drain_backlog
            drain_backlog()
        except Exception:
            traceback.print_exc()
    return rc


if __name__ == "__main__":
    sys.exit(main())
