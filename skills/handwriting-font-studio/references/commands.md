# 运行指引

使用绝对路径，项目放在可写工作区，保留引号。以下示例直接使用已安装的本地引擎，等价于技能目录中的平台启动器。缺少引擎时不要搜索用户电脑中的旧字体。

### 选择输入

用已有笔记时初始化为 `init -p 项目 --source notes --name 字体名`。每个项目只放同一位书写者的材料。无笔记时使用 `--source template --mode compact` 或 `--mode standard`，默认标准版。旧项目默认按模板处理。以下示例使用笔记模式。

### Windows PowerShell

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$tool = Join-Path $env:LOCALAPPDATA 'HandwritingFontStudio\studio.cmd'
$p = Join-Path (Get-Location) '手写项目'
& $tool doctor
& $tool init -p $p --source notes --name '我的手写体'
& $tool resume -p $p --execute --files 'D:\扫描\第一页.jpg' 'D:\扫描\后两页.pdf'
```

### macOS 终端

```sh
tool="$HOME/Library/Application Support/HandwritingFontStudio/studio.sh"
p="$PWD/手写项目"
/bin/sh "$tool" doctor
/bin/sh "$tool" init -p "$p" --source notes --name '我的手写体'
/bin/sh "$tool" resume -p "$p" --execute --files "$HOME/Downloads/第一页.jpg" "$HOME/Downloads/后两页.pdf"
```

### 笔记项目

| 操作 | 用法与判断 |
|---|---|
| 追加笔记 | `resume -p 项目 --execute --files 路径1 路径2 --progress`。目录只读取当前层的 PDF、PNG、JPG、JPEG。进度写入 stderr，stdout 是最终 JSON。 |
| 中断重试 | 再次传入原文件或目录。已完成的文件和页会跳过，文件顺序不影响映射。`files[].input` 是本次展开后的序号，`page` 从 1 开始。 |
| 核对和试写 | `preview -p 项目` 或 `review -p 项目` 生成 `preview` 路径。黑色为实际切片，红色缺字为系统代显。可切换到“全部候选”检查自动选入的字。 |
| 批量校对 | 在本地网页逐项选用、更改字符或排除，下载 JSON。用户确认后运行 `review -p 项目 --decisions 清单路径`。旧清单与项目不符时重新打开新预览。 |
| 单字校对 | `review -p 项目 --select 候选编号` 选中当前字，追加 `--as-char 字` 可修正编码。`--reject 候选编号` 排除该候选。一次使用一种操作。 |
| 自动补写 | `repair -p 项目 --auto` 返回当前需要的补写表，也可直接使用上次的 `repair_pdf`。继续导入笔记后请重新检查缺口。无缺口时不生成空白 PDF。 |
| 表格混采 | `template -p 项目` 获取与当前模式对应的采集表，可只交需要的页。笔记、模板和项目专属补写表可一起导入，按页识别。 |
| 正式输出 | 校对后用 `resume -p 项目 --execute`。只有通过独立验证才会创建新版本。 |

`statistics` 是逐页统计，A、B 是次数。`candidates` 是保留的候选切片数，每字最多 3 个。`unique_han` 只数已经选用的不同汉字，`accepted` 还包括模板提供的符号。`coverage.gaps` 提示缺少的结构或笔画类型，`suggested` 是选出的补写表字符。数字和选写符号不影响笔记采集的 300 字下限。300 至 539 字留出 30 个字，540 字起留出 40 个字。不要把识别分数、相似度或候选数量当成准确率。

不要在公开对话粘贴笔记正文。校对页、项目和清单都要在本机妥善保管。低置信度的字不会自动写入亲笔版。印刷内容、复杂公式、签名、连笔和混写可能识别错误，建议用户只选清晰横排笔记，必要时主动排除非本人笔迹。

### Agent 运行条件

DSH 按 `DSH_HOME`（默认 `~/.dsh`）下的 `skills` 查找专用入口，也可发现默认的 `~/.agents/skills`。同名技能以宿主实际选中的资源目录为准。若项目目录有同名技能或已切换执行主机，请检查加载路径和本地执行权限。不要把扫描件转发到远程工作区。

| 操作 | 用法与条件 |
|---|---|
| 恢复 | resume -p 项目 只返回状态，加 --execute 后自动完成剩余步骤。 |
| 重新取模板 | template -p 项目 会恢复标准文件。 |
| 单独导入 | import -p 项目 --files 文件列表。重复页保留首次结果，inspect -p 项目 查看当前状态。 |
| 重扫替换 | 经用户指定后用 repair -p 项目 --files 重扫文件。会替换该页的有效格。仅几个字有问题时优先补写。 |
| 追加或替换 | repair -p 项目 --chars "春风ABC" 返回 extra_form 补写表。可用范围是扩展版 7,611 字符。 |
| 核对误报 | 向用户展示 review 和 report。核对图最多列前 60 个，完整清单为准。用户明确认可后 repair -p 项目 --accept "字"，不能采纳空白。 |
| 放弃选写 | repair -p 项目 --drop "字"。仅限选写异常或保留原有有效样本。 |
| 分步构建 | model、build、verify、export 均加 -p 项目，各命令会完成前置步骤。verify 对现有产物重验。 |

补写归属原项目，导入补写表沿用 resume --execute --files。若出现 check_files，逐个列出识别失败的文件与页号，只需补交失败页。确认已经导入的其余页正确后可通过 resume --execute 继续。项目内每次变更有效样本会生成新的版本。只读检查请直接查看 project.json。

工坊模板的四角必须完整。建议 300 至 600 dpi，照片短边至少 1000 像素，平整拍摄、避免镜像及阴影。格位决定字码，结构评分是辅助判断。选写页可省略，未采集的非汉字使用几何笔画规则。数学符号支持行内排版。
扩展版使用 Make Me a Hanzi 公开笔画数据，遵循包内 Arphic Public License。原稿版仅来自有效样本。报告中独立留样的结构余弦值比较归一化灰度分布，不能解读为识别率、笔迹相似百分比或身份判断。
