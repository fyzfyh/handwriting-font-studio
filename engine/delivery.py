import base64
import html
import json
import shutil
import zipfile
from datetime import date

from common import ALL, RES, ROOT, digest, layout, location, read, title, write
from paper import Page, ink, red, teal
from PIL import Image, ImageDraw, ImageFont


def proof(out, s, g):
    name = s["name"]
    a = Image.new("RGB", (1550, 980), "#fbf9f2")
    dr = ImageDraw.Draw(a)

    def line(x, y, t, sz, f="SC", col=ink, limit=1360):
        src = RES / "SC.ttf" if f == "SC" else out / (f + ".ttf")
        font = ImageFont.truetype(str(src), sz)
        if font.getlength(t) > limit:
            font = ImageFont.truetype(str(src), int(sz * limit / font.getlength(t)))
        dr.text((x, y), t, font=font, fill=col, anchor="ls")

    dr.rectangle((80, 63, 1470, 66), fill=ink)
    line(80, 116, "INK    /    %04d      +      个人手写字体工坊" % s["revision"], 26, "SC", red)
    line(1100, 116, "7,611 个字符   /   本机生成", 26, "SC", teal)
    line(75, 298, name if set(name) <= set(ALL + " ") else "山川日月，纸上有光", 142, name)
    line(75, 449, "我把春天写进了日记里。风吹过来，花就开了。", 64, name)
    dr.rectangle((80, 505, 1470, 507), fill="#c8d2d0")
    for i, (label, t, face) in enumerate(
        [
            (
                "亲笔原稿",
                "山川日月  木火水田  一二三十"
                if set("山川日月木火水田一二三十") <= set(g["亲笔原稿"])
                else "  ".join(g["亲笔原稿"][:12]),
                name + "原稿版",
            ),
            ("建模补字", "  ".join((g["建模汉字与部首"][200:900:61])[:12]), name),
            ("中英混排", "你好，世界！   Hello, World!    0123456789", name),
            ("数学符号", "α + β = γ       y = x² + 2x + 1       x ∈ ℝ", name),
        ]
    ):
        y = 606 + 94 * i
        line(80, y, label, 27, "SC", teal)
        line(284, y, t, 56, face, ink, 1175)
    dr.rectangle((80, 934, 1470, 936), fill=ink)
    a.save(out / "字体效果样张.png")


def sections(pdf, tag, heading, desc, groups, number=1):
    pdf.heading(tag, heading, desc)
    y = 67
    for i, (title_, rows) in enumerate(groups):
        pdf.text(15, y, "%02d" % (i + 1), 12, red, face="Helvetica-Bold")
        pdf.text(29, y, title_, 13, teal, maxw=165)
        for line in rows:
            y += 8.3
            pdf.text(29, y, line, 10, ink, maxw=165)
        y += 14
    if y > 288:
        raise ValueError("报告内容过长")
    pdf.foot(number)
    pdf.next()


def report(out, s, g, m):
    name = s["name"]
    hold = m["holdout"]
    r = hold["median"]
    note = s.get("source") == "notes"
    source = "笔记与补写" if note else title(s["mode"])
    originals = [f"{k}   /   {len(v)} 个字符" for k, v in g.items()]
    if note:
        origins = list(s["origins"].values())
        originals.append(f"笔记自动选入 {origins.count('note')} 字，人工核对 {origins.count('confirmed')} 字，采集表 {origins.count('template')} 字。")
    a = Page(out / "字体质量报告.pdf", "字体质量报告")
    sections(
        a,
        "QUALITY   /   %04d" % s["revision"],
        name + "   ·   质量报告",
        source + "   /   " + str(date.today()) + "    ·    自动检查范围与留样对比",
        [
            (
                "字库覆盖",
                [
                    "扩展版共 7,611 个可见字符，另有 3 种空格。一级 3,500 字、二级 3,000 字、三级 495 字。",
                    "另含 125 个表外汉字及部首和 491 个其他字符。GB 2312 所有 6,763 个汉字均已覆盖。",
                ],
            ),
            ("字形来源", originals),
            (
                "独立留样对比",
                [
                    f"首次拟合用了 {hold['initial_fit']['count']} 个汉字，另留 {len(hold['comparison'])} 个字对比。完成对比后按亲笔原字入库。",
                    f"留样中位数    /    结构余弦值 {r[0]:.3f}     宽高比对数差 {r[1]:.3f}     归一化笔宽差 {r[2]:.3f}",
                    "结构指标比较归一化后的灰度分布，越接近 1 越相似。两项差值越小越接近，不代表识别准确率。",
                ],
            ),
            (
                "自动检查",
                [
                    "已检查编码、字体名称、轮廓边界、亲笔字一致性和两个字号下的非空渲染。",
                    "建模字只近似个人风格。笔记可能误识别、缺笔或混入印刷体，请重点核对常用字和人名。"
                    if note else "建模字只近似个人风格。格位映射无法保证字义正确，请重点复核人名、复杂字及公式。",
                ],
            ),
        ],
    )
    a.save()
    a = Page(out / "字体安装说明.pdf", "字体安装说明")
    sections(
        a,
        "USE",
        "安装与使用",
        name,
        [
            (
                "先查看实排效果",
                [
                    "用浏览器打开离线试字.html。关掉“区分来源”查看单色效果。",
                    "红色表示该版本缺字，系统可能调用其他字体代显。",
                ],
            ),
            (
                "安装到 Windows 或 Mac",
                [
                    "Windows 双击 TTF 选择安装。Mac 双击 TTF，在“字体册”中验证并安装。",
                    f"重新打开编辑软件，查找“{name}”。原稿版只含已采集字符，可单独安装。",
                    "请保留旧版文件。遇到同名字体，按系统提示处理重复项。",
                ],
            ),
            (
                "继续补字",
                [
                    "保留原项目文件夹。告诉 Agent 要补写的字符，填写补写表后再提交给该项目。",
                    "也可解压本包，将“建模工程”作为项目目录继续。旧版本在原项目的 versions 目录中。",
                ],
            ),
            (
                "隐私与来源",
                [
                    "试字页面、字体及建模工程含有个人笔迹。请自行保管，谨慎分享。",
                    "扩展版使用公开笔画中线，详细许可与修改说明见“许可与来源”。数学符号适用于行内排字。",
                ],
            ),
        ],
    )
    a.save()


