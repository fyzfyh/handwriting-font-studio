"""Supported builds and user paths. No changes to the host environment."""

import os
import platform
import re
import sys
from pathlib import Path

from common import ROOT, digest

VERSION = "1.2.0"
KEY = "handwriting-font-studio"
APP = "HandwritingFontStudio"


def target(system, cpu, bits, mac_version=""):
    arch = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(cpu.lower())
    if bits == 64:
        if system == "win32" and arch == "x64":
            return "windows-x64"
        if system == "darwin" and arch:
            if not mac_version or int(mac_version.split(".")[0]) < 13:
                raise RuntimeError("macOS 版需要 macOS 13 或更高版本。")
            return "macos-" + arch
    raise RuntimeError(f"不支持 {system} / {cpu} / {bits} 位。请选择 Windows x64 或 macOS 13+ 对应的安装包。")


def current_target():
    host = target(sys.platform, platform.machine(), 64 if sys.maxsize > 2**32 else 32, platform.mac_ver()[0])
    spec = ROOT / "TARGET"
    if spec.exists() and spec.read_text(encoding="ascii").strip() != host:
        raise RuntimeError(f"平台不匹配，请下载 {host} 安装包。")
    return host


def ocr_limit(system=None, mac_version=None):
    """Keep template support on macOS 13.0. Both ORT binaries target 13.4."""
    if (system or sys.platform) == "darwin":
        parts = (mac_version or platform.mac_ver()[0]).split(".")
        if tuple(map(int, (parts + ["0"])[:2])) < (13, 4):
            return "此版本的笔记识别需要 macOS 13.4 或更高版本。当前系统可用 A4 模板采集。"
    return None


def app_root(home):
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"])
    return home / "Library/Application Support"


def install_paths(home, local, env):
    dsh = Path(env.get("DSH_HOME") or home / ".dsh").expanduser()
    if not dsh.is_absolute() or ".." in dsh.parts:
        raise ValueError("请将 DSH_HOME 设为绝对目录。")
    return {
        "engine": local / APP,
        "codex": home / ".agents/skills" / KEY,
        "workbuddy": home / ".workbuddy/skills" / KEY,
        "dsh": dsh / "skills" / KEY,
    }


def checked_file(root, rel):
    """Check both manifest paths and older Windows installation records."""
    if not rel or Path(rel).anchor or ":" in rel or any(
        part in ("", ".", "..") for part in re.split(r"[\\/]", rel)
    ):
        raise ValueError("无效文件路径 " + rel)
    path = root / rel
    if path.resolve() != root.resolve() / rel or path.is_symlink():
        raise ValueError("包含重定向路径 " + rel)
    return path


def verify_manifest():
    records = set()
    for row in (ROOT / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines():
        sha, rel = row.split("  ", 1)
        if rel in records or rel == "SHA256SUMS.txt" or digest(checked_file(ROOT, rel)) != sha:
            raise ValueError("文件校验失败 " + rel)
        records.add(rel)
    if not {"TARGET", "engine/studio.py", f"skills/{KEY}/SKILL.md"} <= records:
        raise ValueError("安装包文件清单不完整")
    return sorted(records) + ["SHA256SUMS.txt"]
