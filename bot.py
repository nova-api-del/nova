import asyncio
import logging
import os
import re
import subprocess
import tempfile
from pathlib import Path

import soundfile as sf
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from voice_engine import VoiceEngine

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("nova-voice")

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
DATA_DIR = Path(os.environ.get("OUTPUT_DIR", "data"))
USERS_DIR = DATA_DIR / "users"
MAX_TEXT_CHARS = 1200
MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024

engine: VoiceEngine | None = None


def user_dir(user_id: int) -> Path:
    return USERS_DIR / str(user_id)


def voice_path(user_id: int) -> Path:
    return user_dir(user_id) / "reference.wav"


def transcript_path(user_id: int) -> Path:
    return user_dir(user_id) / "transcript.txt"


def consent_path(user_id: int) -> Path:
    return user_dir(user_id) / "consent.txt"


def has_consent(user_id: int) -> bool:
    return consent_path(user_id).exists()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = (
        "🎙️ NOVA Voice Clone — powered by VoxCPM2\n\n"
        "1) Send /consent to confirm you own the voice or have permission.\n"
        "2) Send /setvoice, then upload a clean audio/voice recording.\n"
        "3) Optionally send /transcript followed by the exact words in that recording.\n"
        "4) Send /speak followed by the text you want spoken.\n\n"
        "Commands: /consent, /setvoice, /transcript, /speak, /deletevoice"
    )
    await update.message.reply_text(msg)


