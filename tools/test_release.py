"""Run a native release from a clean, isolated user home using synthetic forms only."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
KEY = "handwriting-font-studio"
MAC = sys.platform == "darwin"
EXT = ".sh" if MAC else ".cmd"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def exercise(folder, archive, dsh, full, timeout=900):
    parent = folder / "离线 安装"
    home = folder / "测试 Home"
    home.mkdir()
    parent.mkdir()
    if MAC:
        subprocess.run(["/usr/bin/ditto", "-x", "-k", archive, parent], check=True)
    else:
        with ZipFile(archive) as z:
            z.extractall(parent)
    base = parent / archive.stem
    manifest = (base / "SHA256SUMS.txt").read_bytes()
    print("Manifest SHA-256", hashlib.sha256(manifest).hexdigest(), flush=True)
    local = home / ("Library/Application Support" if MAC else "AppData/Local")
    dshhome = home / "DSH 配置"
    codex = home / ".agents/skills" / KEY
    workbuddy = home / ".workbuddy/skills" / KEY
    engine = local / "HandwritingFontStudio"
    special = dshhome / "skills" / KEY
    env = {**os.environ, "USERPROFILE": str(home), "HOME": str(home), "LOCALAPPDATA": str(local),
           "TMP": str(folder), "TEMP": str(folder), "TMPDIR": str(folder),
           "DSH_HOME": str(dshhome), "DSH_AGENTS_HOME": str(home / ".agents"),
           "PYTHONHOME": str(home / "absent"), "PYTHONPATH": str(home / "absent")}
    env.pop("DSH_BUNDLED_SKILL_DIR", None)
    # No Python on PATH, no user-site, no runtime setup commands.
    env["PATH"] = "/usr/bin:/bin:/usr/sbin" if MAC else str(Path(os.environ["SystemRoot"]) / "System32")
    script = base / ("studio" + EXT)
    python = base / ("runtime/bin/python3.13" if MAC else "runtime/python.exe")
    private = [python, "-I", "-B", "-X", "utf8"]
    manager = [base / "一键安装.command"] if MAC else [*private, base / "engine/installer.py"]

    def run(args, reply="", success=True):
        p = subprocess.run(list(map(str, args)), cwd=home, env=env, input=reply, text=True,
                           encoding="utf8", capture_output=True, timeout=timeout)
        if (p.returncode == 0) != success:
            raise AssertionError(f"{args[:4]} exited {p.returncode}\n{p.stdout[-1800:]}\n{p.stderr[-1800:]}")
        return p.stdout.strip()

    def cli(tool, *args):
        result = json.loads(run([tool, *args]))
        assert result["ok"], result
        return result

    def discover(source):
        if not dsh:
            return (special if source == "user-dsh" else codex) / "scripts" / ("studio" + EXT)
        probe = [shutil.which("node"), ROOT / "tools/dsh-test/probe.mjs", home, dshhome, source]
        result = json.loads(run(probe))
        print("DSH registry:", source, result["source"], flush=True)
        return Path(result["launcher"])

    expected = (base / "TARGET").read_text().strip()
    assert archive.stem.endswith("-" + expected)
    check = cli(script, "doctor")
    assert check["target"] == expected and check["integrity"] == "passed", check
    assert check["ocr"]["backend"] == "onnxruntime-cpu"
    if not MAC:
        # Verify the actual loader paths, even on a machine with global VC runtimes.
        print(run([*private, "-c", """
import ctypes as ct, sys
from pathlib import Path
import ocr
ocr.doctor()
kernel = ct.WinDLL("kernel32")
kernel.GetModuleHandleW.restype = ct.c_void_p
kernel.GetModuleFileNameW.argtypes = [ct.c_void_p, ct.c_wchar_p, ct.c_uint]
for dll in ("msvcp140.dll", "msvcp140_1.dll", "vcruntime140.dll", "vcruntime140_1.dll"):
    handle = kernel.GetModuleHandleW(dll)
    name = ct.create_unicode_buffer(32768)
    assert handle and kernel.GetModuleFileNameW(handle, name, len(name)), dll
    assert Path(name.value).samefile(Path(sys.executable).parent / dll), name.value
