import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from videoshell.render import read_session


@unittest.skipIf(os.name == "nt", "Unix PTY")
class UnixTests(unittest.TestCase):
    def test_interactive(self):
        import pty
        import select
        import signal
        import time

        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell), tempfile.TemporaryDirectory() as home:
                binary = shutil.which(shell)
                self.assertIsNotNone(binary)
                Path(home, "." + shell + "rc").write_text("PS1='demo> '\n")
                pid, fd = pty.fork()
                if not pid:
                    os.environ.update(HOME=home, SHELL=binary, TERM="xterm-256color")
                    os.environ.pop("ZDOTDIR", None)
                    os.execv(sys.executable, [sys.executable, "-m", "videoshell", "start"])
                try:
                    for command in [b"printf 'one\\ntwo\\n'", b"false", b"videoshell stop"]:
                        received = b""
                        deadline = time.monotonic() + 10
                        while b"demo> " not in received:
                            self.assertLess(time.monotonic(), deadline, received)
                            if select.select([fd], [], [], .1)[0]:
                                received += os.read(fd, 4096)
                        os.write(fd, command + b"\r")
                    for _ in range(100):
                        if os.waitpid(pid, os.WNOHANG)[0]:
                            pid = None
                            break
                        time.sleep(.05)
                    self.assertIsNone(pid)
                finally:
                    os.close(fd)
                    if pid:
                        os.kill(pid, signal.SIGKILL)
                        os.waitpid(pid, 0)
                path = next(Path(home).glob(".videoshell/*/session.jsonl"))
                self.assertEqual(path.stat().st_mode & 0o077, 0)
                events, _ = read_session(path)
                self.assertEqual([e["data"] for e in events if e["type"] == "command"],
                                 [b"printf 'one\\ntwo\\n'", b"false"])
                output = b"".join(e["data"] for e in events if e["type"] == "output")
                self.assertIn(b"one\r\ntwo\r\n", output)
                self.assertNotIn(b"videoshell", output)