async def consent(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    folder = user_dir(update.effective_user.id)
    folder.mkdir(parents=True, exist_ok=True)
    consent_path(update.effective_user.id).write_text(
        "User confirmed ownership or explicit permission. "
        "Confirmation timestamp is recorded by the host filesystem.",
        encoding="utf-8",
    )
    context.user_data["awaiting_voice"] = False
    await update.message.reply_text(
        "تم تسجيل موافقتك. أرسل /setvoice ثم ارفع عينة الصوت التي تملكها أو لديك إذن صريح باستخدامها."
    )


async def setvoice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not has_consent(update.effective_user.id):
        await update.message.reply_text("أولاً أرسل /consent لتأكيد ملكية الصوت أو حصولك على إذن صاحبه.")
        return
    context.user_data["awaiting_voice"] = True
    await update.message.reply_text(
        "ارفع الآن ملفاً صوتياً أو رسالة صوتية. الأفضل تسجيل واضح 10–30 ثانية، بصوت متحدث واحد وبدون موسيقى أو ضوضاء."
    )


async def transcript(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not has_consent(update.effective_user.id):
        await update.message.reply_text("أرسل /consent أولاً.")
        return
    text = " ".join(context.args).strip()
    if not text:
        context.user_data["awaiting_transcript"] = True
        await update.message.reply_text(
            "أرسل النص المطابق تماماً لما قيل في العينة الصوتية برسالة واحدة."
        )
        return
    if len(text) > 2000:
        await update.message.reply_text("النص طويل جداً. الحد 2000 حرف.")
        return
    transcript_path(update.effective_user.id).write_text(text, encoding="utf-8")
    await update.message.reply_text("تم حفظ نص العينة. التطابق الدقيق يساعد على استنساخ أوضح.")


async def receive_transcript(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if context.user_data.get("awaiting_transcript"):
        text = (update.message.text or "").strip()
        if not text or len(text) > 2000:
            await update.message.reply_text("أرسل نصاً صالحاً لا يتجاوز 2000 حرف.")
            return
        transcript_path(update.effective_user.id).write_text(text, encoding="utf-8")
        context.user_data["awaiting_transcript"] = False
        await update.message.reply_text("تم حفظ نص العينة.")


async def receive_audio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if not has_consent(user_id):
        await update.message.reply_text("أرسل /consent أولاً لتأكيد ملكية الصوت أو الإذن باستخدامه.")
        return
    if not context.user_data.get("awaiting_voice"):
        await update.message.reply_text("لبدء إعداد الصوت أرسل /setvoice أولاً.")
        return

    media = update.message.voice or update.message.audio
    if media is None:
        await update.message.reply_text("أرسل رسالة صوتية أو ملفاً صوتياً.")
        return
    if media.file_size and media.file_size > MAX_DOWNLOAD_BYTES:
        await update.message.reply_text("حجم الملف أكبر من 20 MB. أرسل عينة أقصر.")
        return

    folder = user_dir(user_id)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "source_audio"
        target = Path(tmp) / "reference.wav"
        tg_file = await context.bot.get_file(media.file_id)
        await tg_file.download_to_drive(custom_path=str(source))
        command = [
            "ffmpeg", "-y", "-i", str(source), "-vn",
            "-ac", "1", "-ar", "16000", "-af", "loudnorm",
            str(target),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0 or not target.exists():
            log.error("FFmpeg conversion failed: %s", result.stderr[-1200:])
            await update.message.reply_text("تعذر قراءة الملف الصوتي. جرّب WAV أو MP3 أو OGG.")
            return
        try:
            audio, sr = sf.read(str(target))
            duration = len(audio) / float(sr)
        except Exception:
            await update.message.reply_text("تعذر فحص العينة الصوتية.")
            return
        if duration < 5:
            await update.message.reply_text("العينة قصيرة جداً. أرسل 5 ثوانٍ على الأقل، والأفضل 10–30 ثانية.")
            return
        target.replace(voice_path(user_id))

    context.user_data["awaiting_voice"] = False
    await update.message.reply_text(
        "✅ تم حفظ عينة الصوت. الآن أرسل /transcript مع الكلام الموجود في العينة (اختياري لكنه موصى به)، ثم /speak والنص المطلوب."
    )


def safe_style_text(text: str) -> str:
    # Text is passed as spoken content; do not interpret arbitrary commands as code.
    return text.strip()


async def speak(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global engine
    user_id = update.effective_user.id
    if not has_consent(user_id):
        await update.message.reply_text("أرسل /consent أولاً.")
        return
    ref = voice_path(user_id)
    if not ref.exists():
        await update.message.reply_text("لم تحفظ صوتاً بعد. أرسل /setvoice وارفع عينة.")
        return
    text = safe_style_text(" ".join(context.args))
    if not text:
        await update.message.reply_text("استخدم الأمر هكذا:\n/speak أهلاً بكم في قناتي.")
        return
    if len(text) > MAX_TEXT_CHARS:
        await update.message.reply_text(f"الحد الأقصى {MAX_TEXT_CHARS} حرفاً لكل مقطع.")
        return

    status = await update.message.reply_text("⏳ جاري توليد الصوت. قد يستغرق الأمر بعض الوقت...")
    out_dir = user_dir(user_id)
    out_dir.mkdir(parents=True, exist_ok=True)
    wav_path = out_dir / "generated.wav"
    mp3_path = out_dir / "generated.mp3"
    transcript_file = transcript_path(user_id)
    prompt_text = transcript_file.read_text(encoding="utf-8").strip() if transcript_file.exists() else ""

    try:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(
            None,
            lambda: engine.generate(
                text=text,
                reference_audio=str(ref),
                output_path=str(wav_path),
                reference_transcript=prompt_text or None,
            ),
        )
        converted = subprocess.run(
            ["ffmpeg", "-y", "-i", str(wav_path), "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3_path)],
            capture_output=True,
            text=True,
        )
        if converted.returncode != 0 or not mp3_path.exists():
            raise RuntimeError("MP3 conversion failed")
        with mp3_path.open("rb") as audio_file:
            await update.message.reply_audio(
                audio=audio_file,
                filename="nova_voice_clone.mp3",
                title="NOVA Voice Clone",
            )
        await status.delete()
    except Exception as exc:
        log.exception("Voice generation failed")
        await status.edit_text(
            "تعذر توليد الصوت. تأكد من توفر GPU وذاكرة كافية، ثم راجع سجل التشغيل. "
            f"التفاصيل: {str(exc)[:250]}"
        )


async def deletevoice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    folder = user_dir(update.effective_user.id)
    for name in ("reference.wav", "transcript.txt", "consent.txt", "generated.wav", "generated.mp3"):
        path = folder / name
        if path.exists():
            path.unlink()
    context.user_data.clear()
    await update.message.reply_text("تم حذف عينة الصوت والنصوص والملفات الناتجة المخزنة محلياً لهذا المستخدم.")


def main() -> None:
    global engine
    if not TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN environment variable.")
    engine = VoiceEngine()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("consent", consent))
    app.add_handler(CommandHandler("setvoice", setvoice))
    app.add_handler(CommandHandler("transcript", transcript))
    app.add_handler(CommandHandler("speak", speak))
    app.add_handler(CommandHandler("deletevoice", deletevoice))
    app.add_handler(MessageHandler(filters.AUDIO | filters.VOICE, receive_audio))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_transcript))
    log.info("NOVA Voice Clone bot is starting.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
