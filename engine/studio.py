"""Handwriting Font Studio 1.0 — offline command interface."""

import argparse
import hashlib
import json
import secrets
import shutil
import sys
import traceback
from pathlib import Path

from common import (
    ALL,
    ROOT,
    SETS,
    H,
    S,
    check_name,
    digest,
    layout,
    location,
    paths,
    read,
    split,
    title,
    write,
)


def output(**kw):
    print(json.dumps(kw, ensure_ascii=False))


def doctor():
    import platform

    import cv2
    import pypdfium2
    from fontTools.ttLib import TTFont
    from paper import fonts

    for face in ("SC.ttf", "Math.ttf"):
        with TTFont(ROOT / "resources" / face) as font:
            if not font.getBestCmap():
                raise RuntimeError(f"参考字库无效: {face}")

    fonts()
    if sys.maxsize < 2**32 or sys.platform != "win32":
        raise RuntimeError("需要 Windows x64")
    if len(set(ALL)) != 7611 or set(paths()) != set(H):
        raise ValueError("公共资源不完整")
    for k in ("standard", "compact"):
        q = ROOT / "templates" / title(k)
        with pypdfium2.PdfDocument(str(q / "逐字采集表.pdf")) as d:
            if len(d) != len(layout(k)):
                raise ValueError("模板页数错误")
        if "".join(c["char"] for c in read(q / "字符与格位.json")) != SETS[k]:
            raise ValueError("模板映射错误")
    sha = ROOT / "SHA256SUMS.txt"
    if sha.exists():
        for ln in sha.read_text(encoding="utf8").splitlines():
            expected, f = ln.split("  ", 1)
            if digest(ROOT / f) != expected:
                raise ValueError("文件校验失败 " + f)
    return dict(
        version="1.0",
        platform=platform.machine(),
        runtime=platform.python_version(),
        opencv=cv2.__version__,
        integrity="passed" if sha.exists() else "development",
        han=len(H),
        symbols=len(S),
    )


def patch(p, s, chars):
    from paper import form

    chars = "".join(dict.fromkeys(c for c in chars if not c.isspace()))
    if not chars or set(chars) - set(ALL):
        raise ValueError("补写内容为空或超出支持字符 " + "".join(set(chars) - set(ALL)))
    key = hashlib.sha256(chars.encode()).hexdigest()[:12]
    pdf = p / "补写" / ("补写-" + key + ".pdf")
    batch = {}
    if key not in s["batches"]:
        for i in range(0, len(chars), 90):
            code = str(100 + secrets.randbelow(65400))
            while code in s["patches"]:
                code = str(100 + secrets.randbelow(65400))
            s["patches"][code] = chars[i : i + 90]
            batch[code] = chars[i : i + 90]
        s["batches"][key] = list(batch)
    pages = {c: s["patches"][c] for c in s["batches"][key]}
    pdf.parent.mkdir(exist_ok=True)
    if not pdf.exists():
        form(pdf, s["mode"], pages, True)
    return str(pdf)


def status(p, s):
    from scan import review

    n, k = split(s["mode"])
    missing = [int(key) for key in list(layout(s["mode"]))[:-2] if key not in s["seen"]]
    need = [c for c in SETS[s["mode"]][:k] if c not in s["samples"] and c not in s["issues"]]
    issues = {c: z["reason"] for c, z in s["issues"].items()}
    ready = not (missing or need or issues)
    info = dict(
        project=str(p),
        name=s["name"],
        mode=s["mode"],
        revision=s["revision"],
        accepted=len(s["samples"]),
        ready=ready,
        missing_pages=[x % 10 for x in missing],
        issues=issues,
        stage=(
            "awaiting_scan"
            if missing
            else "review"
            if not ready
            else "ready"
            if s["dirty"]
            else s["stage"]
        ),
    )
    if issues:
        rows = list(issues)
        info.update(review=review(p, s), repair_pdf=patch(p, s, rows))
        (p / "异常清单.txt").write_text(
            "\n".join(
                "表码 " + s["issues"][c]["code"] + "   " + c + "  U+%04X" % ord(c) + "   " + why
                for c, why in issues.items()
            ),
            encoding="utf-8-sig",
        )
        info["report"] = str(p / "异常清单.txt")
    if need and not missing:
        info["missing_repair"] = patch(p, s, need)
    if s["stage"] == "export" and not s["dirty"] and ready:
        info["package"] = str(location(p, s) / s["name"] / "完整字体包.zip")
    return info


def templates(p, s):
    folder = p / "采集资料"
    shutil.copytree(ROOT / "templates" / title(s["mode"]), folder, dirs_exist_ok=True)
    return str(folder)


