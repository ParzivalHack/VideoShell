"""Presentation-only prompt styles. Commands never come from prompt parsing."""
import re

_ANSI = re.compile(r"\x1b\].*?(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]", re.S)
_PATHS = (
    r"^PS (.+?)>+$",                         # PowerShell
    r"\)─\[(.+?)\]",                         # two-line Kali
    r"^[^:\n]+@[^:\n]+:(.*?)[$#]$",           # Bash
    r"^\[[^\s]+ (.+)\][$#]$",                # Arch
    r"^\S+@\S+ (.+) [%#]$",                  # macOS
    r"^([~/].*?)\s*[$#%>]$",
)


def directory_label(raw):
    text = _ANSI.sub("", raw.decode("utf8", "replace")).strip()
    for expr in _PATHS:
        match = re.search(expr, text)
        if match:
            return re.sub(r"[\x00-\x1f\x7f-\x9f]", "", match[1]).strip()
    return ""


def styled_prompt(theme, raw, hide_path):
    path = "./Desktop" if hide_path else directory_label(raw)
    if theme == "windows":
        text = f"PS {path}> "
    elif theme == "kali":
        suffix = f"─[\033[1;39m{path}\033[0;32m]" if path else ""
        text = ("\033[0;32m┌──(\033[1;34mkali㉿kali\033[0;32m)" + suffix
                + "\r\n└─\033[1;34m$\033[0m ")
    elif theme in ("macos", "arch"):
        if not hide_path:
            path = re.split(r"[/\\]", path.rstrip("/\\"))[-1] or path
        suffix = " " + path if path else ""
        text = (f"user@MacBook-Pro{suffix} % " if theme == "macos"
                else f"[user@archlinux{suffix}]$ ")
    elif theme == "ubuntu":
        text = f"\033[1;92muser@ubuntu\033[0m:\033[1;94m{path}\033[0m$ "
    else:
        text = f"user@debian:{path}$ "
    return text.encode("utf8")

