import base64
import io
import json
import unittest

from videoshell.session import Capture


class CaptureTests(unittest.TestCase):
    def test_refuse_nested(self):
        import os
        from unittest.mock import patch
        from videoshell.record import record
        with patch.dict(os.environ, VIDEOSHELL_ACTIVE="1"):
            with self.assertRaisesRegex(ValueError, "Already recording"):
                record()

    def test_fragmented_markers_and_termination(self):
        def m(body):
            return b"\033]133;VS;key;" + body + b"\a"

        cmd = b"  printf 'a\nb'  "
        out = b"\x1b[31ma\r\nb\xff" + m(b"A").replace(b"key", b"fake")
        for ending in [b"videoshell stop", b"exit", b"exit 1", None]:
            stream = (b"videoshell start\r\nRecording" + m(b"A") + b"$ " + m(b"B")
                      + b"echoed" + m(b"C;" + base64.b64encode(cmd)) + out
                      + m(b"D;1") + m(b"A") + b"discard> " + m(b"B"))
            if ending:
                stream += ending + m(b"C;" + base64.b64encode(ending))
            stream += b"exit\r\n"
            f = io.StringIO()
            cap = Capture(f, "key", "bash", (80, 24))
            for byte in stream:
                cap.feed(bytes([byte]))
            events = list(map(json.loads, f.getvalue().splitlines()))
            self.assertEqual(b"".join(base64.b64decode(e["data"]) for e in events
                                      if "data" in e), b"$ " + cmd + out)
            self.assertEqual(events[-1]["status"], 1)

