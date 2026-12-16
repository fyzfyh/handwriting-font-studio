"""Page registration, conservative structural screening and sample quality checks."""

import hashlib
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np
from common import RES, SETS, H, bits, cells, layout
from PIL import Image, ImageDraw, ImageFont, ImageOps

cv.setNumThreads(1)


def images(file, *, checkpoint=None):
    if file.suffix.lower() == ".pdf":
        import pypdfium2 as pdf

        doc = pdf.PdfDocument(str(file))
        try:
            for i in range(len(doc)):
                if checkpoint is not None and str(i + 1) in checkpoint:
                    yield None  # Keep page numbering without rendering it again.
                    continue
                try:
                    p = doc[i]
                    try:
                        w, h = p.get_size()
                        if min(w, h) <= 0:
                            raise ValueError("无效 PDF 页面尺寸")
                        b = p.render(scale=min(3580 / max(w, h), 9), grayscale=True)
                        try:
                            a = b.to_numpy().copy().reshape(b.height, b.width)
                        finally:
                            b.close()
                    finally:
                        p.close()
                except (pdf.PdfiumError, ValueError, OSError) as exc:
                    if checkpoint is None:
                        raise
                    yield exc
                    continue
                yield a
        finally:
            doc.close()
    elif file.suffix.lower() in [".jpg", ".jpeg", ".png"]:
        with Image.open(file) as im:
            im = ImageOps.exif_transpose(im)
            if "A" in im.getbands():
                w = Image.new("RGB", im.size, "white")
                w.paste(im, mask=im.getchannel("A"))
                im = w
            im.thumbnail((5100, 5100))
            yield np.asarray(im.convert("L"))
    else:
        raise ValueError("仅接收 PDF、PNG 或 JPG 文件")


