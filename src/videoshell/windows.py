"""ConPTY bridge. Console input travels only to the child."""
import base64
import ctypes
import os
import select
import shutil
import subprocess
import sys
from pathlib import Path


def shell_name():
    # A pip launcher may sit between python.exe and the interactive shell.
    script = """
    $id = %d
    for ($i=0; $i -lt 4; $i++) {
      $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
      if (!$p) {break}
      if ($p.Name -in 'pwsh.exe','powershell.exe','cmd.exe') {$p.Name; break}
      $id = $p.ParentProcessId
    }
    """ % os.getppid()
    name = subprocess.run(["powershell.exe", "-NoProfile", "-Command", script],
                          capture_output=True, text=True).stdout.strip().lower()
    if name == "cmd.exe":
        raise ValueError("Start VideoShell from PowerShell")
    return name if name in ("pwsh.exe", "powershell.exe") else "powershell.exe"


def spawn(shell, key, env, size):
    from winpty import Backend, PtyProcess

    script = Path(__file__).with_name("windows.ps1").read_text().replace("@KEY@", "$script:vsKey")
    script = "$script:vsKey=$env:VS_KEY; Remove-Item Env:VS_KEY\n" + script
    env = dict(env, VS_KEY=key)
    encoded = base64.b64encode(script.encode("utf-16le")).decode()
    return PtyProcess.spawn([shell, "-NoLogo", "-NoExit", "-EncodedCommand", encoded],
                            dimensions=(size[1], size[0]), env=env, backend=Backend.ConPTY)


def windows(argv, env, capture, size):
    import msvcrt
    from ctypes import byref, c_ulong, c_void_p, create_unicode_buffer

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    handles = [c_void_p(msvcrt.get_osfhandle(i)) for i in (0, 1)]
    modes = [c_ulong(), c_ulong()]
    for h, mode in zip(handles, modes):
        if not api.GetConsoleMode(h, byref(mode)):
            raise ctypes.WinError(ctypes.get_last_error())
    child = spawn(*argv, env, size)
    try:
        # VT input with line editing, echo and Ctrl-C processing disabled.
        for h, flags in zip(handles, [(modes[0].value & ~7) | 512, modes[1].value | 4]):
            if not api.SetConsoleMode(h, flags):
                raise ctypes.WinError(ctypes.get_last_error())
        buf, count = create_unicode_buffer(1024), c_ulong()
        while True:
            if select.select([child.fileobj], [], [], .01)[0]:
                try:
                    data = child.read(65536)
                except EOFError:
                    break
                sys.stdout.buffer.write(capture.feed(data.encode()))
                sys.stdout.buffer.flush()
            if msvcrt.kbhit():
                if not api.ReadConsoleW(handles[0], buf, 1024, byref(count), None):
                    raise ctypes.WinError(ctypes.get_last_error())
                child.write(buf[:count.value])
            new = shutil.get_terminal_size()
            if new != size:
                size = new
                child.setwinsize(size.lines, size.columns)
                capture.emit("resize", cols=size.columns, rows=size.lines)
    finally:
        for h, mode in zip(handles, modes):
            api.SetConsoleMode(h, mode)
        child.close(force=True)

