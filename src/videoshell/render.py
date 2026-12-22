"""Deterministic terminal playback and rasterization."""
import base64
import hashlib
import json
import math
import re
import subprocess
import tempfile
import warnings
from copy import deepcopy
from pathlib import Path
from .prompts import directory_label, styled_prompt
from .progress import windows_events
from .window import THEMES, background, default_theme, font
from .stream import TerminalStream
from PIL import ImageDraw, ImageColor
from wcwidth import wcwidth

FPS = 30
ANSI_NAMES = ("black red green brown blue magenta cyan white brightblack brightred "
              "brightgreen brightbrown brightblue brightmagenta brightcyan brightwhite").split()
PALETTES = {
    "windows": "0c0c0c c50f1f 13a10e c19c00 0037da 881798 3a96dd cccccc 767676 e74856 16c60c f9f1a5 3b78ff b4009e 61d6d6 f2f2f2",
    "arch": "242424 f62b5a 47b413 e3c401 24acd4 f2affd 13c299 e6e6e6 616161 ff4d51 35d450 e9e836 5dc5f8 feabf2 24dfc4 ffffff",
    "ubuntu": "2e3436 cc0000 4e9a06 c4a000 3465a4 75507b 06989a d3d7cf 555753 ef2929 8ae234 fce94f 729fcf ad7fa8 34e2e2 eeeeec",
    "debian": "171421 c01c28 26a269 a2734c 12488b a347ba 2aa1b3 d0cfcc 5e5c64 f66151 33d17a e9ad0c 2a7bde c061cb 33c7de ffffff",
    "macos": "000000 c23621 25bc24 adad27 492ee1 d338d3 33bbc8 cbcccd 818383 fc391f 31e722 eaec23 5833ff f935f8 14f0f0 e9ebeb",
    "kali": "23252e f14c4c 23d18b f5f543 3b8eea d670d6 29b8db e5e5e5 666666 f14c4c 23d18b f5f543 3b8eea d670d6 29b8db ffffff",
}
COLORS = {name: dict(zip(ANSI_NAMES, ("#" + color for color in values.split())))
          for name, values in PALETTES.items()}


def read_session(path):
    raw = Path(path).read_bytes()
    events = []
    lines = raw.splitlines(keepends=True)
    for i, line in enumerate(lines):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            if i == len(lines)-1 and not line.endswith(b"\n"):
                warnings.warn("Ignoring incomplete final event")
                break
            raise
        if "data" in event:
            event["data"] = base64.b64decode(event["data"], validate=True)
        events.append(event)
    if not events or events[0].get("version") != 1:
        raise ValueError("Invalid or unsupported session")
    return events, hashlib.sha256(raw).hexdigest()


def terminal(cols, rows):
    import pyte

    class Screen(pyte.Screen):
        primary = None

        def draw(self, data):
            # Bound pathological runs of combining marks before NFC shaping.
            import unicodedata
            for char in data:
                if unicodedata.combining(char):
                    x, y = self.cursor.x - 1, self.cursor.y
                    if x < 0:
                        x, y = self.columns-1, y-1
                    if y >= 0 and len(self.buffer[y][x].data) >= 32:
                        warnings.warn("Excessive combining marks omitted")
                        continue
                super().draw(char)

        def set_mode(self, *modes, **kwargs):
            if kwargs.get("private") and set(modes) & {47, 1047, 1049}:
                if self.primary is None:
                    old = self.__dict__
                    self.__dict__ = pyte.Screen(self.columns, self.lines).__dict__
                    self.primary = old
            super().set_mode(*modes, **kwargs)

        def reset_mode(self, *modes, **kwargs):
            if kwargs.get("private") and set(modes) & {47, 1047, 1049}:
                if self.primary is not None:
                    size = self.lines, self.columns
                    self.__dict__ = self.primary
                    self.resize(*size)
            super().reset_mode(*modes, **kwargs)

        def debug(self, *args, **kwargs):
            warnings.warn("Unsupported terminal sequence. Replay may differ.")

    screen = Screen(cols, rows)
    return screen, TerminalStream(screen)


