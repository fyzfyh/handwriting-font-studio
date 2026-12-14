# 个人手写字体工坊 · Handwriting Font Studio

把 **3 张或 6 张 A4 手写稿**做成两款可安装的 TTF 字体。原稿版保留你写过的字，扩展版根据这些样本补齐常用汉字与符号，合计 **7,611 个可见字符**。

[**下载 Windows x64 离线包**](https://github.com/fyzfyh/handwriting-font-studio/releases/download/v1.0.0/handwriting-font-studio-v1.0.0-windows-x64.zip) · [安装与使用说明](安装与使用说明.pdf) · [打印采集表](#选择采集表) · [版本与校验值](https://github.com/fyzfyh/handwriting-font-studio/releases/tag/v1.0.0)

Windows 10/11 x64 · 本地处理 · 可搭配 Codex、WorkBuddy 或独立使用命令行

![用模拟采集页制作的字体实排样张，展示中文、英文、数字和数学符号](docs/synthetic-specimen.png)

*样张使用程序生成的模拟采集页。“亲笔原稿”是软件中标示输入样本的栏目名，此处展示的是模拟输入。仓库不含真实用户笔迹。*

## 第一次使用

1. **安装。** 下载上方离线包，完整解压到本地短路径，双击 `一键安装.cmd`。选 `1` 同时安装两个 Agent 入口，`2` 仅 Codex，`3` 仅 WorkBuddy，`4` 仅本地引擎。离线包已带 Python。GitHub 生成的 Source code ZIP 只适合从源码开发。
2. **创建项目。** 新建 Agent 对话，告诉它字体名和想写的页数。例如“帮我做一套叫「山间来信」的个人手写体，先给我精简版采集表。”不使用 Agent 也可以[直接运行命令](#命令行示例)。
3. **打印并书写。** 只打印《逐字采集表》，A4 单面、实际大小 100%。在样字下方用黑笔书写，每格一个字，离格线至少 1 毫米。橙色留样字也要写。
4. **扫描并交回。** 建议扫描为 300–600 dpi 的 PDF，或拍摄清晰的 JPG、PNG。照片短边至少 1,000 像素，完整保留四个黑色定位块和顶部页码。把本地文件路径告诉 Agent，支持乱序和分批导入。
5. **核对并试字。** 有异常时按清单补写对应格子。完成后打开 `离线试字.html`，输入人名、专业术语或常用句子检查效果。选好版本后双击 TTF 安装。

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

**原理与局限。** 工坊根据模板定位格子，由格位确定字符编码。它从样本中估计字面比例、笔宽、倾斜和笔画位置，再按公开笔画中线绘制缺字。首次拟合保留一组未参与建模的字做对照，随后将它们的实际笔迹收入字体。结构评分只能辅助检查，无法保证识别所有错字，也不表示笔迹相似百分比。当前只支持本项目配套模板，普通笔记和自由排版手稿无法直接导入。

## 命令行示例

在**离线包解压目录**打开 PowerShell。每位书写者使用独立的新项目目录，保存在程序目录之外。

```powershell
.\studio.cmd doctor
$project = Join-Path $HOME 'Documents\山间来信'
.\studio.cmd init -p $project --mode compact --name '山间来信'
```

打印项目中生成的表格并书写。扫描后替换下面的示例文件路径，运行自动建库。

```powershell
.\studio.cmd resume -p $project --execute --files 'D:\Scans\sheets.pdf'
.\studio.cmd inspect -p $project
```

程序返回 JSON。`missing_pages` 指出缺失的必写页，`issues` 列出待核对的格子。出现 `stage: "export"` 后，`package` 即为成品路径。

想把模型补出的“山间来信”换成亲笔字，可以随时生成一张补写表。交回后会保留旧版本。

```powershell
.\studio.cmd repair -p $project --chars '山间来信'
.\studio.cmd resume -p $project --execute --files 'D:\Scans\extra.png'
```

更多操作见 [Agent 安装与卸载](AI-Agent安装指南.md) 和 [命令参考](skills/handwriting-font-studio/references/commands.md)。手动导入 WorkBuddy 技能 ZIP 前，先用安装选项 4 部署本地引擎。

## 隐私和使用边界

- 字体引擎在本机运行，无需 API 密钥。Agent 的对话、文件上传和同步由相应客户端管理。处理敏感材料时可以只使用本地命令行。
- 使用自己书写或已获授权的样本。项目目录、字体包、试字页及质量报告都可能包含私人信息。请勿把它们提交到仓库或附在公开 Issue 中。
- 问题反馈请尽量提供复现命令、错误类型及模拟样本。提交前移除用户名和本机绝对路径。

## 开发与复现

[从源码运行、模拟测试及重建 Windows 离线包](CONTRIBUTING.md) · [Agent 技能入口](skills/handwriting-font-studio/SKILL.md) · [第三方资源及许可](THIRD_PARTY.md)

原创代码与文档采用 [MIT License](LICENSE)。扩展字体使用 [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) 的笔画资料，按 [Arphic Public License](licenses/ARPHICPL.TXT) 提供。参考字体和 Unicode 数据保留各自许可。分享生成字体前，请阅读成品的“许可与来源”。

---

**English** · Handwriting Font Studio turns 300 or 540 handwritten Chinese characters into a source-only TrueType font and a 7,611-character extended font. Use the included A4 forms. The Windows x64 engine runs offline, with optional Codex and WorkBuddy integrations. [Download the Windows bundle](https://github.com/fyzfyh/handwriting-font-studio/releases/tag/v1.0.0) or [build from source](CONTRIBUTING.md).
