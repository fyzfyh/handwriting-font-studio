"""Offline project format. All paths are local."""

import gzip
import hashlib
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "resources"


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def write(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_suffix(".new")
    t.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf8")
    os.replace(t, p)


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def paths():
    with gzip.open(RES / "strokes.json.gz", "rt", encoding="utf8") as f:
        return json.load(f)["strokes"]


SETS = read(RES / "sets.json")
H = SETS["han"]
S = SETS["symbols"]
ALL = H + S


def layout(mode):
    short = mode == "compact"
    text = SETS[mode]
    size = 100 if short else 90
    n = 3 if short else 6
    pages = {}
    for i in range(n + 2):
        t = (
            text[i * size : (i + 1) * size]
            if i < n
            else text[n * size + (i - n) * 90 : n * size + (i - n + 1) * 90]
        )
        pages[str((11 if short else 1) + i)] = t
    return pages


def cells(text):
    for i, c in enumerate(text):
        j, k = divmod(i, 10)
        yield c, 15.5 + 18.1 * k, (35.1 + j * 24.85 if len(text) == 100 else 40 + j * 26.7)


def bits(code):
    body = code.to_bytes(2, "big")
    import binascii

    return (
        "110101" + format(code, "016b") + format(binascii.crc_hqx(body, 0xFFFF) % 256, "08b") + "1"
    )


def title(mode):
    return "精简版" if mode == "compact" else "标准版"


def split(mode):
    return (270, 300) if mode == "compact" else (500, 540)


def location(p, ctx):
    return p / "versions" / ("%04d" % ctx["revision"])


def check_name(n):
    import re

    if (
        not re.fullmatch(r"[\w\u3400-\u9fff][\w\u3400-\u9fff ·\-]{0,23}", n)
        or n != n.strip()
        or re.match(r"^(CON|PRN|AUX|NUL|COM\d|LPT\d)$", n, re.I)
    ):
        raise ValueError("请用 1 至 24 个汉字、字母、数字等命名字体，避免路径符号和系统保留名。")
    return n
