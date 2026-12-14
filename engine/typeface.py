"""TrueType output with source separation, versioned names and UTF-32 cmap."""

import string
import unicodedata as ud
from datetime import date

from common import ALL, SETS, H, S, digest, location, paths, read, write
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from marks import mark
from PIL import ImageFont
from scan import cv, np, sample, tight
from style import render

spaces = " \xa0\u3000"


def metrics(c, a, model):
    x, y, w, h = cv.boundingRect(a)
    if c in H:
        scale = np.clip(model["scale"] * 5.55, 4, 14)
        f = min(881 / max(w, h), scale * 0.55 + 794 / max(w, h) * 0.45)
        if c in "丨丿丶冫亻讠阝忄氵扌犭刂纟钅衤礻亠冖艹宀灬":
            f = min(5.55, 865 / max(w, h))
        return (1000, w * f, h * f, 365)
    cm = ud.normalize("NFKC", c)
    ch = ud.normalize("NFD", cm)[0]
    ratio = w / h
    full = 0xFF00 < ord(c) < 0xFFEF
    W = min(835, max(275, ratio**0.74 * 633))
    L = 10
    T = 680
    if ch in string.ascii_lowercase + "αβγδεζηθικλμνξοπρστυφχψω":
        L = -162 if ch in "gjpqyβγζημξρφχψ" else -7
        T = 700 if ch in "bdfhijkltβδθλζξ" or ch != cm else 493
        W = min(675, max(130, ratio**0.78 * (T - L) * 0.91))
        if ch in "ilι":
            W = 151
    elif ch in string.ascii_uppercase + "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ" + "0123456789":
        if ch != cm:
            T = 886
        W = min(780, max(210, ratio**0.65 * 650))
        if ch in "IΙ":
            W = 235
        if ch in "0123456789":
            W = 435 if ch != "1" else 202
    elif c in "、，。；：！？,.!:;?·⋅•‘’“”°′″‴" + chr(96) + chr(39) + chr(34) + "．" or cm in (
        chr(34),
        chr(39),
    ):
        W, L, T = {
            ",": (135, -52, 130),
            "、": (190, 12, 224),
            ".": (90, 0, 90),
            "。": (206, 15, 218),
            "·": (100, 290, 390),
            "⋅": (91, 291, 382),
            "•": (169, 251, 420),
            "!": (134, 0, 696),
            "?": (389, 0, 690),
            ":": (110, 25, 485),
            ";": (135, -54, 485),
            "°": (208, 485, 694),
        }.get(cm, (221 if c in '“”″‴"' else 112, 520, 708))
    elif c in "()[]{}|∣∤∥‖∫∬∭∮∯⌈⌉⌊⌋⟦⟧⟨⟩〈〉《》「」『』【】〔〕（）［］｛｝｜":
        L = -108
        T = 773
        W = 76 if cm in "|∣" else 350 if c in "∫" else 650 if c in "∭∬∮∯" else 298
    elif c in "-–—−_…⋯－＿" or cm in ("-", "_"):
        L = -70 if cm == "_" else 310
        T = L + (97 if c in "…⋯" else 55)
        W = 931 if c == "—" else 385 if cm == "-" else 705
    elif c in "√∛∜∑∏∐∇∆":
        W, L, T = 710, -66, 749
    elif c in "ℂℕℙℚℝℤ𝔼𝕍℃￥¥€$%&@":
        W = 613
    else:
        W = min(782, max(325, ratio * 555))
        ht = min(723, max(180, W / max(0.2, ratio)))
        if cm in "∞∝":
            W = 725
            ht = 382
        if cm in "∶⋮":
            W = 90
            ht = 548
        if cm in "=≠≡≈":
            ht = 337
            W = 640
        if cm in "+×÷±∓":
            ht = 554
            W = 569
        if c in "●○〇∘□⊞⊠⊕⊖⊗⊙△▽◇":
            W = ht = 250 if c == "∘" else 680
        L = 335 - ht * 0.5
        T = L + ht
    if c in "¹²³⁰ⁱ⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢᵣᵤᵥⱼ":
        sub = c in "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢᵣᵤᵥⱼ"
        W *= 0.62
        L, T = (v * 0.56 + (-144 if sub else 434) for v in (L, T))
    adv = (
        1000
        if full or c in "。，！？、；：「」『』《》【】"
        else 590
        if c in "0123456789"
        else round(W + max(68, min(158, W * 0.205)))
    )
    return adv, W, T - L, (L + T) * 0.5