def paint(screen, theme="debian", title="", title_color=None, redact=(), watermark=True):
    bg, fg = THEMES[theme].bg, THEMES[theme].fg
    base, x0, y0, cw, ch, size = background(
        screen.columns, screen.lines, theme, title, title_color, watermark)
    image = base.copy()
    draw = ImageDraw.Draw(image)
    if size < 11:
        warnings.warn("Large terminal. Some text may be illegible at 1080p.")

    def color(value, fallback):
        if value in COLORS[theme]:
            return COLORS[theme][value]
        return "#" + value if re.fullmatch("[a-fA-F0-9]{6}", value) else fallback

    for row in range(screen.lines):
        line = screen.buffer[row]
        y = y0 + round(row * ch)
        cells = [(x, c) for x, c in sorted(line.items()) if c.data]
        masked = set()
        if redact:
            text = "".join(line[i].data for i in range(screen.columns))
            for pattern in redact:
                for match in pattern.finditer(text):
                    masked.update(range(*match.span()))
        index = 0
        for col, c in cells:
            x = x0 + round(cw * col)
            width = max(1, round(wcwidth(c.data[0]) * cw))
            ink, paper = color(c.fg, fg), color(c.bg, bg)
            if c.reverse:
                ink, paper = paper, ink
            block = (x, y, x+width-1, y+max(1,ch)-1)
            if paper != bg:
                draw.rectangle(block, fill=paper)
            index = sum(len(line[j].data) for j in range(col)) if masked else 0
            if masked.intersection(range(index, index+len(c.data))):
                draw.rectangle(block, fill=fg)
            elif c.data == "㉿":
                # DejaVu Sans Mono lacks the double-width Korean KS symbol.
                r = min(width, ch) * .44
                cx, cy = x + width/2, y + ch/2
                draw.ellipse((cx-r, cy-r, cx+r, cy+r), outline=ink, width=max(1,size//14))
                for letter, dx, dy in (("K", -.28, -.16), ("S", .26, .16)):
                    draw.text((cx+dx*r, cy+dy*r), letter, font=font(max(1, int(r)), True),
                              fill=ink, anchor="mm")
            elif c.data != " ":
                face = font(size, c.bold, c.italics)
                if ord(c.data[0]) > 127 and bytes(face.getmask(c.data)) == bytes(face.getmask("\uffff")):
                    warnings.warn(f"Missing bundled glyph U+{ord(c.data[0]):04X}")
                draw.text((x, y), c.data, fill=ink, font=face)
            if c.underscore:
                draw.line((x, y+ch-2, x+width-1, y+ch-2), fill=ink)
            if c.strikethrough:
                draw.line((x, y+ch//2, x+width-1, y+ch//2), fill=ink)
    cursor = screen.cursor
    if not cursor.hidden:
        x = x0 + round(min(screen.columns-1, cursor.x)*cw)
        y = y0 + round(cursor.y*ch)
        if theme == "windows":
            draw.line((x, y, x, y+max(1,ch)-1), fill="#ffffff", width=2)
        else:
            draw.rectangle((x, y, x+max(1,cw)-1, y+max(1,ch)-1), outline=fg, width=2)
    return image


def frames(events, speed=1., max_idle=2., **style):
    head = events[0]
    screen, stream = terminal(head["cols"], head["rows"])
    stream.conpty = head.get("os") == "Windows"
    overlay = None
    previous = None
    clock = 0.
    emitted = 0

    def hold(seconds, minimum=0):
        nonlocal clock, emitted
        clock += seconds * FPS / speed
        count = max(minimum, round(clock)-emitted)
        if count:
            frame = paint(overlay if overlay is not None else screen, **style)
            emitted += count
            clock = max(clock, emitted)
            for _ in range(count):
                yield frame

    playback = windows_events(events[1:]) if stream.conpty else events[1:]
    for e in playback:
        kind = e["type"]
        if previous is not None and kind != "command":
            yield from hold(min(max_idle, max(0, e["t"]-previous)/1e6))
        previous = e["t"]
        if kind == "progress":
            overlay = deepcopy(screen)
            TerminalStream(overlay).feed(e["data"])
        elif kind == "progress_end":
            overlay = None
        elif kind == "resize":
            screen.resize(lines=e["rows"], columns=e["cols"])
        elif kind == "prompt":
            stream.feed(e["data"])
            yield from hold(.22, 1)
        elif kind == "command":
            command = e["data"].decode("utf8", "replace")
            if "\ufffd" in command:
                warnings.warn("Command may contain invalid UTF-8")
            for char in command:
                stream.feed(("\r\n" if char == "\n" else char).encode())
                yield from hold(.059)
            yield from hold(.16, 1)
            stream.feed(b"\r\n")
        elif kind == "output":
            # Stop before a scroll can erase unseen lines in a large PTY read.
            for chunk in re.findall(rb"[^\n]*\n|[^\n]+$", e["data"]):
                # Bound implicit wraps even for output with no line breaks.
                start = 0
                n = max(1, screen.columns // 2)
                while len(chunk) - start > screen.columns:
                    stream.feed(chunk[start:start+n])
                    start += n
                    if screen.cursor.y == screen.lines-1:
                        yield from hold(0, 1)
                chunk = chunk[start:]
                if screen.cursor.y == screen.lines-1 and chunk.endswith(b"\n"):
                    stream.feed(chunk[:-1])
                    yield from hold(0, 1)
                    stream.feed(b"\n")
                else:
                    stream.feed(chunk)
        elif kind != "command_end":
            warnings.warn(f"Unknown event {kind}")
    stream.feed(b"", final=True)
    yield from hold(1.25, 1)


def validate(speed, max_idle, title_color, redact):
    if not math.isfinite(speed) or speed <= 0:
        raise ValueError("--speed must be finite and positive")
    if not math.isfinite(max_idle) or max_idle < 0:
        raise ValueError("--max-idle must be finite and nonnegative")
    if title_color is not None and not (
        re.fullmatch(r"#[a-fA-F0-9]{6}", title_color)
        or title_color.lower() in ImageColor.colormap
    ):
        raise ValueError("--title-color requires #RRGGBB or a named color")
    try:
        return [re.compile(p) for p in redact]
    except re.error as exc:
        raise ValueError(f"Invalid --redact regex ({exc})") from exc


def mask(events, patterns, directories=()):
    # Match complete commands before animation and coalesce adjacent output
    # for matching, preserving the original byte offsets for playback.
    from itertools import groupby
    paths = sorted({p for p in directories if len(p) > 1 and
                    (p.startswith(("/", "~/", "\\\\")) or re.match(r"^[A-Za-z]:[\\/]", p))},
                   key=len, reverse=True)
    path_pattern = re.compile("|".join(map(re.escape, paths))) if paths else None
    for kind, group in groupby(events, key=lambda e: e["type"]):
        if kind not in {"command", "output", "prompt"}:
            continue
        parts = list(group)
        raw = b"".join(e["data"] for e in parts)
        text = raw.decode("utf8", "surrogateescape")
        visible = []
        positions = []
        for m in re.finditer(r"\x1b\[[0-?]*[ -/]*[@-~]|.", text, re.S):
            if len(m[0]) == 1:
                visible.append(m[0])
                positions.append(m.start())
        hidden = set()
        replacements = {}
        visible_text = "".join(visible)
        for pattern in patterns:
            for hit in pattern.finditer(visible_text):
                hidden.update(positions[hit.start():hit.end()])
        if path_pattern and kind != "prompt":
            for hit in path_pattern.finditer(visible_text):
                matched = positions[hit.start():hit.end()]
                hidden.update(matched)
                replacements[matched[0]] = b"./Desktop"
                for pos in matched[1:]:
                    replacements[pos] = b""
        if hidden:
            offset = 0
            chunks = iter(parts)
            part = next(chunks)
            end = len(part["data"])
            replacement = bytearray()
            for i, char in enumerate(text):
                encoded = char.encode("utf8", "surrogateescape")
                while offset >= end:
                    part["data"] = bytes(replacement)
                    replacement.clear()
                    part = next(chunks)
                    end += len(part["data"])
                if i in replacements:
                    replacement.extend(replacements[i])
                elif i in hidden and wcwidth(char) >= 0:
                    encoded_mask = b"*" * wcwidth(char)
                    replacement.extend(encoded_mask)
                else:
                    replacement.extend(encoded)
                offset += len(encoded)
            part["data"] = bytes(replacement)
            for tail in chunks:
                tail["data"] = b""


def render_session(session, output, *, title="", title_color=None, theme=None,
                   speed=1., max_idle=2., redact=(), watermark=True, hide_path=False):
    """Render a JSONL session to MP4 and return the input SHA-256."""
    patterns = validate(speed, max_idle, title_color, redact)
    events, digest = read_session(session)
    style_prompts = theme is not None or hide_path
    if theme is None:
        theme = default_theme(events[0])
    if theme not in THEMES:
        raise ValueError("Unknown theme")
    directories = set()
    if style_prompts:
        for event in events:
            if event["type"] == "prompt":
                if hide_path:
                    directories.add(directory_label(event["data"]))
                event["data"] = styled_prompt(theme, event["data"], hide_path)
    if patterns or directories:
        mask(events, patterns, directories)
    if not any(e["type"] == "command" for e in events):
        raise ValueError("No recorded commands. Check shell hook support.")
    import imageio_ffmpeg
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.resolve() == Path(session).resolve():
        raise ValueError("Video destination cannot be the session file")
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix=".mp4", delete=False) as f:
        temporary = Path(f.name)
    try:
        argv = [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080",
                "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(temporary)]
        with subprocess.Popen(argv, stdin=subprocess.PIPE) as encoder:
            for frame in frames(events, speed, max_idle, theme=theme, title=title,
                                title_color=title_color, redact=patterns, watermark=watermark):
                encoder.stdin.write(frame.tobytes())
        if encoder.returncode or not temporary.stat().st_size:
            raise RuntimeError("ffmpeg failed to encode video")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    return digest