def run(a):
    if a.command == "doctor":
        return doctor()
    if not a.project:
        raise ValueError("需要 --project 指定独立项目目录")
    p = Path(a.project).resolve()
    if p.is_relative_to(ROOT):
        raise ValueError("请把项目保存到安装目录之外")
    f = p / "project.json"
    cmd = a.command
    if cmd == "init":
        if p.exists() and any(p.iterdir()):
            raise ValueError("项目目录已存在内容。请使用 resume 或新目录")
        s = dict(
            schema=1,
            mode=a.mode,
            name=check_name(a.name),
            id=secrets.token_hex(10),
            samples={},
            issues={},
            seen=[],
            patches={},
            batches={},
            revision=0,
            dirty=True,
            stage="init",
        )
        (p / "samples").mkdir(parents=True, exist_ok=True)
        write(f, s)
    else:
        if not f.exists():
            raise ValueError("找不到 project.json，请核对项目目录")
        s = read(f)
        import re

        check_name(s["name"])
        if set(s["samples"]) - set(ALL) or set(s["issues"]) - set(ALL):
            raise ValueError("字集无效")
        if not 0 <= s["revision"] <= 9999 or any(
            not k.isdigit()
            or not 100 <= int(k) <= 65535
            or not 1 <= len(v) <= 90
            or set(v) - set(ALL)
            for k, v in s["patches"].items()
        ):
            raise ValueError("项目元数据无效")
        if (
            s["schema"] != 1
            or s["mode"] not in ("compact", "standard")
            or not re.fullmatch("[0-9a-f]{20}", s["id"])
        ):
            raise ValueError("项目版本或标识无效")
        for item in [*s["samples"].values(), *(v["image"] for v in s["issues"].values())]:
            if not re.fullmatch("[a-f0-9]{64}", item):
                raise ValueError("无效样本标识")
    result = {}
    if cmd in ("init", "template"):
        result["templates"] = templates(p, s)
    if cmd == "repair":
        if a.chars:
            result["extra_form"] = patch(p, s, a.chars)
        if a.accept or a.drop:
            from scan import cv, sample

            for c in a.accept or "":
                item = s["issues"][c]["image"]
                if cv.countNonZero(sample(p, item)) < 10:
                    raise ValueError("空白格不能设为有效")
                s["samples"][c] = item
                s["issues"].pop(c)
                s["dirty"] = True
            for c in a.drop or "":
                if c in SETS[s["mode"]][: split(s["mode"])[1]] and c not in s["samples"]:
                    raise ValueError("必写字需要补写")
                s["issues"].pop(c, None)
    if a.files:
        from scan import ingest

        result["files"] = ingest(p, s, a.files, cmd == "repair")
        write(f, s)
    elif cmd == "import":
        raise ValueError("请用 --files 指定文件")
    info = status(p, s)
    write(f, s)
    if result.get("files") and any(v.get("error") for v in result["files"]):
        return dict(**info, **result, action="check_files")
    if cmd == "resume" and not a.execute:
        return dict(**info, **result)
    if cmd == "resume":
        cmd = "export"
    steps = ["model", "build", "verify", "export"]
    if cmd in steps and info["ready"]:
        import delivery
        import style
        import typeface

        if s["dirty"]:
            s["revision"] += 1
            s["dirty"] = False
            s["stage"] = "pending"
            base = location(p, s)
            base.mkdir(parents=True, exist_ok=False)
            write(f, s)
        base = location(p, s)
        if not base.resolve().is_relative_to(p):
            raise ValueError("项目版本目录异常")
        if cmd == "verify" and s["stage"] in ("verify", "export"):
            result["verify"] = typeface.verify(p, s)
        for step in steps[: steps.index(cmd) + 1]:
            if s["stage"] in steps and steps.index(s["stage"]) >= steps.index(step):
                continue
            if step == "model":
                m = style.train(p, s)
                write(base / "model.json", m)
                write(base / "snapshot.json", s)
                result["model"] = dict(
                    training=m["holdout"]["initial_fit"]["count"],
                    holdout=len(m["holdout"]["comparison"]),
                    final=m["count"],
                )
            elif step == "build":
                result[step] = typeface.build(p, s)
            elif step == "verify":
                result[step] = typeface.verify(p, s)
            elif step == "export":
                delivery.export(p, s)
            s["stage"] = step
            write(f, s)
        info = status(p, s)
        result["version_dir"] = str(base)
    if not info["ready"]:
        result["action"] = "submit_pages" if info["missing_pages"] else "review_cells"
    return dict(**info, **result)


def main():
    ap = argparse.ArgumentParser(description="Handwriting Font Studio")
    ap.add_argument(
        "command",
        choices="doctor init template import inspect repair model build verify export resume".split(),
    )
    ap.add_argument("--project", "-p")
    ap.add_argument("--mode", choices=["standard", "compact"], default="standard")
    ap.add_argument("--name", default="我的手写体")
    ap.add_argument("--files", nargs="+")
    ap.add_argument("--chars")
    ap.add_argument("--accept")
    ap.add_argument("--drop")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--debug", action="store_true")
    a = ap.parse_args()
    try:
        if a.files and a.command not in ["repair", "import", "resume"]:
            raise ValueError("此命令不接收扫描文件")
        res = run(a)
        output(ok=True, **res)
    except Exception as e:
        if a.debug:
            traceback.print_exc()
        output(ok=False, error=str(e), kind=type(e).__name__)
        sys.exit(1)


if __name__ == "__main__":
    main()
