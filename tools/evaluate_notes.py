"""Local, opt-in evaluation on independently labeled Han masks. No downloads or image output.

Input ZIP layout: any/path/<character>_<id>.png, dark ink on white. Each page
contains different Han. An accepted candidate passes if its label is on the
page and each normalized foreground covers >=96% of the other (2 px tolerance).
These are reconstructed pages, not measurements from full notebook scans.
"""

import argparse
import json
import random
import sys
from collections import defaultdict
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import ocr
from coverage_han import HAN
from scan import cv, np, tight


def read_index(stack, paths, excluded):
    index = defaultdict(list)
    for f in sorted(paths):
        archive = stack.enter_context(ZipFile(f))
        for info in archive.infolist():
            name = Path(info.filename).name
            if len(name) < 3 or name[0] not in HAN or name[1] != "_" or not name.endswith(".png"):
                continue
            ident = sha256(info.filename.encode()).hexdigest()
            if ident not in excluded and info.file_size < 1_000_000:
                index[name[0]].append((archive, info, ident))
    for items in index.values():
        items.sort(key=lambda t: t[-1])
    return index


def agree(a, b):
    def normalized(mask):
        return cv.resize(tight(mask), (84, 84), interpolation=cv.INTER_AREA) > 111

    def within(x, y):
        return cv.dilate(np.uint8(y), np.ones((5, 5), np.uint8))[x].mean() >= 0.96

    left, right = normalized(a), normalized(b)
    return bool(within(left, right) and within(right, left))


def compose(index, rng, number):
    truth = {}
    page = np.full((930, 1120), 252, np.uint8)
    if number % 3:
        for y in range(35, 924, 86):
            cv.line(page, (10, y), (1110, y), 178, 1)
    if number % 3 == 2:
        for x in range(68, 1065, 82):
            cv.line(page, (x, 35), (x, 895), 185, 1)
    for j, c in enumerate(rng.sample(sorted(c for c in index if index[c]), 120)):
        items = index[c]
        while items:
            archive, info, _ = items.pop(rng.randrange(len(items)))
            original = cv.imdecode(np.frombuffer(archive.read(info), np.uint8), 0)
            if original is not None and original.min() < 128:
                ink = tight(255 - original)
                break
        else:
            raise ValueError("No nonblank reference left for a selected character")
        scale = rng.uniform(49, 67) / max(ink.shape)
        ink = cv.resize(ink, None, fx=scale, fy=scale, interpolation=cv.INTER_LINEAR)
        r, col = divmod(j, 12)
        x = 109 + 82 * col - ink.shape[1] // 2 + rng.randint(-5, 5)
        y = 78 + 86 * r - ink.shape[0] // 2 + rng.randint(-5, 5)
        dst = page[y : y + ink.shape[0], x : x + ink.shape[1]]
        np.minimum(dst, 255 - ink, out=dst)
        truth[c] = np.uint8(ink > 120) * 255
    return np.ascontiguousarray(np.rot90(page, number % 4)), truth


def evaluate(index, pages, seed):
    count = correct = reviewed = 0
    rng = random.Random(seed)
    for i in range(pages):
        page, truth = compose(index, rng, i)
        items, _ = ocr.extract(page)
        used = set()
        for c, tile, grade, _ in items:
            if grade != "A":
                reviewed += 1
                continue
            count += 1
            if c in truth and c not in used and agree(tile, truth[c]):
                correct += 1
                used.add(c)
        print(f"{i + 1}/{pages}: {correct}/{count}", file=sys.stderr, flush=True)
    return dict(
        pages=pages,
        input_glyphs=pages * 120,
        accepted=count,
        correct=correct,
        pending=reviewed,
        precision=correct / count if count else 0,
        seed=seed,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zips", type=Path, nargs="+")
    parser.add_argument("--exclude", type=Path, help="one SHA-256 of ZIP member name per line")
    parser.add_argument("--seed", type=int, default=121026)
    parser.add_argument("--pages", type=int, default=100)
    a = parser.parse_args()
    blacklist = set(a.exclude.read_text(encoding="ascii").splitlines()) if a.exclude else set()
    with ExitStack() as stack:
        records = read_index(stack, a.zips, blacklist)
        report = evaluate(records, a.pages, a.seed)
    print(json.dumps(report))
    if report["precision"] < 0.995:
        raise SystemExit(1)
