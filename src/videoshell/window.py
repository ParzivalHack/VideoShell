"""Window geometry and cached desktop artwork for the 1080p renderer."""
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .desktop import desktop

WATERMARK = "Generated with: github.com/ParzivalHack/VideoShell"


class Theme(NamedTuple):
    bg: str
    bar: str
    fg: str
    accent: str
    radius: int
    height: int


THEMES = {
    "macos": Theme("#1d1d1d", "#39393d", "#f2f2f2", "#acb4c6", 24, 53),
    "debian": Theme("#171421", "#303030", "#d0cfcc", "#3584e4", 14, 54),
    "windows": Theme("#0c0c0c", "#202020", "#cccccc", "#4393ed", 12, 52),
    "kali": Theme("#20232d", "#242730", "#e7e9ef", "#367bf0", 6, 74),
    "ubuntu": Theme("#300a24", "#303030", "#eeeeec", "#e95420", 18, 57),
    "arch": Theme("#002b36", "#285577", "#839496", "#4c7899", 0, 34),
}


def default_theme(header):
    if header["os"] == "Windows":
        return "windows"
    if header["os"] == "Darwin":
        return "macos"
    distro = header.get("distro")
    return distro if distro in ("kali", "ubuntu", "arch") else "debian"


@lru_cache(maxsize=64)
def font(size, bold=False, italic=False):
    style = ("Bold" if bold else "") + ("Oblique" if italic else "")
    name = "DejaVuSansMono" + ("-" + style if style else "") + ".ttf"
    return ImageFont.truetype(str(Path(__file__).with_name(name)), size,
                              layout_engine=ImageFont.Layout.BASIC)


def kali_chrome(draw, box):
    """Xfce decorations above QTerminal's separate application menu."""
    t = THEMES["kali"]
    left, top, right, bottom = box
    y = top + 19
    draw.rounded_rectangle(box, t.radius, fill=t.bar, outline="#484e5e")
    draw.rectangle((left+1, top+38, right-1, top+73), fill="#30333f")
    draw.rectangle((left+1, top+74, right-1, bottom-1), fill=t.bg)
    x = left + 21
    draw.rounded_rectangle((x-11, y-9, x+11, y+9), 3, fill="#131723", outline="#8792a9")
    draw.line((x-6, y-4, x-2, y, x-6, y+4), fill="#80baff", width=2)
    draw.line((x, y+4, x+6, y+4), fill=t.fg)
    for i in range(3):
        x = right - 21 - i*32
        draw.ellipse((x-11, y-11, x+11, y+11), fill=t.accent if i == 0 else "#424754")
        if i == 0:
            draw.line((x-4, y-4, x+4, y+4), fill="white", width=2)
            draw.line((x-4, y+4, x+4, y-4), fill="white", width=2)
        elif i == 1:
            draw.rectangle((x-4, y-4, x+4, y+4), outline=t.fg)
        else:
            draw.line((x-4, y+2, x+4, y+2), fill=t.fg, width=2)
    x = left + 14
    for label in ("File", "Actions", "Edit", "View", "Help"):
        draw.text((x, top+55), label, font=font(17), fill=t.fg, anchor="lm")
        x += round(font(17).getlength(label)) + 23
    draw.rectangle((right-13, top+74, right-1, bottom-1), fill="#292c36")
    draw.rounded_rectangle((right-10, top+78, right-4, bottom-5), 3, fill="#545967")
    return y


def chrome(draw, name, box, title, title_color):
    t = THEMES[name]
    left, top, right, bottom = box
    if name == "kali":
        y = kali_chrome(draw, box)
    elif name == "arch":
        # A tiled client has no application menu or floating window controls.
        draw.rectangle(box, fill=t.bg, outline=t.accent, width=3)
        if title:
            draw.rectangle((left+3, top+3, right-3, top+t.height), fill=t.bar)
        y = top + 17
    else:
        floating_chrome(draw, name, box)
        y = top + t.height // 2
    available = right-left-(712 if name == "windows" else 456 if name == "ubuntu" else 320)
    size = min(18 if name in ("kali", "arch") else 21,
               int(available / (.62*max(1, len(title)))))
    if size < 10 or "\n" in title or "\r" in title:
        raise ValueError("Title must fit on one line in the window")
    draw.text((960, y), title, font=font(size, True), fill=title_color or "#efefef", anchor="mm")


