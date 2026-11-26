"""YouTube upload for approved Shorts (YouTube Data API v3, OAuth as the channel owner).

One-time setup:
  1. Google Cloud console: create a project, enable "YouTube Data API v3", create an
     OAuth client of type "Desktop app", download JSON to ~/.config/jee-shorts/client_secret.json
     (add your Google account as a test user on the OAuth consent screen).
  2. On a headless host, forward the callback port first:  ssh -L 8765:localhost:8765 <user>@<host>
     then run:  venv/bin/python -m pipeline.youtube auth
     and open the printed URL in your local browser; pick the channel's account.

Usage:
    venv/bin/python -m pipeline.youtube auth | status | upload <qid>
"""

import argparse
import os
import re
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from .bank import load_status
from .schema import Storyboard
from .speech import caption_text

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = Path.home() / ".config" / "jee-shorts"
CLIENT_SECRET = CONFIG_DIR / "client_secret.json"
TOKEN = CONFIG_DIR / "youtube_token.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    # Read-only, to show which channel the token belongs to.
    "https://www.googleapis.com/auth/youtube.readonly",
]
AUTH_PORT = 8765
PRIVACY = os.environ.get("SHORTS_YT_PRIVACY", "public")  # public | unlisted | private
EDUCATION_CATEGORY = "27"


def configured() -> bool:
    return TOKEN.exists()


def _credentials() -> Credentials:
    creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not creds.valid and creds.refresh_token:
        creds.refresh(Request())
        TOKEN.write_text(creds.to_json())
    return creds


def auth() -> None:
    if not CLIENT_SECRET.exists():
        raise SystemExit(f"missing {CLIENT_SECRET} (see the module docstring)")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
    creds = flow.run_local_server(
        host="localhost", port=AUTH_PORT, open_browser=False,
        authorization_prompt_message=(
            f"With `ssh -L {AUTH_PORT}:localhost:{AUTH_PORT}` open, visit this URL on your Mac:\n{{url}}"
        ),
    )
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    TOKEN.write_text(creds.to_json())
    TOKEN.chmod(0o600)
    print(f"[youtube] token saved to {TOKEN}")
    status()


def status() -> None:
    if not configured():
        print("[youtube] not configured: run `venv/bin/python -m pipeline.youtube auth`")
        return
    yt = build("youtube", "v3", credentials=_credentials())
    items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    names = [c["snippet"]["title"] for c in items]
    print(f"[youtube] authorised for channel(s): {', '.join(names) or '(none)'}; uploads are {PRIVACY}")


def _metadata(sb: Storyboard) -> dict:
    chapter = sb.tag.split("·")[-1].strip() if sb.tag else "Chemistry"
    source = sb.source.label() if sb.source else "JEE"
    title = f"{chapter} | {source} Chemistry PYQ #shorts"[:100]
    script = " ".join(
        caption_text(s.narration) for s in sb.scenes if s.type not in ("question", "cta")
    )
    exam_tag = re.sub(r"\s+", "", sb.source.exam) if sb.source else "JEE"
    description = (
        f"{sb.hook}\n\n"
        f"{source} · Chemistry · {sb.question.type}\n"
        f"Answer: {sb.answer}\n\n"
        f"{script}\n\n"
        f"#JEE #{exam_tag} #Chemistry #{re.sub(r'[^A-Za-z]', '', chapter)} #shorts"
    )
    return {
        "snippet": {
            "title": title,
            "description": description[:4900],
            "tags": ["JEE", "JEE Advanced", "JEE Main", "Chemistry", chapter, "PYQ", "IIT JEE"],
            "categoryId": EDUCATION_CATEGORY,
        },
        "status": {"privacyStatus": PRIVACY, "selfDeclaredMadeForKids": False},
    }


def upload(qid: str) -> str:
    """Upload the approved video for qid; returns the YouTube URL."""
    st = load_status()[qid]
    sb = Storyboard.model_validate_json((ROOT / st["storyboard"]).read_text())
    video = ROOT / st["video"]
    yt = build("youtube", "v3", credentials=_credentials())
    req = yt.videos().insert(
        part="snippet,status",
        body=_metadata(sb),
        media_body=MediaFileUpload(str(video), mimetype="video/mp4", chunksize=-1, resumable=True),
    )
    response = None
    while response is None:
        _, response = req.next_chunk()
    return f"https://youtube.com/shorts/{response['id']}"


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("auth")
    sub.add_parser("status")
    up = sub.add_parser("upload")
    up.add_argument("qid")
    args = ap.parse_args()
    if args.cmd == "auth":
        auth()
    elif args.cmd == "status":
        status()
    else:
        print(upload(args.qid))


if __name__ == "__main__":
    main()
