"""Exercise offline recognition from public strokes, corrections and export privacy."""

import argparse
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch as mock_patch
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "engine"), str(HERE)]

import notes
import ocr
from common import H, SETS, read, write
from scan import cv, np
from coverage_han import coverage, split_notes
from note_fixture import sheet, save
from PIL import Image
from simulate import simulate
from studio import arguments, run


def cli(p, command, *args):
    return run(arguments([command, "-p", str(p), *map(str, args)]))


def sets():
    pixels = np.random.default_rng(1).integers(256, size=(998, 1536), dtype="uint8")
    digest = notes.page_id(pixels)
    assert all(notes.page_id(np.rot90(pixels, k)) == digest for k in range(1, 4))
    pixels[97, 113] ^= 1
    assert notes.page_id(pixels) != digest
    for name, size, k in [("compact", 300, 30), ("standard", 540, 40)]:
        text = SETS[name][:size]
        info = coverage(text)
        assert not info["suggested"] and info["unique_han"] == size
        a, b = split_notes(text * 2)
        assert len(b) == k and len(a) == size - k and not set(a).intersection(b)
        assert split_notes(text[::-1]) == (a, b)
    x = SETS["compact"][:278]
    extra = coverage(x)["suggested"]
    assert len(extra) == 22 and not set(x).intersection(extra)
    assert not coverage(x + extra)["suggested"]
    simple = H[:300]
    extra = coverage(simple)["suggested"]
    assert extra and not coverage(simple + extra)["suggested"]
    assert coverage("字" * 1200)["unique_han"] == 1
    print("PASS dynamic holdout, structures, unique count and gap filling", flush=True)


def verify_package(p, info):
    assert info["stage"] == "export", info["stage"]
    assert info["verify"][info["name"]]["visible"] == 7611
    assert info["verify"][info["name"] + "原稿版"]["visible"] == info["accepted"]
    package = Path(info["package"])
    with ZipFile(package) as z:
        assert z.testzip() is None
        j = f"{info['name']}/建模工程/"
        portable = json.loads(z.read(j + "project.json"))
        assert portable["notes"] == notes.empty()
        selected = set(portable["samples"].values())
        images = {Path(f).stem for f in z.namelist() if f.startswith(j + "samples/")}
        assert selected == images and not set(portable["samples"]) - set(portable["origins"])
        for filename in z.namelist():
            if filename.endswith((".json", ".txt", ".html")):
                raw = z.read(filename)
                assert str(p).encode() not in raw and b"private-marker" not in raw
            assert "校对" not in filename and "预览" not in filename
    restored = cli(package.parent / "建模工程", "resume")
    assert restored["ready"] and restored["accepted"] == info["accepted"]
    assert cli(p, "resume", "--execute")["revision"] == info["revision"]


def check_failed_validation(p, state):
    """A valid split alone must not allow a failed model to be exported."""
    _, holdout = split_notes(state["samples"])
    failed = dict(
        holdout=dict(median=[0.5, 0.42, 0.06], comparison={c: [0.5, 0.42, 0.06] for c in holdout})
    )
    with mock_patch("style.train", return_value=failed):
        report = cli(p, "resume", "--execute")
        assert report["action"] == "review_validation" and not report["ready"]
        assert not report["validation"]["passed"] and report["revision"] == 0
        assert set(report["suggested"]) <= set(holdout) and len(report["suggested"]) == 12
        assert Path(report["repair_pdf"]).is_file() and Path(report["preview"]).is_file()
        assert "package" not in cli(p, "export") and not (p / "versions").exists()
    # Restore only this synthetic test fixture. The real model runs immediately after.
    write(p / "project.json", state)
    print("PASS failed holdout blocks export and keeps preview and focused supplement", flush=True)


