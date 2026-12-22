import unittest
from unittest.mock import patch

from videoshell.prompts import directory_label, styled_prompt
from videoshell.render import frames, mask
from videoshell.progress import windows_events


class PromptTests(unittest.TestCase):
    def test_theme_prompts(self):
        raw = b"\x1b[31mkali@kali\x1b[m:\x1b[34m~/Desktop\x1b[m$ "
        self.assertEqual(directory_label(raw), "~/Desktop")
        for theme, identity in (("macos", "user@MacBook-Pro"), ("arch", "[user@archlinux"),
                                ("ubuntu", "user@ubuntu"), ("debian", "user@debian"),
                                ("kali", "kali㉿kali"), ("windows", "PS ")):
            prompt = styled_prompt(theme, raw, False).decode()
            self.assertIn(identity, prompt)
            if theme != "kali":
                self.assertNotIn("kali", prompt)
            self.assertIn("Desktop", prompt)
            private = styled_prompt(theme, b"custom /secret\x1b[0m> ", True)
            self.assertIn(b"./Desktop", private)
            self.assertNotIn(b"secret", private)

    def test_path_copies(self):
        path = directory_label(b"PS C:\\Users\\Person Name\\private> ")
        self.assertEqual(path, r"C:\Users\Person Name\private")
        events = [dict(type="command", data=b"cd " + path.encode()),
                  dict(type="output", data=b"C:\\Users\\\x1b[34mPer"),
                  dict(type="output", data=b"son Name\\private\\file\x1b[m token")]
        import re
        mask(events, [re.compile("token")], [path])
        self.assertEqual(events[0]["data"], b"cd ./Desktop")
        self.assertEqual(events[1]["data"]+events[2]["data"],
                         b"./Desktop\x1b[34m\\file\x1b[m *****")

    def test_windows_repaint(self):
        raw = (b"\x1b[6n\x1b[4;1Hbefore\r\n"
               b"\x1b7\x1b[1;1H\x1b[0;93;46mreading\x1b8"
               b"\x1b7\x1b[1;1H\x1b[0mOLD COMMAND\x1b8after")
        events = [dict(type="header", cols=50, rows=12, os="Windows"),
                  dict(type="prompt", data=b"PS ./Desktop> ", t=0),
                  dict(type="command", data=b"echo hello", t=0)]
        events.extend(dict(type="output", data=bytes([b]), t=i*5000)
                      for i, b in enumerate(raw))
        with patch("videoshell.render.paint", side_effect=lambda s, **kw: s.display):
            screens = list(frames(events))
        self.assertTrue(any("reading" in s[0] for s in screens))
        self.assertFalse(any("OLD COMMAND" in "".join(s) for s in screens))
        self.assertEqual([row.rstrip() for row in screens[-1][:3]],
                         ["PS ./Desktop> echo hello", "before", "after"])

    def test_regular_cursor_save_is_preserved(self):
        events = [dict(type="output", data=b"\x1b7\x1b[3;1Htext\x1b8", t=0)]
        self.assertEqual(list(windows_events(events)), events)

