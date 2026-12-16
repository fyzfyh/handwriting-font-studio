# 个人手写字体工坊 · Handwriting Font Studio

**让写过的笔记，成为自己的字体。**

导入横排中文笔记，工坊会在本机识别、切字，挑出清晰的亲笔字。样本足够时，**不用重新抄一遍字表**。还缺一些字，可以再导入笔记，也可以只补写工坊列出的字。没有现成笔记时，从 3 张或 6 张 A4 采集表开始。

你会得到两款可安装的 TTF 字体。原稿版保留你写过的字，扩展版根据样本补齐常用汉字与符号，合计 **7,611 个可见字符**。

**Windows 和 macOS** · 离线引擎自带 Python · 支持 Codex、WorkBuddy、DeepSeek Harness（DSH）和独立命令行

## 下载 v1.2.0

按电脑类型选择一个完整离线包。三个包都自带笔记识别模型，解压后可以断网使用。v1.0 和 v1.1 的模板项目可以继续使用，导入旧笔记请新建笔记项目。

> **macOS 版尚未完成手动实机测试验证。** Apple 芯片与 Intel 版分别进行 [GitHub Actions 原生自动化测试](https://github.com/fyzfyh/handwriting-font-studio/actions/workflows/release.yml)。自动化测试不覆盖首次打开时的系统安全提示和各款 Agent 的图形界面。

| 电脑 | 下载完整离线包 | 解压后双击 |
| --- | --- | --- |
| Windows 10 / 11，Intel 或 AMD x64 | [Windows x64](https://github.com/fyzfyh/handwriting-font-studio/releases/download/v1.2.0/handwriting-font-studio-v1.2.0-windows-x64.zip) | `一键安装.cmd` |
| macOS 13 或更高版本，Apple 芯片 | [Mac · Apple Silicon](https://github.com/fyzfyh/handwriting-font-studio/releases/download/v1.2.0/handwriting-font-studio-v1.2.0-macos-arm64.zip) | `一键安装.command` |
| macOS 13 或更高版本，Intel 处理器 | [Mac · Intel](https://github.com/fyzfyh/handwriting-font-studio/releases/download/v1.2.0/handwriting-font-studio-v1.2.0-macos-x64.zip) | `一键安装.command` |

[发布说明](https://github.com/fyzfyh/handwriting-font-studio/releases/tag/v1.2.0) · [安装手册](安装与使用说明.pdf) · [打印采集表](#选择采集表) · [安装与卸载](AI-Agent安装指南.md) · [校验清单](https://github.com/fyzfyh/handwriting-font-studio/releases/download/v1.2.0/SHA256SUMS.txt) · [校验方法](AI-Agent安装指南.md#选择和核对离线包)

**Mac 笔记识别需要 macOS 13.4 或更高版本。** 13.0 至 13.3 可以继续用模板采集。可在“关于本机”查看版本及芯片类型。Mac 离线包尚未使用 Developer ID 签名和 Apple 公证。首次打开可能收到安全提示，请先核验来源和校验值，参照 [Apple 的安全打开说明](https://support.apple.com/zh-cn/102445) 操作。

![用模拟采集页制作的字体实排样张，展示中文、英文、数字和数学符号](docs/synthetic-specimen.png)

*样张使用程序生成的模拟采集页。“亲笔原稿”是软件中标示输入样本的栏目名，此处展示的是模拟输入。仓库不含真实用户笔迹。*

## 第一次使用

1. **安装。** 完整解压对应的离线包到本地短路径，按上表运行一键安装。选 `1` 安装全部入口，`2` 选 Codex，`3` 选 WorkBuddy，`4` 选 DSH，`5` 只装引擎。GitHub 自动生成的 Source code ZIP 供源码开发使用。
2. **说出字体名和手头材料。** 可以直接对本机 Agent 说“用我之前的扫描笔记，做一套叫山间来信的手写字体”。给出本地文件或文件夹路径。没有笔记时，请它提供精简版或标准版采集表。
3. **先看试字预览。** 预览中黑色为已选笔迹，红色是暂时缺少的字。可以改正识别结果、替换字形或排除不想收录的字。将网页下载的校对 JSON 路径告诉 Agent 即可应用。
4. **按需补充。** 同一个字出现多次只计一次。笔记足够时直接建库，样本不足时可以再交一批笔记或只填最新补写表。不同人、不同书写风格请分项目处理。
5. **检查成品。** 打开 `离线试字.html`，重点查看姓名、专业术语及常用句子。满意后双击 TTF 安装。项目目录和字体包都含笔迹，请妥善保管。

## 如何选择输入材料

| 手头材料 | 工坊会做什么 |
| --- | --- |
| 日记、课堂或会议笔记 | 识别横排中文，支持白纸、横线纸、方格纸。可批量导入 PDF、JPG、JPEG 和 PNG。 |
| 一部分笔记 | 保留通过检查的字，按结构、偏旁和笔画覆盖生成专属补写表。每页最多 90 字。 |
| 没有笔记 | 打印下方任一套采集表，按样字在对应格子里书写，按固定格位切字。 |

**笔记如何达标。** 先筛选不同的可靠汉字，再检查结构覆盖。300 至 539 字留出 30 个字验证，540 字及以上留出 40 个字。验证时同一汉字的不同写法不会混进训练集。通过后再把留样的亲笔字收入成品。例如已有 278 个可靠汉字且结构覆盖充分时，只需再补 22 个字。收录数量取决于书写和扫描情况。

**笔记适用范围。** 建议使用清晰、行距适中的横排中文，优先提供只含本人手写内容的页面。建议扫描 300 至 600 dpi。严重连笔、图表、印刷段落和公式可能被跳过，也可能被误认。程序不能判断作者身份。每个汉字最多保留三个候选，A 级自动筛选，B 级仅供核对。英语、希腊字母及数学符号仍可通过选写页采集。

## 选择采集表

| 方案 | 必写 | 建模与独立留样 | 选写 | 打印与预览 |
| --- | ---: | ---: | ---: | --- |
| 精简版 | 前 3 页，300 字 | 270 + 30 | 后 2 页，180 格 | [逐字采集表](templates/精简版/逐字采集表.pdf) · [一页清单](templates/精简版/一页参考清单.pdf) |
| 标准版 | 前 6 页，540 字 | 500 + 40 | 后 2 页，180 格 | [逐字采集表](templates/标准版/逐字采集表.pdf) · [一页清单](templates/标准版/一页参考清单.pdf) |

两版的扩展字库范围相同。想先试试效果就选精简版。想多保留一些原字就选标准版。选写页包含英文字母、数字、标点、希腊字母和数学符号。不填写时，扩展版会使用几何笔画规则绘制相应符号。

<details>
<summary>展开查看精简版第一页及拍摄说明</summary>

![精简版首张空白采集表，含四角定位块与页码](docs/compact-sheet.png)

请打印上表中的 PDF。拍照时把纸张放平，避开反光和遮挡。[查看书写与扫描指南](templates/精简版/书写与扫描指南.pdf)。

</details>

## 哪些字来自你的笔迹？

| 文件 | 内容 |
| --- | --- |
| `字体名原稿版.ttf` | 仅收录通过核对的输入字形，经过裁切、矢量化和排版调整。 |
| `字体名.ttf` | 保留全部原稿字形，补到 7,120 个汉字及部首和 491 个其他字符。 |
| `离线试字.html` | 分色查看原稿字、建模字、通用符号及缺字，支持按字符或 Unicode 码位检索。 |
| `字体质量报告.pdf` | 显示样本数量、独立留样对比及自动检查结果。 |
| `完整字体包.zip` | 包含上述文件、实排样张、字符清单、许可及可继续补字的建模工程。 |

扩展版覆盖《通用规范汉字表》一级 3,500 字、二级 3,000 字、三级 495 字和 125 个表外汉字及部首，也覆盖 GB 2312 的全部 6,763 个汉字。两套字符表有重叠。数学符号可用于行内排版，未提供 OpenType MATH 表。

**原理与局限。** 笔记通过本地 PP-OCRv6 识别文字行，结合原图墨迹边界逐字切割、独立复认。模板由格位确定字符编码。它从样本中估计字面比例、笔宽、倾斜和笔画位置，再按公开笔画中线绘制缺字。首次拟合保留一组未参与建模的字做对照，随后将它们的实际笔迹收入字体。结构评分只能辅助检查，无法保证识别所有错字，也不表示笔迹相似百分比。笔记采集的识别和切字都可能出错。建模字只能近似书写风格。

## 命令行示例

在**离线包解压目录**打开终端。每位书写者使用独立的新项目目录，保存在程序目录之外。按手头材料选择下列入口，路径换成自己的项目和扫描件。

### Windows PowerShell

```powershell
.\studio.cmd doctor
$project = Join-Path $HOME 'Documents\山间来信'
.\studio.cmd init -p $project --source notes --name '山间来信'
```

一次可指定多个本地文件或目录。目录仅读取当前层，跳过隐藏文件和不支持的格式。

```powershell
.\studio.cmd resume -p $project --execute --files 'D:\Scans\notes.pdf'
.\studio.cmd inspect -p $project
```

### macOS 终端

```sh
./studio.sh doctor
project="$HOME/Documents/山间来信"
./studio.sh init -p "$project" --source notes --name '山间来信'
```

一次可指定多个本地文件或目录。目录仅读取当前层，跳过隐藏文件和不支持的格式。

```sh
./studio.sh resume -p "$project" --execute --files "$HOME/Downloads/notes.pdf"
./studio.sh inspect -p "$project"
```

### 预览、校对与模板采集

笔记项目可以随时查看预览、核对候选。以下命令展示如何在 Windows 应用网页下载的校对清单。Mac 将命令开头改成 `./studio.sh` 并使用本机路径。

```powershell
.\studio.cmd preview -p $project
.\studio.cmd review -p $project --decisions 'D:\Scans\校对清单.json'
.\studio.cmd resume -p $project --execute
```

`repair -p 项目 --auto` 获取当前补写表。再次提交时使用 `resume -p 项目 --execute --files 路径`。中断后重交原文件即可从已保存的页面继续。大批量处理可加 `--progress` 查看逐页进度。

没有笔记时，在新的空目录执行 `init -p 项目 --source template --mode compact --name 字体名`，标准版把 compact 换成 standard。A4 按实际大小打印逐字采集表，保留全部定位块和页码。已有笔记项目用 `template -p 项目` 也能取得对应版本的模板和选写页。

### 检查和补写

程序返回 JSON。`missing_pages` 指出缺失的必写页，`issues` 列出待核对的格子。出现 `stage: "export"` 后，`package` 即为成品路径。

想把模型补出的“山间来信”换成亲笔字，可以随时生成一张补写表。交回后会保留旧版本。

```powershell
.\studio.cmd repair -p $project --chars '山间来信'
.\studio.cmd resume -p $project --execute --files 'D:\Scans\extra.png'
```

```sh
./studio.sh repair -p "$project" --chars '山间来信'
./studio.sh resume -p "$project" --execute --files "$HOME/Downloads/extra.png"
```

从 v1.0 或 v1.1 升级时，原项目和已打印的两套模板可以继续使用。手动导入 [WorkBuddy 技能 ZIP](https://github.com/fyzfyh/handwriting-font-studio/releases/download/v1.2.0/handwriting-font-studio-workbuddy.zip) 前，先用 **v1.2 的选项 5** 部署本地引擎。更多操作见 [Agent 安装与卸载](AI-Agent安装指南.md) 和 [命令参考](skills/handwriting-font-studio/references/commands.md)。

## 隐私和使用边界

- 完整离线包内置识别模型、字典和 CPU 推理环境。引擎不联网，无需 API 密钥。Agent 的对话、文件上传和同步由相应客户端管理。处理敏感材料时可以只使用本地命令行。
- 不保存整篇识别文本，原始文件、未选候选、页面索引与来源路径不进入成品包。工坊保留本机项目的字形切片及页指纹以便恢复。
- 使用自己书写或已获授权的样本。项目目录、字体包、试字页及质量报告都可能包含私人信息。请勿把它们提交到仓库或附在公开 Issue 中。
- 问题反馈请尽量提供复现命令、错误类型及模拟样本。提交前移除用户名和本机绝对路径。

## 开发与复现

[跨平台构建与模拟测试](CONTRIBUTING.md) · [原生构建记录](https://github.com/fyzfyh/handwriting-font-studio/actions/workflows/release.yml) · [Agent 技能入口](skills/handwriting-font-studio/SKILL.md) · [第三方资源及许可](THIRD_PARTY.md)

原创代码与文档采用 [MIT License](LICENSE)。扩展字体使用 [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) 的笔画资料，按 [Arphic Public License](licenses/ARPHICPL.TXT) 提供。参考字体和 Unicode 数据保留各自许可。分享生成字体前，请阅读成品的“许可与来源”。

---

**English** · Handwriting Font Studio turns scanned Chinese notes or printable collection sheets into two TrueType fonts. Review uncertain glyphs offline and fill only the gaps. One preserves the submitted glyphs. The other extends them to 7,611 visible characters. [Check available releases](https://github.com/fyzfyh/handwriting-font-studio/releases) for Windows x64 or macOS 13+ (Apple Silicon or Intel). Scanned notes require v1.2 or later and macOS 13.4+ on Mac. Use Codex, WorkBuddy, DeepSeek Harness or the standalone CLI. Mac bundles have not been manually verified on end-user hardware and are not notarized. [Build from source](CONTRIBUTING.md).