def vector(c, im, m, personal):
    a = tight(im)
    if not a.size:
        raise ValueError("空轮廓 " + c)
    if min(a.shape) < 6:
        a = cv.resize(a, None, fx=4, fy=4)
    adv, W, ht, cy = metrics(c, im, m)
    h, w = a.shape
    pen = TTGlyphPen(None)
    binary = cv.threshold(cv.GaussianBlur(np.pad(a, 5), (5, 5), 0.91), 114, 255, cv.THRESH_BINARY)[
        1
    ]
    contours, tree = cv.findContours(binary, cv.RETR_TREE, cv.CHAIN_APPROX_SIMPLE)
    n = 0
    for i, q in enumerate(contours):
        if abs(cv.contourArea(q)) < 2:
            continue
        q = cv.approxPolyDP(q, 0.74, True).reshape(-1, 2).astype(float)
        if len(q) < 3:
            continue
        q = (q - [5 + (w - 1) / 2, 5 + (h - 1) / 2]) * [W / w, -ht / h] + [adv * 0.5, cy]
        j = tree[0, i, 3]
        depth = 0
        while j >= 0:
            depth += 1
            j = tree[0, j, 3]
        if (cv.contourArea(q.astype("float32"), oriented=True) > 0) == (depth % 2 == 0):
            q = q[::-1]
        mid = np.rint((q + np.roll(q, -1, axis=0)) * 0.5).astype(int)
        pen.moveTo(tuple(mid[-1]))
        for pt, end in zip(np.rint(q).astype(int), mid):
            pen.qCurveTo(tuple(pt), tuple(end))
        pen.closePath()
        n += 1
    if not n:
        raise ValueError("无法提取轮廓 " + c)
    g = pen.glyph()
    g.recalcBounds(None)
    return g, (int(adv), int(g.xMin))


def newfont(name, uid, revision, letters, glyphs, widths, path, extended):
    ps = "Ink" + uid[:10] + ("Plus" if extended else "Raw") + "-Regular"
    fb = FontBuilder(1000, isTTF=True)
    mp = {ord(c): ("uni%04X" if ord(c) < 65536 else "u%05X") % ord(c) for c in letters + spaces}
    order = [".notdef"] + list(mp.values())
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(mp)
    pen = TTGlyphPen(None)
    pen.moveTo((82, 0))
    pen.lineTo((82, 692))
    pen.lineTo((577, 692))
    pen.lineTo((577, 0))
    pen.closePath()
    pen.moveTo((130, 50))
    pen.lineTo((528, 50))
    pen.lineTo((528, 642))
    pen.lineTo((130, 642))
    pen.closePath()
    glyph = {".notdef": pen.glyph()}
    metrics = {".notdef": (660, 82)}
    for k, key in mp.items():
        c = chr(k)
        if c in spaces:
            glyph[key] = TTGlyphPen(None).glyph()
            metrics[key] = (1000 if k == 12288 else 320, 0)
        else:
            glyph[key] = glyphs[c]
            metrics[key] = widths[c]
    fb.setupGlyf(glyph)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=960, descent=-250)
    version = "1.%03d" % revision
    names = {
        1: name,
        2: "Regular",
        3: version + ";HFST;" + ps,
        4: name,
        5: "Version " + version,
        6: ps,
        16: name,
        17: "Regular",
    }
    if extended:
        names.update(
            {
                0: "Copyright (C) 1999 Arphic Technology Co., Ltd. Modified "
                + str(date.today())
                + " with new hand samples, redrawn median strokes, symbols, layout and name. No warranty.",
                13: "Arphic Public License. See ARPHICPL.TXT.",
            }
        )
    fb.setupNameTable(names, mac=False)
    for key in [1, 4, 16]:
        fb.font["name"].setName(name, key, 3, 1, 2052)
    fb.setupOS2(
        sTypoAscender=960,
        sTypoDescender=-250,
        sTypoLineGap=0,
        usWinAscent=960,
        usWinDescent=250,
        fsType=0,
        achVendID="HFST",
    )
    fb.setupPost()
    fb.font["head"].fontRevision = float(version)
    fb.save(str(path))


