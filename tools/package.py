"""Build an allowlisted Windows x64 release from pinned CPython and wheels."""

import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SKILL = "handwriting-font-studio"
PACKAGE = f"{SKILL}-v1.0.0-windows-x64"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def add(z, key, data):
    info = ZipInfo(key, date_time=(2026, 1, 1, 0, 0, 0))
    info.external_attr = 0o100644 << 16
    z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)


def workbuddy(files):
    header = """display_name: 个人手写字体工坊
display_name_en: Handwriting Font Studio
description_zh: 从采集表和扫描件生成个人字体，需预装本地离线引擎。
description_en: Create a personal font from handwriting sheets using the local studio engine.
version: "1.0.0"
author: Handwriting Font Studio
examples_zh:
  - 帮我制作一套属于自己的手写字体
  - 继续上次的手写字体采集项目
  - 我想为已有字体补写汉字
"""
    result = io.BytesIO()
    with ZipFile(result, "w") as archive:
        for file in ["SKILL.md", "scripts/studio.cmd", "references/commands.md"]:
            data = files[f"skills/{SKILL}/{file}"]
            if file == "SKILL.md":
                needle = f"name: {SKILL}\n"
                text = data.decode("utf-8-sig").replace("\r\n", "\n")
                if needle not in text:
                    raise ValueError("Unexpected skill identifier")
                data = text.replace(needle, needle + header, 1).encode()
            add(archive, f"{SKILL}/{file}", data)
    return result.getvalue()


def inputs(cache):
    files = {}
    for key in (ROOT / "tools/files.txt").read_text(encoding="utf8").splitlines():
        src = (ROOT / key).resolve()
        if not src.is_relative_to(ROOT) or ".." in Path(key).parts or Path(key).is_absolute():
            raise ValueError(key)
        files[key] = src.read_bytes()
    files["WorkBuddy技能导入.zip"] = workbuddy(files)
    for row in files["licenses/components.txt"].decode().splitlines()[1:]:
        name, expected = row.split()
        is_wheel = name.endswith(".whl")
        path = cache / "wheels" / name if is_wheel else cache / name
        if sha(path.read_bytes()) != expected:
            raise ValueError(f"Checksum mismatch: {name}")
        with ZipFile(path) as z:
            for item in z.infolist():
                key = item.filename
                if item.is_dir():
                    continue
                if ("/tests/" in key or "/test/" in key) and "license" not in key.lower():
                    continue
                if ".." in Path(key).parts or key.startswith("/") or "\\" in key:
                    raise ValueError(key)
                files[("runtime/lib/" if is_wheel else "runtime/") + key] = z.read(item)
    files["runtime/python313._pth"] = b"python313.zip\n.\nlib\n..\\engine\n"
    return files


def build(cache, dest):
    files = inputs(cache)
    files["SHA256SUMS.txt"] = "".join(f"{sha(files[k])}  {k}\n" for k in sorted(files)).encode()
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / (PACKAGE + ".zip")
    with ZipFile(out, "w") as z:
        for key in sorted(files):
            add(z, PACKAGE + "/" + key, files[key])
    with ZipFile(out) as z:
        if len(z.namelist()) != len(files) or z.testzip():
            raise ValueError("Broken release archive")
        for key, data in files.items():
            if z.read(PACKAGE + "/" + key) != data:
                raise ValueError(key)
    (dest / (SKILL + "-workbuddy.zip")).write_bytes(files["WorkBuddy技能导入.zip"])
    binaries = [out, dest / (SKILL + "-workbuddy.zip")]
    checks = "".join(f"{sha(path.read_bytes())}  {path.name}\n" for path in binaries)
    (dest / "SHA256SUMS.txt").write_text(checks, encoding="ascii", newline="\n")
    print(checks, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".cache")
    parser.add_argument("--dest", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    build(args.cache, args.dest)
