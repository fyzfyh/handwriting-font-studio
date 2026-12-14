# 开发与贡献

请使用 Windows x64 和 CPython 3.13。依赖文件锁定 Windows wheel 的 SHA-256。首次准备开发环境需要下载依赖，字体引擎本身可离线运行。

## 从源码运行

在仓库根目录打开 PowerShell。建议在项目外保留测试目录，每次测试使用新目录。

```powershell
py -3.13 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --only-binary=:all: --require-hashes -r requirements.txt
& $python -X utf8 engine/studio.py doctor
& $python -X utf8 tests/regression.py
```

源码目录没有运行时清单，doctor 会返回 `integrity: "development"`。完整离线包应返回 `"passed"`。源码运行时使用 `engine/studio.py` 代替仅供离线包使用的 `studio.cmd`。

## 模拟完整建库

下列命令生成两套模拟采集页，并用精简版前三页检查从采集到交付的过程。输入来自通用印刷字，禁止使用未经授权的私人手稿作为测试夹具。

```powershell
$root = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
$fixtures = Join-Path $root 'fixtures'
$p = Join-Path $root 'project'
& $python -X utf8 tests/simulate.py $fixtures
& $python -X utf8 engine/studio.py init -p $p --mode compact --name '模拟字库'
& $python -X utf8 engine/studio.py resume -p $p --execute --files "$fixtures\compact\11.jpg" "$fixtures\compact\12.jpg" "$fixtures\compact\13.jpg"
& $python -X utf8 engine/studio.py verify -p $p
```

预期得到 300 个可见字符的原稿版和 7,611 个可见字符的扩展版。实际输出以 JSON 的 stage、package 和 verify 为准。首次拟合不使用留样字。源码中的验证覆盖编码、轮廓、原稿一致性及两种字号下的非空渲染，不检查语义正确率。

## 重建离线包

使用官方嵌入式解释器和对应 wheel 文件。联网准备一次缓存后，打包命令仅从本地读取，校验值见 [组件清单](licenses/components.txt)。

```powershell
New-Item -ItemType Directory -Force -Path .cache\wheels | Out-Null
Invoke-WebRequest 'https://www.python.org/ftp/python/3.13.12/python-3.13.12-embed-amd64.zip' -OutFile .cache\embed.zip
& $python -m pip download --only-binary=:all: --require-hashes --dest .cache\wheels -r requirements.txt
& $python -X utf8 tools/package.py
```

打包器只包含 [指定文件](tools/files.txt) 和经过 SHA-256 校验的运行时、依赖，另外生成独立的 WorkBuddy 技能包和校验值，保存至 `dist`。发布前解压完整 ZIP，运行 `studio.cmd doctor`，检查两个技能入口并使用模拟数据回归。不要把项目目录、个人字体、项目日志或原始扫描件放入发布目录。

## 代码导览

| 入口 | 作用 |
| --- | --- |
| `engine/studio.py` | CLI、项目状态、补写和版本管理 |
| `engine/common.py`、`engine/paper.py` | 两套格位、定位码、A4 模板与 PDF |
| `engine/scan.py` | 定位、透视校正、切字及结构异常提示 |
| `engine/style.py`、`engine/marks.py` | 几何特征拟合、笔画重绘和补充符号 |
| `engine/typeface.py`、`engine/delivery.py` | 构建、验证、离线试字、样张及可恢复工程 |
| `skills/handwriting-font-studio` | Agent 调用规范和入口 |

修改采集表布局时，请同步更新定位与裁切逻辑。在开发副本中执行 `& $python -X utf8 engine/paper.py` 会重新生成两套模板。提交前请检查所有页的编号、定位标记和可写范围。

欢迎通过 Issue 报告可复现的问题。提交 PR 时写明输入类型、预期结果、实际结果和运行过的测试。请使用模拟页，避免在截图、终端输出及文件路径中暴露个人信息。
