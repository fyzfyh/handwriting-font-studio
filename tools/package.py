"""Create offline bundles using only allowlisted files and verified local inputs."""

import argparse
import hashlib
import io
import sys
import tarfile
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from fetch import ROOT, TARGETS, pins

sys.path.insert(0, str(ROOT / "engine"))
from platforms import KEY as SKILL, VERSION


def sha(data):
    return hashlib.sha256(data).hexdigest()


def executable(key):
    return key.endswith((".command", ".sh", "/bin/python3.13"))


def add(z, key, data):
    info = ZipInfo(key, date_time=(2026, 1, 1, 0, 0, 0))
    info.create_system = 3
    info.external_attr = (0o100755 if executable(key) else 0o100644) << 16
    z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)


def workbuddy(files):
    header = f"""display_name: 个人手写字体工坊
display_name_en: Handwriting Font Studio
description_zh: 从横排笔记、采集表或两者生成个人字体，需预装本地离线引擎。
description_en: Create a personal font from scanned notes or handwriting sheets using the local studio engine.
version: "{VERSION}"
author: Handwriting Font Studio
examples_zh:
  - 帮我制作一套属于自己的手写字体
  - 用我以前的扫描笔记制作手写字体
  - 我想为已有字体补写汉字
"""
    result = io.BytesIO()
    with ZipFile(result, "w") as archive:
        for file in ["SKILL.md", "scripts/studio.cmd", "scripts/studio.sh", "references/commands.md"]:
            data = files[f"skills/{SKILL}/{file}"]
            if file == "SKILL.md":
                needle = f"name: {SKILL}\n"
                text = data.decode("utf-8-sig").replace("\r\n", "\n")
                if needle not in text:
                    raise ValueError("Unexpected skill identifier")
                data = text.replace(needle, needle + header, 1).encode()
            add(archive, f"{SKILL}/{file}", data)
    return result.getvalue()


def put(files, key, data):
    if (not key or any(p in ("", ".", "..") for p in key.split("/"))
            or "\\" in key or ":" in key or key in files or "\n" in key):
        raise ValueError(f"Unsafe or duplicate member {key}")
    files[key] = data


def mac_python(files, path, arch):
    # Paths are relative to the executable in Astral's install_only build.
    # Use the real versioned binary. No symlinks, pip or developer tools needed.
    with tarfile.open(path, "r:gz") as tf:
        for entry in tf:
            if not entry.isfile():
                continue
            key = str(PurePosixPath(entry.name).relative_to("python"))
            if not (key.startswith("lib/") or key == "bin/python3.13"):
                continue
            if any(part in key for part in ("/__pycache__/", "/site-packages/", "/ensurepip/",
                                            "/test/", "/tests/")) or key.endswith((".pyc", ".a")):
                continue
            put(files, "runtime/" + key, tf.extractfile(entry).read())
    exe = files["runtime/bin/python3.13"]
    machine = {"arm64": 0x0100000C, "x64": 0x01000007}[arch]
    if exe[:4] != b"\xcf\xfa\xed\xfe" or int.from_bytes(exe[4:8], "little") != machine:
        raise ValueError("Mac runtime architecture mismatch")


def inputs(cache, target):
    mac = target.startswith("macos-")
    files = {}
    for key in (ROOT / "tools/files.txt").read_text(encoding="utf8").splitlines():
        src = ROOT / key
        if src.resolve() != src or Path(key).is_absolute():
            raise ValueError(key)
        if "/" not in key and key.endswith((".sh", ".command") if not mac else ".cmd"):
            continue
        data = src.read_bytes()
        if key.endswith(".cmd"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if key.endswith((".sh", ".command")):
            data = data.replace(b"\r\n", b"\n")
        put(files, key, data)
    put(files, "TARGET", (target + "\n").encode("ascii"))
    put(files, "WorkBuddy技能导入.zip", workbuddy(files))
    library = "runtime/lib/python3.13/site-packages/" if mac else "runtime/lib/"
    for path, expected in pins(target, cache):
        if sha(path.read_bytes()) != expected:
            raise ValueError(f"Checksum mismatch: {path.name}")
        if path.suffix == ".onnx":
            put(files, "resources/ocr/" + path.name, path.read_bytes())
            continue
        if path.name.endswith(".tar.gz"):
            mac_python(files, path, target.split("-")[1])
            continue
        with ZipFile(path) as z:
            if path.name.startswith("msvc_runtime-"):
                # App-local C++ dependencies of ONNX Runtime. Never read DLLs from
                # the build machine. Keep the original binaries and their notice.
                prefix = path.name.split("-cp313-")[0]
                for dll in ("msvcp140.dll", "msvcp140_1.dll"):
                    put(files, "runtime/" + dll, z.read(f"{prefix}.data/data/{dll}"))
                for notice in ("licenses/LICENSE", "METADATA"):
                    key = f"{prefix}.dist-info/{notice}"
                    put(files, library + key, z.read(key))
                continue
            for item in z.infolist():
                key = item.filename
                if item.is_dir() or key.endswith(".pyc"):
                    continue
                if ("/tests/" in key or "/test/" in key) and "license" not in key.lower():
                    continue
                if path.name == "embed.zip" and key == "python313._pth":
                    continue
                put(files, (library if path.suffix == ".whl" else "runtime/") + key, z.read(item))
    if mac:
        from check_macos import check

        check(files, target.split("-")[1])
    else:
        put(files, "runtime/python313._pth", b"python313.zip\n.\nlib\n..\\engine\n")
    if len(set(k.casefold() for k in files)) != len(files):
        raise ValueError("Name conflict on a case-insensitive filesystem")
    return files


def build(cache, dest, target):
    package = f"{SKILL}-v{VERSION}-{target}"
    files = inputs(cache, target)
    manifest = "".join(f"{sha(files[k])}  {k}\n" for k in sorted(files)).encode()
    put(files, "SHA256SUMS.txt", manifest)
    out = dest / (package + ".zip")
    with ZipFile(out, "w") as z:
        for key in sorted(files):
            add(z, package + "/" + key, files[key])
    with ZipFile(out) as z:
        if len(z.namelist()) != len(files):
            raise ValueError("Broken release archive")
        for key, data in files.items():
            member = z.getinfo(package + "/" + key)
            if bool((member.external_attr >> 16) & 0o111) != executable(key) or z.read(member) != data:
                raise ValueError(key)
    (dest / (SKILL + "-workbuddy.zip")).write_bytes(files["WorkBuddy技能导入.zip"])
    print(target, "manifest SHA-256", sha(manifest), flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--dest", type=Path, default=ROOT / "dist" / ("v" + VERSION))
    ap.add_argument("--target", choices=(*TARGETS, "all"), default="windows-x64")
    a = ap.parse_args()
    a.dest.mkdir(parents=True, exist_ok=True)
    targets = TARGETS if a.target == "all" else [a.target]
    packages = [build(a.cache, a.dest, target) for target in targets]
    packages.append(a.dest / (SKILL + "-workbuddy.zip"))
    checks = "".join(f"{sha(f.read_bytes())}  {f.name}\n" for f in packages)
    (a.dest / "SHA256SUMS.txt").write_text(checks, encoding="ascii", newline="\n")
    print(checks, end="")
