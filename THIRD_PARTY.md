# 第三方资料与许可

[MIT](LICENSE) 适用于本项目的原创软件和文档。下列第三方资源按各自条款提供，使用和再分发时请保留相应声明。

| 资源 | 用途与修改 | 许可及来源 |
| --- | --- | --- |
| `resources/strokes.json.gz` | 2026-12-14，从公开 graphics.txt 筛选笔画中线，按部件组合补充缺字，转为压缩 JSON。扩展版在此基础上重绘轮廓并加入个人样本和符号。 | [Make Me a Hanzi](https://github.com/skishore/makemeahanzi) 的 [graphics.txt 来源声明](licenses/COPYING)，[Arphic Public License](licenses/ARPHICPL.TXT)。Copyright (C) 1999 Arphic Technology Co., Ltd. |
| `resources/sets.json` | 规范汉字分级依据 Unicode Unihan 的 kTGH 数据。 | [Unihan 数据](https://www.unicode.org/Public/UCD/latest/ucd/Unihan.zip) · [Unicode License v3](licenses/Unicode.txt)。Unicode Character Database © 2026 Unicode, Inc. |
| `resources/SC.ttf` | Noto Sans SC 固定字重 450，内部名称修改为 HFSPrintSC。用于模板、文档、核对和模拟测试。 | [上游](https://github.com/google/fonts/tree/main/ofl/notosanssc) · [SIL Open Font License 1.1](licenses/SC-OFL.txt) |
| `resources/Math.ttf` | Noto Sans Math，内部名称修改为 HFSPrintMath，用于参考样字及模拟测试。 | [上游](https://github.com/google/fonts/tree/main/ofl/notosansmath) · [SIL Open Font License 1.1](licenses/Math-OFL.txt) |
| PP-OCRv6 模型与字典 | CPU 离线推理。模型原文件随三套完整包提供。2026-12-16 将识别模型 inference.yml 中的 character_dict 按原顺序转换为 `resources/ocr-dict.json`。 | PaddlePaddle [检测模型](https://huggingface.co/PaddlePaddle/PP-OCRv6_small_det_onnx) 和 [识别模型](https://huggingface.co/PaddlePaddle/PP-OCRv6_medium_rec_onnx)，[Apache 2.0](licenses/Apache-2.0.txt) · [版本及 SHA-256](licenses/ocr-models.txt)。 |
| 推理依赖 | ONNX Runtime CPU 及其依赖。 | [ONNX Runtime](https://github.com/microsoft/onnxruntime) 的 LICENSE 和 ThirdPartyNotices.txt 随 wheel 分发。[FlatBuffers](https://github.com/google/flatbuffers) 使用 [Apache 2.0](licenses/Apache-2.0.txt)。 |
| Windows 版随附 Python 与依赖 | 安装包内置 CPython Embedded x64 和锁定版本的 Windows wheels。 | [组件名称及 SHA-256](licenses/components.txt)。各组件原始许可随完整安装包放在 runtime 和 runtime/lib 下，包括各自的 dist-info 目录。 |
| Windows 版 C++ 运行库 | [msvc-runtime 14.44.35112](https://pypi.org/project/msvc-runtime/14.44.35112/) 中的原始 Microsoft `msvcp140.dll` 和 `msvcp140_1.dll` 随离线引擎在本地加载。 | Microsoft 专有组件。说明见包中 `runtime/lib/msvc_runtime-14.44.35112.dist-info/licenses/LICENSE`。对外再分发须满足 [Microsoft 授权条件](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution) 和适用的 Visual Studio 许可，项目的 MIT 许可不涵盖这些文件。 |
| macOS 版随附 Python 与依赖 | [Astral python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261211) 的 CPython 3.13.18 安装版，省略 pip、开发工具和缓存。两个架构单独打包。 | [Apple 芯片清单](licenses/components-macos-arm64.txt) · [Intel 清单](licenses/components-macos-x64.txt) · [Python 与编译依赖的许可](licenses/python-macos.txt)。各 wheel 的许可位于 runtime/lib/python3.13/site-packages 下的对应目录。 |

DSH 技能发现的开发测试使用 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) 的官方 npm 组件。它们仅用于开发测试，离线包不分发 Agent 客户端。

## 生成内容

- 识别模型仅用于筛选和标注，不进入成品字体。原稿版基于用户输入，独立提取有效轮廓。请在有权使用样本的前提下处理手稿。
- 扩展版使用源自 AR PL KaitiM GB 和 AR PL UKai 的笔画资料。若再分发扩展字体及其衍生数据，请附上未改动的 ARPHICPL.TXT，保留作者和修改说明，并遵循其中的完整修改版共享要求。试字页也嵌入了字体。
- 项目只使用 Make Me a Hanzi 的笔画数据，未使用其 dictionary.txt。两者在上游有不同许可。
- README 的示意图采用模拟输入，未分发模拟项目产生的字体。源码中的 tests/simulate.py 会用参考字体合成测试表，只适合功能验证。
