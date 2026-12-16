"""Page-level checkpoints and a private candidate index for unstructured notes."""

import base64
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import ocr
from PIL import Image
from common import ROOT, read, write
from coverage_han import HAN, coverage
from platforms import ocr_limit
from scan import cv, images, np, register, registered, sample


def empty():
    return dict(pool={}, pages={}, inputs={}, rejected=[])


def validate(s):
    state = s["notes"]
    if set(s["origins"]) - set(s["samples"]) or set(s["origins"].values()) - {
        "note",
        "template",
        "confirmed",
    }:
        raise ValueError("无效的样本来源")
    for c, row in state["pool"].items():
        if c not in HAN or len(row) > 3:
            raise ValueError("候选索引损坏")
        for item in row:
            if (
                not re.fullmatch("[0-9a-f]{64}", item["image"])
                or item["grade"] not in ("A", "B")
                or not 0 <= item["score"] <= 1.001
            ):
                raise ValueError("无效的候选字")
    for c in s["samples"]:
        s["origins"].setdefault(c, "confirmed")


def token(s):
    # A saved correction sheet should never silently override a newer selection.
    x = [s["id"], s["samples"], s["origins"], s["notes"]["pool"]]
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()


def key(c, item):
    return f"{ord(c):04X}-" + item["image"][:16]


def source_files(paths, p):
    generated = tuple(p / name for name in ("samples", "versions", "试字预览", "采集资料", "补写"))
    for name in paths:
        f = Path(name).expanduser().resolve()
        if not f.is_dir():
            yield f
            continue
        if f == p or f.is_relative_to(ROOT) or any(f.is_relative_to(root) for root in generated):
            raise ValueError("请选择存放扫描件的文件夹，避免导入项目输出或安装文件")
        for path in sorted(f.iterdir()):
            if (
                path.is_file()
                and not path.is_symlink()
                and not path.name.startswith(".")
                and not getattr(path.stat(), "st_file_attributes", 0) & 2
                and path.suffix.lower() in (".pdf", ".jpg", ".jpeg", ".png")
            ):
                yield path


