"""Online build step only. Cache release inputs verified against committed SHA-256 pins."""

import argparse
import concurrent.futures
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ("windows-x64", "macos-arm64", "macos-x64")


def models():
    for line in (ROOT / "licenses/ocr-models.txt").read_text(encoding="utf8").splitlines()[1:]:
        name, expected, repo, revision = line.split()
        if (name not in ("det.onnx", "rec.onnx") or not re.fullmatch("[0-9a-f]{64}", expected)
                or not re.fullmatch(r"PP-OCRv6_(small_det|medium_rec)_onnx", repo)
                or not re.fullmatch("[0-9a-f]{40}", revision)):
            raise ValueError(line)
        yield name, expected, f"https://huggingface.co/PaddlePaddle/{repo}/resolve/{revision}/inference.onnx"


def pins(target, cache):
    suffix = "" if target == "windows-x64" else "-" + target
    manifest = ROOT / "licenses" / f"components{suffix}.txt"
    for line in manifest.read_text(encoding="utf8").splitlines()[1:]:
        name, expected = line.split()
        if not re.fullmatch(r"[\w.+-]+", name) or not re.fullmatch("[0-9a-f]{64}", expected):
            raise ValueError(line)
        yield cache / ("wheels" if name.endswith(".whl") else "") / name, expected
    for name, sha, _ in models():
        yield cache / "ocr" / name, sha


def get(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": "handwriting-font-studio-build"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def url_for(name, sha):
    for filename, expected, url in models():
        if (name, sha) == (filename, expected):
            return url
    if name == "embed.zip":
        return "https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip"
    if name.endswith(".tar.gz"):
        release = name.split("+")[1].split("-")[0]
        return ("https://github.com/astral-sh/python-build-standalone/releases/download/"
                f"{release}/{urllib.parse.quote(name)}")
    package, version = name.split("-")[:2]
    meta = json.loads(get(f"https://pypi.org/pypi/{package}/{version}/json"))
    for item in meta["urls"]:
        if (item["filename"] == name and item["digests"]["sha256"] == sha
                and item["url"].startswith("https://files.pythonhosted.org/")):
            return item["url"]
    raise ValueError(f"PyPI metadata differs for {name}")


def fetch(pair):
    path, sha = pair
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha:
        return
    path.parent.mkdir(exist_ok=True, parents=True)
    for attempt in range(4):
        try:
            url = url_for(path.name, sha)
            if path.suffix == ".onnx" and attempt % 2:
                repo = url.split("/")[4]
                url = f"https://modelscope.cn/models/PaddlePaddle/{repo}/resolve/master/inference.onnx"
            data = get(url, 45 if attempt == 0 else 120)
            if hashlib.sha256(data).hexdigest() != sha:
                raise OSError(f"Checksum mismatch: {path.name}")
            break
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    temp = path.with_suffix(".partial")
    temp.write_bytes(data)
    temp.replace(path)
    print("Verified", path.name, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--target", choices=(*TARGETS, "all"), default="windows-x64")
    a = ap.parse_args()
    targets = TARGETS if a.target == "all" else [a.target]
    sources = set(pair for target in targets for pair in pins(target, a.cache))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(fetch, sorted(sources)))
    print(f"{len(sources)} build inputs verified.")
