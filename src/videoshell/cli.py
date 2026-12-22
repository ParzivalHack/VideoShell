import argparse
import subprocess
from pathlib import Path

from .record import record
from .render import THEMES, render_session, validate
from .session import directory


def confirm_removal():
    questions = (
        "Are you sure you want to turn watermarking off for this video? (y/n)",
        "Are you super duper mega sure? (y/n)",
        "Pls bro, this is the only way for me to show VideoShell to other people "
        "and get new users, pleeeaase :') (y/n)",
    )
    for question in questions:
        while True:
            try:
                answer = input(question + " ").strip().lower()
            except EOFError:
                print()
                return False
            if answer in ("n", "no"):
                return False
            if answer in ("y", "yes"):
                break
            print("Please enter y or n.")
    return True


def main(args=None):
    parser = argparse.ArgumentParser(prog="videoshell", allow_abbrev=False)
    parser.add_argument("action", nargs="?", choices=("start", "stop"))
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--title")
    parser.add_argument("--title-color")
    parser.add_argument("--theme", choices=THEMES)
    parser.add_argument("--hide-path", action="store_true", default=None,
                        help="Show ./Desktop in place of the prompt directory")
    parser.add_argument("--speed", type=float)
    parser.add_argument("--max-idle", type=float)
    parser.add_argument("--redact", action="append")
    parser.add_argument("--watermark", choices=("on", "off"),
                        help="Show the VideoShell credit (default on). Off asks for confirmation.")
    ns = parser.parse_args(args)
    if bool(ns.action) == ns.generate:
        parser.error("Choose start, stop or --generate")
    options = {k: v for k, v in vars(ns).items()
               if k not in ("generate", "action", "output_dir") and v is not None}
    if not ns.generate and (options or ns.output_dir):
        parser.error("Video options require --generate")
    try:
        if ns.action == "stop":
            parser.error("Run videoshell stop inside the recording shell")
        if ns.action == "start":
            print(record())
            return
        validate(options.get("speed", 1), options.get("max_idle", 2),
                 ns.title_color, ns.redact or ())
        last = max(directory().glob("*/session.jsonl"), default=None)
        if last is None:
            parser.error("No recording found. Run videoshell start first.")
        output = (ns.output_dir or Path.cwd()) / ("videoshell-" + last.parent.name + ".mp4")
        options["watermark"] = ns.watermark != "off" or not confirm_removal()
        if ns.watermark == "off" and options["watermark"]:
            print("Keeping the watermark on for this video.")
        digest = render_session(last, output, **options)
        print(f"Session SHA-256  {digest}")
        print(output)
    except (ValueError, OSError, RuntimeError, ImportError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))