def build(p, s):
    root = location(p, s)
    m = read(root / "model.json")
    raw = s["samples"]
    name = s["name"]
    g = {}
    w = {}
    for c, key in raw.items():
        g[c], w[c] = vector(c, sample(p, key), m, True)
    personal = "".join(c for c in ALL if c in raw)
    newfont(
        name + "原稿版", s["id"], s["revision"], personal, g, w, root / (name + "原稿版.ttf"), False
    )
    d = paths()
    for c in ALL:
        if c in raw:
            continue
        im = render(c, d, m) if c in d else mark(c, m)
        g[c], w[c] = vector(c, im, {**m, "scale": 1}, False)
    newfont(name, s["id"], s["revision"], ALL, g, w, root / (name + ".ttf"), True)
    groups = {
        "亲笔原稿": personal,
        "建模汉字与部首": "".join(c for c in H if c not in raw),
        "通用补充符号": "".join(c for c in S if c not in raw),
    }
    write(root / "groups.json", groups)
    return {k: len(v) for k, v in groups.items()}


def verify(p, s):
    root = location(p, s)
    name = s["name"]
    results = {}
    gb = set(
        "".join(
            bytes([x, y]).decode("gb2312", "ignore")
            for x in range(176, 248)
            for y in range(161, 255)
        )
    )
    if (
        len(gb) != 6763
        or len(set(H)) != 7120
        or len(set(S)) != 491
        or not (set(SETS["table"][:6500]) | gb) <= set(H)
        or len(set(H) & set(SETS["table"][6500:])) != 495
    ):
        raise ValueError("字库覆盖异常")
    previous = {}
    for raw in [True, False]:
        title = name + ("原稿版" if raw else "")
        file = root / (title + ".ttf")
        ft = TTFont(file, checkChecksums=2)
        for tag in ft.keys()[1:]:
            ft[tag]
        cm = ft.getBestCmap()
        chars = set(s["samples"] if raw else ALL)
        if set(map(chr, cm)) != chars | set(spaces):
            raise ValueError("编码不符")
        for t in [1, 4, 16]:
            if ft["name"].getName(t, 3, 1, 2052).toUnicode() != title:
                raise ValueError("内部名称不符")
        for c in chars:
            key = cm[ord(c)]
            gl = ft["glyf"][key]
            width = ft["hmtx"][key][0]
            if not gl.numberOfContours or not (
                0 <= gl.xMin < gl.xMax <= width and -250 <= gl.yMin < gl.yMax <= 960
            ):
                raise ValueError(
                    "越界或空白 " + c + str((gl.xMin, gl.xMax, width, gl.yMin, gl.yMax))
                )
            if raw:
                previous[c] = gl.compile(ft["glyf"])
            elif c in previous and gl.compile(ft["glyf"]) != previous[c]:
                raise ValueError("原稿不一致 " + c)
        for sz in (21, 58):
            face = ImageFont.truetype(str(file), sz)
            for c in chars:
                if not face.getmask(c).getbbox():
                    raise ValueError("无法渲染 " + c + str(sz))
        results[title] = {"visible": len(chars), "sha256": digest(file)}
        ft.close()
    write(root / "checks.json", results)
    return results