def file_id(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def page_id(a):
    # Hash original pixels. Resampling can round differently after a rotation,
    # or make sparse pages with different tiny annotations look identical.
    def fingerprint(rotated):
        h = hashlib.sha256(str(rotated.shape).encode("ascii"))
        h.update(np.ascontiguousarray(rotated))
        return h.hexdigest()

    return min(fingerprint(np.rot90(a, k)) for k in range(4))


def set_sample(s, c, image, origin):
    if image != s["samples"].get(c) or origin != s["origins"].get(c):
        s["dirty"] = True
        if image:
            s["samples"][c] = image
            s["origins"][c] = origin
            s["issues"].pop(c, None)
        else:
            s["samples"].pop(c, None)
            s["origins"].pop(c, None)


def promote(p, s, c):
    if s["origins"].get(c) in ("confirmed", "template"):
        return
    choices = [t for t in s["notes"]["pool"].get(c, ()) if t["grade"] == "A"]
    if not choices:
        return
    if len(choices) > 1:
        # Prefer a representative over a visually atypical but confident crop.
        feats = np.array([ocr.stamp(sample(p, item["image"])) for item in choices])
        ids = np.argmax(
            np.array([item["score"] for item in choices]) + 0.14 * (feats @ feats.T).mean(1)
        )
        best = choices[int(ids)]
    else:
        best = choices[0]
    set_sample(s, c, best["image"], "note")


def rank(s, c, candidates):
    # Keep manual selections even when three newer scores are higher.
    keep = s["samples"].get(c) if s["origins"].get(c) == "confirmed" else None
    candidates.sort(key=lambda v: (v["image"] != keep, v["grade"], -v["score"], v["image"]))
    del candidates[3:]


def collect(p, s, items):
    pool = s["notes"]["pool"]
    rejected = set(s["notes"]["rejected"])
    touched = set()
    for c, tile, grade, score in sorted(items, key=lambda t: t[0]):
        data = cv.imencode(".png", tile)[1].tobytes()
        h = hashlib.sha256(data).hexdigest()
        item = dict(image=h, grade=grade, score=score)
        if h in rejected:
            continue
        candidates = pool.setdefault(c, [])
        if any(v["image"] == h for v in candidates):
            continue
        candidates.append(item)
        rank(s, c, candidates)
        if item in candidates:
            dst = p / "samples" / (h + ".png")
            if not dst.exists() or file_id(dst) != h:
                temp = dst.with_suffix(".new")
                temp.write_bytes(data)
                temp.replace(dst)
            touched.add(c)
    for c in sorted(touched):
        promote(p, s, c)


def looks_like_form(a):
    # A damaged studio sheet must not fall through to OCR of the printed labels.
    small = cv.resize(a, (560, 560), interpolation=cv.INTER_AREA)
    corners = [small[:60, :60], small[:60, -60:], small[-60:, :60], small[-60:, -60:]]
    markers = 0
    for corner in corners:
        comps = cv.connectedComponentsWithStats(np.uint8(corner < 80))[2]
        if any(
            5 <= w <= 19 and 5 <= h <= 19 and area > 0.76 * w * h for x, y, w, h, area in comps[1:]
        ):
            markers += 1
    return markers >= 3


def process_page(p, s, row, a, replace):
    state = s["notes"]
    if isinstance(a, Exception):
        raise a
    if a.ndim != 2 or min(a.shape) < 128:
        raise ValueError("笔记图像过小")
    code = page_id(a)
    if code in state["pages"]:
        row["skip"] = "重复页"
        return code
    try:
        form, page = register(a)
    except ValueError:
        form = None
    if form:
        row["type"] = "template"
        registered(p, s, row, form, page, replace)
    elif looks_like_form(a):
        row["error"] = "疑似工坊采集表，页码无法读取。请重新扫描该页。"
    else:
        row["type"] = "notes"
        items, counts = ocr.extract(a)
        collect(p, s, items)
        row.update(counts)
        state["pages"][code] = counts
    return code


INPUT_ERRORS = (OSError, RuntimeError, ValueError, Image.DecompressionBombError, cv.error)


def ingest(p, s, files, replace=False, progress=False):
    if reason := ocr_limit():
        raise RuntimeError(reason)
    state = s["notes"]
    rows = []
    for number, src in enumerate(source_files(files, p), 1):
        try:
            fid = file_id(src)
            completed = state["inputs"].setdefault(fid, {})
            if completed.get("done") and not replace:
                rows.append(dict(input=number, skip="文件已导入"))
                continue
            failed = False
            checkpoint = {} if replace else completed
            for idx, a in enumerate(images(src, checkpoint=checkpoint), 1):
                row = dict(input=number, page=idx)
                rows.append(row)
                if str(idx) in checkpoint:
                    row["skip"] = "已处理"
                    continue
                try:
                    code = process_page(p, s, row, a, replace)
                except INPUT_ERRORS as exc:
                    row.update(
                        error="此页无法处理，请检查图像尺寸、清晰度或运行 doctor。",
                        kind=type(exc).__name__,
                    )
                if "error" not in row:
                    completed[str(idx)] = code
                else:
                    failed = True
                    completed.pop(str(idx), None)
                    completed.pop("done", None)
                # Atomic checkpoints allow a bad page to be retried independently.
                write(p / "project.json", s)
                if progress:
                    print(
                        json.dumps({**row, "selected": len(s["samples"])}, ensure_ascii=False),
                        file=sys.stderr,
                        flush=True,
                    )
            if not failed:
                completed["done"] = True
            write(p / "project.json", s)
        except INPUT_ERRORS as e:
            # Never serialize paths, PDF metadata or text from an exception.
            rows.append(
                dict(input=number, error="无法读取文件，请检查格式和权限。", kind=type(e).__name__)
            )
    if not rows:
        raise ValueError("没有可导入的 PDF、JPG 或 PNG 文件")
    return rows


def apply_decisions(p, s, decisions):
    if not isinstance(decisions, list) or not decisions:
        raise ValueError("校对清单为空")
    pool = s["notes"]["pool"]
    by_id = {key(c, t): (c, t) for c, items in pool.items() for t in items}
    used, targets, actions = set(), set(), []
    for line in decisions:
        ident, target = line["id"], line["char"]
        if ident not in by_id or ident in used:
            raise ValueError("候选编号无效或重复，请刷新校对页")
        if not isinstance(target, str) or (target and (target not in HAN or target in targets)):
            raise ValueError("每个目标汉字只能选择一个候选，且须在支持范围内")
        c, item = by_id[ident]
        if target:
            targets.add(target)
        used.add(ident)
        actions.append((c, item, target))
    for c, item, target in actions:
        h = item["image"]
        if target != c:
            pool[c].remove(item)
            if not pool[c]:
                del pool[c]
            if s["samples"].get(c) == h and s["origins"].get(c) != "template":
                set_sample(s, c, None, None)
                promote(p, s, c)
            if h not in s["notes"]["rejected"]:
                s["notes"]["rejected"].append(h)
    for c, item, target in actions:
        if target:
            set_sample(s, target, item["image"], "confirmed")
            choices = pool.setdefault(target, [])
            if all(t["image"] != item["image"] for t in choices):
                choices.append({**item, "grade": "B"})
            rank(s, target, choices)
    return len(actions)


def review(p, s, args):
    if args.decisions:
        batch = read(args.decisions)
        if batch.get("token") != token(s):
            raise ValueError("项目或候选字已有变化，请重新打开最新校对页")
        actions = batch["changes"]
    elif args.select or args.reject:
        ident = args.select or args.reject
        if not re.fullmatch("[A-F0-9]{4,6}-[a-f0-9]{16}", ident):
            raise ValueError("请从校对页复制候选编号")
        c = chr(int(ident.split("-")[0], 16))
        actions = [{"id": ident, "char": (args.as_char or c) if args.select else ""}]
    else:
        return 0
    return apply_decisions(p, s, actions)


def status(p, s):
    stats = Counter()
    state = s["notes"]
    for values in state["pages"].values():
        stats.update(values)
    info = coverage(s["samples"])
    suggestions = info.pop("suggested")
    candidates = sum(len(row) for row in state["pool"].values())
    pending = sum(c not in s["samples"] for c in state["pool"])
    validation = s.get("validation", {})
    if validation.get("signature") != sample_signature(s):
        validation = {}
    if validation and not validation["passed"]:
        suggestions = validation["suggested"]
    return dict(
        pages=len(state["pages"]),
        statistics=dict(stats),
        coverage=info,
        unique_han=info["unique_han"],
        candidates=candidates,
        pending_chars=pending,
        origins=dict(Counter(s["origins"].values())),
        suggested=suggestions,
        validation={k: v for k, v in validation.items() if k not in ("signature", "suggested")},
    )


def sample_signature(s):
    return hashlib.sha256(json.dumps(s["samples"], sort_keys=True).encode()).hexdigest()


def assess(s, model):
    """Compare the disjoint holdout before allowing a font revision to be emitted."""
    hold = model["holdout"]
    shape, logratio, pen = hold["median"]
    passed = shape >= 0.61 and logratio <= 0.37 and pen <= 0.058

    def loss(c):
        sim, ratio, thickness = hold["comparison"][c]
        return 1 - sim + 0.6 * ratio + 4 * thickness

    worst = sorted(hold["comparison"], key=loss, reverse=True)
    s["validation"] = dict(
        signature=sample_signature(s),
        passed=bool(passed),
        median=hold["median"],
        holdout=len(worst),
        suggested="" if passed else "".join(worst[:12]),
    )
    return bool(passed)


def preview(p, s):
    """Self-contained local review. No raw page, location or original text order."""
    out = p / "试字预览"
    out.mkdir(exist_ok=True)
    dest = out / "笔记校对与试字.html"
    images = {}
    selected = {}
    candidates = []

    def thumbnail(h):
        if h not in images:
            mask = sample(p, h)
            if mask is None or mask.shape != (180, 180):
                raise ValueError("笔迹切片已损坏")
            data = cv.imencode(".png", 255 - mask)[1].tobytes()
            images[h] = base64.b64encode(data).decode()
        return h

    for c, h in sorted(s["samples"].items()):
        selected[c] = thumbnail(h)
    for c, items in sorted(s["notes"]["pool"].items()):
        for item in items:
            candidates.append(
                dict(
                    id=key(c, item),
                    char=c,
                    image=thumbnail(item["image"]),
                    grade=item["grade"],
                    score=item["score"],
                )
            )
    data = dict(
        token=token(s),
        name=s["name"],
        selected=selected,
        origins=s["origins"],
        images=images,
        candidates=candidates,
        han="".join(sorted(HAN)),
    )
    html = (ROOT / "engine/notes.html").read_text(encoding="utf8")
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    temp = dest.with_suffix(".new")
    temp.write_text(html.replace("@@STATE@@", text), encoding="utf8")
    temp.replace(dest)
    return str(dest)
