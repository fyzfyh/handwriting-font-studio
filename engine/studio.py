"""Handwriting Font Studio offline command interface."""

import argparse
import hashlib
import json
import secrets
import shutil
import sys
import traceback
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from platforms import VERSION, current_target, ocr_limit, verify_manifest
from common import (
    ALL,
    ROOT,
    SETS,
    H,
    S,
    check_name,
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

    host = current_target()
    import cv2
    import ocr
    import pypdfium2
    from fontTools.ttLib import TTFont
    from paper import fonts

    for face in ("SC.ttf", "Math.ttf"):
        with TTFont(ROOT / "resources" / face) as font:
            if not font.getBestCmap():
                raise RuntimeError(f"参考字库无效: {face}")

    fonts()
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
        verify_manifest()
    return dict(
        version=VERSION,
        target=host,
        platform=platform.machine(),
        runtime=platform.python_version(),
        opencv=cv2.__version__,
        ocr=ocr.doctor(),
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

    if s.get("source") == "notes":
        import notes

        details = notes.status(p, s)
        first = not (details["pages"] or s["samples"] or s["issues"])
        if first:
            details["suggested"] = ""
        ready = not first and not details["suggested"]
        stage = "awaiting_notes" if first else "supplement" if not ready else (
            "ready" if s["dirty"] else s["stage"])
        info = dict(project=str(p), name=s["name"], mode=s["mode"], source="notes",
                    revision=s["revision"], accepted=len(s["samples"]), ready=ready,
                    stage=stage, missing_pages=[], **details,
                    issues={c: v["reason"] for c, v in s["issues"].items()})
        if info["issues"]:
            info["review"] = review(p, s)
        if details["suggested"]:
            info["repair_pdf"] = patch(p, s, details["suggested"])
        if stage == "export" and ready:
            info["package"] = str(location(p, s) / s["name"] / "完整字体包.zip")
        return info

    n, k = split(s["mode"])
    missing = [int(key) for key in list(layout(s["mode"]))[:-2] if key not in s["seen"]]
    need = [c for c in SETS[s["mode"]][:k] if c not in s["samples"] and c not in s["issues"]]
    issues = {c: z["reason"] for c, z in s["issues"].items()}
    ready = not (missing or need or issues)
    info = dict(
        project=str(p),
        source="template",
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
    if a.source and cmd != "init":
        raise ValueError("--source 只用于创建项目")
    if cmd == "init":
        if a.source == "notes" and (reason := ocr_limit()):
            raise RuntimeError(reason)
        if p.exists() and any(p.iterdir()):
            raise ValueError("项目目录已存在内容。请使用 resume 或新目录")
        s = dict(
            schema=2 if a.source == "notes" else 1,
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
        if a.source == "notes":
            import notes

            s.update(source="notes", notes=notes.empty(), origins={})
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
            (s["schema"], s.get("source", "template")) not in ((1, "template"), (2, "notes"))
            or s["mode"] not in ("compact", "standard")
            or not re.fullmatch("[0-9a-f]{20}", s["id"])
        ):
            raise ValueError("项目版本或标识无效")
        for item in [*s["samples"].values(), *(v["image"] for v in s["issues"].values())]:
            if not re.fullmatch("[a-f0-9]{64}", item):
                raise ValueError("无效样本标识")
    use_notes = s.get("source") == "notes"
    if use_notes:
        import notes

        notes.validate(s)
    elif cmd in ("preview", "review") or a.auto:
        raise ValueError("模板项目请使用 inspect 或 repair。笔记采集请新建 --source notes 项目。")
    result = {}
    if cmd == "template" or (cmd == "init" and not use_notes):
        result["templates"] = templates(p, s)
    if cmd == "review":
        result["changes"] = notes.review(p, s, a)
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
                if use_notes:
                    s["origins"][c] = "confirmed"
                s["issues"].pop(c)
                s["dirty"] = True
            for c in a.drop or "":
                if not use_notes and c in SETS[s["mode"]][: split(s["mode"])[1]] and c not in s["samples"]:
                    raise ValueError("必写字需要补写")
                s["issues"].pop(c, None)
    if a.files:
        from scan import ingest

        if use_notes:
            result["files"] = notes.ingest(p, s, a.files, cmd == "repair", a.progress)
        else:
            result["files"] = ingest(p, s, a.files, cmd == "repair")
        write(f, s)
    elif cmd == "import":
        raise ValueError("请用 --files 指定文件")
    info = status(p, s)
    write(f, s)
    if use_notes:
        if (cmd in ("preview", "review") or a.files
                or (cmd in ("inspect", "resume") and (s["samples"] or s["notes"]["pool"]))):
            result["preview"] = notes.preview(p, s)
        if a.auto and info.get("repair_pdf"):
            result["extra_form"] = info["repair_pdf"]
    if result.get("files") and any(v.get("error") for v in result["files"]):
        return dict(**info, **result, action="check_files")
    if cmd in ("resume", "import") and a.execute:
        cmd = "export"
    steps = ["model", "build", "verify", "export"]
    if cmd in steps and info["ready"]:
        import delivery
        import style
        import typeface

        fitted = None
        if use_notes and (s["dirty"] or s["stage"] == "pending"):
            fitted = style.train(p, s)
            if not notes.assess(s, fitted):
                info = status(p, s)
                write(f, s)
                return dict(**info, **result, action="review_validation")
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
                m = fitted or style.train(p, s)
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
        if use_notes:
            result["action"] = ("submit_notes" if info["stage"] == "awaiting_notes"
                                else "review_validation" if info["validation"].get("passed") is False
                                else "review_or_supplement")
        else:
            result["action"] = "submit_pages" if info["missing_pages"] else "review_cells"
    return dict(**info, **result)


def arguments(argv=None):
    ap = argparse.ArgumentParser(description="Handwriting Font Studio")
    ap.add_argument(
        "command",
        choices="doctor init template import inspect preview review repair model build verify export resume".split(),
    )
    ap.add_argument("--project", "-p")
    ap.add_argument("--mode", choices=["standard", "compact"], default="standard")
    ap.add_argument("--source", choices=["template", "notes"])
    ap.add_argument("--name", default="我的手写体")
    ap.add_argument("--files", nargs="+")
    ap.add_argument("--chars")
    ap.add_argument("--accept")
    ap.add_argument("--drop")
    review = ap.add_mutually_exclusive_group()
    review.add_argument("--select")
    review.add_argument("--reject")
    review.add_argument("--decisions")
    ap.add_argument("--as-char")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--progress", action="store_true", help="逐页将进度 JSON 写到 stderr")
    ap.add_argument("--execute", action="store_true")
    ap.add_argument("--debug", action="store_true")
    return ap.parse_args(argv)


def main():
    a = arguments()
    try:
        if (a.select or a.reject or a.decisions or a.as_char) and a.command != "review":
            raise ValueError("候选字更改请使用 review")
        if a.as_char and not a.select:
            raise ValueError("--as-char 需要 --select 指定候选编号")
        if a.auto and (a.command != "repair" or a.chars):
            raise ValueError("请单独使用 repair --auto")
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
