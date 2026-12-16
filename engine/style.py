"""Fit stroke width, geometry, axis lean and relative component positions per writer."""

from common import SETS, H, paths, split
from scan import cv, np, sample, tight


def geom(paths):
    z = np.vstack(paths)
    lo = z.min(0)
    size = np.maximum(z.max(0) - lo, 1)
    q = [(a - lo) / size for a in paths]
    length = sum(np.linalg.norm(np.diff(a, axis=0), axis=1).sum() for a in q)
    r = np.clip(np.log(size[0] / size[1]), -1.65, 1.65)
    return q, np.array(
        [
            1,
            r,
            abs(r),
            min(2, length / 6),
            min(2, len(q) / 9),
            min(1.2, size[0] / 850),
            min(1.2, size[1] / 850),
        ]
    )


def prepare(d, c):
    return geom([np.asarray(p, dtype=float) * [1, -1] for p in d[c] if len(p) > 1])


def properties(a):
    x, y, w, h = cv.boundingRect(a)
    dist = cv.distanceTransform(a, cv.DIST_L2, 5)
    vals = dist[(dist >= cv.dilate(dist, np.ones((3, 3), np.uint8)) - 0.03) & (dist >= 1.39)]
    pen = max(2, float(np.median(vals) * 2 - 1)) if vals.size else 3.0
    ys, xs = np.where(a)
    return np.array([w, h, pen, xs.mean() - x - w / 2, ys.mean() - y - h / 2])


def slopes(a):
    lines = cv.HoughLinesP(a, 1, np.pi / 180, threshold=25, minLineLength=35, maxLineGap=3)
    if lines is None:
        return [], []
    hl = []
    vl = []
    for x, y, u, v in lines[:, 0]:
        if abs(u - x) > 29 and abs(v - y) < abs(u - x) * 0.25:
            hl.append((v - y) / (u - x))
        if abs(v - y) > 30 and abs(u - x) < abs(v - y) * 0.28:
            vl.append((u - x) / (v - y))
    return hl, vl


