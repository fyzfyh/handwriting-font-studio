"""Optional large import test using 105 different, public-stroke images and a forced stop."""

import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "engine"), str(HERE)]

import notes
from common import SETS, read
from note_fixture import save, sheet
from notes_regression import cli


def run(folder):
    p = folder / "百页项目"
    inputs = folder / "多页材料"
    text = SETS["standard"][:540] + SETS["table"][:1600]
    cli(p, "init", "--source", "notes")
    for i in range(105):
        sample = text[i * 18 : i * 18 + 18]
        save(
            inputs / f"{i:03}.png",
            sheet(sample, ("ruled", "plain", "grid")[i % 3], seed=i + 17, rot=i % 4, cols=9),
        )
    original = notes.images
    count = 0

    def interrupt(file, **options):
        nonlocal count
        for img in original(file, **options):
            if count == 12:
                raise KeyboardInterrupt()
            count += 1
            yield img

    notes.images = interrupt
    try:
        cli(p, "import", "--files", inputs)
    except KeyboardInterrupt:
        pass
    finally:
        notes.images = original
    before = read(p / "project.json")["notes"]["pages"]
    assert len(before) == 12
    print("PASS interruption after 12 pages", flush=True)
    info = cli(p, "import", "--files", inputs, "--progress")
    assert sum("skip" in item for item in info["files"]) == 12
    after = read(p / "project.json")
    assert before.items() <= after["notes"]["pages"].items()
    assert info["pages"] == 105 and info["ready"], str(info)[:1200]
    assert max(len(x) for x in after["notes"]["pool"].values()) <= 3
    again = cli(p, "import", "--files", inputs)
    assert all(item.get("skip") for item in again["files"])
    assert again["accepted"] == info["accepted"]
    result = cli(p, "model")
    assert result["validation"]["passed"]
    print("PASS 105-page recovery, deduplication and validation", result["model"], flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
