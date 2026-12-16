"""A4 layout in millimetres. Position and encoding functions shared with the scanner."""

from functools import lru_cache

from common import RES, ROOT, bits, cells, layout, split, title, write
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ink = "#162e36"
teal = "#07665f"
red = "#a24b28"
muted = "#455d64"
line = "#cad9d7"


@lru_cache
def fonts():
    for n in ["SC", "Math"]:
        pdfmetrics.registerFont(TTFont(n, str(RES / (n + ".ttf"))))


def font(c):
    fonts()
    return next((f for f in ("SC", "Math") if ord(c) in pdfmetrics.getFont(f).face.charWidths), "")


class Page:
    def __init__(self, path, title):
        fonts()
        self.c = Canvas(str(path), pagesize=A4, invariant=True, pageCompression=1)
        self.c.setTitle(title)
        self.c.setAuthor("个人手写字体工坊")

    def text(self, x, y, s, size=10, color=ink, align="l", face="SC", maxw=179):
        s = str(s)
        w = pdfmetrics.stringWidth(s, face, size) / mm
        if w > maxw:
            size *= maxw / w
        self.c.setFillColor(color)
        self.c.setFont(face, size)
        dict(l=self.c.drawString, c=self.c.drawCentredString, r=self.c.drawRightString)[align](
            x * mm, (297 - y) * mm, s
        )

    def box(self, x, y, w, h, color, stroke=0):
        self.c.setFillColor(color)
        self.c.setStrokeColor(color)
        self.c.setLineWidth(0.43)
        self.c.rect(x * mm, (297 - y - h) * mm, w * mm, h * mm, fill=1 - stroke, stroke=stroke)

    def label(self, x, y, c, size):
        f = font(c)
        if not f:
            import unicodedata

            alt = unicodedata.normalize("NFKC", c)
            if c == "✗":
                alt = "×"
            self.text(x, y - 1.4, alt, 10, ink, "c", maxw=8)
            self.text(x, y + 0.35, "U+%04X" % ord(c), 4, muted, "c")
            return
        self.text(x, y, c, size, ink, "c", f, 9)

    def next(self):
        self.c.showPage()

    def save(self):
        self.c.save()

    def heading(self, tag, title, desc):
        self.box(15, 14, 180, 0.65, ink)
        self.text(15, 23, "INK   /   01     •     " + tag, 10, teal)
        self.text(195, 23, "个人手写字体工坊     /     1.2", 9, muted, "r")
        self.text(15, 39, title, 22)
        self.text(15, 49, desc, 10, muted)

    def foot(self, n):
        self.box(15, 276, 180, 0.27, line)
        self.text(15, 283, "HANDWRITING   /   FONT STUDIO     +     本机离线处理", 8, muted)
        self.text(195, 283, "%02d" % n, 9, teal, "r")


def form(pdf, mode, pages, patch=False):
    a = Page(pdf, "手写字体逐字采集表")
    start = 0
    train, req = split(mode)
    headings = (
        ["基础字形与部件", "部件与包围结构", "复杂字与独立留样"]
        if mode == "compact"
        else [
            "基础笔画与常用字",
            "常见偏旁与组合",
            "包围结构与走向",
            "上下结构与重心",
            "左右结构与复杂字",
            "补充汉字与独立留样",
        ]
    )
    headings += ["英文、数字与标点", "希腊字母与数学符号"]
    for i, (code, text) in enumerate(pages.items()):
        for x in (11, 199):
            for y in (11, 286):
                a.box(x - 2.35, y - 2.35, 4.7, 4.7, "#000000")
        for j, v in enumerate(bits(int(code))):
            if v == "1":
                a.box(17 + j * 2.9, 9.9, 2.05, 2.2, "#000000")
        a.text(
            193,
            12.4,
            "INK     /     " + title(mode) + "     •     %02d  /  %02d" % (i + 1, len(pages)),
            9,
            teal,
            "r",
        )
        a.text(15.5, 22.1, "补写与替换" if patch else headings[i], 15)
        a.text(
            194,
            21.9,
            "编号 %05d" % int(code)
            if patch
            else ("选写" if start >= req else "必写")
            + "     %03d – %03d" % (start + 1, start + len(text)),
            10,
            red if patch else teal,
            "r",
        )
        if len(text) <= 90:
            a.text(
                15.5,
                29,
                "仅补写本批次的字。请用黑笔写在样字下方，保持平常笔迹，扫描后交回原项目。"
                if patch else "请用黑笔写在样字下方，保持平常笔迹。橙色为独立留样。选写字符可以留空。",
                8.8,
                muted,
            )
        for j, (c, x, y) in enumerate(cells(text)):
            pos = start + j
            alt = train <= pos < req and not patch
            bg = "#f9eadf" if alt else "#e8f1ef" if pos < req or patch else "#e9edf8"
            a.box(x, y - 6.49, 16, 6.49, bg)
            a.text(
                x + 0.65, y - 2.4, "%03d" % (pos + 1), 6.3, red if alt else muted, face="Helvetica"
            )
            a.label(x + 10.35, y - 1.65, c, 13 if pos < req or patch else 14)
            a.box(x, y, 16, 16, "#a1b3b5", 1)
        a.text(16, 280, "一格一字，离边框至少 1 毫米。可分批交回，不要涂改页码。" if patch else
               "黑笔写在样字下方，离边框至少 1 毫米。橙色留样字请照常书写。", 8.4, muted)
        a.text(
            16,
            286.6,
            "A4 实际大小打印    /    保留四角黑块及页码    /    建议 300 至 600 dpi",
            8,
            teal,
        )
        a.box(171, 284.5, 20, 0.2, ink)
        a.box(171, 283.5, 0.2, 2, ink)
        a.box(191, 283.5, 0.2, 2, ink)
        a.text(181, 282.3, "20 mm", 7.8, muted, "c")
        a.next()
        start += len(text)
    a.save()


