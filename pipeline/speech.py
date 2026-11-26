"""Narration markup: what the captions show vs what the voice says.

    "{1/Λₘ|one over lambda m} is linear in {cΛₘ|c lambda m}"

Plain words go through LEXICON, so common chemistry tokens are fixed without
markup. TTS word timings are aligned back onto these segments so each caption
token shows the display form for exactly as long as its spoken form lasts.
"""

import re

MARKUP_RE = re.compile(r"\{([^|{}]*)\|([^{}]*)\}")

# Plain-word fixes: word -> (caption form, spoken form). Matched without surrounding punctuation.
LEXICON = {
    "Ka": ("Kₐ", "K a"),
    "Kb": ("Kb", "K b"),
    "pKa": ("pKₐ", "p K a"),
    "pKb": ("pKb", "p K b"),
    "Kw": ("Kw", "K w"),
    "Kc": ("Kc", "K c"),
    "Kp": ("Kp", "K p"),
    "pH": ("pH", "p H"),
    "pOH": ("pOH", "p O H"),
    "vs": ("vs", "versus"),
    "NMe2": ("NMe₂", "N M e two"),
    "Λm": ("Λₘ", "lambda m"),
    "Λm°": ("Λₘ°", "lambda m nought"),
    "α": ("α", "alpha"),
    "Δ": ("Δ", "delta"),
}

_PUNCT_RE = re.compile(r"^([\"'(\[]*)(.*?)([\"').,;:!?\]]*)$")


def segments(narration: str) -> list[tuple[str, str]]:
    """Split narration into (display, spoken) segments, one per caption token."""
    out: list[tuple[str, str]] = []
    pos = 0
    for m in MARKUP_RE.finditer(narration):
        out += _plain(narration[pos : m.start()])
        display, spoken = m.group(1).strip(), m.group(2).strip()
        # Punctuation glued to the closing brace belongs to this token.
        out.append((display, spoken))
        pos = m.end()
    out += _plain(narration[pos:])
    # Attach leading punctuation-only fragments (", " after markup) to the previous token.
    merged: list[tuple[str, str]] = []
    for display, spoken in out:
        if merged and not re.search(r"\w", display + spoken):
            merged[-1] = (merged[-1][0] + display, merged[-1][1] + spoken)
        else:
            merged.append((display, spoken))
    return merged


def _plain(text: str) -> list[tuple[str, str]]:
    out = []
    for word in text.split():
        lead, core, trail = _PUNCT_RE.match(word).groups()
        if core in LEXICON:
            display, spoken = LEXICON[core]
            out.append((lead + display + trail, lead + spoken + trail))
        else:
            out.append((word, word))
    return out


def spoken_text(narration: str) -> str:
    return " ".join(s for _, s in segments(narration))


def caption_text(narration: str) -> str:
    return " ".join(d for d, _ in segments(narration))


def _norm(s: str) -> str:
    return re.sub(r"[^0-9a-z]", "", s.lower())


def align(narration: str, words: list[dict]) -> list[dict]:
    """Map TTS word boundaries ({text,startMs,endMs}) onto caption tokens.

    Returns [{text, startMs, endMs}] with one entry per narration segment that
    received at least one spoken word.
    """
    segs = segments(narration)
    stream, owner = "", []
    for i, (_, spoken) in enumerate(segs):
        n = _norm(spoken)
        stream += n
        owner += [i] * len(n)

    timing: dict[int, list[float]] = {}
    pos = 0
    for w in words:
        n = _norm(w["text"])
        if not n:
            continue
        idx = stream.find(n, pos)
        if idx < 0:
            # Unmatched (TTS normalised it differently): give it to the current segment.
            idx = min(pos, len(owner) - 1)
        else:
            pos = idx + len(n)
        seg = owner[idx] if owner else 0
        t = timing.setdefault(seg, [w["startMs"], w["endMs"]])
        t[0], t[1] = min(t[0], w["startMs"]), max(t[1], w["endMs"])

    return [
        {"text": segs[i][0], "startMs": timing[i][0], "endMs": timing[i][1]}
        for i in sorted(timing)
    ]
