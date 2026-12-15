"""User-only offline installer. Keep changed files, projects and upgrade backups."""

import json
import os
import shutil
import sys
import uuid
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import ROOT, digest, read, write
from platforms import KEY, VERSION, app_root, checked_file, current_target, install_paths, verify_manifest

MARK = ".hfs-install.json"
CHOICES = {
    "1": ("engine", "codex", "workbuddy", "dsh"),
    "2": ("engine", "codex"),
    "3": ("engine", "workbuddy"),
    "4": ("engine", "dsh"),
    "5": ("engine",),
}


def guard(t):
    if t.is_symlink() or getattr(t, "is_junction", lambda: False)():
        raise ValueError("不操作重定向目录 " + str(t))
    if t.resolve() == ROOT or ROOT.is_relative_to(t.resolve()) or t.resolve().is_relative_to(ROOT):
        raise ValueError("请在原始解压目录中维护，安装位置与解压目录不能互相包含。")
    if t.exists():
        record = checked_file(t, MARK)
        if not record.is_file() or read(record).get("id") != KEY:
            raise ValueError("同名目录不属于本安装程序，未更改 " + str(t))


def backup(t):
    return t.with_name(".backup-" + t.name + "-" + uuid.uuid4().hex[:12])


def skill_backup(local, t, key):
    # Avoid placing an active SKILL.md under another name in a scanned root.
    directory = local / "HFS-Skill-Backups"
    directory.mkdir(parents=True, exist_ok=True)
    if t.parent.stat().st_dev != directory.stat().st_dev:
        directory = t.parent.parent / "HFS-Skill-Backups"
        directory.mkdir(parents=True, exist_ok=True)
    return directory / (key + "-" + uuid.uuid4().hex[:12])


def install(home, local, choice):
    allfiles = verify_manifest()
    # Other integrations must also work with an unset or invalid DSH configuration.
    paths = install_paths(home, local, os.environ if "dsh" in CHOICES[choice] else {})
    selected = []
    for k in CHOICES[choice]:
        t = paths[k]
        guard(t)
        if any(t.resolve() == other.resolve() for _, other in selected):
            continue
        if any(t.resolve().is_relative_to(other.resolve()) or other.resolve().is_relative_to(t.resolve())
               for _, other in selected):
            raise ValueError("安装路径冲突，请检查 DSH_HOME。")
        selected.append((k, t))
    changed = []
    skipped = []
    h = digest(ROOT / "SHA256SUMS.txt")
    try:
        for k, t in selected:
            t.parent.mkdir(parents=True, exist_ok=True)
            source = ROOT if k == "engine" else ROOT / "skills" / KEY
            entries = [
                (ROOT / x, (ROOT / x).relative_to(source))
                for x in allfiles
                if (ROOT / x).is_relative_to(source)
            ]
            if (
                t.exists()
                and read(t / MARK).get("build") == h
                and all(checked_file(t, rel.as_posix()).is_file()
                        and digest(t / rel) == digest(src)
                        and (os.name == "nt" or not os.access(src, os.X_OK) or os.access(t / rel, os.X_OK))
                        for src, rel in entries)
            ):
                skipped.append(k)
                continue
            tmp = t.with_name(".hfs-tmp-" + uuid.uuid4().hex)
            tmp.mkdir()
            try:
                hashes = {}
                for src, rel in entries:
                    dst = tmp / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(src, dst)  # also retain native launcher permissions
                    hashes[rel.as_posix()] = digest(src)
                    if hashes[rel.as_posix()] != digest(dst):
                        raise IOError("复制校验失败 " + str(rel))
                write(tmp / MARK, dict(id=KEY, version=VERSION, build=h, files=hashes))
                old = None
                if t.exists():
                    old = backup(t) if k == "engine" else skill_backup(local, t, k)
                    t.rename(old)
                try:
                    tmp.rename(t)
                except Exception:
                    if old:
                        old.rename(t)
                    raise
                changed.append((t, old))
            except Exception:
                # Only a newly created, private staging directory can be discarded.
                if tmp.is_dir() and tmp.parent.resolve() == t.parent.resolve() and not tmp.is_symlink():
                    shutil.rmtree(tmp)
                raise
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
    try:
        paths = install_paths(home, local, os.environ)
    except ValueError:
        print("当前 DSH_HOME 无效，暂时保留 DSH 专用入口。")
        paths = install_paths(home, local, {})
        paths.pop("dsh")
    for t in dict.fromkeys(paths[k] for k in ("dsh", "codex", "workbuddy", "engine") if k in paths):
        if not (t / MARK).is_file():
            continue
        guard(t)
        info = read(t / MARK)
        files = [(checked_file(t, rel), sha) for rel, sha in info["files"].items()]
        dirs = set()
        for dest, sha in files:
            if not dest.is_file() or digest(dest) != sha:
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
    host = current_target()
    home = Path.home()
    local = app_root(home)
    if len(sys.argv) > 1:
        choice = sys.argv[1]
    else:
        print(f"""
 个人手写字体工坊  {VERSION}     /     {host}

 1   全部入口（Codex、WorkBuddy、DeepSeek Harness）
 2   Codex
 3   WorkBuddy
 4   DeepSeek Harness（DSH）
 5   仅本地引擎
 6   检查当前解压包
 7   卸载工具及已安装入口
 0   退出

 选项 1 至 5 均包含离线引擎。
""")
        choice = input("请选择  ").strip()
    if choice in ("remove", "7"):
        if input("只卸载本工具管理的文件，保留个人项目。输入 YES 确认  ").strip() == "YES":
            remove(home, local)
        else:
            print("已取消。")
    elif choice in CHOICES:
        install(home, local, choice)
    elif choice == "6":
        from studio import doctor

        print(json.dumps(dict(ok=True, **doctor()), ensure_ascii=False))
    elif choice == "0":
        print("已取消。")
    else:
        raise ValueError("请选择 0 至 7。")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("操作未完成。" + str(e))
        sys.exit(1)
