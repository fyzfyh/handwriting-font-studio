"""Run with the bundled interpreter in a new, temporary test directory."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import runpy
import tempfile
from types import SimpleNamespace

from common import ROOT, read
from platforms import KEY, checked_file, install_paths, ocr_limit, target
from PIL import Image
from studio import run

simulate = runpy.run_path(str(ROOT / "tests/simulate.py"))["simulate"]


def platforms(t):
    assert target("win32", "AMD64", 64) == "windows-x64"
    assert target("darwin", "arm64", 64, "13.0") == "macos-arm64"
    assert target("darwin", "x86_64", 64, "15.7") == "macos-x64"
    assert ocr_limit("darwin", "13.3.1") and ocr_limit("darwin", "13")
    assert not ocr_limit("darwin", "13.4") and not ocr_limit("darwin", "14")
    assert not ocr_limit("win32")
    paths = install_paths(t, t / "local", {})
    assert paths["dsh"] == t / ".dsh" / "skills" / KEY
    assert paths["codex"] == t / ".agents" / "skills" / KEY
    assert paths["workbuddy"] == t / ".workbuddy" / "skills" / KEY
    for fn, args in [
        (target, ("win32", "AMD64", 32)),
        (target, ("darwin", "x86_64", 64, "12.7")),
        (target, ("darwin", "unknown", 64, "15.0")),
        (install_paths, (t, t, {"DSH_HOME": "../bad"})),
        (checked_file, (t, "../outside")),
        (checked_file, (t, r"C:\outside")),
    ]:
        try:
            fn(*args)
        except (ValueError, RuntimeError):
            continue
        raise AssertionError(args)
    print("PASS platform and path guards")


def exercise(t):
    p = t / "test project"

    def cli(command, files=None, **kw):
        return run(
            SimpleNamespace(
                command=command,
                project=str(p),
                mode="compact",
                name="离线测试",
                files=files,
                source=None,
                auto=False,
                execute=False,
                **dict(dict(accept=None, chars=None, drop=None), **kw),
            )
        )

    assert len(cli("init")["missing_pages"]) == 3
    source = t / "source"
    simulate("compact", source, 0, skip="大", bad="木", wrong="一", optional=False)
    q = t / "input.pdf"
    ims = [Image.open(source / x).convert("RGB") for x in ["13.jpg", "11.jpg", "11.jpg"]]
    ims[0].save(q, save_all=True, append_images=ims[1:], resolution=220, quality=95)
    one = cli("import", [q])
    print("PDF", one["files"], one["issues"], flush=True)
    assert len(one["missing_pages"]) == 1 and one["files"][2].get("skip")
    two = cli("import", [source / "12.jpg"])
    print("Issues", two["issues"], flush=True)
    assert set(two["issues"]) == set("木大一")
    state = read(p / "project.json")
    d = t / "correction"
    simulate("compact", d, 0, (Path(two["repair_pdf"]), state["patches"]))
    fix = cli("repair", list(d.glob("*.jpg")))
    print("After patch", fix["accepted"], fix["issues"])
    assert fix["ready"] and fix["accepted"] == 300
    assert all(read(p / "project.json")["samples"][c] == z for c, z in state["samples"].items())
    assert cli("resume")["accepted"] == 300
    assert not cli("inspect")["issues"]
    add = cli("repair", chars="蝴蝶A")
    patches = {i: c for i, c in read(p / "project.json")["patches"].items() if c == "蝴蝶A"}
    simulate("compact", t / "extra", 0, (Path(add["extra_form"]), patches))
    v = cli("repair", list((t / "extra").glob("*.jpg")))
    assert v["ready"] and v["accepted"] == 303
    print("PASS PDF/photo/tilt/rotation/batches/duplicate/missing/wrong/blot/repair/extra/resume")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        platforms(Path(d))
        exercise(Path(d))
