# 运行指引

使用绝对路径，项目放在可写工作区，保留引号。以下示例直接使用已安装的本地引擎，等价于技能目录中的平台启动器。缺少引擎时不要搜索用户电脑中的旧字体。

### Windows PowerShell

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$tool = Join-Path $env:LOCALAPPDATA 'HandwritingFontStudio\studio.cmd'
$p = Join-Path (Get-Location) '手写项目'
& $tool doctor
& $tool init -p $p --mode compact --name '我的手写体'
& $tool resume -p $p --execute --files 'D:\扫描\第一页.jpg' 'D:\扫描\后两页.pdf'
```

### macOS 终端

```sh
tool="$HOME/Library/Application Support/HandwritingFontStudio/studio.sh"
p="$PWD/手写项目"
/bin/sh "$tool" doctor
/bin/sh "$tool" init -p "$p" --mode compact --name '我的手写体'
/bin/sh "$tool" resume -p "$p" --execute --files "$HOME/Downloads/第一页.jpg" "$HOME/Downloads/后两页.pdf"
```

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

四角必须完整。建议 300 至 600 dpi，照片短边至少 1000 像素，平整拍摄、避免镜像及阴影。格位决定字码，结构评分是辅助判断，未提供自由手稿 OCR。选写页可省略，未采集的非汉字使用几何笔画规则。数学符号支持行内排版。
扩展版使用 Make Me a Hanzi 公开笔画数据，遵循包内 Arphic Public License。原稿版仅来自有效样本。报告中独立留样的结构余弦值比较归一化灰度分布，不能解读为识别率、笔迹相似百分比或身份判断。