def templates(dest, mode):
    dest.mkdir(parents=True, exist_ok=True)
    pages = layout(mode)
    form(dest / "逐字采集表.pdf", mode, pages)
    a = Page(dest / "一页参考清单.pdf", "采集清单")
    n, m = split(mode)
    a.heading(
        "CAPTURE   /   " + title(mode),
        "我的手写字库   ·   " + title(mode),
        f"{n} 个建模汉字   +   {m - n} 个独立留样字   +   180 个选写字符。请在配套采集表上书写。",
    )
    mapping = []
    k = 0
    for i, (code, t) in enumerate(pages.items()):
        y = 58 + i * (26.7 if len(pages) == 8 else 39)
        a.box(15, y, 180, 0.22, line)
        a.text(15, y + 8, "%02d" % (i + 1), 14, teal, face="Helvetica-Bold")
        a.text(15, y + 16, "必写" if k < m else "选写", 9, muted)
        for j, (c, x, cy) in enumerate(cells(t)):
            col = (j // 10) % 3
            row = j // 30
            a.label(
                38 + 54 * col + (j % 10) * 5.14,
                y + 7.6 + row * (7.1 if len(pages) == 8 else 8.8),
                c,
                10.7,
            )
            mapping.append(
                dict(
                    page=i + 1,
                    code=int(code),
                    id=k + 1,
                    char=c,
                    unicode="U+%04X" % ord(c),
                    x_mm=round(x, 2),
                    y_mm=round(cy, 2),
                    size_mm=16,
                    split="train" if k < n else "holdout" if k < m else "optional",
                )
            )
            k += 1
    a.foot(1)
    a.save()
    write(dest / "字符与格位.json", mapping)
    examples(dest)


def examples(dest):
    a = Page(dest / "书写与扫描指南.pdf", "书写与扫描")
    a.heading(
        "GUIDE",
        "先写得自然，再扫得清楚",
        "逐字采集表需要打印。本页和一页参考清单供查看，无需一起回传。",
    )
    for i, (t, ls) in enumerate(
        [
            (
                "按实际大小打印",
                [
                    "选择 A4 单面，缩放设为 100%。用尺子检查底部标尺是否为 20 毫米。",
                    "精简版前 3 页必写，标准版前 6 页必写。最后两页可以不写。",
                ],
            ),
            (
                "在样字下方写一个字",
                [
                    "选择黑色中性笔。用平时写字的速度和大小，笔画与格线至少相距 1 毫米。",
                    "橙色样字也需要写。写错请留空，后面可以单独补写。",
                ],
            ),
            (
                "扫描或拍照",
                [
                    "扫描建议 300 至 600 dpi，保存为 PDF、PNG 或 JPG。多页可以合并。",
                    "拍照时将纸张放平，使用浅色背景，四角黑块和顶部编码都要清晰完整。",
                ],
            ),
            (
                "交给本机工坊",
                [
                    "把文件保存到本机，告诉 Agent 当前项目和文件路径。请勿把空白清单一起导入。",
                    "若有提示，只需按异常清单补写。使用补写表时请交回对应项目。",
                ],
            ),
        ]
    ):
        y = 67 + i * 43 + (29 if i >= 2 else 0)
        a.text(15, y, "0%d" % (i + 1), 13, red, face="Helvetica-Bold")
        a.text(29, y, t, 13, teal)
        for j, note in enumerate(ls):
            a.text(29, y + 10 + j * 7.5, note, 10, maxw=165)
    for x, z, txt, good in [
        (29, 28, "合适，四周留白", True),
        (87, 50, "过大，笔画压线", False),
        (145, 8, "过小，细节难辨", False),
    ]:
        a.box(x, 135, 16, 16, muted, 1)
        a.text(x + 8, 143 + z * 0.12, "木", z, ink, "c")
        a.text(x + 20, 145, txt, 8.4, teal if good else red)
    a.text(15, 264, "示意字仅演示占格大小，请按自己的习惯书写。", 9, muted)
    a.foot(1)
    a.save()


if __name__ == "__main__":
    for key in ("compact", "standard"):
        templates(ROOT / "templates" / title(key), key)