print("PASS ONNX Runtime uses bundled Microsoft C++ libraries")
"""]), flush=True)
    assert check["han"] == 7120 and check["symbols"] == 491
    assert check["ocr"]["backend"] == "onnxruntime-cpu"
    print(check, flush=True)
    assert json.loads(run([*manager, "6"])) == check
    # A modified file must fail integrity checks without touching any installation.
    sample = base / "AI-Agent安装指南.md"
    data = sample.read_bytes()
    sample.write_bytes(data + b"!")
    assert not json.loads(run([script, "doctor"], success=False))["ok"]
    run([*manager, "4"], success=False)
    assert not engine.exists()
    sample.write_bytes(data)

    # Unmanaged skill folders must be left alone.
    special.mkdir(parents=True)
    foreign = special / "SKILL.md"
    foreign.write_text("unmanaged", encoding="utf8")
    run([*manager, "1"], success=False)
    assert foreign.read_text() == "unmanaged" and not engine.exists()
    special.rename(home / "unmanaged")
    run([*manager, "5"])
    assert engine.is_dir() and not any(d.exists() for d in (special, codex, workbuddy))
    run([*manager, "2"])
    assert cli(discover("user-agents"), "doctor") == check
    assert not workbuddy.exists() and not special.exists()
    run([*manager, "4"])
    assert special.is_dir() and not workbuddy.exists()
    tool = discover("user-dsh")
    assert cli(tool, "doctor") == check
    run([*manager, "3"])
    assert cli(workbuddy / "scripts" / ("studio" + EXT), "doctor") == check
    repeated = run([*manager, "1"])
    assert "engine, codex, workbuddy, dsh" in repeated, repeated
    assert cli(discover("user-dsh"), "doctor") == check
    # Test migration from a previously managed, edited copy.
    (special / "SKILL.md").write_text("custom edit", encoding="utf8")
    run([*manager, "1"])
    assert any(f.read_text(encoding="utf8") == "custom edit"
               for f in (local / "HFS-Skill-Backups").glob("*/SKILL.md"))
    assert cli(tool, "doctor") == check
    with ZipFile(base / "WorkBuddy技能导入.zip") as z:
        assert not z.testzip()
        assert b"display_name:" in z.read(f"{KEY}/SKILL.md")
        assert z.read(f"{KEY}/scripts/studio{EXT}") == (workbuddy / "scripts" / ("studio" + EXT)).read_bytes()
    print("PASS install, integrity, custom DSH_HOME, all skills, repeat install and backup", flush=True)

    project = home / "字库 测试"
    first = cli(tool, "init", "-p", project, "--name", "山间来信", "--mode", "compact")
    assert first["missing_pages"] == [1, 2, 3] and Path(first["templates"]).is_dir()
    assert cli(tool, "resume", "-p", project)["stage"] == "awaiting_scan"
    if full:
        print(run([*private, base / "tests/regression.py"]), flush=True)
        for case in ("mixed", "notes"):
            print("Checking", case, flush=True)
            print(run([*private, base / "tests/notes_regression.py", "--full", "--case", case]), flush=True)
        fixtures = home / "模拟 采集"
        print(run([*private, base / "tests/simulate.py", fixtures])[-380:], flush=True)
        models = []
        for mode, count, fit, hold, name in (("compact", 300, 270, 30, "山间来信"),
                                              ("standard", 720, 500, 40, "山外来信")):
            p = project
            images = sorted((fixtures / mode).glob("*.jpg"))
            if mode == "standard":
                p = home / "标准版"
                cli(tool, "init", "-p", p, "--name", name, "--mode", mode)
            else:
                images = images[:3]
            batch = cli(tool, "resume", "-p", p, "--execute", "--files", images[-1])
            assert batch["missing_pages"] and not batch["ready"]
            print("Building", mode, flush=True)
            data = cli(tool, "resume", "-p", p, "--execute", "--files", *images[:-1])
            assert data["stage"] == "export" and data["accepted"] == count, str(data)[:1200]
            assert data["model"]["training"] == fit and data["model"]["holdout"] == hold
            assert data["verify"][name]["visible"] == 7611
            assert data["verify"][name + "原稿版"]["visible"] == count
            assert cli(tool, "verify", "-p", p)["verify"] == data["verify"]
            package = Path(data["package"])
            assert package.is_file()
            with ZipFile(package) as z:
                assert not z.testzip()
                assert f"{name}/建模工程/project.json" in z.namelist()
                assert f"{name}/离线试字.html" in z.namelist()
                assert not any(f.endswith(".jpg") for f in z.namelist())
            restored = cli(tool, "resume", "-p", package.parent / "建模工程")
            assert restored["accepted"] == count and restored["ready"]
            models.append(read(Path(data["version_dir"]) / "model.json")["widthHeightPen"])
            if MAC:
                subprocess.run(["/usr/bin/swift", ROOT / "tools/check_font.swift",
                                package.parent / (name + ".ttf"), package.parent / (name + "原稿版.ttf")],
                               check=True, timeout=240)
            print("PASS", mode, count, "original, 7611 extended, 6763 GB2312, report and recovery", flush=True)
        assert models[0] != models[1]

    original = (project / "project.json").read_bytes()
    run([*manager, "7"], "NO\n")
    assert engine.is_dir()
    changed = workbuddy / "SKILL.md"
    changed.write_bytes(b"local changes")
    run([*manager, "7"], "YES\n")
    assert not (engine / "studio.py").exists() and not (engine / "engine/studio.py").exists()
    assert not (codex / "SKILL.md").exists() and not (special / "SKILL.md").exists()
    assert changed.read_bytes() == b"local changes"
    assert (project / "project.json").read_bytes() == original
    assert (home / "unmanaged" / "SKILL.md").is_file()
    print("PASS cancel, uninstall, project and edited file retention", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--dsh", action="store_true", help="Use the official DSH component installed under tools/dsh-test")
    parser.add_argument("--full", action="store_true", help="Generate and verify both fonts in each mode")
    parser.add_argument("--timeout", type=int, default=900, help="Per-command time limit in seconds")
    a = parser.parse_args()
    (ROOT / ".cache").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="qa-", dir=ROOT / ".cache") as root:
        exercise(Path(root).resolve(), a.archive.resolve(), a.dsh, a.full, a.timeout)
