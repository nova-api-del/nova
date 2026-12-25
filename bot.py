import asyncio
import logging
import os
import subprocess
import tempfile
import uuid
from pathlib import Path

import soundfile as sf
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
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

engine = None
engine_lock = asyncio.Lock()
user_locks = {}


def user_dir(user_id: int) -> Path:
    return USERS_DIR / str(user_id)


def voice_path(user_id: int) -> Path:
    return user_dir(user_id) / "reference.wav"


def pending_voice_path(user_id: int) -> Path:
    return user_dir(user_id) / "pending_reference.wav"


def transcript_path(user_id: int) -> Path:
    return user_dir(user_id) / "transcript.txt"


def consent_path(user_id: int) -> Path:
    return user_dir(user_id) / "consent.txt"


def has_consent(user_id: int) -> bool:
    return consent_path(user_id).exists()


def get_user_lock(user_id: int) -> asyncio.Lock:
    if user_id not in user_locks:
        user_locks[user_id] = asyncio.Lock()
    return user_locks[user_id]


async def get_engine():
    global engine
    if engine is None:
        async with engine_lock:
            if engine is None:
                engine = await asyncio.to_thread(VoiceEngine)
    return engine


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "🎙️ NOVA — استنساخ صوتك\n\n"
        "• أرسل عينة صوتية، وسأسألك هل أستخدم العينة الجديدة أم السابقة.\n"
        "• بعدها أرسل أي نص، وسأحوّله إلى صوتك وأعيده MP3.\n"
        "• يمكنك إرسال عينة جديدة بأي وقت.\n\n"
        "أول استخدام: أرسل /consent لتأكيد أنك صاحب الصوت أو لديك إذن صريح.\n"
        "الأوامر: /consent /transcript /deletevoice /status"
    )


