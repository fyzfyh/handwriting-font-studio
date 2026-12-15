# 个人手写字体工坊 1.1 · 安装与维护

一次安装提供本机引擎和所选的 Agent 技能。字体引擎不需要联网，不安装 AI 客户端。请在保存扫描件的电脑上操作，用户项目放在程序目录之外。

## 选择和核对离线包

从 [v1.1.0 Release](https://github.com/fyzfyh/handwriting-font-studio/releases/tag/v1.1.0) 下载一个完整 ZIP 和 `SHA256SUMS.txt`。按文件名选择对应的一行，比较 64 位十六进制校验值，大小写不影响结果。值不同请停止并重新下载。GitHub 自动生成的源码包没有内置 Python。

| 电脑 | ZIP 文件名后缀 | 安装与检查入口 |
| --- | --- | --- |
| Windows 10 / 11 x64 | `windows-x64.zip` | `一键安装.cmd` 和 `环境自检.cmd` |
| macOS 13+，Apple 芯片 | `macos-arm64.zip` | `一键安装.command` 和 `环境自检.command` |
| macOS 13+，Intel | `macos-x64.zip` | `一键安装.command` 和 `环境自检.command` |

Windows PowerShell 在下载目录运行以下命令。

```powershell
Get-FileHash -Algorithm SHA256 .\handwriting-font-studio-v1.1.0-windows-x64.zip
```

Mac 在“关于本机”确认芯片。以下命令在下载目录中检查已有的 Mac 离线包。

```sh
shasum -a 256 handwriting-font-studio-v1.1.0-macos-*.zip
```

完整解压 ZIP。Windows 建议使用本地短路径，避免过长的目录名。Mac 建议使用系统“归档实用工具”保留脚本权限。Mac 包尚未做 Apple Developer ID 签名和公证。如遇未知开发者提示，请先确认下载来源和校验值，再参考 [Apple 官方说明](https://support.apple.com/zh-cn/102445)。若系统提示恶意软件、文件损坏或单位策略禁止运行，请停止操作。无需关闭系统安全功能。

## 选项和安装目录

从解压目录双击一键安装，输入数字并回车。请保留原始解压目录，便于升级、自检与卸载。

| 选项 | 操作 | 技能位置 |
| --- | --- | --- |
| 1 | 安装引擎和全部三个入口 | 下列三个目录 |
| 2 | 引擎和 Codex | `~/.agents/skills/handwriting-font-studio` |
| 3 | 引擎和 WorkBuddy | `~/.workbuddy/skills/handwriting-font-studio` |
| 4 | 引擎和 DeepSeek Harness（DSH） | `$DSH_HOME/skills/handwriting-font-studio`，默认在 `~/.dsh/skills` 下 |
| 5 | 只装共享引擎 | 不新增技能 |
| 6 | 检查当前解压包 | 不安装 |
| 7 | 卸载本工具管理的引擎和入口 | 输入 `YES` 才执行 |
| 0 | 退出 | 不改动 |

**从 1.0 升级请注意**，旧版的选项 4 在 1.1 改为 DSH，单独安装引擎改为 5。已经打印的 1.0 采集表和已有项目保持可用。新建项目时请使用新目录，继续旧项目请直接使用 `resume`。

- Windows 引擎位于 `%LOCALAPPDATA%\HandwritingFontStudio`。Mac 引擎位于 `~/Library/Application Support/HandwritingFontStudio`。均为当前用户安装，不修改系统 Python、PATH 或注册表。
- DSH 还可发现 Codex 使用的共享目录。同名入口由宿主按优先级选取，专用目录与共享目录使用同一套脚本。使用自定义 `DSH_HOME` 时，请在同一终端先设置该变量为绝对路径，再运行安装、升级和卸载。项目内的同名技能可能优先加载。可参阅 [DSH 官方目录规则](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.zh.md)。
- WorkBuddy 若需手动导入，先选 5 安装引擎，在“添加技能”中上传解压目录里的 `WorkBuddy技能导入.zip`。其内容与 Release 上的 `handwriting-font-studio-workbuddy.zip` 一致。已选 1 或 3 时无需重复导入，手动导入的副本在宿主中管理。
- 其他支持 `SKILL.md` 的 Agent 可导入整个 `skills/handwriting-font-studio` 目录。技能自身只含指引与启动器，需同一台电脑上的本地引擎。

## 安装后验证

双击环境自检会检查解压目录。要检查已安装的入口，在 Agent 中新建对话，发送“请使用 handwriting-font-studio 执行 doctor，告诉我版本、平台和文件校验结果”。成功时 `ok` 为 true，`version` 为 `1.1.0`，`target` 对应下载的平台，`integrity` 为 `passed`。若没有找到技能，请确认当前用户和工作区、检查宿主所加载的技能目录，然后重启应用。

### Windows PowerShell

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$tool = Join-Path $env:LOCALAPPDATA 'HandwritingFontStudio\studio.cmd'
& $tool doctor
```

### macOS 终端

```sh
tool="$HOME/Library/Application Support/HandwritingFontStudio/studio.sh"
/bin/sh "$tool" doctor
```

若希望 Agent 代装，在用户要求安装后，从解压目录执行下列任一平台对应的命令。示例选择 DSH，按需替换数字。

```powershell
& .\runtime\python.exe -I -B -X utf8 .\engine\installer.py 4
```

```sh
./一键安装.command 4
```

## 制作、恢复与补写

可直接告诉 Agent “帮我制作一套叫山间来信的手写体，先用精简版”。得到采集表后，打印填写并把**本地路径**告诉 Agent。换对话时说明原项目目录和扫描件路径，要求继续建库。可随时说“请把山间来信四字改用亲笔，生成补写表”。

没有 Agent 时，可直接运行解压目录中的 `studio.cmd` 或 `studio.sh`。详见 [命令行示例](README.md#命令行示例) 和 [命令参考](skills/handwriting-font-studio/references/commands.md)。同一项目一次只运行一条写入命令。

交付以 JSON 中的 `stage` 为 `export` 且 `package` 文件存在为准。转移到另一台电脑时，可将完整字体包解压到个人目录，选择其中的“建模工程”继续补字。个人项目、试字页面和字体包均包含笔迹。Agent 的对话、附件和同步由宿主控制，敏感材料请使用本地命令行。

## 升级和卸载

重新安装会校验文件，跳过相同的版本。升级时再次选择需要的入口。引擎备份与安装目录同级，技能备份放在同级的 `HFS-Skill-Backups` 中，跨盘的 DSH 入口备份放在对应 DSH 根目录下。未受本工具管理的同名目录不会被覆盖。

从原解压目录运行卸载工具或选 7。卸载只处理当前安装记录中未改动的文件，保留外部项目、备份及新增或编辑过的文件。自行安装到系统中的字体和手动导入的技能需在对应宿主管理。
