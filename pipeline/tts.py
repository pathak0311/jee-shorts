"""Per-scene voiceover with word timings, via edge-tts (free, no key)."""

from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

# edge-tts reports offsets in 100 ns ticks.
TICKS_PER_MS = 10_000


async def synthesize(text: str, voice: str, rate: str, out_path: Path) -> tuple[float, list[dict]]:
    """Write an MP3 and return (duration_seconds, words), words as {text, startMs, endMs}."""
    words: list[dict] = []
    communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    with open(out_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / TICKS_PER_MS
                words.append(
                    {
                        "text": chunk["text"],
                        "startMs": start,
                        "endMs": start + chunk["duration"] / TICKS_PER_MS,
                    }
                )
    return MP3(out_path).info.length, words