def test_notes(tmp, full):
    p = tmp / "笔记 项目"
    init = cli(p, "init", "--name", "墨水测试", "--source", "notes")
    assert (
        init["stage"] == "awaiting_notes" and not init["missing_pages"] and "templates" not in init
    )
    img = p / "原始扫描"
    img.mkdir()
    try:
        list(notes.source_files([p / "samples"], p))
    except ValueError:
        pass
    else:
        raise AssertionError("generated samples treated as scans")
    first = SETS["compact"][90:160]
    path = img / "private-marker.png"
    save(path, sheet(first, "grid", rot=1))
    one = cli(p, "import", "--execute", "--files", img)
    assert one["pages"] == 1 and one["stage"] == "supplement"
    assert 12 <= one["accepted"] <= len(first), one["statistics"]
    assert Path(one["preview"]).is_file() and Path(one["repair_pdf"]).is_file()
    assert not (p / "versions").exists()
    assert len(one["suggested"]) + one["unique_han"] == 300
    assert cli(p, "repair", "--auto")["extra_form"] == one["repair_pdf"]
    assert cli(p, "import", "--files", path)["files"][0]["skip"]
    rotated = img / "other-name.png"
    with Image.open(path) as original_image:
        save(rotated, np.rot90(np.asarray(original_image), 3))
    assert cli(p, "import", "--files", rotated)["files"][0]["skip"] == "重复页"
    state = read(p / "project.json")
    assert "private-marker" not in json.dumps(state)
    assert set(state["samples"]).issubset(first)
    choices = [(c, row[0]) for c, row in state["notes"]["pool"].items() if c in state["samples"]]
    original, item = choices[0]
    patch = tmp / "决策.json"
    write(
        patch,
        {
            "token": notes.token(state),
            "changes": [{"id": notes.key(original, item), "char": original}],
        },
    )
    cli(p, "review", "--decisions", patch)
    try:
        cli(p, "review", "--decisions", patch)
    except ValueError:
        pass
    else:
        raise AssertionError("stale decisions accepted")
    wrong, candidate = choices[1]
    cli(p, "review", "--reject", notes.key(wrong, candidate))
    assert wrong not in read(p / "project.json")["samples"]
    state = read(p / "project.json")
    c, it = choices[2]
    other = next(t for t in H if t not in state["samples"])
    cli(p, "review", "--select", notes.key(c, it), "--as-char", other)
    edited = read(p / "project.json")
    assert edited["samples"][other] == it["image"] and c not in edited["samples"]
    # Correct it again through the public interface, using the new candidate ID.
    cli(p, "review", "--select", notes.key(other, it), "--as-char", c)
    assert read(p / "project.json")["samples"][c] == it["image"]
    print(
        "PASS rotated grid, preview, import by folder, duplicate, correction and stale decisions",
        flush=True,
    )

    text = SETS["standard"][210:280]
    printed = sheet(text, printed=True)
    assert not ocr.extract(printed)[0], "printed text was accepted"
    table = sheet(text)
    for x in range(50, 1480, 350):
        cv.line(table, (x, 50), (x, table.shape[0] - 50), 17, 3)
    for y in range(50, table.shape[0], 122):
        cv.line(table, (50, y), (1450, y), 17, 3)
    assert not ocr.extract(table)[0], "table was accepted"
    a = Image.fromarray(sheet(text, "ruled", rot=2, seed=941))
    b = Image.fromarray(sheet(text, "ruled", rot=3, seed=524))
    pdf = img / "private-marker.pdf"
    Image.init()
    a.save(pdf, save_all=True, append_images=[a, b], resolution=240, quality=96)
    with mock_patch(
        "notes.images", return_value=[ValueError("private-marker"), np.zeros((65, 98), np.uint8)]
    ):
        errors = cli(p, "resume", "--execute", "--files", pdf)
        assert errors["action"] == "check_files" and errors["pages"] == 1
        assert [v["page"] for v in errors["files"] if "error" in v] == [1, 2]
        assert "private-marker" not in str(errors["files"])
    original_images = notes.images

    def damaged_middle(file, **options):
        for i, page in enumerate(original_images(file, **options), 1):
            yield ValueError("private-marker") if i == 2 else page

    with mock_patch("notes.images", side_effect=damaged_middle):
        partial = cli(p, "resume", "--execute", "--files", pdf)
    assert partial["pages"] == 3 and partial["action"] == "check_files"
    assert [t["page"] for t in partial["files"] if "error" in t] == [2]
    from pypdfium2 import PdfPage

    with mock_patch.object(PdfPage, "render", autospec=True, side_effect=PdfPage.render) as render:
        two = cli(p, "import", "--files", pdf)
        assert render.call_count == 1, "completed PDF pages were rendered again"
    assert two["files"][0]["skip"] == two["files"][2]["skip"] == "已处理"
    assert two["pages"] == 3 and two["files"][1].get("skip"), two["files"]
    assert two["unique_han"] > one["unique_han"], two["statistics"]
    state = read(p / "project.json")
    assert state["samples"][original] == item["image"] and state["origins"][original] == "confirmed"
    assert not set(two["suggested"]) & set(state["samples"])
    # Use only the most recent supplement batch. A previous PDF must remain usable.
    active = state["batches"][Path(two["repair_pdf"]).stem.split("-")[-1]]
    chars = {code: state["patches"][code] for code in active}
    assert "".join(chars.values()) == two["suggested"]
    simulate("standard", tmp / "补填", 0, (Path(two["repair_pdf"]), chars))
    fixed = cli(p, "import", "--files", tmp / "补填")
    assert fixed["ready"] and fixed["unique_han"] == 300, str(fixed)[:900]
    assert cli(p, "inspect")["origins"]["template"] == len(two["suggested"])
    print("PASS multipage PDF, two rotations, repeated page and individual repair", flush=True)
    check_failed_validation(p, read(p / "project.json"))
    result = cli(p, "resume", "--execute") if full else cli(p, "model")
    assert result["validation"]["passed"] and result["model"]["holdout"] == 30, result
    print("PASS mixed project", result["validation"], flush=True)
    if full:
        verify_package(p, result)
        print("PASS mixed source export and portable project", flush=True)


