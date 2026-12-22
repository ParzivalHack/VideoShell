"""Bound terminal control strings and isolate malformed sequences from text."""
import codecs
import unicodedata
import warnings

from wcwidth import wcwidth


class TerminalStream:
    def __init__(self, screen):
        import pyte
        self.screen = screen
        self.parser = pyte.Stream(screen)
        self.decoder = codecs.getincrementaldecoder("utf8")("replace")
        self.state = ""
        self.pending = ""
        self.escaped = False
        self.conpty = False
        self.await_position = False
        self.row_offset = 0

    def dispatch(self, value):
        if self.conpty and getattr(self.screen, "primary", None) is None:
            # ConPTY echoes the cursor position after DSR. The original
            # window can include startup rows that were never recorded.
            if value == "\x1b[6n":
                self.await_position = True
                return
            if value.startswith("\x1b[") and value.endswith("H"):
                coords = value[2:-1].split(";")
                if len(coords) == 2 and all(x.isdecimal() for x in coords):
                    row, col = map(int, coords)
                    if self.await_position and col == self.screen.cursor.x + 1:
                        self.row_offset = row - self.screen.cursor.y - 1
                    value = f"\x1b[{max(1,row-self.row_offset)};{col}H"
            if value in ("\x1b[2J", "\x1b[H", "\x1bc"):
                self.row_offset = 0
            self.await_position = False
        try:
            self.parser.feed(value)
        except (ValueError, TypeError, LookupError, OverflowError, AssertionError,
                UnboundLocalError, AttributeError):
            import pyte
            warnings.warn("Malformed terminal sequence ignored. Replay may differ.")
            self.parser = pyte.Stream(self.screen)

    def feed(self, data, final=False):
        text = self.decoder.decode(data, final)
        if "\ufffd" in text:
            warnings.warn("Invalid UTF-8 or replacement character in terminal output")
        plain = []
        for c in text:
            if self.state == "string":
                if c in "\x07\x18\x1a\x9c" or (self.escaped and c == "\\"):
                    self.state = ""
                elif c in "\r\n":
                    warnings.warn("Unterminated control string ignored")
                    self.state = ""
                    self.dispatch(c)
                self.escaped = c == "\x1b"
                continue
            if c in "\x1b\x9b\x9d\x90\x98\x9e\x9f":
                if plain:
                    self.dispatch("".join(plain))
                    plain.clear()
                self.state = "esc"
                if c == "\x1b":
                    continue
                c = chr(ord(c)-64)
            if self.state == "esc":
                if c in "]PX^_":
                    if c != "]":
                        warnings.warn("Unsupported terminal graphics or control string ignored")
                    self.state = "string"
                    self.escaped = False
                elif c == "[":
                    self.state = "csi"
                    self.pending = ""
                elif c in "()#%":
                    self.pending = "\x1b" + c
                    self.state = "charset"
                else:
                    self.dispatch("\x1b" + c)
                    self.state = ""
                continue
            if self.state == "charset":
                self.dispatch(self.pending + c)
                self.state = ""
                continue
            if self.state == "csi":
                if "@" <= c <= "~":
                    params = self.pending
                    if params.startswith("?"):
                        params = params[1:]
                    if len(self.pending) <= 256 and all(ch in "0123456789;" for ch in params):
                        self.dispatch("\x1b[" + self.pending + c)
                    else:
                        warnings.warn("Unsupported or oversized terminal sequence ignored")
                    self.state = ""
                elif " " <= c <= "?":
                    if len(self.pending) <= 256:
                        self.pending += c
                else:
                    self.state = ""
                    warnings.warn("Malformed terminal sequence ignored")
                continue
            if c in "\r\n\t\b\x07\v\f\x0e\x0f":
                plain.append(c)
            elif wcwidth(c) > 0 or unicodedata.combining(c):
                plain.append(c)
            elif ord(c) >= 128:
                warnings.warn("Unsupported nonprinting character ignored. Replay may differ.")
        if plain:
            self.dispatch("".join(plain))
        if final and self.state:
            warnings.warn("Incomplete terminal sequence at end of session")

