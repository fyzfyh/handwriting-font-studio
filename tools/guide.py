"""Recreate the installation guide with the same embedded fonts as the A4 forms."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
from paper import Page, ROOT, ink, muted, red, teal

paper = "#edf5f3"
sand = "#f9f2eb"


def section(q, n, y, title, *lines):
    q.text(15, y, f"{n:02d}", 11.5, red, face="Helvetica-Bold")
    q.text(28, y, title, 13.3, teal)
    for i, text in enumerate(lines):
        q.text(28, y + 9 + 7 * i, text, 10, ink, maxw=166)


def note(q, title, detail):
    q.box(15, 247, 180, 20, sand)
    q.text(20, 255, title, 10.3, red)
    q.text(20, 262, detail, 9, ink, maxw=169)


def guide():
    q = Page(ROOT / "安装与使用说明.pdf", "个人手写字体工坊 1.2 · 安装与使用")
    q.heading("SETUP", "安装个人手写字体工坊", "按电脑类型下载一个完整 ZIP。离线包自带运行环境，无需安装 Python。")
    q.box(15, 59, 180, 12, teal)
    for x, text in zip([20, 90, 144], ["电脑", "文件名末尾", "双击启动"]):
        q.text(x, 67, text, 10, "#ffffff")
    for i, row in enumerate([
        ("Windows 10 / 11，64 位", "windows-x64.zip", "一键安装.cmd"),
        ("macOS 13+，Apple 芯片", "macos-arm64.zip", "一键安装.command"),
        ("macOS 13+，Intel 处理器", "macos-x64.zip", "一键安装.command"),
    ]):
        y = 71 + i * 13
        q.box(15, y, 180, 13, [paper, "#f7f9f8"][i % 2])
        for x, text in zip([20, 90, 144], row):
            q.text(x, y + 8.5, text, 10)
    q.text(20, 117, "Mac 上的笔记识别需要 macOS 13.4 或更高版本。13.0 至 13.3 可用模板采集。", 9, red)
    section(q, 1, 126, "核对来源并完整解压",
            "核对与离线包同批的 SHA256SUMS.txt。Windows 建议用本地短路径。",
            "在 Mac 上用“关于本机”确认芯片，再用系统归档实用工具解压。请保留解压目录。")
    section(q, 2, 161, "按上表双击一键安装，输入数字后回车",
            "1 安装全部入口，2 只选 Codex，3 只选 WorkBuddy，4 只选 DeepSeek Harness。",
            "5 只装引擎。选项 1 至 5 都含引擎。6 检查当前包，7 卸载，0 退出。")
    section(q, 3, 196, "检查环境，开始新对话",
            "双击“环境自检”。看到 ok 为 true、integrity 为 passed 后，在本机新建对话。")
    q.box(28, 214, 167, 21, paper)
    q.text(33, 227, "用我以前的扫描笔记做一套叫「山间来信」的个人手写体。", 11.2, teal)
    note(q, "Mac 首次打开可能触发系统安全提示",
         "本版未做 Apple 开发者签名和公证。请先核验下载来源，按系统提示处理，勿关闭系统保护。")
    q.foot(1)
    q.next()

    q.heading("NOTES", "用手边的笔记开始", "已有笔记可以直接导入。没有笔记，请翻到第 3 页领取打印表。")
    q.box(15, 59, 180, 26, paper)
    q.text(20, 69, "横排中文   /   白纸、横线纸和方格纸", 13, teal)
    q.text(20, 78, "支持多页 PDF、JPG、JPEG 和 PNG。建议扫描 300 至 600 dpi，照片请保持清晰、平整。", 10)
    section(q, 1, 100, "把自己的笔记放进独立文件夹",
            "尽量选择同一时期、相近书写习惯的页面。排除他人批注和敏感信息，避免大面积印刷正文。",
            "把文件或文件夹的本机路径交给 Agent。可以分批导入，中断后重交原文件即可跳过已处理页。")
    section(q, 2, 135, "查看本地试字预览",
            "工坊会对照整行和单字识别结果，每字最多保留三个候选。黑色是实际切片，红色为缺字提示。",
            "A 级可自动收录，B 级需核对。可选用、改字或排除，下载校对清单并将路径交回原项目。")
    section(q, 3, 170, "按需追加或补写",
            "以选入的不同汉字计数。重复出现的同一个字只算一次。达到 300 字后还会检查字形结构，",
            "留出 30 个字独立验证，达到 540 字留出 40 个。通过后自动生成两款字体，无需另填整套表。")
    section(q, 4, 205, "只写缺少的部分",
            "样本不足时优先追加笔记，或者打印项目最新的补写表，每页最多 90 字。写完后扫回原项目。",
            "英文、数字、希腊字母和数学符号可用选写页补充。未手写的符号由通用规则生成。")
    note(q, "请核对常用字和人名",
         "连笔、复杂公式、插图及印刷内容可能漏识或误识。预览和校对清单含个人信息，请在本机保管。")
    q.foot(2)
    q.next()

    q.heading("CAPTURE", "没有笔记时，使用 A4 采集表", "两种方案都能生成原稿版和扩展版。写得越多，字体中保留的亲笔字也越多。")
    for x, title, count, desc in [(15, "精简版", "3 页  /  300 字", "270 个建模字与 30 个留样字"),
                                  (107, "标准版", "6 页  /  540 字", "500 个建模字与 40 个留样字")]:
        q.box(x, 59, 88, 35, paper)
        q.text(x + 5, 67, title, 9.5, teal)
        q.text(x + 5, 79, count, 17, ink)
        q.text(x + 5, 89, desc, 9.5, muted)
    section(q, 1, 108, "只打印项目里的逐字采集表",
            "A4 单面，实际大小 100%。底部标尺应为 20 毫米。每套最后两页共 180 格，可选写",
            "字母、数字、标点、希腊字母及数学符号。未写的符号将按通用几何规则补齐。")
    section(q, 2, 142, "写在样字下方，一格一字",
            "用黑笔按平常习惯书写，离边框至少 1 毫米。橙色编号的留样字也要写全。",
            "不要涂改四角黑块和顶部编码。一页参考清单仅供查阅。普通笔记请用第 2 页的方式导入。")
    section(q, 3, 176, "交回扫描 PDF 或清晰照片",
            "推荐 300 至 600 dpi。JPG、PNG 照片短边至少 1,000 像素。平铺拍摄，避免反光、阴影。",
            "把本机文件路径和项目位置告诉 Agent。可分批交回，也可打乱页序。")
    section(q, 4, 210, "只处理异常格",
            "只补交缺失的必写页。对照核对图和异常清单，填写补写表并交回原项目。",
            "确认误报后可请 Agent 采纳原字。选写内容允许跳过。")
    note(q, "扫描件和成品包含个人笔迹",
         "引擎在本机离线工作。Agent 的对话与附件可能经云端处理，敏感材料建议只用本地命令行。")
    q.foot(3)
    q.next()

    q.heading("FONT LIBRARY", "试字、补写与维护", "扩展版收录 7,611 个可见字符。原稿版仅保留通过核对的亲笔字。")
    section(q, 1, 68, "先检查字体效果，再安装",
            "打开“离线试字.html”，切换两款字体，按来源区分字形。重点核对人名和常用术语。",
            "建模补字只能近似你的书写习惯，质量报告中的结构评分不代表识别准确率。",
            "双击 TTF。Windows 选择安装，Mac 在“字体册”中验证并安装。重新打开编辑软件。")
    section(q, 2, 111, "继续同一个项目",
            "请保留项目文件夹。要换成自己的原字，可以说“把山间来信四个字生成补写表”。",
            "交回补写表后，旧版仍在 versions 文件夹里。换电脑时可解压完整字体包，",
            "把其中的“建模工程”指定为项目目录。扩展字体的授权说明在“许可与来源”中。")
    section(q, 3, 154, "技能没有出现时",
            "确认在同一台电脑上安装了引擎和技能，并允许 Agent 运行本地命令。新建对话再试。",
            "DSH 自定义目录需先设置 DSH_HOME。WorkBuddy 手动导入时，先选 5 安装引擎，",
            "再通过“添加技能”上传 WorkBuddy技能导入.zip。已选 1 或 3 的用户无需重复导入。")
    section(q, 4, 197, "升级与卸载",
            "重新安装会跳过相同版本，更新时备份旧目录。升级时请再次选择需要的 Agent。",
            "从原解压目录运行“卸载工具”，输入 YES 确认。工具保留个人项目、改动文件和备份。",
            "请把项目放在独立目录。手动导入的技能和自行安装的字体由宿主或系统管理。")
    note(q, "不使用 Agent 也能建库",
         "在解压目录打开终端。Windows 运行 .\\studio.cmd doctor，Mac 运行 ./studio.sh doctor。详见 AI-Agent 安装指南。")
    q.foot(4)
    q.save()


if __name__ == "__main__":
    guide()
