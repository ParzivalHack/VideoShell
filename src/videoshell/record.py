import errno
import os
import secrets
import shutil
import sys
from pathlib import Path

from .session import Capture, create

HERE = Path(__file__).parent


def unix(argv, env, capture, size):
    import fcntl
    import pty
    import select
    import struct
    import termios
    import tty

    def resize(fd, dimensions):
        cols, rows = dimensions
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    saved = termios.tcgetattr(0)
    pid, master = pty.fork()
    if not pid:
        try:
            termios.tcsetattr(0, termios.TCSANOW, saved)
            resize(0, size)
            os.execvpe(argv[0], argv, env)
        finally:
            os._exit(127)
    try:
        tty.setraw(0)
        while True:
            new = shutil.get_terminal_size()
            if new != size:
                size = new
                resize(master, size)
                capture.emit("resize", cols=size.columns, rows=size.lines)
            ready, _, _ = select.select([master, 0], [], [], .08)
            if master in ready:
                try:
                    data = os.read(master, 65536)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        break
                    raise
                if not data:
                    break
                sys.stdout.buffer.write(capture.feed(data))
                sys.stdout.buffer.flush()
            if 0 in ready:
                data = os.read(0, 65536)
                if not data:
                    break
                while data:
                    data = data[os.write(master, data):]
    finally:
        termios.tcsetattr(0, termios.TCSADRAIN, saved)
        os.close(master)
        os.waitpid(pid, 0)


def record():
    if os.getenv("VIDEOSHELL_ACTIVE"):
        raise ValueError("Already recording. Run videoshell stop.")
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Start in an interactive terminal")
    env = dict(os.environ, VIDEOSHELL_ACTIVE="1")
    key = secrets.token_hex(24)
    shell = os.environ.get("SHELL", "/bin/bash")
    bridge = unix
    if os.name == "nt":
        from .windows import shell_name, windows
        shell, bridge = shell_name(), windows
    size = shutil.get_terminal_size()
    file, path = create()
    with file:
        hook = path.with_name("hook")
        if os.name == "nt":
            argv = [shell, key]
        elif Path(shell).name == "bash":
            hook.write_text((HERE / "bash.rc").read_text().replace("@KEY@", key),
                            encoding="utf8")
            argv = [shell, "--rcfile", str(hook), "-i"]
        elif Path(shell).name == "zsh":
            hook = path.with_name(".zshrc")
            hook.write_text((HERE / "zsh.rc").read_text().replace("@KEY@", key),
                            encoding="utf8")
            shutil.copyfile(HERE / "zsh.env", path.with_name(".zshenv"))
            env.update(VS_REAL_ZDOT=env.get("ZDOTDIR", ""),
                       VS_HAD_ZDOT="yes" if "ZDOTDIR" in env else "",
                       ZDOTDIR=str(path.parent.absolute()))
            argv = [shell, "-i"]
        else:
            raise ValueError("Unsupported shell")
        cap = Capture(file, key, shell, size)
        print("Recording. Run videoshell stop to finish.", flush=True)
        try:
            bridge(argv, env, cap, size)
        finally:
            cap.feed(b"", final=True)
            hook.unlink(missing_ok=True)
            path.with_name(".zshenv").unlink(missing_ok=True)
    return path

