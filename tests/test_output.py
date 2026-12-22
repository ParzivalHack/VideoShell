import random
import unittest
import warnings

from videoshell.render import COLORS, paint, terminal
from PIL import ImageColor
from videoshell.window import THEMES, default_theme, background


class OutputTests(unittest.TestCase):
    def test_theme_ansi_and_direct_rgb(self):
        screen, stream = terminal(100, 28)
        stream.feed(b"\x1b[41m \x1b[48;2;18;52;86m \x1b[0m")
        for theme in THEMES:
            _, x, y, cw, _, _ = background(100, 28, theme, "", None)
            image = paint(screen, theme)
            self.assertEqual(len(COLORS[theme]), 16)
            self.assertEqual(image.getpixel((x, y)), ImageColor.getrgb(COLORS[theme]["red"]))
            self.assertEqual(image.getpixel((x+cw, y)), (18, 52, 86))

    def test_kali_and_arch_layouts(self):
        kali, kx, ky, *_ = background(100, 28, "kali", "", None)
        arch, ax, ay, *_ = background(100, 28, "arch", "", None)
        titled, tx, ty, *_ = background(100, 28, "arch", "Replay", None)
        self.assertLess(ax, kx)
        self.assertEqual(tx, ax)
        self.assertEqual(ty-ay, THEMES["arch"].height)
        self.assertLess(ty, ky)
        # Kali's menu occupies the band immediately above its first row.
        self.assertGreater(len(kali.crop((kx, ky-41, kx+320, ky-13)).getcolors(65536)), 10)
        self.assertEqual(arch.getpixel((ax, ay)), titled.getpixel((tx, ty)))

    def test_themes(self):
        self.assertEqual(set(THEMES), {"macos", "windows", "debian", "ubuntu", "arch", "kali"})
        self.assertEqual(default_theme({"os": "Windows"}), "windows")
        self.assertEqual(default_theme({"os": "Linux"}), "debian")
        for distro in ("arch", "ubuntu", "kali"):
            self.assertEqual(default_theme({"os": "Linux", "distro": distro}), distro)
        for theme in THEMES:
            img, x, y, cw, ch, _ = background(120, 30, theme, "", None)
            self.assertLess(x + cw*120, 1920)
            self.assertLess(y + ch*30, 1030)
            self.assertGreater(len(img.crop((1440,1042,1890,1068)).getcolors(65536)), 40)

    def test_split_controls_and_unicode(self):
        screen, stream = terminal(100, 25)
        bad = (b"\x1b[1;2;3H\x1b[38;5;9999m\xff\x00"
               b"\x1b]8;;url\x1b\\link\x1b]8;;\x07"
               b"\x1bPqhidden\x1b\\\x1b[" + b"9"*5000 + b"m")
        tail = "a\u200bb e\u0301 ┌─┐ 日本語 🙂 x" + "\u0300"*300 + " END"
        with self.assertWarns(UserWarning):
            for b in bad + tail.encode():
                stream.feed(bytes([b]))
            paint(screen)
        visible = "".join(cell.data for row in screen.buffer.values() for cell in row.values())
        self.assertIn("linkab é", visible)
        self.assertIn("日本語", visible)
        self.assertNotIn("hidden", visible)
        self.assertIn(" END", visible)

    def test_binary_noise(self):
        rng = random.Random(102)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for _ in range(10):
                screen, stream = terminal(80, 24)
                stream.feed(rng.randbytes(4096))
                stream.feed(b"\x18\x1b[0m\r\nstill alive", final=True)
                self.assertEqual(paint(screen).size, (1920,1080))
                self.assertTrue(any("still alive" in line for line in screen.display))

    def test_invalid_erase_mode(self):
        screen, stream = terminal(80, 24)
        with self.assertWarns(UserWarning):
            stream.feed(b"before\x1b[?9999Jafter")
        self.assertIn("beforeafter", screen.display[0])

