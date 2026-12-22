"""Original logo-free wallpaper studies. Draw once per theme, off the frame loop."""
from functools import lru_cache
from math import cos, sin, pi

from PIL import Image, ImageDraw, ImageFilter, ImageOps

SIZE = (960, 540)


def gradient(top, bottom):
    mask = Image.linear_gradient("L").resize(SIZE)
    return ImageOps.colorize(mask, top, bottom)


def layer(canvas, points, top, bottom, blur=0):
    mask = Image.new("L", SIZE)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    if blur:
        mask = mask.filter(ImageFilter.GaussianBlur(blur))
    canvas.paste(gradient(top, bottom), mask=mask)


def waves(canvas, bands, phase, blur):
    for i, (height, amplitude, high, low) in enumerate(bands):
        points = [(x, height + amplitude*sin(x/190 + phase + i*.27)
                   + 26*cos(x/97 + i*.48)) for x in range(-4, 967, 3)]
        layer(canvas, points + [(965, 550), (-5, 550)], high, low, blur)


def folds(canvas):
    # A lit edge on each curved sheet rolls into a shadow on the next.
    for i in range(7):
        points = []
        for x in range(-4, 966, 2):
            u = x/960
            y = (i*92 - 124 + 160*sin(4.5*u + i*.79)
                 + 42*cos(9*u - i*.48) + (u-.5)*140)
            points.append((x, y))
        for inset, top, bottom in [(0, "#75caff", "#2072ff"),
                                   (6, "#268bfe", "#1040c4"),
                                   (28, "#0b47c9", "#081e80"),
                                   (70, "#051c75", "#03113b")]:
            curve = [(x, y+inset*(1+.48*cos(x/120+i))) for x,y in points]
            layer(canvas, curve + [(965, 850), (-5, 850)], top, bottom, 3+inset//4)
    return canvas


@lru_cache(maxsize=6)
def desktop(name):
    if name == "debian":
        canvas = gradient("#11354d", "#316079")
        waves(canvas, [(36, 54, "#184859", "#19515c"),
                       (119, 86, "#206970", "#155259"),
                       (220, 92, "#176065", "#0c424e"),
                       (340, 75, "#15475b", "#092e42"),
                       (435, 92, "#10324d", "#081e34")], 3.2, 1)
    elif name == "ubuntu":
        canvas = gradient("#38134e", "#c83668")
        waves(canvas, [(65, 117, "#75298a", "#521661"),
                       (86, 115, "#9d3e99", "#57154c"),
                       (166, 160, "#6b2587", "#3f105d"),
                       (330, 151, "#b22a78", "#5a155e"),
                       (395, 161, "#ed6445", "#731657")], 3.7, 8)
    elif name == "windows":
        canvas = folds(gradient("#07132b", "#071632"))
    elif name == "macos":
        canvas = gradient("#141848", "#090e28")
        for cx, cy, rx, ry, light, dark in [
            (108, 386, 490, 493, "#516ac8", "#101644"),
            (110, 388, 435, 455, "#192262", "#393ca3"),
            (780, 80, 460, 419, "#353f9d", "#7d96ff"),
            (780, 56, 450, 410, "#111431", "#244fb0"),
            (1080, 715, 870, 424, "#bbc5ff", "#24308a"),
            (1070, 742, 862, 440, "#384fb8", "#0b1035")]:
            points = [(cx+rx*cos(a*pi/180), cy+ry*sin(a*pi/180)) for a in range(360)]
            layer(canvas, points, light, dark, 9)
    elif name == "kali":
        canvas = gradient("#182036", "#080e20")
        for x, color in [(80, "#233956"), (112, "#152942"), (190, "#101c32"),
                         (620, "#182c48"), (688, "#243f62"), (711, "#101931")]:
            layer(canvas, [(x, -1), (x+400, -1), (x-80, 541), (x-480, 541)],
                  color, "#0b1425", 1)
        for x in range(10, 1700, 45):
            ImageDraw.Draw(canvas, "RGBA").line((x, 0, x-480, 540), "#72baff15")
    else:
        canvas = gradient("#32363a", "#15191d")
        for x, gray in [(0, "#373d42"), (345, "#282f35"), (707, "#21282e")]:
            layer(canvas, [(x, 0), (x+435, 0), (x-79, 540), (x-514, 540)],
                  gray, "#16191e")
    return canvas.resize((1920, 1080), Image.Resampling.LANCZOS)

