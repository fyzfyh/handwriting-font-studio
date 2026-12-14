# 个人手写字体工坊 1.0

Windows 10 / 11 x64。完整解压后双击“一键安装.cmd”。未安装也可直接运行解压目录的 studio.cmd。请保留原始解压目录，方便后续自检与卸载。

## 安装入口

| 选项 | 作用 |
|---|---|
| 1 | 为当前用户安装离线引擎及两个技能入口 |
| 2 | 引擎及 Codex，技能目录为 `%USERPROFILE%\.agents\skills\handwriting-font-studio` |
| 3 | 引擎及 WorkBuddy，技能目录为 `%USERPROFILE%\.workbuddy\skills\handwriting-font-studio` |
| 4 | 仅安装共享引擎，位于 `%LOCALAPPDATA%\HandwritingFontStudio` |

手动导入 WorkBuddy 时先选 4，再通过“添加技能 → 上传技能”导入 WorkBuddy技能导入.zip。若已通过选项 1 或 3 安装，请避免重复导入。远端同步、可信提示和授权由宿主管理。
其他 Agent 可读取 skills/handwriting-font-studio/SKILL.md，调用同一套本地接口。需允许执行本地命令并访问项目。本工具不安装 AI 客户端或模型。

为 Agent 安装时，可以指定 1 至 4 的单个参数调用 runtime 下的 python.exe，即 `& .\runtime\python.exe -I -B -X utf8 .\engine\installer.py 2`。只在用户要求安装后执行。应用自检直接运行 `& .\studio.cmd doctor`。已安装副本可用下面的 $tool 运行 doctor。升级备份保留在应用同级的 .backup- 开头的目录和 %LOCALAPPDATA%\HFS-Skill-Backups。卸载只处理带安装标识的目录，保留改动和项目。

## 在对话中使用

- “帮我做一套叫‘山间来信’的个人手写体，选精简版。”
- “这是我写完的采集表，保存在本地文件夹，请继续刚才的建模。”
- “请继续上次的手写项目，我想把‘山间来信’四个字换成自己的原稿。”

建议提供本地文件的完整路径，避免把含有个人笔迹的图像传给云端。工坊不会联网；Agent 的会话和上传机制由宿主决定。

## 不使用 Agent 时的 PowerShell 示例

在解压目录打开 PowerShell，逐步执行。更换示例路径。

```powershell
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$tool = Join-Path (Get-Location) 'studio.cmd'
# 已安装的引擎也可以使用下面一行
# $tool = Join-Path $env:LOCALAPPDATA 'HandwritingFontStudio\studio.cmd'
$p = Join-Path $HOME 'Documents\山间来信项目'
& $tool doctor
& $tool init -p $p --name '山间来信' --mode compact
# 写好采集表，按实际路径提交。标准版把上一行 compact 改为 standard
& $tool resume -p $p --execute --files 'D:\扫描件\采集.pdf'
& $tool inspect -p $p
# 按需增加亲笔字符
& $tool repair -p $p --chars '山间来信'
& $tool resume -p $p --execute --files 'D:\扫描件\补写.png'
```

所有操作均返回 JSON。ok 表示指令是否成功执行。先检查 files 中的 error、action、missing_pages、issues，stage 为 export 并有 package 路径时才是已交付。补写、重扫、采纳异常、模型分步命令详见 skills/handwriting-font-studio/references/commands.md。不要让多个进程同时写入同一个项目。

## 验证与限制

可运行 `& .\runtime\python.exe -I -B -X utf8 .\tests\regression.py` 做离线模拟回归。运行 `& .\runtime\python.exe -I -B -X utf8 .\tests\simulate.py "$HOME\Documents\工坊新测试"` 可生成两套带不同风格的模拟采集页，需要一个全新目录。这些测试图只用于检查功能，禁止当作真实笔迹交付。原稿只来自用户采集表，生成字为几何拟合。未做逐字语义识别，建议检查关键字符。使用前请阅读 licenses/sources.txt。
