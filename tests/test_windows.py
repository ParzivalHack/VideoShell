import io
import json
import os
import shutil
import threading
import time
import unittest
import importlib.util
import tempfile
from pathlib import Path
from base64 import b64decode

from videoshell.session import Capture
from videoshell.windows import spawn


@unittest.skipUnless(os.name == "nt", "ConPTY")
class PowerShellTests(unittest.TestCase):
    def test_interactive(self):
        for shell in ["powershell.exe", "pwsh.exe"]:
            if shutil.which(shell):
                with self.subTest(shell=shell):
                    self.exercise(shell)

    def exercise(self, shell):
        data = io.StringIO()
        cap = Capture(data, "example", shell, (100, 30))
        p = spawn(shell, "example", os.environ, (100, 30))
        ready = threading.Event()

        def drain():
            try:
                while True:
                    cap.feed(p.read(8192).encode())
                    if cap.state == "edit":
                        ready.set()
            except EOFError:
                pass

        thread = threading.Thread(target=drain, daemon=True)
        thread.start()
        commands = ["Set-Alias videoshell Write-Error",
                    "Write-Host green -ForegroundColor Green",
                    'foreach ($i in 1..3) { [Console]::Write("\u0060r[###] $i"); Start-Sleep -Milliseconds 120 }',
                    'if ($true) {\r"multiline"\r}', '1/0',
                    'python -c "import time;print(\'\\033[?1049h\\033[2J\\033[Hfull-screen\',flush=True);time.sleep(.4);print(\'\\033[?1049l\')"']
        try:
            for cmd in commands + ["videoshell stop"]:
                self.assertTrue(ready.wait(15), cmd)
                time.sleep(.15)
                ready.clear()
                p.write(cmd + "\r")
            thread.join(10)
            # PtyProcess.isalive marks the bridge closed before close can
            # release its sockets. Query the underlying process instead.
            self.assertFalse(p.pty.isalive())
        finally:
            p.close(force=True)
        rows = list(map(json.loads, data.getvalue().splitlines()))
        actual = [b64decode(e["data"]).decode() for e in rows if e["type"] == "command"]
        self.assertEqual(actual, [cmd.replace("\r", "\n") for cmd in commands])
        output = b"".join(b64decode(e["data"]) for e in rows if e["type"] == "output")
        for text in [b"green", b"###", b"multiline", b"full-screen", b"\033["]:
            self.assertIn(text, output)
        self.assertNotIn(b"videoshell stop", output)
        self.assertEqual(sum(e["type"] == "prompt" for e in rows), len(commands))
        self.assertTrue(any(e.get("status") for e in rows))
        if importlib.util.find_spec("pyte") and importlib.util.find_spec("imageio_ffmpeg"):
            from videoshell import render_session
            import imageio_ffmpeg
            with tempfile.TemporaryDirectory() as folder:
                session = Path(folder) / "live.jsonl"
                session.write_text(data.getvalue(), encoding="utf8")
                output = Path(folder) / "live.mp4"
                render_session(session, output, speed=8)
                reader = imageio_ffmpeg.read_frames(str(output))
                self.assertEqual(next(reader)["size"], (1920, 1080))
                self.assertGreater(sum(1 for _ in reader), 5)

