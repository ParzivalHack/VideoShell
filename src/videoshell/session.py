"""Output-only capture. Never pass terminal input to Capture."""
import base64
import json
import os
import platform
import re
import secrets
import subprocess
import time
from pathlib import Path


def directory():
    return Path(os.environ.get("VIDEOSHELL_HOME", Path.home() / ".videoshell"))


def linux_distribution():
    if hasattr(platform, "freedesktop_os_release"):
        try:
            return platform.freedesktop_os_release().get("ID", "").lower()
        except OSError:
            return ""
    # Python 3.9 lacks freedesktop_os_release. Only the ID field is needed.
    for path in (Path("/etc/os-release"), Path("/usr/lib/os-release")):
        try:
            for line in path.read_text(encoding="utf8", errors="replace").splitlines():
                if line.startswith("ID="):
                    return line[3:].strip().strip("\"'").lower()
        except OSError:
            continue
    return ""


def create():
    root = directory()
    root.mkdir(mode=0o777 if os.name == "nt" else 0o700, parents=True, exist_ok=True)
    if root.is_symlink():
        raise ValueError("Refusing symbolic session directory")
    folder = root / (str(time.time_ns()) + "-" + secrets.token_hex(6))
    if os.name != "nt":
        folder.mkdir(mode=0o700)
    if os.name == "nt":
        # Set an inheritable private DACL before creating any files.
        script = """
        $ErrorActionPreference='Stop'
        $id=[Security.Principal.WindowsIdentity]::GetCurrent().User
        $acl=New-Object Security.AccessControl.DirectorySecurity
        $acl.SetOwner($id)
        $acl.SetAccessRuleProtection($true,$false)
        $acl.AddAccessRule([Security.AccessControl.FileSystemAccessRule]::new(
          $id,'FullControl','ContainerInherit,ObjectInherit','None','Allow'))
        $null=[IO.Directory]::CreateDirectory($env:VS_DIRECTORY,$acl)
        """
        subprocess.run(["powershell.exe", "-NoProfile", "-Command", script],
                       env=dict(os.environ, VS_DIRECTORY=str(folder.absolute())), check=True)
    path = folder / "session.jsonl"
    return os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600),
                     "w", encoding="utf8", buffering=1), path


class Capture:
    def __init__(self, file, nonce, shell, size):
        self.file = file
        self.prefix = b"\033]133;VS;" + nonce.encode() + b";"
        self.buffer = b""
        self.state = "wait"
        self.prompt = bytearray()
        self.start = time.monotonic_ns()
        distro = linux_distribution() if platform.system() == "Linux" else ""
        self.emit("header", version=1, shell=shell, os=platform.system(), distro=distro,
                  cols=size[0], rows=size[1])

    def emit(self, kind, data=None, **fields):
        if data is not None:
            fields["data"] = base64.b64encode(data).decode()
        t = (time.monotonic_ns() - self.start) // 1000
        print(json.dumps(dict(type=kind, t=t, **fields)), file=self.file)

    def raw(self, data):
        if self.state == "prompt":
            self.prompt.extend(data)
        elif self.state == "output" and data:
            self.emit("output", data)

    def marker(self, body):
        if body == b"A":
            self.prompt.clear()
            self.state = "prompt"
        elif body == b"B" and self.state == "prompt":
            self.state = "edit"
        elif body.startswith(b"C;") and self.state == "edit":
            try:
                cmd = base64.b64decode(body[2:], validate=True)
            except ValueError:
                return False
            self.state = "wait"
            if cmd.strip() and not re.fullmatch(
                rb"(?:videoshell(?:\.exe)?\s+stop|exit(?:\s+[+-]?\d+)?|logout)\s*;?",
                cmd.strip(), re.I if os.name == "nt" else 0
            ):
                self.emit("prompt", self.prompt)
                self.emit("command", cmd)
                self.state = "output"
        elif re.fullmatch(rb"D;-?\d+", body):
            if self.state == "output":
                self.emit("command_end", status=int(body[2:]))
            self.state = "wait"
        else:
            return False
        return True

    def feed(self, data, final=False):
        self.buffer += data
        shown = bytearray()
        while self.buffer:
            i = self.buffer.find(self.prefix)
            if i < 0:
                i = len(self.buffer)
                if not final:
                    for n in range(min(i, len(self.prefix)-1), 0, -1):
                        if self.buffer.endswith(self.prefix[:n]):
                            i -= n
                            break
            if i:
                part, self.buffer = self.buffer[:i], self.buffer[i:]
                shown.extend(part)
                self.raw(part)
            if not self.buffer.startswith(self.prefix):
                break
            end = self.buffer.find(b"\a")
            if end < 0 and not final:
                break
            if end >= 0 and self.marker(self.buffer[len(self.prefix):end]):
                self.buffer = self.buffer[end+1:]
            else:
                self.raw(self.buffer[:1])
                shown.extend(self.buffer[:1])
                self.buffer = self.buffer[1:]
        return bytes(shown)

