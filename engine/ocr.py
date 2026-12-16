"""Local PP-OCRv6 inference. Only character masks and aggregate counts leave this module."""

from collections import Counter
from functools import lru_cache
from hashlib import sha256

from common import RES, ROOT, read
from coverage_han import HAN
from PIL import ImageFont
from platforms import ocr_limit
from scan import cv, np, fea, tight


@lru_cache(1)
def sessions():
    if reason := ocr_limit():
        raise RuntimeError(reason)
    import onnxruntime as ort

    ort.disable_telemetry_events()
    opt = ort.SessionOptions()
    opt.intra_op_num_threads = 3
    opt.inter_op_num_threads = 1
    opt.enable_cpu_mem_arena = False
    opt.enable_mem_pattern = False
    opt.log_severity_level = 3
    providers = ["CPUExecutionProvider"]
    folder = RES / "ocr"
    if not (ROOT / "TARGET").exists() and not folder.is_dir():
        folder = ROOT / ".cache/ocr"
    models = {}
    for row in (ROOT / "licenses/ocr-models.txt").read_text(encoding="utf8").splitlines()[1:]:
        name, checksum, _, _ = row.split()
        path = folder / name
        if name not in ("det.onnx", "rec.onnx") or not path.is_file():
            raise ValueError(
                "缺少本地识别模型。请使用完整离线包，源码开发请先执行 tools/fetch.py。"
            )
        if sha256(path.read_bytes()).hexdigest() != checksum:
            raise ValueError("离线识别模型校验失败，请重新解压完整安装包")
        models[path.stem] = ort.InferenceSession(str(path), sess_options=opt, providers=providers)
    chars = "\0" + read(RES / "ocr-dict.json") + " "
    if models["rec"].get_outputs()[0].shape[-1] != len(chars):
        raise ValueError("识别字典与模型不匹配")
    return models["det"], models["rec"], chars


def doctor():
    if reason := ocr_limit():
        return {"available": False, "reason": reason}
    import onnxruntime

    det, rec, chars = sessions()
    for model, shape in [(det, (1, 3, 128, 128)), (rec, (1, 3, 48, 160))]:
        out = model.run(None, {"x": np.zeros(shape, dtype=np.float32)})[0]
        if not np.isfinite(out).all():
            raise ValueError("识别模型推理异常")
    return {
        "available": True,
        "backend": "onnxruntime-cpu",
        "version": onnxruntime.__version__,
        "model": "PP-OCRv6_small_det+medium_rec",
        "dictionary": len(chars) - 2,
    }


