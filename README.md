# NOVA Voice Clone

A Telegram voice-cloning bot powered by **VoxCPM2**. Send a clean reference recording, confirm that you own the voice or have permission to use it, then send text and receive generated speech as MP3.

## Why VoxCPM2?

- Supports Arabic and English among 30 languages.
- Supports short-reference voice cloning and optional reference transcript for higher-fidelity continuation cloning.
- Generates 48 kHz audio.
- Apache-2.0 model/code license (review all upstream notices before redistribution).

Official model: https://github.com/OpenBMB/VoxCPM  
Model card: https://huggingface.co/openbmb/VoxCPM2

## Important hardware requirement

VoxCPM2 is a 2B-parameter model and the official project lists about **8 GB VRAM** for the standard setup. This bot is designed for a Linux machine with an NVIDIA GPU, CUDA 12+, Python 3.10–3.12, and FFmpeg.

**GitHub Actions free runners are not a suitable always-on GPU host.** This repository contains the bot and setup files; it does not provide free permanent GPU hosting. You can test on a temporary GPU notebook, but a continuously available Telegram bot needs an always-on GPU machine or hosted GPU service.

## Setup

1. Create a Telegram bot with BotFather and copy its token.
2. On a Linux NVIDIA GPU machine, install Python 3.10–3.12, CUDA 12+, and FFmpeg.
3. Clone this repository and install dependencies:

```bash
sudo apt-get update && sudo apt-get install -y ffmpeg
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements.txt
```

4. Set the bot token:

```bash
export TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
python bot.py
```

The first start downloads VoxCPM2 model weights from Hugging Face. Allow several GB of disk space and enough GPU memory.

## Telegram commands

- `/start` — instructions and available commands.
- `/consent` — confirm that the reference voice is yours or you have explicit permission to clone it.
- `/setvoice` — start voice setup, then send an audio or voice message.
- `/transcript` — save the exact words spoken in your reference recording. Optional, but recommended for higher-fidelity cloning.
- `/speak Your text here` — generate speech using your saved voice.
- `/deletevoice` — delete your saved reference audio and transcript from this bot's local storage.

Send a clean recording (ideally 10–30 seconds, one speaker, no music or background noise). The transcript must match the recording exactly. You can generate Arabic or English speech; dialect quality depends on the reference and the model.

## Privacy and responsible use

- The bot requires an explicit consent confirmation before accepting a voice reference.
- Clone only your own voice or a voice for which you have clear permission.
- Never use generated audio for fraud, impersonation, harassment, or misleading people.
- Reference audio and transcripts are stored locally under `data/users/` on the machine running the bot. Protect that machine and its backups.
- Telegram messages and generated audio are processed through Telegram's service.
- Use `/deletevoice` to remove the locally stored reference and transcript.

## Configuration

- `TELEGRAM_BOT_TOKEN` — required Telegram bot token.
- `VOXCPM_MODEL` — optional model ID; defaults to `openbmb/VoxCPM2`.
- `OUTPUT_DIR` — optional output directory; defaults to `data`.

## Project scope

This repository is now dedicated to voice cloning. Video-generation scripts, video workflows, and unrelated project files were removed from the current main-branch tree.
