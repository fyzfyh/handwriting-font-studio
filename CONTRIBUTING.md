# 开发与复现

源代码、构建缓存和个人项目请分别存放。运行时离线，首次准备构建输入和 DSH 集成测试依赖时需要联网。请勿将个人扫描件、项目目录、成品字体、凭据或未经授权的样本提交到仓库。问题报告可使用下方模拟流程复现。

## 构建任一平台的完整离线包

构建脚本使用 Python 3.12 或 3.13 标准库，无需在构建机安装 OpenCV 或 FontTools。以下命令均在仓库根目录运行，Mac 上可将 `python` 换为 `python3`。

```sh
python tools/fetch.py --target all
python tools/package.py --target all
```

两条命令可以分别选择 `windows-x64`、`macos-arm64`、`macos-x64`。省略参数默认打包 Windows。为同一个版本发布全套文件时使用 `all`，单独打包时建议指定独立的 `--dest` 目录，每次清单只列出本次的产物。

1. `fetch.py` 从 python.org、Astral 的 GitHub Release、PyPI 下载固定版本到忽略跟踪的 `.cache`，依次核对 [Windows](licenses/components.txt)、[Mac arm64](licenses/components-macos-arm64.txt) 和 [Mac x64](licenses/components-macos-x64.txt) 的 SHA-256。已有合格缓存不会再次下载。
2. `package.py` 仅使用上述已校验的运行时、依赖和 [发布文件白名单](tools/files.txt)，离线组装 ZIP。Mac 使用 python-build-standalone 的版本化可执行文件，保留启动脚本执行位。每个 ZIP 有独立的 `TARGET` 和内部校验清单。构建器会重新打开 ZIP 并逐项校验。
3. 在 `dist/v1.1.0/` 检查三种 ZIP、通用 WorkBuddy 导入包和 `SHA256SUMS.txt`。打包版本来自 `engine/platforms.py`。安装包中不含 Node、DSH 服务或测试账号。Mac 包尚未经过 Developer ID 签名或 Apple 公证。

## 在目标系统运行集成测试

测试机需要 Node 24 和 npm 才能运行官方 DSH 组件测试。普通用户安装工坊不需要这些工具。示例按电脑替换 ZIP 名称。测试创建临时用户目录，指定独立的 DSH 配置，并通过已安装的启动器处理模拟手稿。

```sh
npm ci --prefix tools/dsh-test --ignore-scripts --no-audit --no-fund
python tools/test_release.py dist/v1.1.0/handwriting-font-studio-v1.1.0-windows-x64.zip --dsh --full
```

- 省略 `--dsh` 可以在未安装 Node 的环境测试三个入口的脚本。带此选项会调用官方技能注册表和文件系统插件，确认共享目录和专用目录都能发现技能，使用实际返回的资源路径启动引擎。不会登录或调用大模型服务。
- 省略 `--full` 仅运行安装、自检、完整性、入口、初始化、恢复、升级和卸载检查。完整测试加入多页 PDF、旋转、透视、分批与重页、漏字、补写，以及两套字体的建模和导出。
- 精简版只提交前三页。标准版交回全部八页，使用不同的模拟字形。应分别得到 300 和 720 个原稿字，两版各有 7,611 个扩展字符。验证涵盖字码、轮廓、GB 2312、原稿一致性、两种字号的非空渲染及工程恢复。Mac 还会使用 Swift 和 CoreText 检查写出的 TTF，需要 Xcode 命令行工具。
- 这些测试不衡量个人笔迹相似度，不覆盖图形客户端的授权对话、浏览器下载隔离状态和用户电脑的安全策略。

[原生构建工作流](.github/workflows/release.yml) 在推送 `release/**` 分支、推送 `v*` 标签或手动启动时，在 Windows x64 和两种 Mac 运行器上构建和测试。标签和手动运行保留一天的构建产物。工作流只有仓库读取权限，正式发布前核对构建记录和各平台清单。

## 直接调试代码

在 Windows x64 上可用项目虚拟环境。根目录的 `requirements.txt` 仅锁定 Windows CPython 3.13 的 wheel，其他系统请按下方命令生成当前平台的安装清单。

```powershell
py -3.13 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install --only-binary=:all: --require-hashes -r requirements.txt
& $python -X utf8 engine/studio.py doctor
& $python -X utf8 tests/regression.py
```

Mac 可使用与芯片匹配的本机 CPython 3.13。Intel 机型将 `macos-arm64` 改为 `macos-x64`。下面从已校验的本地 wheel 文件安装到项目虚拟环境。

```sh
python3.13 -m venv .venv
python3.13 tools/fetch.py --target macos-arm64
awk 'NR>1 && /[.]whl / {print ".cache/wheels/" $1 " --hash=sha256:" $2}' licenses/components-macos-arm64.txt > .cache/requirements-mac.txt
.venv/bin/python -m pip install --no-index --no-deps --require-hashes -r .cache/requirements-mac.txt
.venv/bin/python -X utf8 engine/studio.py doctor
.venv/bin/python -X utf8 tests/regression.py
```

源码目录的自检结果为 `integrity: "development"`，离线包应为 `"passed"`。源码调试使用 `engine/studio.py`。在已安装项目依赖的解释器中运行 `tools/guide.py` 可重新生成安装手册。仅在需要修改采集表时运行 `engine/paper.py`，提交前请核对格位映射和历史版本兼容性。

## 代码导览

| 文件 | 作用 |
| --- | --- |
| `engine/studio.py` | 统一 CLI、项目状态、补写和版本管理 |
| `engine/platforms.py`、`engine/installer.py` | 支持平台、路径、完整性和安装维护 |
| `engine/common.py`、`engine/paper.py` | 两套格位、定位码、A4 模板与 PDF |
| `engine/scan.py` | 定位、透视校正、切字及结构异常提示 |
| `engine/style.py`、`engine/marks.py` | 几何特征拟合、笔画重绘和补充符号 |
| `engine/typeface.py`、`engine/delivery.py` | 构建、验证、离线试字、样张和建模工程 |
| `skills/handwriting-font-studio` | Agent 调用规范和平台启动器 |
