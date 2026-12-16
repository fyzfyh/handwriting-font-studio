"""Opt-in replay of the v1.2 character-level evaluation, using four user-provided ZIPs.

Po-Chuan Chen (2020), Traditional Chinese Handwriting Dataset.
AI . FREE Team development from STUST EECS_Chinese MNIST. CC BY-NC-SA 4.0.
https://github.com/AI-FREE-Team/Traditional-Chinese-Handwriting-Dataset
No downloads. No fonts are built. No images or sample identifiers are written.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate_notes import HAN, compose, evaluate, read_index

EXPECTED = (
    "85058afed57615af0f0739b0b57137fb3249628e5081fed3f651af3ee1282f28",
    "f96ec438532aef71db051421473377ab563ef645c83c1b0b5183844461fa1c5d",
    "0a3a76136c8f879066d008f8119f329aa6d78f17ef8599d48a0f43ffb69ccab0",
    "1679bcad268525ccbc9b04c89ad577dcad0fa7cfd2dad026e8e86c2f6ddaad48",
)


def excluded(files):
    # Replay two pilot draws, which sampled with replacement. Advance the
    # exact same RNG past each scale and pair of offsets.
    used = set()
    for group, pages, seed in ((files[:2], 15, 5329), (files[2:], 55, 1231)):
        names = defaultdict(list)
        for path in group:
            with ZipFile(path) as z:
                for key in z.namelist():
                    c = Path(key).name[0]
                    if c in HAN:
                        names[c].append(key)
        rng = random.Random(seed)
        alphabet = sorted(names)
        for _ in range(pages):
            for c in rng.sample(alphabet, 120):
                used.add(sha256(rng.choice(names[c]).encode()).hexdigest())
                rng.uniform(49, 67)
                rng.randint(-5, 5)
                rng.randint(-5, 5)

    # A subsequent development run sampled without replacement.
    with ExitStack() as stack:
        index = read_index(stack, files, used)
        before = {t[2] for group in index.values() for t in group}
        rng = random.Random(121026)
        for i in range(105):
            compose(index, rng, i)
        used.update(before - {t[2] for group in index.values() for t in group})
    digest = sha256("\n".join(sorted(used)).encode("ascii")).hexdigest()
    if digest != "f1c2c59186b24d6025c2ad8e2e6754ac852c004740252717edcf55735486bd31":
        raise ValueError("The evaluation split has changed")
    return used


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder", type=Path, help="Local directory with the four original ZIPs")
    ap.add_argument("--check-split", action="store_true", help="Check the split only")
    a = ap.parse_args()
    files = [a.folder / f"cleaned_data(50_50)-20200420T071507Z-00{i}.zip" for i in range(1, 5)]
    for file, digest in zip(files, EXPECTED):
        if sha256(file.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected data digest: {file.name}")
    reserved = excluded(files)
    print(f"Excluded {len(reserved)} earlier images", file=sys.stderr, flush=True)
    if not a.check_split:
        with ExitStack() as stack:
            report = evaluate(read_index(stack, files, reserved), 105, 507131)
        print(json.dumps(report), flush=True)
        if report["precision"] < 0.995:
            raise SystemExit(1)
