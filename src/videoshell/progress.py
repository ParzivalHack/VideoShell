"""Separate transient Windows PowerShell progress panes from their raw repaints."""
from bisect import bisect_right
from itertools import groupby
import re

# ConPTY emits a saved-cursor rectangle and later repaints those same rows
# from the original screen. That repaint contains stale PSReadLine echoes.
_PANE = re.compile(rb"\x1b7\x1b\[(\d+);1H\x1b\[0;93;46m")
_RECT = re.compile(rb"\x1b7\x1b\[(\d+);1H(?:[^\x1b\r\n]|\x1b\[[0-9;]*[Hm])*\x1b8")
_ROW = re.compile(rb"\x1b\[(\d+);1H")


def windows_events(events):
    for output, group in groupby(events, key=lambda e: e["type"] == "output"):
        if not output:
            yield from group
            continue
        chunks = list(group)
        if not any(b"\x1b" in e["data"] for e in chunks):
            yield from chunks
            continue
        data = b"".join(e["data"] for e in chunks)
        if not _PANE.search(data):
            yield from chunks
            continue
        ends = []
        end = 0
        for e in chunks:
            end += len(e["data"])
            ends.append(end)

        def original(start, stop):
            i = bisect_right(ends, start)
            while start < stop:
                base = ends[i-1] if i else 0
                until = min(stop, ends[i])
                yield dict(chunks[i], data=chunks[i]["data"][start-base:until-base])
                start = until
                i += 1

        start = 0
        for pane in _PANE.finditer(data):
            if pane.start() < start:
                continue
            rect = _RECT.match(data, pane.start())
            if not rect:
                continue
            restore = _RECT.match(data, rect.end())
            if (not restore or _PANE.match(data, rect.end())
                    or _ROW.findall(rect[0]) != _ROW.findall(restore[0])):
                continue
            yield from original(start, pane.start())
            yield dict(type="progress", data=rect[0], t=chunks[bisect_right(ends, pane.start())]["t"])
            yield dict(type="progress_end", t=chunks[bisect_right(ends, restore.start())]["t"])
            start = restore.end()
        yield from original(start, len(data))

