# Subtitle Cleaner

A small, dependency-free Python tool for video creators who work with
auto-generated captions. It cleans, time-shifts, and converts **SRT** and
**WebVTT** subtitle files — the messy output you get from YouTube / TikTok /
speech-to-text auto-captions before you burn subtitles into a video or
upload them to a platform.

## What it fixes

- Strips HTML tags (`<i>`, `<b>`, …) and decodes entities (`&amp;` → `&`)
- Collapses repeated whitespace and drops empty cues
- Merges consecutive duplicate lines (auto-captions repeat the same line
  over and over)
- Repairs broken timing (cue ending before it starts) and trims overlaps
- Shifts all cues earlier/later by milliseconds (audio/video sync fix)
- Converts SRT ⇄ WebVTT based on the output file extension
- Renumbers SRT cues

## Install

Requires Python 3.10+. No third-party dependencies.

```bash
git clone https://github.com/<your-username>/subtitle-cleaner.git
cd subtitle-cleaner
pip install .
```

Or run it without installing:

```bash
PYTHONPATH=src python3 -m subtitle_cleaner.cli examples/sample.vtt -o sample.srt
```

## Usage

```bash
# Clean a file (writes captions.clean.srt next to the input)
subtitle-cleaner captions.srt

# Convert WebVTT auto-captions to SRT
subtitle-cleaner captions.vtt -o captions.srt

# Subtitles are 1.5 seconds late: shift everything earlier
subtitle-cleaner captions.srt --shift-ms -1500 -o captions.fixed.srt

# Keep duplicate lines instead of merging them
subtitle-cleaner captions.srt --no-dedupe
```

## Example

Input (`examples/sample.vtt`, typical auto-caption output):

```vtt
WEBVTT

00:01.000 --> 00:03.000
<i>Hello</i>   world &amp; friends

00:03.000 --> 00:04.000
Hello world & friends
```

Output (`subtitle-cleaner examples/sample.vtt -o sample.srt`):

```srt
1
00:00:01,000 --> 00:00:04,000
Hello world & friends
```

## Development

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- ASS/SSA input support
- Split over-long lines for vertical (9:16) video
- Batch mode for a folder of episode subtitles
- Optional spell-check pass with a user dictionary

## License

MIT — see [LICENSE](LICENSE).