def floating_chrome(draw, name, box):
    t = THEMES[name]
    left, top, right, bottom = box
    y = top + t.height // 2
    base = top + t.height
    draw.rounded_rectangle(box, t.radius, fill=t.bar)
    draw.rounded_rectangle((left, base-t.radius, right, bottom), t.radius, fill=t.bg)
    draw.rectangle((left, base-t.radius, right, base), fill=t.bar)
    draw.line((left, base, right, base), fill="#ffffff1c")
    draw.rounded_rectangle(box, t.radius, outline="#ffffff36")
    if name == "macos":
        for i, color in enumerate(("#ff5f57", "#febc2e", "#28c840")):
            x = left + 27 + 27*i
            draw.ellipse((x-8, y-8, x+8, y+8), fill=color, outline="#00000032")
        return
    if name == "windows":
        # Active profile tab, tab close, new tab and profile dropdown.
        draw.rounded_rectangle((left+10, top+8, left+280, base+9), 10, fill=t.bg)
        draw.rectangle((left+10, base-6, left+280, base+9), fill=t.bg)
        x = left+36
        draw.rounded_rectangle((x-11, y-6, x+11, y+13), 3, fill="#225c99")
        draw.line((x-6, y-2, x-1, y+3, x-6, y+8), fill="white", width=2)
        draw.line((x, y+8, x+6, y+8), fill="white", width=2)
        draw.text((left+58, y+4), "PowerShell", font=font(17), fill="#eeeeee", anchor="lm")
        draw.text((left+258, y+4), "×", font=font(20), fill=t.fg, anchor="mm")
        draw.text((left+306, y+3), "+", font=font(24), fill=t.fg, anchor="mm")
        draw.line((left+332, y+1, left+337, y+6, left+342, y+1), fill=t.fg, width=2)
    else:
        # GNOME Terminal and Ptyxis expose different header actions.
        x = left + 30
        if name == "debian":
            draw.rounded_rectangle((x-18,y-16,x+18,y+16), 6, fill="#414141", outline="#555555")
            draw.rectangle((x-10,y-7,x+5,y+5), outline=t.fg, width=2)
        else:
            draw.line((x+24,y-2,x+29,y+3,x+34,y-2), fill=t.fg, width=2)
        draw.text((x+5 if name=="debian" else x, y+3), "+", font=font(22), fill=t.fg, anchor="mm")
        x = right - (80 if name=="debian" else 164)
        for dy in (-6,0,6):
            draw.line((x-8,y+dy,x+8,y+dy), fill=t.fg, width=2)
        if name == "debian":
            draw.ellipse((x-54,y-9,x-40,y+5), outline=t.fg, width=2)
            draw.line((x-42,y+3,x-36,y+9), fill=t.fg, width=2)
        else:
            draw.rounded_rectangle((x-53,y-10,x-33,y+10), 5, outline=t.fg, width=2)
            draw.text((x-43,y), "1", font=font(13), anchor="mm", fill=t.fg)
    gap = 59 if name == "windows" else 39
    x = right - 29
    if name != "windows":
        for i in range(1 if name=="debian" else 3):
            cx = x-i*gap
            draw.ellipse((cx-13,y-13,cx+13,y+13), fill="#ffffff1e")
    draw.line((x-5,y-5,x+5,y+5), fill=t.fg, width=2)
    draw.line((x-5,y+5,x+5,y-5), fill=t.fg, width=2)
    if name != "debian":
        x -= gap
        draw.rectangle((x-6,y-6,x+6,y+6), outline=t.fg)
        draw.line((x-gap-6,y+3,x-gap+6,y+3), fill=t.fg, width=2)


@lru_cache(maxsize=4)
def background(cols, rows, name, title, title_color, watermark=True):
    t = THEMES[name]
    # Fit the window to the recorded grid. Limit extra space on narrow and
    # ultrawide grids while keeping the first cell close to the window edge.
    size = max(1, min(44, int(1780 / (.602*cols)), int(890 / (1.19*rows))))
    cw = min(1780 / cols, round(size * .602))
    ch = min(890 / rows, round(size * 1.21))
    bar = 0 if name == "arch" and not title else t.height
    padx, pady = (14, 11) if name == "kali" else (24, 18)
    width = max(980, round(cols*cw)+2*padx+(13 if name == "kali" else 0))
    height = max(480, round(rows*ch)+2*pady+2+bar)
    if name == "arch":
        width, height = 1848, 992
    left = (1920-width)//2
    top = (1056-height)//2
    box = left, top, left+width, top+height
    image = desktop(name).copy()
    if name != "arch":
        shadow = Image.new("L", image.size)
        ImageDraw.Draw(shadow).rounded_rectangle((left, top+14, left+width, top+height+14),
                                                 t.radius, fill=155)
        image.paste((0, 0, 0), mask=shadow.filter(ImageFilter.GaussianBlur(23)))
    draw = ImageDraw.Draw(image, "RGBA")
    chrome(draw, name, box, title, title_color)
    if watermark:
        draw.text((1886, 1054), WATERMARK, font=font(15), fill="#ffffff82", anchor="rm")
    return image, left+padx, top+bar+pady, cw, ch, size