def only_notes(tmp, full):
    p = tmp / "免补写"
    folder = tmp / "笔记"
    cli(p, "init", "--source", "notes", "--name", "纸上山水")
    text = "".join(dict.fromkeys(SETS["standard"][:540] + SETS["table"][:1000]))
    for i in range(7):
        start = 112 * i
        save(
            folder / f"page-{i}.png",
            sheet(
                text[start : start + 112], ("plain", "grid", "ruled")[i % 3], seed=13 + i, rot=i % 4
            ),
        )
    info = cli(p, "import", "--files", folder)
    assert info["ready"] and info["unique_han"] >= 300, str(info)[:1300]
    assert not info["missing_pages"] and not info["suggested"] and "repair_pdf" not in info
    assert not set(read(p / "project.json")["samples"]) - set(text[:784])
    n = 40 if info["unique_han"] >= 540 else 30
    result = cli(p, "resume", "--execute") if full else cli(p, "model")
    assert result["validation"]["passed"] and result["model"]["holdout"] == n, result
    assert result["model"]["training"] == info["unique_han"] - n
    print("PASS notes only", info["unique_han"], result["validation"], flush=True)
    if full:
        verify_package(p, result)
        print("PASS notes-only export", flush=True)


if __name__ == "__main__":

    def offline(event, args):
        if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
            raise AssertionError("Network access during offline font processing")

    sys.addaudithook(offline)
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--case", choices=("mixed", "notes", "both"), default="both")
    args = parser.parse_args()
    sets()
    with tempfile.TemporaryDirectory() as d:
        if args.case != "notes":
            test_notes(Path(d), args.full)
        if args.case != "mixed":
            only_notes(Path(d), args.full)
