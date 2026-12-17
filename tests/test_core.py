import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from subtitle_cleaner.core import Cue, clean_cues, parse_srt, parse_vtt, render_srt, render_vtt

SRT = """1
00:00:01,000 --> 00:00:03,000
<i>Hello</i>   world &amp; friends

2
00:00:03,000 --> 00:00:04,000
Hello world & friends

3
00:00:05,500 --> 00:00:05,400
Broken timing
"""

VTT = """WEBVTT

NOTE this is a comment

00:01.000 --> 00:03.000
First line

00:04.000 --> 00:06.000 align:start
Second <b>line</b>
"""


class ParseTests(unittest.TestCase):
    def test_parse_srt(self):
        cues = parse_srt(SRT)
        self.assertEqual(len(cues), 3)
        self.assertEqual((cues[0].start_ms, cues[0].end_ms), (1000, 3000))

    def test_parse_vtt_skips_header_and_note(self):
        cues = parse_vtt(VTT)
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[1].start_ms, 4000)


class CleanTests(unittest.TestCase):
    def test_strips_tags_entities_and_merges_duplicates(self):
        cleaned = clean_cues(parse_srt(SRT))
        self.assertEqual(cleaned[0].text, "Hello world & friends")
        self.assertEqual(cleaned[0].end_ms, 4000)  # merged with cue 2
        self.assertEqual(len(cleaned), 2)

    def test_repairs_broken_timing(self):
        cleaned = clean_cues([Cue(5500, 5400, "x")])
        self.assertEqual(cleaned[0].end_ms, 5900)

    def test_shift_and_clamp_at_zero(self):
        cleaned = clean_cues([Cue(1000, 2000, "x")], shift_ms=-5000)
        self.assertEqual(cleaned[0].start_ms, 0)
        self.assertGreater(cleaned[0].end_ms, cleaned[0].start_ms)

    def test_overlap_trimmed(self):
        cleaned = clean_cues([Cue(0, 5000, "a"), Cue(3000, 6000, "b")])
        self.assertEqual(cleaned[0].end_ms, 3000)

    def test_empty_cues_dropped(self):
        self.assertEqual(clean_cues([Cue(0, 1000, "<i></i>")]), [])


class RenderTests(unittest.TestCase):
    def test_srt_round_trip(self):
        cues = clean_cues(parse_srt(SRT))
        self.assertEqual(parse_srt(render_srt(cues)), cues)

    def test_vtt_output_has_header(self):
        self.assertTrue(render_vtt([Cue(0, 1000, "hi")]).startswith("WEBVTT\n\n00:00:00.000"))


if __name__ == "__main__":
    unittest.main()
