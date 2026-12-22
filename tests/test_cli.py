import contextlib
import io
import unittest
from pathlib import Path
from unittest.mock import patch
from videoshell.cli import main
from videoshell.render import mask, validate


class CliTests(unittest.TestCase):
    def test_watermark_confirmation(self):
        cases = [
            ([], [], True),
            (["--watermark", "on"], [], True),
            (["--watermark", "off"], ["n"], True),
            (["--watermark", "off"], ["yes", "NO"], True),
            (["--watermark", "off"], ["y", "y", "n"], True),
            (["--watermark", "off"], ["y", EOFError()], True),
            (["--watermark", "off"], ["Y", " yes ", "y"], False),
            (["--watermark", "off"], ["?", "y", "y", "yes"], False),
        ]
        for flags, replies, expected in cases:
            with self.subTest(replies=replies), patch("videoshell.cli.directory") as root, \
                    patch("videoshell.cli.render_session") as render, \
                    patch("builtins.input", side_effect=replies) as ask, \
                    contextlib.redirect_stdout(io.StringIO()):
                root.return_value.glob.return_value = [Path("123/session.jsonl")]
                main(["--generate", *flags])
                self.assertEqual(ask.call_count, len(replies))
                render.assert_called_once()
                self.assertIs(render.call_args.kwargs["watermark"], expected)

    def test_invalid(self):
        for flag, value in [("--watermark", "maybe"), ("--speed", "nan"), ("--speed", "0"), ("--max-idle", "-2"),
                            ("--theme", "fake"), ("--title-color", "#hhhhhh"), ("--redact", "[")]:
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()) as err:
                main(["--generate", flag, value])
            self.assertIn(flag, err.getvalue())

    def test_mask(self):
        events = [dict(type="command", data=b"echo secret"),
                  dict(type="output", data=b"se\x1b[31mc"), dict(type="output", data=b"ret")]
        mask(events, validate(1, 0, "red", ["secret"]))
        self.assertEqual(b"".join(e["data"] for e in events), b"echo ********\x1b[31m****")