async def consent(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    folder = user_dir(update.effective_user.id)
    folder.mkdir(parents=True, exist_ok=True)
    consent_path(update.effective_user.id).write_text(
        "User confirmed ownership or explicit permission.",
        encoding="utf-8",
    )
    await update.message.reply_text(
        "تم تسجيل موافقتك. أرسل الآن عينة صوتية، وسأطلب منك اختيار استخدامها أو الاحتفاظ بالعينة السابقة."
    )


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    exists = voice_path(update.effective_user.id).exists()
    await update.message.reply_text(
        "✅ لديك عينة صوت محفوظة. أرسل نصاً لتوليد الصوت، أو أرسل عينة جديدة لتغييرها."
        if exists
        else "لا توجد عينة محفوظة بعد. أرسل عينة صوتية أولاً."
    )


async def transcript(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if not has_consent(user_id):
        await update.message.reply_text("أرسل /consent أولاً.")
        return
    text = " ".join(context.args).strip()
    if not text:
        context.user_data["awaiting_transcript"] = True
        await update.message.reply_text(
            "أرسل النص المطابق تماماً للكلام الموجود في آخر عينة اخترت استخدامها. هذا اختياري لكنه قد يحسّن تطابق الصوت."
        )
        return
    if len(text) > 2000:
        await update.message.reply_text("الحد الأقصى 2000 حرف.")
        return
    transcript_path(user_id).write_text(text, encoding="utf-8")
    await update.message.reply_text("تم حفظ نص العينة.")


async def receive_audio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if not has_consent(user_id):
        await update.message.reply_text(
            "قبل استخدام العينة، أرسل /consent لتأكيد أنك صاحب الصوت أو لديك إذن صريح باستخدامه."
        )
        return

    media = update.message.voice or update.message.audio
    if media is None:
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
        result = subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(source), "-vn",
                "-ac", "1", "-ar", "16000", "-af", "loudnorm",
                str(target),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0 or not target.exists():
            log.error("FFmpeg conversion failed: %s", result.stderr[-1000:])
            await update.message.reply_text("تعذر قراءة التسجيل. جرّب إرسال Voice أو MP3 أو WAV.")
            return

        try:
            audio, sample_rate = sf.read(str(target))
            duration = len(audio) / float(sample_rate)
        except Exception:
            await update.message.reply_text("تعذر فحص التسجيل الصوتي.")
            return

        if duration < 5:
            await update.message.reply_text("العينة قصيرة جداً. أرسل 5 ثوانٍ على الأقل، والأفضل 10–30 ثانية.")
            return

        target.replace(pending_voice_path(user_id))

    has_previous = voice_path(user_id).exists()
    keyboard = [[InlineKeyboardButton("استخدم العينة الجديدة", callback_data="voice:new")]]
    if has_previous:
        keyboard.append(
            [InlineKeyboardButton("استخدم العينة السابقة", callback_data="voice:old")]
        )

    await update.message.reply_text(
        "🎧 وصلتني العينة الجديدة. أي صوت تريد أن أستخدمه للنصوص القادمة؟",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def choose_voice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    action = query.data.split(":", 1)[1]

    pending = pending_voice_path(user_id)
    active = voice_path(user_id)

    if action == "new":
        if not pending.exists():
            await query.edit_message_text("انتهت صلاحية العينة المؤقتة. أرسلها مرة ثانية.")
            return
        pending.replace(active)
        old_transcript = transcript_path(user_id)
        if old_transcript.exists():
            old_transcript.unlink()
        await query.edit_message_text(
            "✅ اعتمدت العينة الجديدة وحفظتها كصوتك الحالي. أرسل الآن النص الذي تريد تحويله إلى صوت."
        )
        return

    if action == "old":
        if not active.exists():
            await query.edit_message_text("لا توجد عينة سابقة محفوظة. أرسل عينة جديدة.")
            return
        if pending.exists():
            pending.unlink()
        await query.edit_message_text(
            "✅ أبقيت العينة السابقة كما هي. أرسل الآن النص الذي تريد تحويله إلى صوت."
        )
        return

    await query.edit_message_text("اختيار غير معروف. أرسل العينة مرة ثانية.")


async def generate_and_send(update: Update, text: str) -> None:
    user_id = update.effective_user.id
    reference = voice_path(user_id)

    if not has_consent(user_id):
        await update.message.reply_text("أرسل /consent أولاً.")
        return
    if not reference.exists():
        await update.message.reply_text("أرسل عينة صوتية أولاً حتى أحفظ صوتك.")
        return
    if not text:
        return
    if len(text) > MAX_TEXT_CHARS:
        await update.message.reply_text(f"الحد الأقصى {MAX_TEXT_CHARS} حرفاً لكل رسالة.")
        return

    lock = get_user_lock(user_id)
    if lock.locked():
        await update.message.reply_text("⏳ ما زلت أعالج طلبك السابق. انتظر وصول الصوت ثم أرسل النص التالي.")
        return

    async with lock:
        status_message = await update.message.reply_text("⏳ جاري إنشاء الصوت...")
        folder = user_dir(user_id)
        job_id = uuid.uuid4().hex
        wav_path = folder / f"{job_id}.wav"
        mp3_path = folder / f"{job_id}.mp3"
        transcript_file = transcript_path(user_id)
        reference_text = (
            transcript_file.read_text(encoding="utf-8").strip()
            if transcript_file.exists()
            else ""
        )

        try:
            voice_engine = await get_engine()
            await asyncio.to_thread(
                voice_engine.generate,
                text,
                str(reference),
                str(wav_path),
                reference_text or None,
            )
            converted = await asyncio.to_thread(
                subprocess.run,
                [
                    "ffmpeg", "-y", "-i", str(wav_path),
                    "-codec:a", "libmp3lame", "-b:a", "192k",
                    str(mp3_path),
                ],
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
            await status_message.delete()
        except Exception as exc:
            log.exception("Voice generation failed")
            await status_message.edit_text(
                "تعذر إنشاء الصوت. قد تكون ذاكرة GPU غير كافية أو حدث خطأ في النموذج. "
                f"التفاصيل: {str(exc)[:180]}"
            )
        finally:
            for path in (wav_path, mp3_path):
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass


async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    text = (update.message.text or "").strip()

    if context.user_data.get("awaiting_transcript"):
        if not text or len(text) > 2000:
            await update.message.reply_text("أرسل نصاً صالحاً لا يتجاوز 2000 حرف.")
            return
        transcript_path(user_id).write_text(text, encoding="utf-8")
        context.user_data["awaiting_transcript"] = False
        await update.message.reply_text("تم حفظ نص العينة. أرسل النص المراد تحويله إلى صوت.")
        return

    await generate_and_send(update, text)


async def deletevoice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    folder = user_dir(update.effective_user.id)
    if folder.exists():
        for name in folder.iterdir():
            if name.is_file():
                name.unlink()
    context.user_data.clear()
    await update.message.reply_text("تم حذف عينتك المحفوظة ونصها والملفات المؤقتة لهذا المستخدم.")


def main() -> None:
    if not TOKEN:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN environment variable.")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("consent", consent))
    app.add_handler(CommandHandler("status", status))
    app.add_handler(CommandHandler("transcript", transcript))
    app.add_handler(CommandHandler("deletevoice", deletevoice))
    app.add_handler(CallbackQueryHandler(choose_voice, pattern=r"^voice:(new|old)$"))
    app.add_handler(MessageHandler(filters.AUDIO | filters.VOICE, receive_audio))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, receive_text))

    log.info("NOVA Voice Clone bot is starting.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
