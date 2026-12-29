# QuickVoice Skill

[简体中文](README.zh-CN.md) · **Unofficial voice skill for Muse and other agent workflows**

QuickVoice generates natural short text replies as playable WAV attachments using NeuTTS Mini 1 on the agent's own machine. It keeps synthesis offline after setup, supports authorized personal voice profiles, and does not need whole-device filesystem access or a public TTS server.

**Not a native Muse plugin or real-time call voice replacement.** Playback in ordinary Muse chat uses complete WAV attachments, not streamed PCM. The user must enable the skill deliberately.

## Features

- Short Chinese voice replies; built-in `mei` or an authorized `.mtv` voice profile.
- Pinned, SHA-256-verified model files and hash-locked CPU wheels.
- UTF-8 stdin, no shell interpolation, 100-character limit, unique PCM 16-bit mono 24 kHz WAV.
- Offline inference, no silent fallback, no original reply text in the application's own error messages.
- Repeatable tests and a separate optional local voice-encoding workflow.

## Install

Reference configurations: Python **3.12**, 64-bit x86 CPU with AVX2, Windows or Linux (glibc >= 2.28). Other platforms are not covered by these lockfiles. Set up a fresh directory and virtual environment; do not use global Python or an existing unrelated project.

Linux (including a compatible Muse Secure VM):

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-linux-py312.lock
.venv/bin/python -m pip check
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements-windows-py312.lock
.venv\Scripts\python.exe -m pip check
```

Use the Python executable from the venv for the remaining commands. If pip cannot resolve the pinned wheels, stop; don't disable hash checking or silently install a different model.

## Obtain the model

The model is **not included**. Visit [the official model page](https://huggingface.co/neuphonic/neutts-mini-1), read its terms and receive access on your own account. In a private terminal, use the venv's `hf auth login` and a read-only token with access to the gated model. Do not paste tokens into a chat or this repository. Download the pinned release:

```sh
hf download neuphonic/neutts-mini-1 config.json SHA256SUMS LICENSE THIRD_PARTY_NOTICES.md neutts-backbone-q8_0.gguf neutts-decoder-q8_0.gguf --revision 0d00c58515ae2063ef41a9781a64005a0bab6ed0 --local-dir models
python verify_models.py models
```

Use `.venv/bin/hf` or `.venv\Scripts\hf.exe` if your venv is not activated. The verifier checks independent expected hashes for config, backbone and decoder. Retain the upstream license and notices in your local model directory. After successful setup, inference does not require a token.

## Say something

```sh
printf '你好呀，今天过得怎么样？' | python speak.py --model-dir models --speaker mei --language zh --metrics
```

On Windows, use a UTF-8 terminal (for example PowerShell 7 with `$OutputEncoding = [System.Text.UTF8Encoding]::new()`) and pipe a short literal string to the venv Python. The command prints the generated WAV path; optional timing measurements go to stderr.

For your own authorized voice, download the encoder in addition to the preceding assets:

```sh
hf download neuphonic/neutts-mini-1 neutts-voice-encoder-q8_0.gguf --revision 0d00c58515ae2063ef41a9781a64005a0bab6ed0 --local-dir models
python verify_models.py models --encoder
python create_voice.py --model-dir models --audio private/reference.wav --transcript-file private/transcript.txt --private-dir private/profile --language zh --i-have-consent
printf '你好呀。' | python speak.py --model-dir models --voice-config private/profile/voice.json
```

Use an authorized single-speaker mono WAV, ideally 5–8 seconds of clean speech, and the exact spoken words. No original audio is embedded in the repository. The .mtv and transcript are sensitive personal data; keep them private. The voice encoder is not needed to replay an existing .mtv.

## Use in an agent

Review [SKILL.md](SKILL.md). Ask your agent to install it as a user-level skill in an isolated directory, configure the verified model, enable the rule only for casual short replies, and attach the generated WAV. Use the safe argument-vector API illustrated in the skill. Do not modify native voice settings or grant broad filesystem access.

## Test

```sh
python -m unittest discover -v
QUICKVOICE_TEST_MODELS=/absolute/path/to/models python -m unittest discover -v
```

The integration test needs local verified files and verifies actual audio. Set `QUICKVOICE_TEST_ENCODER=1` alongside `QUICKVOICE_TEST_MODELS` to test the stock-sample encoding round trip when the optional encoder is installed. Run `python benchmark.py --model-dir models` to reproduce independent timing measurements. On Windows PowerShell set `$env:QUICKVOICE_TEST_MODELS` to the model directory before the second command.

A prototype on an Intel Core Ultra 7 155H CPU generated the first short audio chunk in approximately 40–55 ms when warm. A compatible Linux agent VM reported approximately 1.67 s for a fresh process to generate a complete short WAV. These are example synthesis measurements, **not** guarantees, not results from every machine, and not the total Muse response/playback delay.

## License and privacy

QuickVoice's independently authored integration code is MIT-licensed. NeuTTS Mini 1 and its runtime have their own [NeuTTS Open License](https://github.com/neuphonic/neutts/blob/v2.0.1/LICENSE), including commercial restrictions. No model weights or upstream binary code are distributed here. See [third-party notices](THIRD_PARTY_NOTICES.md) and [security guidance](SECURITY.md). This project is not affiliated with or endorsed by Meta or Neuphonic.