def fit(p, s, d, chars):
    X = []
    Y = []
    bias = []
    hs = []
    vs = []
    rough = []
    term = []
    gravity = []
    for c in chars:
        m = sample(p, s["samples"][c])
        q, f = prepare(d, c)
        props = properties(m)
        Y.append(props[:3])
        X.append(f)
        gravity.append(props[3:] / props[:2])
        a = tight(m)
        yy, xx = np.where(a)
        xy = np.column_stack([xx, yy]) / np.array(a.shape[::-1])
        coords = np.vstack(
            [
                np.linspace(x, y, 5 + int(np.linalg.norm(x - y) * 40))
                for path in q
                for x, y in zip(path, path[1:])
            ]
        )
        grid = np.linspace(0, 1, 9)
        dif = np.quantile(xy, grid, axis=0) - np.quantile(coords, grid, axis=0)
        bias.append(dif - np.linspace(dif[0], dif[-1], len(dif)))
        h, v = slopes(m)
        hs += h
        vs += v
        # Profile local contour curvature and terminal taper using distance ridges.
        edges = cv.findContours(m, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
        for edge in edges:
            if len(edge) < 12:
                continue
            per = cv.arcLength(edge, True)
            rough.append(per / (cv.arcLength(cv.approxPolyDP(edge, 1.6, True), True) + 0.01))
        dist = cv.distanceTransform(m, cv.DIST_L2, 5)
        for path in q:
            u, vv = path[-1]
            y0, x0 = np.argwhere(m > 0).min(axis=0)
            ix = int(x0 + u * props[0])
            iy = int(y0 + vv * props[1])
            r = round(props[2] * 0.9 + 2)
            term.append(2 * dist[max(0, iy - r) : iy + r, max(0, ix - r) : ix + r].max() / props[2])
    X = np.asarray(X)
    Y = np.asarray(Y)
    med = np.median(Y, 0)
    model = np.linalg.solve(X.T @ X + np.diag([0, 0.68, 0.68, 0.65, 0.65, 0.65, 0.65]), X.T @ Y)
    return dict(
        count=len(chars),
        widthHeightPen=med.tolist(),
        coef=model.tolist(),
        scale=round(float(np.clip(143 / np.max(med[:2]), 0.82, 2.1)), 5),
        bias=np.clip(np.median(bias, 0), -0.09, 0.09).tolist(),
        gravity=np.median(gravity, 0).tolist(),
        tilt=float(np.clip(np.median(hs or [0]), -0.2, 0.2)),
        lean=float(np.clip(np.median(vs or [0]), -0.25, 0.25)),
        curve=float(np.clip(np.median(rough or [1.05]), 1, 1.3)),
        terminal=float(np.clip(np.median(term or [1]), 0.68, 1.23)),
    )


def stroke(path):
    # Round off corners without replacing short hooks.
    path = np.asarray(path)
    if len(path) <= 2:
        return path
    a, b, c = path[:-2], path[1:-1], path[2:]
    return np.vstack(
        [
            path[0],
            np.stack(
                (b * 0.79 + a * 0.21, b * 0.91 + (a + c) * 0.045, b * 0.79 + c * 0.21), 1
            ).reshape(-1, 2),
            path[-1],
        ]
    )


def render(c, d, m):
    q, f = prepare(d, c)
    scale = m["scale"]
    med = np.array(m["widthHeightPen"]) * scale
    pred = (f @ np.asarray(m["coef"])) * scale
    wh = np.clip(0.84 * pred[:2] + 0.16 * med[:2], (78, 80), (151, 155))
    if c in "丨丿丶冫亻讠阝忄氵扌犭刂纟钅衤礻亠冖艹宀灬":
        wh = np.array(
            {
                "丨": (5, 143),
                "丿": (80, 142),
                "丶": (43, 49),
                "冫": (52, 132),
                "亻": (55, 145),
                "讠": (63, 130),
                "阝": (65, 145),
                "忄": (56, 140),
                "氵": (46, 134),
                "扌": (66, 144),
                "犭": (70, 145),
                "刂": (60, 148),
                "纟": (69, 129),
                "钅": (69, 140),
                "衤": (76, 145),
                "礻": (69, 138),
                "亠": (135, 38),
                "冖": (129, 41),
                "艹": (140, 52),
                "宀": (132, 67),
                "灬": (134, 44),
            }[c]
        )
    pen = np.clip(0.6 * med[2] + 0.4 * pred[2], 4.3, max(5.9, 13.6 - 0.39 * len(q)))
    wh = np.maximum(wh - pen, 1)
    rng = np.random.default_rng(ord(c) * 217)
    lag = np.asarray(m["bias"])
    a = np.zeros((188, 188), np.uint8)
    noise = np.clip(1.25 - (m["curve"] - 1) * 3, 0.55, 1.2)
    grid = np.linspace(0, 1, 9)
    rot = rng.uniform(-0.025, 0.025) + m["tilt"] * 0.72
    shear = m["lean"] * 0.84 + rng.uniform(-0.023, 0.023)
    for path in q:
        z = path.copy()
        for j in (0, 1):
            z[:, j] += np.interp(path[:, j], grid, lag[:, j]) * 0.82
        xy = (z - 0.5) * wh
        xy = xy @ np.array([[1, rot], [shear, 1]]) + 94
        xy += rng.normal(0, noise, size=(1, 2)) + rng.normal(0, noise * 0.57, size=xy.shape)
        thick = round(pen * rng.uniform(0.9, 1.07))
        ps = np.rint(stroke(xy)).astype("int32")
        cv.polylines(a, [ps], False, 255, thick, cv.LINE_AA)
        cv.circle(a, ps[-1], round(thick * 0.5 * m["terminal"]), 255, -1, cv.LINE_AA)
    return cv.threshold(a, 122, 255, cv.THRESH_BINARY)[1]


def quality(ref, pred):
    u = properties(ref)
    v = properties(pred)
    a = cv.resize(tight(ref), (56, 56))
    b = cv.resize(tight(pred), (56, 56))
    a = cv.GaussianBlur(a, (11, 11), 2.4).astype(float)
    b = cv.GaussianBlur(b, (11, 11), 2.4).astype(float)
    return [
        float(np.sum(a * b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-7)),
        float(abs(np.log(u[0] / u[1] * v[1] / v[0]))),
        float(abs(u[2] / max(u[:2]) - v[2] / max(v[:2]))),
    ]


def train(p, s):
    d = paths()
    if s.get("source") == "notes":
        from coverage_han import split_notes

        learning, testing = split_notes(s["samples"])
    else:
        t = SETS[s["mode"]]
        n, k = split(s["mode"])
        learning, testing = t[:n], t[n:k]
    base = fit(p, s, d, learning)
    results = {}
    for c in testing:
        results[c] = quality(sample(p, s["samples"][c]), render(c, d, base))
    used = learning + testing
    model = fit(p, s, d, used + "".join(c for c in s["samples"] if c in H and c not in used))
    model["holdout"] = {
        "initial_fit": base,
        "comparison": results,
        "median": np.round(np.median(list(results.values()), 0), 5).tolist(),
    }
    return model
