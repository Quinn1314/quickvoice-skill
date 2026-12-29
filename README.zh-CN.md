# QuickVoice Skill

[English](README.md) · **适用于 Muse 等智能体的非官方语音技能**

把普通聊天中的简短回复通过 NeuTTS Mini 1 离线生成 WAV 语音附件。支持官方预设音色，也支持使用已取得授权的个人 `.mtv` 音色。无需开通整台电脑的文件系统权限，也无需公开 TTS 服务。

**这不是 Muse 原生实时通话换声插件**。普通 Muse 聊天中发送的是完整的音频附件，不是实时 PCM 流。

## 安装（Python 3.12，64 位 x86，AVX2）

Linux（包括兼容的 Muse 专属 VM）：

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-linux-py312.lock
.venv/bin/python -m pip check
```

Windows PowerShell：

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-windows-py312.lock
.venv\Scripts\python.exe -m pip check
```

使用虚拟环境里的 Python；不要向全局环境安装依赖。Linux 要求 glibc >= 2.28。其他平台未提供锁定清单。

## 下载并校验模型

仓库**不包含模型权重**。前往 [官方模型页面](https://huggingface.co/neuphonic/neutts-mini-1) 阅读并接受许可，用自己的账号获取授权。在本地终端使用虚拟环境的 `hf auth login`，只使用有权读取该模型的令牌。不要把令牌发到聊天或 GitHub。

```sh
hf download neuphonic/neutts-mini-1 config.json SHA256SUMS LICENSE THIRD_PARTY_NOTICES.md neutts-backbone-q8_0.gguf neutts-decoder-q8_0.gguf --revision 0d00c58515ae2063ef41a9781a64005a0bab6ed0 --local-dir models
python verify_models.py models
```

保留上游许可证及第三方声明；模型哈希不匹配就停止，不要跳过校验。

## 生成语音

Linux：

```sh
printf '你好呀，今天过得怎么样？' | python speak.py --model-dir models --speaker mei --language zh --metrics
```

Windows PowerShell（将 PowerShell 的输出编码设为 UTF-8 并使用虚拟环境 Python）：

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new()
'你好呀，今天过得怎么样？' | .venv\Scripts\python.exe speak.py --model-dir models --speaker mei --language zh --metrics
```

每条回复至多 100 字；成功打印唯一 WAV 路径，失败不静默换个音色。普通聊天可以按 [技能说明](SKILL.md) 先发文字，再附上同样文字的语音；长文默认文字。用户可随时要求只要文字。

## 自定义授权音色

额外下载同一官方版本的 voice encoder，并校验：

```sh
hf download neuphonic/neutts-mini-1 neutts-voice-encoder-q8_0.gguf --revision 0d00c58515ae2063ef41a9781a64005a0bab6ed0 --local-dir models
python verify_models.py models --encoder
python create_voice.py --model-dir models --audio private/reference.wav --transcript-file private/transcript.txt --private-dir private/profile --language zh --i-have-consent
printf '你好呀。' | python speak.py --model-dir models --voice-config private/profile/voice.json
```

使用本人或明确获授权的、5–8 秒为佳的单人清晰语音 WAV 及逐字文本。音色文件、原始录音和参考文本留在私有目录，不上传到 GitHub。使用已有 .mtv 不需要重新编码或下载编码器。

## 验证和实际速度

`python -m unittest discover -v` 运行基础验证。已有模型可以设置 `QUICKVOICE_TEST_MODELS` 为本地模型目录，再运行完整测试。已下载编码器时还可设置 `QUICKVOICE_TEST_ENCODER=1`，测试官方预设样音的编码与复载。执行 `python benchmark.py --model-dir models` 可以复测语音速度。

原型在 Intel Core Ultra 7 155H 上热启动首音频片段约 40–55 毫秒；兼容 Linux 智能体 VM 的短句独立进程生成 WAV 实测约 1.67 秒。这是示例环境的语音生成速度，不是端到端聊天延迟或所有电脑的保证。

## 许可

本项目独立的胶水代码采用 MIT。NeuTTS Mini 1 与运行时适用其自己的 [NeuTTS Open License](https://github.com/neuphonic/neutts/blob/v2.0.1/LICENSE)，商业使用存在条件，不随仓库分发权重。详见 [第三方说明](THIRD_PARTY_NOTICES.md) 和 [安全说明](SECURITY.md)。本项目不是 Meta 或 Neuphonic 官方产品，也未获其背书。

