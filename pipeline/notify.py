"""Send a rendered Short to Telegram (via OpenClaw) for review, with inline buttons.

A button press reaches the OpenClaw agent as "callback_data: shorts:<action>:<qid>";
the workspace skill skills/jee-shorts-review maps it to pipeline.review.

Usage:
    venv/bin/python -m pipeline.notify <qid>
"""

import argparse
import json
import os
import subprocess
from pathlib import Path

from .bank import load_status
from .schema import Storyboard
from .speech import caption_text

ROOT = Path(__file__).resolve().parent.parent
# Telegram chat id that receives notifications (optional): export SHORTS_TELEGRAM_TARGET=<chat id>
TARGET = os.environ.get("SHORTS_TELEGRAM_TARGET", "")
# Telegram media captions are capped at 1024 characters.
CAPTION_LIMIT = 1000


def review_message(sb: Storyboard) -> str:
    head = (
        f"🎬 New JEE Short for review: {sb.id}\n"
        f"{sb.source.label() if sb.source else 'Source unknown'} · {sb.question.type} · key: {sb.answer}\n\n"
    )
    tail = "\n\nApprove uploads it to YouTube."
    script = ""
    for i, s in enumerate(sb.scenes):
        if s.type == "cta":
            continue
        line = f"{i}. {caption_text(s.narration)}\n"
        if len(head) + len(script) + len(line) + len(tail) > CAPTION_LIMIT:
            script += "…\n"
            break
        script += line
    return head + script.rstrip() + tail


def buttons(qid: str) -> str:
    # callback_data is capped at 64 bytes by Telegram; "shorts:regenerate:<qid>" fits.
    def button(label: str, action: str, style: str | None = None) -> dict:
        b = {"label": label, "action": {"type": "callback", "value": f"shorts:{action}:{qid}"}}
        if style:
            b["style"] = style
        return b

    return json.dumps({"blocks": [{"type": "buttons", "buttons": [
        button("✅ Approve", "approve", "success"),
        button("❌ Reject", "reject", "danger"),
        button("🔁 Regenerate", "regenerate"),
    ]}]}, ensure_ascii=False)


def send_review(qid: str) -> None:
    if not TARGET:
        print("[notify] SHORTS_TELEGRAM_TARGET not set; skipping Telegram review message")
        return
    st = load_status()[qid]
    sb = Storyboard.model_validate_json((ROOT / st["storyboard"]).read_text())
    video = ROOT / st["video"]
    subprocess.run(
        [
            "openclaw", "message", "send", "--channel", "telegram", "--target", TARGET,
            # Absolute path: the gateway resolves media relative to its own working directory.
            "--media", str(video.resolve()), "--message", review_message(sb),
            "--presentation", buttons(qid),
        ],
        check=True, capture_output=True, text=True, timeout=300,
    )


def send_published(qid: str, url: str) -> None:
    """Informational Telegram message after an automatic upload (no buttons)."""
    if not TARGET:
        return
    st = load_status()[qid]
    sb = Storyboard.model_validate_json((ROOT / st["storyboard"]).read_text())
    src = sb.source.label() if sb.source else "JEE"
    subprocess.run(
        ["openclaw", "message", "send", "--channel", "telegram", "--target", TARGET,
         "--message", f"✅ Published JEE Short: {src} ({qid})\n{url}"],
        check=True, capture_output=True, text=True, timeout=120,
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("qid")
    send_review(ap.parse_args().qid)
    print("[notify] sent")


if __name__ == "__main__":
    main()
