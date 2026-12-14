"""Synthetic fixtures only. No user scans. Run via the embedded Python."""

import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from common import RES, ROOT, cells, layout, title, write
from paper import font
from scan import images, ingest


def simulate(mode, dest, style=0, patch=None, skip="", bad="", wrong="", optional=True):
    dest.mkdir(exist_ok=True, parents=True)
    pages = layout(mode) if not patch else patch[1]
    forms = images(ROOT / "templates" / title(mode) / "逐字采集表.pdf" if not patch else patch[0])
    for (key, text), a in zip(pages.items(), forms):
        if not optional and int(key) in [7, 8, 14, 15]:
            continue
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        for c, x, y in cells(text):
            if c in skip:
                continue
            z = (int((x + 8) * a.shape[1] / 210), int((y + 8) * a.shape[0] / 297))
            face = font(c) or "SC"
            f = ImageFont.truetype(str(RES / (face + ".ttf")), 133 if style == 0 else 119)
            s = "林" if c in wrong else c
            x0, y0, x1, y1 = f.getbbox(s)
            d.text(
                (z[0] - (x0 + x1) / 2, z[1] - (y0 + y1) / 2),
                s,
                font=f,
                fill=24,
                stroke_width=style * 2,
            )
            if c in bad:
                d.rectangle((z[0] - 75, z[1] - 65, z[0] + 60, z[1] + 60), fill=0)
            if style:
                q = im.crop((z[0] - 84, z[1] - 84, z[0] + 84, z[1] + 84))
                q = q.transform(
                    q.size, Image.Transform.AFFINE, (1.09, 0.13, -18, 0.02, 1, -2), fillcolor=255
                )
                im.paste(q, (z[0] - 84, z[1] - 84))
        im.thumbnail((1850, 2600))
        if not patch and int(key) % 3 == 2:
            a = np.asarray(im)
            h, w = a.shape
            M = cv.getPerspectiveTransform(
                np.float32([[0, 0], [w, 0], [0, h], [w, h]]),
                np.float32([[115, 78], [w - 52, 27], [28, h - 116], [w - 124, h - 52]]),
            )
            im = Image.fromarray(cv.warpPerspective(a, M, (w, h), borderValue=242))
        im = im.rotate(int(key) % 4 * 90, expand=True)
        im.save(dest / ("%02d.jpg" % int(key)), quality=93)


if __name__ == "__main__":
    p = Path(sys.argv[1])
    if p.exists():
        raise SystemExit("Use a new output directory.")
    for t, k in enumerate(["compact", "standard"]):
        simulate(k, p / k, t)
        d = p / k
        (d / "samples").mkdir()
        state = dict(mode=k, samples={}, seen=[], issues={}, patches={})
        print(ingest(d, state, sorted(d.glob("*.jpg"))))
        print(k, len(state["samples"]), list(state["issues"])[:30], flush=True)
        write(d / "state.json", state)
