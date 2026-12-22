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

    def dispatch(self, value):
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

