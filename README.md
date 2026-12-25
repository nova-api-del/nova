# NOVA Voice Clone

A Telegram voice-cloning bot powered by **VoxCPM2**. Send a voice sample, choose whether to use the new sample or keep your previous one, then send ordinary text and receive an MP3 using the selected voice.

## Telegram experience

1. Send `/start`.
2. The first time only, send `/consent` to confirm that the voice is yours or you have explicit permission to use it.
3. Send a voice message or audio file. The bot asks:
   - **Use the new sample** — replaces the currently saved voice.
   - **Use the previous sample** — keeps the existing voice and discards this new sample.
4. Send any normal text message. The bot generates and returns an MP3 using the selected voice.
5. Send another audio sample at any time to choose again.
6. Optional: send `/transcript`, then send the exact words spoken in the currently selected sample. This can improve high-fidelity cloning.
7. Send `/status` to check whether a voice is saved, or `/deletevoice` to delete your locally stored voice and generated files.

The bot accepts voice messages and audio files up to 20 MB. Samples must be at least 5 seconds; 10–30 seconds of clean speech from one speaker is recommended.

## Model and quality

VoxCPM2 supports reference-only voice cloning. For higher fidelity, provide both the reference recording and its exact transcript. Arabic and English are supported; dialect quality depends on the recording and model.

Official documentation:
- [VoxCPM API reference](https://voxcpm.readthedocs.io/en/latest/reference/api.html)
- [VoxCPM2 model card](https://huggingface.co/openbmb/VoxCPM2)
- [OpenBMB VoxCPM source](https://github.com/OpenBMB/VoxCPM)

The model requires Python 3.10+, PyTorch 2.5+, and CUDA 12+ for the intended GPU setup. The model is large and the upstream project lists approximately 8 GB of VRAM for the standard setup. CPU-only generation may be extremely slow and is not a practical always-on bot configuration.

## Important: GitHub Actions is not a permanent Telegram bot host

This repository stores the code, but **GitHub Actions runners are temporary and do not provide a permanent Telegram webhook endpoint or guaranteed GPU**. A Telegram bot using `run_polling()` must stay running on a machine with persistent storage and sufficient compute. A scheduled GitHub Actions workflow is not equivalent: scheduled workflows have a minimum interval of five minutes and can be delayed or skipped during high load. It would also not provide the GPU memory needed for reliable VoxCPM2 inference.

Therefore, the bot code is ready for deployment on a persistent Linux NVIDIA-GPU machine, but it is **not yet a live bot just because the code is in GitHub**. No external host or GPU has been provisioned by this repository.

## Setup on a persistent Linux NVIDIA GPU machine

1. Create a Telegram bot with [@BotFather](https://t.me/BotFather) and keep its token private.
2. Install Python 3.10–3.12, CUDA 12+, and FFmpeg.
3. Clone this repository and install dependencies:

```bash
sudo apt-get update && sudo apt-get install -y ffmpeg
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements.txt
```

4. Set the token and start the bot:

```bash
export TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
python bot.py
```

The first start downloads VoxCPM2 model weights from Hugging Face. Allow several GB of disk space and sufficient GPU memory. Keep the process running for the bot to receive messages.

## Configuration

- `TELEGRAM_BOT_TOKEN` — required token from BotFather.
- `VOXCPM_MODEL` — optional model ID; defaults to `openbmb/VoxCPM2`.
- `OUTPUT_DIR` — optional local data directory; defaults to `data`.

## Privacy and responsible use

- The bot requires explicit confirmation that the user owns the voice or has permission to clone it.
- Clone only your own voice or a voice for which you have clear permission.
- Never use generated audio for fraud, impersonation, harassment, or misleading people.
- Reference audio and transcripts are stored locally under `data/users/<telegram-user-id>/` on the machine running the bot. Protect that machine and its backups.
- Do not commit reference recordings, generated audio, bot tokens, or user data to this public repository.
- Use `/deletevoice` to remove the locally stored reference, transcript, and generated files for your Telegram account.

## Project scope

This repository is dedicated to voice cloning. Unrelated video-generation projects and workflows are not part of this repository's current main-branch tree.
