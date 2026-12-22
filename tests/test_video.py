import importlib.util
import tempfile
import unittest
from pathlib import Path

from videoshell import render_session
from videoshell.render import frames, read_session
from videoshell.session import Capture


@unittest.skipUnless(importlib.util.find_spec("pyte") and importlib.util.find_spec("imageio_ffmpeg"),
                     "requires pyte and imageio-ffmpeg")
class VideoTests(unittest.TestCase):
    def test_mp4(self):
        import imageio_ffmpeg
        with tempfile.TemporaryDirectory() as d:
            session = Path(d) / "test.jsonl"
            movie = Path(d) / "out.mp4"
            with session.open("w") as f:
                cap = Capture(f, "k", "bash", (80, 24))
                cap.emit("prompt", b"$ ")
                cap.emit("command", b"echo hello")
                cap.emit("output", b"\x1b[32mhello\r\n")
            events, digest = read_session(session)
            def pixels():
                return [frame.tobytes() for frame in frames(events, speed=12)]
            self.assertEqual(pixels(), pixels())
            self.assertEqual(render_session(session, movie, speed=12), digest)
            reader = imageio_ffmpeg.read_frames(str(movie))
            try:
                meta = next(reader)
                self.assertEqual(meta["size"], (1920, 1080))
                self.assertEqual(meta["fps"], 30)
                self.assertIn("h264", meta["codec"])
                self.assertEqual(len(next(reader)), 1920*1080*3)
            finally:
                reader.close()

