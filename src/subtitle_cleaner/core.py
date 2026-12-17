"""Core parsing / cleaning / rendering for SRT and WebVTT files.

Standard library only. Times are stored as integer milliseconds so that
shifting and overlap repair never accumulate floating-point error.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass

_TAG_RE = re.compile(r"<[^>]+>")
_SRT_TIME_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*"
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{1,3})"
)
_VTT_TIME_RE = re.compile(
    r"(?:(\d{1,2}):)?(\d{2}):(\d{2})\.(\d{1,3})\s*-->\s*"
    r"(?:(\d{1,2}):)?(\d{2}):(\d{2})\.(\d{1,3})"
)


@dataclass
class Cue:
    start_ms: int
    end_ms: int
    text: str


def _to_ms(hours: str | None, minutes: str, seconds: str, millis: str) -> int:
    return (
        int(hours or 0) * 3_600_000
        + int(minutes) * 60_000
        + int(seconds) * 1_000
        + int(millis.ljust(3, "0"))
    )


def _format_ms(ms: int, sep: str) -> str:
    ms = max(0, ms)
    hours, rem = divmod(ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}{sep}{millis:03d}"


def _blocks(text: str) -> list[list[str]]:
    text = text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
    return [b.split("\n") for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]


def parse_srt(text: str) -> list[Cue]:
    cues: list[Cue] = []
    for lines in _blocks(text):
        for i, line in enumerate(lines):
            m = _SRT_TIME_RE.search(line)
            if m:
                cues.append(
                    Cue(
                        _to_ms(m.group(1), m.group(2), m.group(3), m.group(4)),
                        _to_ms(m.group(5), m.group(6), m.group(7), m.group(8)),
                        "\n".join(lines[i + 1 :]).strip(),
                    )
                )
                break
    return cues


def parse_vtt(text: str) -> list[Cue]:
    cues: list[Cue] = []
    for lines in _blocks(text):
        if lines and lines[0].strip().upper().startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            # Header / metadata block; a cue never starts inside one.
            if not any("-->" in line for line in lines):
                continue
        for i, line in enumerate(lines):
            m = _VTT_TIME_RE.search(line)
            if m:
                cues.append(
                    Cue(
                        _to_ms(m.group(1), m.group(2), m.group(3), m.group(4)),
                        _to_ms(m.group(5), m.group(6), m.group(7), m.group(8)),
                        "\n".join(lines[i + 1 :]).strip(),
                    )
                )
                break
    return cues


def parse(text: str, fmt: str) -> list[Cue]:
    fmt = fmt.lower().lstrip(".")
    if fmt == "srt":
        return parse_srt(text)
    if fmt in ("vtt", "webvtt"):
        return parse_vtt(text)
    raise ValueError(f"unsupported subtitle format: {fmt!r} (expected srt or vtt)")


def clean_text(text: str) -> str:
    """Strip markup/entities and collapse whitespace, line by line."""
    cleaned_lines = []
    for line in text.splitlines():
        line = html.unescape(_TAG_RE.sub("", line))
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            cleaned_lines.append(line)
    return "\n".join(cleaned_lines)


def clean_cues(
    cues: list[Cue],
    *,
    shift_ms: int = 0,
    min_duration_ms: int = 400,
    dedupe: bool = True,
) -> list[Cue]:
    """Return cleaned cues: text cleaned, times shifted/repaired, sorted.

    - Empty cues are dropped.
    - Consecutive cues with identical text are merged (auto-caption exports
      repeat the same line many times).
    - A cue that ends at/before it starts is extended to ``min_duration_ms``.
    - Overlapping cues are trimmed so each ends when the next begins.
    """
    out: list[Cue] = []
    for cue in sorted(cues, key=lambda c: (c.start_ms, c.end_ms)):
        text = clean_text(cue.text)
        if not text:
            continue
        start = max(0, cue.start_ms + shift_ms)
        end = max(start + min_duration_ms, cue.end_ms + shift_ms)
        if dedupe and out and out[-1].text == text and start <= out[-1].end_ms + 1_000:
            out[-1].end_ms = max(out[-1].end_ms, end)
            continue
        out.append(Cue(start, end, text))
    for prev, nxt in zip(out, out[1:]):
        if prev.end_ms > nxt.start_ms:
            prev.end_ms = max(prev.start_ms + 1, nxt.start_ms)
    return out


def render_srt(cues: list[Cue]) -> str:
    parts = [
        f"{i}\n{_format_ms(c.start_ms, ',')} --> {_format_ms(c.end_ms, ',')}\n{c.text}"
        for i, c in enumerate(cues, 1)
    ]
    return "\n\n".join(parts) + ("\n" if parts else "")


def render_vtt(cues: list[Cue]) -> str:
    parts = [
        f"{_format_ms(c.start_ms, '.')} --> {_format_ms(c.end_ms, '.')}\n{c.text}"
        for c in cues
    ]
    return "WEBVTT\n\n" + "\n\n".join(parts) + ("\n" if parts else "")


def render(cues: list[Cue], fmt: str) -> str:
    fmt = fmt.lower().lstrip(".")
    if fmt == "srt":
        return render_srt(cues)
    if fmt in ("vtt", "webvtt"):
        return render_vtt(cues)
    raise ValueError(f"unsupported subtitle format: {fmt!r} (expected srt or vtt)")