def export(p, s):
    name = s["name"]
    base = location(p, s)
    out = base / name
    out.mkdir(exist_ok=True)
    g = read(base / "groups.json")
    m = read(base / "model.json")
    checks = read(base / "checks.json")
    page = (ROOT / "engine/studio.html").read_text(encoding="utf-8-sig")
    for key, title_ in [("PLUS", name), ("RAW", name + "原稿版")]:
        f = base / (title_ + ".ttf")
        if digest(f) != checks[title_]["sha256"]:
            raise ValueError("字体已更改，请重新核验")
        shutil.copyfile(f, out / f.name)
        page = page.replace("@@" + key + "@@", base64.b64encode(f.read_bytes()).decode())
    page = (
        page.replace("@@DATA@@", json.dumps(g, ensure_ascii=False).replace("<", "\\u003c"))
        .replace("@@NAME@@", html.escape(name))
        .replace("@@VER@@", "1.%03d" % s["revision"])
        .replace("@@DATE@@", str(date.today()))
        .replace(
            "@@LICENSE@@", html.escape((ROOT / "licenses/ARPHICPL.TXT").read_text(encoding="ascii"))
        )
    )
    (out / "离线试字.html").write_text(page, encoding="utf8")
    sources = ""
    if s.get("source") == "notes":
        for key, label in [("note", "笔记自动选入"), ("confirmed", "人工核对"), ("template", "采集表")]:
            text = "".join(c for c in g["亲笔原稿"] if s["origins"][c] == key)
            sources += f"\n\n{label}  /  {len(text)}\n" + "\n".join(
                text[i : i + 24] for i in range(0, len(text), 24))
    (out / "字符收录清单.txt").write_text(
        "\n\n".join(
            f"{k}  /  {len(t)}\n" + "\n".join(t[i : i + 24] for i in range(0, len(t), 24))
            for k, t in g.items()
        ) + sources,
        encoding="utf-8-sig",
    )
    proof(out, s, g)
    report(out, s, g, m)
    lic = out / "许可与来源"
    lic.mkdir(exist_ok=True)
    for n in [
        "ARPHICPL.TXT",
        "COPYING",
        "sources.txt",
        "Unicode.txt",
        "SC-OFL.txt",
        "Math-OFL.txt",
    ]:
        shutil.copyfile(ROOT / "licenses" / n, lic / n)
    (lic / "修改说明.txt").write_text(
        str(date.today())
        + "  本次创建 "
        + name
        + "。扩展版按用户样本重绘笔画、合并原稿、补充符号并命名。许可见 ARPHICPL.TXT。原稿版独立提取。",
        encoding="utf-8-sig",
    )
    proj = out / "建模工程"
    (proj / "samples").mkdir(exist_ok=True, parents=True)
    for h in set(s["samples"].values()):
        shutil.copyfile(p / "samples" / (h + ".png"), proj / "samples" / (h + ".png"))
    # Explicit allowlist. The private page index and unused candidates never leave the project.
    portable = {k: s[k] for k in ("schema", "mode", "name", "id", "revision")}
    portable.update(samples=dict(sorted(s["samples"].items())), stage="init", dirty=True,
                    batches={}, patches={}, issues={}, seen=[x for x in s["seen"] if x in layout(s["mode"])])
    if s.get("source") == "notes":
        from notes import empty
        portable.update(source="notes", notes=empty(), origins=dict(sorted(s["origins"].items())))
    write(proj / "project.json", portable)
    for n in ["model.json", "groups.json", "checks.json"]:
        shutil.copyfile(base / n, proj / n)
    zipname = out / "完整字体包.zip"
    with zipfile.ZipFile(zipname, "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        files = [
            out / x
            for x in (
                name + ".ttf",
                name + "原稿版.ttf",
                "离线试字.html",
                "字符收录清单.txt",
                "字体效果样张.png",
                "字体质量报告.pdf",
                "字体安装说明.pdf",
            )
        ]
        files.extend(
            lic / x
            for x in (
                "ARPHICPL.TXT",
                "COPYING",
                "sources.txt",
                "Unicode.txt",
                "SC-OFL.txt",
                "Math-OFL.txt",
                "修改说明.txt",
            )
        )
        files.extend(proj / x for x in ("project.json", "model.json", "groups.json", "checks.json"))
        files.extend(proj / "samples" / (x + ".png") for x in sorted(set(s["samples"].values())))
        for f in files:
            z.write(f, f.relative_to(base))
    with zipfile.ZipFile(zipname) as z:
        if z.testzip():
            raise ValueError("归档校验失败")
