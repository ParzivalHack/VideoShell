import importlib.util
import unittest
from types import SimpleNamespace as NS
from videoshell.render import paint, terminal


class RenderTests(unittest.TestCase):
    def test_paint(self):
        line = {i: NS(data=c, fg="green", bg="default", reverse=False,
                      bold=False, italics=False, underscore=False, strikethrough=False)
                for i, c in enumerate("$ printf 'hello'")}
        screen = NS(columns=80, lines=24, buffer=[line]+[{}]*23,
                    cursor=NS(hidden=False, x=16, y=0))
        a = paint(screen, title="VideoShell")
        self.assertEqual(a.size, (1920, 1080))
        self.assertEqual(a.tobytes(), paint(screen, title="VideoShell").tobytes())
        from PIL import ImageChops
        clean = paint(screen, title="VideoShell", watermark=False)
        diff = ImageChops.difference(a, clean).getbbox()
        self.assertIsNotNone(diff)
        self.assertGreater(diff[1], 1030)
        self.assertEqual(a.tobytes(), paint(screen, title="VideoShell", watermark=True).tobytes())

    @unittest.skipUnless(importlib.util.find_spec("pyte"), "pyte unavailable")
    def test_emulator(self):
        screen, stream = terminal(40, 10)
        stream.feed(b"\x1b[31m000%\r100%")
        self.assertEqual(screen.buffer[0][0].fg, "red")
        stream.feed(b"\x1b[?1049hvim")
        self.assertTrue(screen.display[0].startswith("vim"))
        stream.feed(b"\x1b[?1049l")
        self.assertTrue(screen.display[0].startswith("100%"))

