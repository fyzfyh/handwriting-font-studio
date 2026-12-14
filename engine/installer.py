"""Per-user installation. Never remove unrelated content or project files."""

import os
import shutil
import sys
import uuid
from pathlib import Path

from common import ROOT, digest, read, write

KEY = "handwriting-font-studio"
MARK = ".hfs-install.json"


def verified():
    manifest = ROOT / "SHA256SUMS.txt"
    records = []
    for ln in manifest.read_text(encoding="utf8").splitlines():
        expected, fn = ln.split("  ", 1)
        src = (ROOT / fn).resolve()
        if (
            not src.is_relative_to(ROOT)
            or Path(fn).is_absolute()
            or ".." in Path(fn).parts
            or digest(src) != expected
        ):
            raise ValueError("完整性检查失败 " + fn)
        records.append(fn)
    return records + ["SHA256SUMS.txt"]


def guard(target):
    if target.is_symlink() or getattr(target, "is_junction", lambda: False)():
        raise ValueError("不操作重定向目录 " + str(target))
    if target.exists():
        if not (target / MARK).is_file() or read(target / MARK).get("id") != KEY:
            raise ValueError("同名目录不属于本安装程序，未更改 " + str(target))
    if target.resolve() == ROOT:
        raise ValueError("请使用原始安装包进行维护。")


def backup(t):
    return t.with_name(".backup-" + t.name + "-" + uuid.uuid4().hex[:10])


def install(home, local, target):
    paths = {
        "engine": local / "HandwritingFontStudio",
        "codex": home / ".agents/skills" / KEY,
        "workbuddy": home / ".workbuddy/skills" / KEY,
    }
    allfiles = verified()
    choice = {
        "1": ["engine", "codex", "workbuddy"],
        "2": ["engine", "codex"],
        "3": ["engine", "workbuddy"],
        "4": ["engine"],
    }[target]
    for k in choice:
        guard(paths[k])
    changed = []
    skipped = []
    try:
        for k in choice:
            t = paths[k]
            t.parent.mkdir(parents=True, exist_ok=True)
            source = ROOT if k == "engine" else ROOT / "skills" / KEY
            entries = [
                (ROOT / x, (ROOT / x).relative_to(source))
                for x in allfiles
                if (ROOT / x).is_relative_to(source)
            ]
            h = digest(ROOT / "SHA256SUMS.txt")
            if (
                t.exists()
                and read(t / MARK).get("build") == h
                and all((t / j).is_file() and digest(t / j) == digest(q) for q, j in entries)
            ):
                skipped.append(k)
                continue
            tmp = t.with_name(".hfs-tmp-" + uuid.uuid4().hex[:14])
            tmp.mkdir()
            for src, rel in entries:
                dst = tmp / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                if digest(src) != digest(dst):
                    raise IOError("复制校验失败 " + str(rel))
            old = None
            if t.exists():
                old = (
                    backup(t)
                    if k == "engine"
                    else local / "HFS-Skill-Backups" / (k + "-" + uuid.uuid4().hex[:12])
                )
                old.parent.mkdir(parents=True, exist_ok=True)
            write(
                tmp / MARK,
                dict(
                    id=KEY,
                    version="1.0",
                    build=h,
                    files={str(rel): digest(src) for src, rel in entries},
                ),
            )
            if old:
                t.rename(old)
            try:
                tmp.rename(t)
            except Exception:
                if old:
                    old.rename(t)
                raise
            changed.append((t, old))
    except Exception:
        for t, old in reversed(changed):
            t.rename(backup(t))
            if old:
                old.rename(t)
        raise
    print("安装完成。已校验 " + str(paths["engine"]))
    for t, old in changed:
        print("已安装 " + str(t))
        if old:
            print("旧版备份 " + str(old))
    if skipped:
        print("已有相同版本，已跳过 " + ", ".join(skipped))
    print("请新建 Agent 对话。如未加载，请重启应用。个人项目请放在应用目录外。")


def remove(home, local):
    for t in [
        home / ".agents/skills" / KEY,
        home / ".workbuddy/skills" / KEY,
        local / "HandwritingFontStudio",
    ]:
        if not (t / MARK).is_file():
            continue
        guard(t)
        info = read(t / MARK)
        if info.get("id") != KEY:
            continue
        dirs = set()
        kept = []
        for rel, sha in info["files"].items():
            dest = t / rel
            if (
                not dest.resolve().is_relative_to(t.resolve())
                or dest.is_symlink()
                or dest.resolve() != dest.absolute()
            ):
                raise ValueError("异常安装路径，未操作该项")
            if not dest.is_file():
                continue
            if digest(dest) != sha:
                kept.append(str(dest))
                continue
            dest.unlink()
            cur = dest.parent
            while cur != t and cur.is_relative_to(t):
                dirs.add(cur)
                cur = cur.parent
        for d in sorted(dirs, key=lambda f: -len(f.parts)):
            if d.is_dir() and not any(d.iterdir()):
                d.rmdir()
        (t / MARK).unlink()
        if not any(t.iterdir()):
            t.rmdir()
        else:
            print("保留新增或更改过的文件 " + str(t))
    print("已卸载由工坊安装且未修改的文件。保留用户项目与升级备份。")


def main():
    home = Path.home()
    local = Path(os.environ["LOCALAPPDATA"])
    if "remove" in sys.argv:
        if input("只卸载本工具管理的文件，保留个人项目。输入 YES 确认  ").strip() == "YES":
            remove(home, local)
    else:
        print(
            "\n 个人手写字体工坊  1.0     /     Windows x64\n\n 1   Codex 和 WorkBuddy\n 2   仅 Codex\n 3   仅 WorkBuddy\n 4   仅本地运行引擎\n 0   退出\n"
        )
        choice = sys.argv[1] if len(sys.argv) > 1 else input("选择安装目标  ").strip()
        if choice in ("1", "2", "3", "4"):
            install(home, local, choice)
        else:
            print("已取消。")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("操作未完成。" + str(e))
        sys.exit(1)