def suppress_tables(ink):
    """Suppress connected dark table frames. Leave regular square writing grids intact."""
    h, w = ink.shape
    dark = np.uint8(ink > 125)
    horizontal = cv.morphologyEx(dark, cv.MORPH_OPEN, np.ones((1, max(72, w // 8)), np.uint8))
    vertical = cv.morphologyEx(dark, cv.MORPH_OPEN, np.ones((max(72, h // 8), 1), np.uint8))
    crosses = horizontal & vertical
    if cv.countNonZero(crosses) < 4:
        return
    frames = cv.findContours(horizontal | vertical, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]

    def bands(a):
        ids = np.flatnonzero(a)
        return ids[np.r_[True, np.diff(ids) > 3]] if ids.size else ids

    for frame in frames:
        x, y, width, height = cv.boundingRect(frame)
        if width < w * 0.18 or height < h * 0.09:
            continue
        nodes = crosses[y : y + height, x : x + width]
        xs = bands(nodes.any(0))
        ys = bands(nodes.any(1))
        if min(len(xs), len(ys)) < 2 or max(len(xs), len(ys)) < 3:
            continue
        dx, dy = np.diff(xs), np.diff(ys)
        ratio = np.median(dx) / np.median(dy)
        if (
            0.68 < ratio < 1.47
            and np.std(dx) < 0.14 * np.mean(dx)
            and np.std(dy) < 0.14 * np.mean(dy)
        ):
            continue
        ink[y : y + height, x : x + width] = 0


def flatten(a):
    """Remove uneven lighting and long ruled lines. Never erase short horizontal strokes."""
    h, w = a.shape
    side = max(h, w)
    f = min(1.0, 720 / side)
    small = cv.resize(a, None, fx=f, fy=f, interpolation=cv.INTER_AREA)
    bg = cv.morphologyEx(
        small, cv.MORPH_CLOSE, cv.getStructuringElement(cv.MORPH_ELLIPSE, (17, 17))
    )
    bg = cv.resize(cv.GaussianBlur(bg, (15, 15), 0), (w, h))
    gray = cv.divide(a, np.maximum(bg, 1), scale=250)
    ink = 255 - gray
    suppress_tables(ink)
    for axis in (0, 1):
        view = ink.T if axis else ink
        width = view.shape[1]
        # Estimate ruling colour with long openings. Preserve dark crossings of
        # lighter lines, in particular the centre stroke of 十.
        kernel = cv.getStructuringElement(cv.MORPH_RECT, (max(65, width // 7), 1))
        ruled = cv.morphologyEx(view, cv.MORPH_OPEN, kernel)
        ruled = cv.dilate(ruled, np.ones((3, 1), np.uint8))
        erase = (ruled > 20) & (view <= ruled.astype(np.int16) + 34)
        view[erase] = 0
    ink[ink < 21] = 0
    return 255 - ink


def detect(gray):
    det = sessions()[0]
    h, w = gray.shape
    scale = min(1536 / max(gray.shape), 1.8)
    nw, nh = [max(32, round(n * scale / 32) * 32) for n in (w, h)]
    a = cv.resize(gray, (nw, nh), interpolation=cv.INTER_AREA).astype(np.float32) / 255
    a = a[None, :, :] - np.float32([0.485, 0.456, 0.406])[:, None, None]
    a /= np.float32([0.229, 0.224, 0.225])[:, None, None]
    prob = det.run(None, {"x": a[None]})[0][0, 0]
    contours = cv.findContours((prob > 0.2).astype("uint8"), cv.RETR_LIST, cv.CHAIN_APPROX_SIMPLE)[
        0
    ]
    lines = []
    for contour in sorted(contours, key=cv.contourArea, reverse=True)[:3000]:
        x, y, cw, ch = cv.boundingRect(contour)
        if min(cw, ch) < 4:
            continue
        mask = np.zeros((ch, cw), np.uint8)
        cv.fillPoly(mask, [contour - (x, y)], 1)
        score = cv.mean(prob[y : y + ch, x : x + cw], mask=mask)[0]
        if score < 0.45:
            continue
        points = contour.astype(np.float32) * np.float32([w / nw, h / nh])
        center, (rw, rh), angle = cv.minAreaRect(points)
        if rh > rw:
            angle += 90
            rw, rh = rh, rw
        angle = (angle + 90) % 180 - 90
        pad = 1.4 * rw * rh / max(1, 2 * (rw + rh))
        cw, ch = round(rw + 2 * pad), round(rh + 2 * pad)
        if ch < 21 or cw < 1.65 * ch or ch > max(h, w) * 0.38:
            continue
        lines.append((center, cw, ch, angle, score))
    return lines


def crop_line(a, box):
    (x, y), width, height, angle, _ = box
    mat = cv.getRotationMatrix2D((x, y), angle, 1)
    mat[:, 2] += [width / 2 - x, height / 2 - y]
    return cv.warpAffine(a, mat, (width, height), borderValue=255)


def decode(pred, w, input_width):
    """CTC peak centres give a prior, not the final glyph boundaries."""
    ids = pred.argmax(1)
    seen = []
    prev = -1
    for i, token in enumerate(ids):
        if token:
            center = (i + 0.5) * w / pred.shape[0]
            if center > input_width + 2:
                break
            current = (int(token), float(pred[i, token]), center / input_width)
            if token != prev:
                seen.append(current)
            elif current[1] > seen[-1][1]:
                seen[-1] = current
        prev = token
    return seen


def recognize(lines):
    _, rec, chars = sessions()
    result = [None] * len(lines)
    widths = [min(3200, max(16, round(48 * im.shape[1] / im.shape[0]))) for im in lines]
    # Group short and long lines separately. Bound the large 18710-class output tensor.
    indices = sorted(range(len(lines)), key=widths.__getitem__)
    while indices:
        count = min(8, len(indices))
        while count > 1 and widths[indices[count - 1]] * count > 4608:
            count -= 1
        group, indices = indices[:count], indices[count:]
        w = max(128, ((widths[group[-1]] + 31) // 32) * 32)
        x = np.zeros((len(group), 3, 48, w), dtype=np.float32)
        for pos, i in enumerate(group):
            img = cv.resize(lines[i], (widths[i], 48), interpolation=cv.INTER_LINEAR)
            x[pos, :, :, : widths[i]] = img.astype(np.float32) / 127.5 - 1
        y = rec.run(None, {"x": x})[0]
        for pos, i in enumerate(group):
            result[i] = [
                (chars[t], conf, coord * lines[i].shape[1])
                for t, conf, coord in decode(y[pos], w, widths[i])
            ]
        del y
    return result


def content_score(tokens):
    return sum(conf for c, conf, _ in tokens if c in HAN and conf > 0.70)


def oriented_lines(gray, boxes):
    # Use character evidence to tell upright from upside down. Avoid combining
    # orthogonal headers/side notes with the dominant direction of writing.
    if not boxes:
        return [], []
    votes = [
        sum(b[1] for b in boxes if abs(b[3]) <= 22),
        sum(b[1] for b in boxes if abs(b[3]) >= 68),
    ]
    vertical = votes[1] > votes[0]
    main = [b for b in boxes if (abs(b[3]) >= 68 if vertical else abs(b[3]) <= 22)]
    main.sort(key=lambda b: -b[1] * b[4])
    lines = []
    for b in main:
        line = crop_line(gray, b)
        if vertical and b[3] < 0:
            line = cv.flip(line, -1)
        lines.append(line)
    probe = lines[:3]
    if not probe:
        return [], []
    both = recognize(probe + [cv.flip(line, -1) for line in probe])
    n = len(probe)
    normal, rotated = both[:n], both[n:]
    if sum(map(content_score, rotated)) > sum(map(content_score, normal)):
        lines = [cv.flip(line, -1) for line in lines]
        normal = rotated
    return lines, normal + recognize(lines[n:])


@lru_cache(1)
def print_font():
    return ImageFont.truetype(str(RES / "SC.ttf"), 108)


@lru_cache(8000)
def reference(c):
    glyph = print_font().getmask(c, mode="L")
    im = np.asarray(glyph, dtype=np.uint8).reshape(glyph.size[::-1])
    return fea(im), stamp(im)


def stamp(mask):
    small = cv.resize(tight(mask), (44, 44), interpolation=cv.INTER_AREA)
    values = cv.GaussianBlur(small, (5, 5), 1).ravel().astype(np.float32)
    return values / max(1, np.linalg.norm(values))


def seam(projection, expected, gap):
    r = max(1, gap * 0.24)
    xs = np.arange(max(0, int(expected - r)), min(len(projection), int(expected + r) + 1))
    if not xs.size:
        return int(np.clip(round(expected), 0, len(projection)))
    cost = projection[xs] * 10 + np.abs(xs - expected) / r
    return int(xs[cost.argmin()])


def pieces(line, tokens, debug):
    """Segment on the original pixels, checking for ink crossing either seam."""
    h, w = line.shape
    threshold = np.clip(cv.threshold(line, 0, 255, cv.THRESH_BINARY | cv.THRESH_OTSU)[0], 78, 213)
    mask = np.uint8(line <= threshold) * 255
    n, labs, stats, _ = cv.connectedComponentsWithStats(mask)
    survive = stats[:, 4] >= max(3, round(h * h * 0.0007))
    survive[0] = False
    mask = np.uint8(survive[labs]) * 255
    projection = np.count_nonzero(mask, axis=0) / h
    centres = [t[2] for t in tokens]
    mids = [
        seam(projection, (x + y) / 2, min(1.35 * h, y - x)) for x, y in zip(centres, centres[1:])
    ]
    result = []
    for (c, confidence, cx), start, end in zip(tokens, [0] + mids, mids + [w]):
        if c not in HAN or confidence < 0.66 or not start < cx < end:
            debug["uncertain"] += 1
            continue
        tile = mask[:, start:end]
        x, y, tw, th = cv.boundingRect(tile)
        if (
            max(tw, th) < max(21, 0.38 * h)
            or tw > 1.6 * h
            or min(tw, th) < 2
            or cv.countNonZero(tile) < max(32, 0.012 * h * h)
            or cv.countNonZero(tile) > 0.68 * tw * th
            and c not in "一丨"
            or y == 0
            or y + th == h
            or x == 0
            or x + tw == end - start
        ):
            debug["edge_or_noise"] += 1
            continue
        if abs(x + start + tw / 2 - cx) > h * 0.33:
            debug["alignment"] += 1
            continue
        crop = tight(tile)
        result.append((c, confidence, crop, start + x, y + th))
    return result


def upright(rows):
    # A multilingual recognizer can read sideways Han in a vertical column.
    # A good transcription alone does not establish the orientation of its ink.
    votes = []
    for c, score, crop, _, _ in sorted((v for row in rows for v in row), key=lambda v: -v[1])[:48]:
        if score < 0.8 or c in "一十口日田工二三王中":
            continue
        rough, exact = reference(c)
        votes.append(
            [
                0.55 * (fea(r) @ rough) + 0.45 * (stamp(r) @ exact)
                for r in (np.rot90(crop, i) for i in range(4))
            ]
        )
    if not votes:
        return 0, False
    scores = np.mean(votes, axis=0)
    k = int(scores.argmax())
    certain = bool(len(votes) >= 3 and scores[k] - np.partition(scores, -2)[-2] >= 0.025)
    return k if certain else 0, certain


def assess(row, k, debug):
    result = []
    for c, confidence, tile, x, y in row:
        crop = np.ascontiguousarray(np.rot90(tile, k))
        ref, exact = reference(c)
        shape = float(fea(crop) @ ref)
        if shape < 0.50:
            debug["structure"] += 1
            continue
        result.append((c, confidence, crop, shape, float(stamp(crop) @ exact), x, y))
    return result


def printed(row):
    """Detect common print, including unfamiliar typefaces with mechanical spacing."""
    if not row:
        return False
    if np.median([item[4] for item in row]) > 0.935:
        return True
    if len(row) < 5:
        return False
    heights = np.asarray([item[2].shape[0] for item in row], dtype=float)
    base = np.asarray([item[-1] for item in row])
    advance = np.diff([item[5] + item[2].shape[1] / 2 for item in row])
    unit = np.median(heights)
    centres = base - heights / 2
    if (
        len(row) >= 7
        and np.median(abs(centres - np.median(centres))) < unit * 0.021
        and np.median(abs(advance - np.median(advance))) < unit * 0.027
    ):
        return True
    return (
        np.median(abs(base - np.median(base))) < unit * 0.019
        and np.median(abs(heights - unit)) < unit * 0.035
        and np.median(abs(advance - np.median(advance))) < unit * 0.04
    )


def normalize(crop, em):
    scale = min(140 / em, 164 / max(crop.shape))
    tile = cv.resize(crop, None, fx=scale, fy=scale, interpolation=cv.INTER_LINEAR)
    tile = cv.threshold(tile, 127, 255, cv.THRESH_BINARY)[1]
    h, w = tile.shape
    out = np.zeros((180, 180), np.uint8)
    y, x = (180 - h) // 2, (180 - w) // 2
    out[y : y + h, x : x + w] = tile
    return out


def extract(a):
    """Return quality-ranked glyphs, never a transcript or page image."""
    debug = Counter()
    if min(a.shape) < 128:
        raise ValueError("笔记图像过小")
    gray = flatten(a)
    boxes = detect(gray)
    lines, text = oriented_lines(gray, boxes)
    debug["regions"] = len(boxes)
    rows = []
    for line, tokens in zip(lines, text):
        han = sum(c in HAN for c, _, _ in tokens)
        operators = sum(c in "=+×÷∑∫√≥≤±∏≈∂∞∈^" for c, _, _ in tokens)
        if han < 2 or han < 0.57 * len(tokens) or content_score(tokens) < 1.5 or operators >= 2:
            debug["other_lines"] += 1
            continue
        debug["recognized_han"] += han
        rows.append(pieces(line, tokens, debug))
    k, certain = upright(rows)
    debug["rotation_uncertain"] = int(not certain)
    ready = []
    for raw in rows:
        row = assess(raw, k, debug)
        if printed(row):
            debug["print_lines"] += 1
            continue
        if not row:
            continue
        typical = np.median([max(t[2].shape) for t in row])
        for c, line_score, crop, shape, match, _, _ in row:
            if match > 0.962 and c not in "一二三十":
                debug["print_chars"] += 1
                continue
            tile = normalize(crop, typical)
            ready.append((c, line_score, tile, shape))
    # Re-read the isolated ink without sentence context to catch label drift.
    chars = recognize([255 - cv.resize(t[2], (68, 68), interpolation=cv.INTER_AREA) for t in ready])
    results = []
    for (c, confidence, tile, shape), prediction in zip(ready, chars):
        check = prediction[0][1] if len(prediction) == 1 and prediction[0][0] == c else 0
        score = float(0.42 * confidence + 0.38 * check + 0.2 * shape)
        if check < 0.20 and confidence < 0.96:
            debug["disagree"] += 1
            continue
        # Both reads must agree, and the relative stroke layout must be plausible.
        # The score is for ranking only. It is not a calibrated probability.
        grade = "A" if certain and confidence >= 0.997 and check >= 0.993 and shape >= 0.80 else "B"
        results.append((c, tile, grade, round(score, 6)))
        debug[grade] += 1
    return results, dict(debug)
