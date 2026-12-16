"""Deterministic ruled, grid and plain pages rendered only from public stroke data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

from functools import lru_cache
from common import RES, paths
from scan import cv, np
from style import render
from PIL import Image, ImageFont, ImageDraw


@lru_cache(1)
def strokes():
    return paths()


def sheet(text, paper="plain", seed=31, printed=False, rot=0, cols=14, writer=0, face=None):
    rng = np.random.default_rng(seed)
    side = 100
    width = 100 + side * cols
    height = 100 + (122 * ((len(text) + cols - 1) // cols))
    a = np.full((height, width), 250, np.uint8)
    if paper in ("ruled", "grid"):
        for y in range(50, height - 25, 122):
            cv.line(a, (28, y), (width - 28, y), 181, 2)
    if paper == "grid":
        for x in range(50, width - 25, side):
            cv.line(a, (x, 50), (x, height - 50), 192, 2)
    f = ImageFont.truetype(str(face or (RES / "SC.ttf")), 80)
    model = dict(
        scale=1,
        widthHeightPen=[139, 139, 8 + writer * 2],
        coef=[[139, 139, 8 + writer * 2]] + [[0, 0, 0]] * 6,
        bias=[[0, 0]] * 9,
        tilt=-0.025,
        lean=-0.04 + writer * 0.1,
        terminal=1,
        curve=1.08,
    )
    for i, c in enumerate(text):
        row, col = divmod(i, cols)
        x, y = col * side + 100, row * 122 + 110
        if printed or face:
            im = Image.new("L", (100, 100), 0)
            ImageDraw.Draw(im).text((50, 50), c, fill=255, font=f, anchor="mm")
            letter = np.asarray(im)
        else:
            letter = render(c, strokes(), model)
            letter = cv.resize(letter, (100, 100), interpolation=cv.INTER_AREA)
        if not printed:
            x, y = x + rng.integers(-5, 6), y + rng.integers(-6, 7)
            mat = cv.getRotationMatrix2D(
                (50, 50), float(rng.uniform(-4, 5)), float(rng.uniform(0.9, 1.08))
            )
            letter = cv.warpAffine(letter, mat, (100, 100))
        dest = a[y - 50 : y + 50, x - 50 : x + 50]
        np.minimum(dest, 250 - (letter.astype(float) * 0.87).astype("uint8"), out=dest)
    return np.ascontiguousarray(np.rot90(a, rot))


def save(path, a):
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    Image.fromarray(a).save(path)
