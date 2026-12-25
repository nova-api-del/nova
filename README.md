# NOVA Telegram Voice Clone

Telegram voice-cloning worker using Coqui XTTS-v2 on CPU in GitHub Actions.

## Setup

1. Add the current BotFather token as repository secret `TELEGRAM_BOT_TOKEN` in **Settings → Secrets and variables → Actions**.
2. Open **Actions → NOVA Telegram Voice Worker** and run **Run workflow** once, or wait for the five-minute schedule.
3. In Telegram send `/start`, then `/consent`.
4. Send a clean 6–30 second voice sample and choose whether to use the new sample or keep the previous one.
5. Send Arabic or English text to receive an MP3.

Commands: `/consent`, `/status`, `/deletevoice`.

## Important limitations

This is a free CPU-only best-effort setup, not a guaranteed always-on service. GitHub can delay scheduled runs, so replies are not guaranteed within five minutes. XTTS-v2 model download and CPU inference may take several minutes; Arabic accent quality varies. GitHub Actions free quotas and cache limits apply.

## Privacy

The sample and Telegram update offset are stored encrypted in the Actions cache. Encryption is derived from `TELEGRAM_BOT_TOKEN`; no voice file is committed to this public repository. Rotating the token makes the old encrypted cache unreadable, so send a new sample after token rotation. Only clone voices you own or have explicit permission to use.