def register(a):
    h, w = a.shape
    if min(w, h) < 1000:
        raise ValueError("短边不足 1000 像素，请提高分辨率")
    scale = min(1, 1700 / max(w, h))
    z = cv.resize(a, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    hh, ww = z.shape
    black = cv.threshold(z, 0, 255, cv.THRESH_OTSU + cv.THRESH_BINARY_INV)[1]
    n, labels, stats, centres = cv.connectedComponentsWithStats(black)
    cand = []
    for i in range(1, n):
        x, y, b, t, area = stats[i].tolist()
        if 0.000065 < area / (hh * ww) < 0.00135 and 0.53 < b / t < 1.92 and area / (b * t) > 0.52:
            cand.append(centres[i] / [ww, hh])
    if len(cand) < 4:
        raise ValueError("四角定位块不完整，请拍全纸张")
    from itertools import product

    near = []
    for xy in [[0, 0], [1, 0], [1, 1], [0, 1]]:
        dist = sorted([(float(np.linalg.norm(q - xy)), i) for i, q in enumerate(cand)])
        near.append([i for d, i in dist[:3] if d < 0.39])
    target = np.float32([[11, 11], [199, 11], [199, 286], [11, 286]]) * 12
    for ids in product(*near):
        corners = np.float32([cand[j] for j in ids]) * np.float32([w, h])
        if cv.contourArea(corners) < w * h * 0.28:
            continue
        for k in range(4):
            A = cv.getPerspectiveTransform(np.roll(corners, k, axis=0), target)
            stripe = cv.warpPerspective(a, A, (1330, 170), borderValue=255)
            seg = [
                stripe[125:140, x - 6 : x + 7].mean()
                for x in [round(12 * (18.02 + i * 2.9)) for i in range(31)]
            ]
            if max(seg) - min(seg) < 70:
                continue
            key = "".join("1" if x < (min(seg) + max(seg)) * 0.5 else "0" for x in seg)
            code = int(key[6:22], 2)
            if key == bits(code):
                return str(code), cv.warpPerspective(a, A, (2520, 3564), borderValue=255)
    raise ValueError("无法读取顶部页码或四角定位，检查纸张是否完整、平整且未镜像")


def tight(a):
    x, y, w, h = cv.boundingRect(a)
    return a[y : y + h, x : x + w]


def fea(a):
    a = tight(a)
    im = cv.resize(a, (40, 40), interpolation=cv.INTER_AREA)
    x = cv.resize(
        cv.dilate(im, np.ones((3, 3), np.uint8)), (8, 8), interpolation=cv.INTER_AREA
    ).astype(float)
    return x.ravel() / (np.linalg.norm(x) + 1e-6)


@lru_cache
def refs():
    f = ImageFont.truetype(str(RES / "SC.ttf"), 110)
    arr = []
    for c in SETS["standard"][:540]:
        g = f.getmask(c, mode="L")
        arr.append(fea(np.asarray(g, dtype="uint8").reshape(g.size[::-1])))
    return np.array(arr)


def clean(a, c):
    bg = cv.morphologyEx(a, cv.MORPH_CLOSE, cv.getStructuringElement(cv.MORPH_ELLIPSE, (25, 25)))
    ink = cv.subtract(bg, a)
    thresh = max(37, min(106, cv.threshold(ink, 0, 255, cv.THRESH_OTSU)[0] * 0.92))
    m = np.uint8(ink > thresh) * 255
    n, lab, t, _ = cv.connectedComponentsWithStats(m)
    areas = t[1:, 4]
    ok = areas >= max(6, min(15, areas.max(initial=0) * 0.007))
    m = (np.r_[False, ok][lab] * 255).astype("uint8")
    mass = cv.countNonZero(m)
    han = c in H
    if mass < (42 if han else 10):
        return m, "空白" if mass < 10 else "笔迹太淡或不完整"
    x, y, w, h = cv.boundingRect(m)
    if x < 2 or y < 2 or x + w >= m.shape[1] - 1 or y + h >= m.shape[0] - 1:
        return m, "疑似越界或压线"
    if mass > m.size * 0.41 or np.count_nonzero(areas > 2) > 95:
        return m, "污点过多或大面积涂改"
    if han and (max(w, h) < 43 or mass < 85 or ok.sum() > 42):
        return m, "疑似断笔、字形太小或残缺"
    if c in SETS["standard"][:540]:
        if c == "一" and h > w * 0.62:
            return m, "结构异常，请核对样字"
        if c not in "一二三" and (w > 4.8 * h or h > 5.2 * w):
            return m, "字形比例异常"
        scores = refs() @ fea(m)
        match = scores[SETS["standard"].index(c)]
        if match < 0.44 or (scores.max() > 0.95 and scores.max() - match > 0.19):
            return m, "疑似写错或缺笔，请对照样字"
    return m, None


def sample(p, item):
    return cv.imdecode(np.frombuffer((p / "samples" / (item + ".png")).read_bytes(), np.uint8), 0)


def registered(p, state, row, key, page, replace=False):
    normal = layout(state["mode"])
    row["code"] = key
    table = {**normal, **state["patches"]}
    if key not in table:
        row["error"] = "页面与项目不匹配，检查精简版、标准版及补写批次"
        return
    patch = key not in normal
    if (
        key in state["seen"]
        and not replace
        and (not patch or not set(table[key]).intersection(state["issues"]))
    ):
        row["skip"] = "重复页，已保留首次结果。如需替换请用 repair。"
        return
    rec = []
    opt = set(SETS["standard"][540:])
    for c, x, y in cells(table[key]):
        u, v = round(x * 12), round(y * 12)
        tile = page[v + 6 : v + 186, u + 6 : u + 186]
        im, msg = clean(tile, c)
        if msg == "空白" and c in opt and not patch:
            continue
        if msg and c in state["samples"] and not patch and not replace:
            row.setdefault("unchanged", []).append(c)
            continue
        buf = cv.imencode(".png", im)[1].tobytes()
        h = hashlib.sha256(buf).hexdigest()
        f = p / "samples" / (h + ".png")
        if not f.exists():
            f.write_bytes(buf)
        rec.append((c, h, msg))
    if key not in state["seen"]:
        state["seen"].append(key)
        state["dirty"] = True
    for c, h, msg in rec:
        if msg:
            if state.get("source") == "notes" and c in state["samples"]:
                continue
            state["issues"][c] = dict(image=h, reason=msg, code=key)
        else:
            if state.get("source") == "notes":
                if state["origins"].get(c) == "confirmed" and not replace and not patch:
                    continue
                state["origins"][c] = "template"
            if state["samples"].get(c) != h:
                state["dirty"] = True
            state["samples"][c] = h
            state["issues"].pop(c, None)
    row["review"] = sum(bool(x[2]) for x in rec)
    row["accepted"] = len(rec) - row["review"]


def ingest(p, state, files, replace=False):
    results = []
    for src in files:
        try:
            for idx, a in enumerate(images(Path(src))):
                row = dict(file=Path(src).name, page=idx + 1)
                results.append(row)
                try:
                    key, page = register(a)
                except ValueError as e:
                    row["error"] = str(e)
                    continue
                registered(p, state, row, key, page, replace)
        except Exception as e:
            results.append(dict(file=Path(src).name, error=str(e)))
    return results


def review(p, state):
    bad = state["issues"]
    if not bad:
        return None
    f = p / "待核对.png"
    font = ImageFont.truetype(str(RES / "SC.ttf"), 18)
    items = list(bad.items())[:60]
    a = Image.new("RGB", (1060, ((len(items) + 4) // 5) * 160), "white")
    d = ImageDraw.Draw(a)
    for i, (c, b) in enumerate(items):
        x = i % 5 * 212
        y = i // 5 * 160
        m = Image.fromarray(255 - sample(p, b["image"]))
        m.thumbnail((98, 98))
        a.paste(m, (x + 60, y + 26))
        d.text((x + 8, y), "%s  U+%04X  ·  %s" % (c, ord(c), b["code"]), font=font, fill="#136759")
        d.text((x + 8, y + 127), b["reason"][:11], font=font, fill="#994324")
    a.save(f)
    return str(f)
