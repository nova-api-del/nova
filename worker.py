import base64
import hashlib
import json
import logging
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import requests
import soundfile as sf
from cryptography.fernet import Fernet, InvalidToken
from TTS.api import TTS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("nova-worker")
TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
FILE_API = f"https://api.telegram.org/file/bot{TOKEN}"
STATE_FILE = Path(".nova_state.enc")
MAX_FILE = 20 * 1024 * 1024
MAX_TEXT = 900
MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"
tts = None

def cipher():
    key = base64.urlsafe_b64encode(hashlib.sha256(TOKEN.encode()).digest())
    return Fernet(key)

def load_state():
    if not STATE_FILE.exists():
        return {"offset": 0, "users": {}}
    try:
        data = json.loads(cipher().decrypt(STATE_FILE.read_bytes()).decode("utf-8"))
        data.setdefault("offset", 0)
        data.setdefault("users", {})
        return data
    except (InvalidToken, ValueError, json.JSONDecodeError):
        log.exception("Encrypted state could not be read")
        return {"offset": 0, "users": {}}

def save_state(state):
    payload = json.dumps(state, ensure_ascii=False, separators=(",", ":")).encode()
    STATE_FILE.write_bytes(cipher().encrypt(payload))

def api(method, payload=None, timeout=30):
    response = requests.post(f"{API}/{method}", json=payload or {}, timeout=timeout)
    response.raise_for_status()
    data = response.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram API {method}: {data}")
    return data["result"]

def send(chat_id, text, **kwargs):
    return api("sendMessage", {"chat_id": chat_id, "text": text, **kwargs})

def user_state(state, user_id):
    return state["users"].setdefault(str(user_id), {"consent": False})

def download_audio(file_id):
    meta = api("getFile", {"file_id": file_id})
    if meta.get("file_size", 0) > MAX_FILE:
        raise ValueError("حجم التسجيل أكبر من 20 MB.")
    response = requests.get(f"{FILE_API}/{meta['file_path']}", timeout=60)
    response.raise_for_status()
    if len(response.content) > MAX_FILE:
        raise ValueError("حجم التسجيل أكبر من 20 MB.")
    with tempfile.TemporaryDirectory() as tmp:
        src, wav = Path(tmp) / "input", Path(tmp) / "sample.wav"
        src.write_bytes(response.content)
        proc = subprocess.run(
            ["ffmpeg", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "22050",
             "-af", "loudnorm", str(wav)], capture_output=True, text=True)
        if proc.returncode:
            raise ValueError("تعذر قراءة الملف الصوتي. جرّب Voice أو MP3 أو WAV.")
        audio, rate = sf.read(str(wav))
        if len(audio) / float(rate) < 6:
            raise ValueError("العينة قصيرة. أرسل 6 ثوانٍ على الأقل، والأفضل 10–30 ثانية.")
        return base64.b64encode(wav.read_bytes()).decode("ascii")

def get_tts():
    global tts
    if tts is None:
        log.info("Loading XTTS-v2 on CPU; first run downloads model files")
        tts = TTS(model_name=MODEL_NAME, progress_bar=False, gpu=False)
    return tts

def generate_audio(text, reference_b64):
    with tempfile.TemporaryDirectory() as tmp:
        ref, out, mp3 = Path(tmp)/"reference.wav", Path(tmp)/"output.wav", Path(tmp)/"output.mp3"
        ref.write_bytes(base64.b64decode(reference_b64))
        lang = "ar" if re.search(r"[\u0600-\u06ff]", text) else "en"
        get_tts().tts_to_file(text=text, speaker_wav=str(ref), language=lang, file_path=str(out))
        proc = subprocess.run(
            ["ffmpeg", "-y", "-i", str(out), "-codec:a", "libmp3lame", "-b:a", "160k", str(mp3)],
            capture_output=True, text=True)
        if proc.returncode:
            raise RuntimeError("MP3 conversion failed: " + proc.stderr[-400:])
        return mp3.read_bytes()

def handle_message(message, state):
    chat_id, user_id = message["chat"]["id"], message["from"]["id"]
    u = user_state(state, user_id)
    text = (message.get("text") or "").strip()
    if text.startswith("/start"):
        send(chat_id, "🎙️ بوت استنساخ الصوت\n\nأرسل /consent لتأكيد أن الصوت لك أو لديك إذن. ثم أرسل عينة 6–30 ثانية، واختر الجديدة أو السابقة، وبعدها أرسل النص لأعيده MP3.\nالأوامر: /consent /status /deletevoice")
        return
    if text.startswith("/consent"):
        u["consent"] = True
        send(chat_id, "تم تسجيل موافقتك. أرسل عينة صوتية الآن.")
        return
    if text.startswith("/status"):
        send(chat_id, "لديك عينة صوت محفوظة." if u.get("reference") else "لا توجد عينة محفوظة. أرسل عينة صوتية.")
        return
    if text.startswith("/deletevoice"):
        u.pop("reference", None); u.pop("pending", None)
        send(chat_id, "تم حذف العينة الصوتية المحفوظة.")
        return
    audio = message.get("voice") or message.get("audio")
    if audio:
        if not u.get("consent"):
            send(chat_id, "قبل استخدام الصوت أرسل /consent لتأكيد أنك صاحبه أو لديك إذن صريح.")
            return
        u["pending"] = download_audio(audio["file_id"])
        keyboard = {"inline_keyboard": [[{"text":"استخدم العينة الجديدة","callback_data":"voice:new"}]]}
        if u.get("reference"):
            keyboard["inline_keyboard"].append([{"text":"استخدم العينة السابقة","callback_data":"voice:old"}])
        send(chat_id, "وصلت العينة. هل أستخدم الجديدة أم أبقي السابقة؟", reply_markup=keyboard)
        return
    if text and not text.startswith("/"):
        if not u.get("consent"):
            send(chat_id, "أرسل /consent أولاً، ثم عينة صوتية."); return
        if not u.get("reference"):
            send(chat_id, "أرسل عينة صوتية أولاً."); return
        if len(text) > MAX_TEXT:
            send(chat_id, f"الحد الأقصى {MAX_TEXT} حرفاً في الرسالة."); return
        send(chat_id, "⏳ بدأت إنشاء الصوت. قد يستغرق التوليد عدة دقائق على CPU.")
        try:
            audio_bytes = generate_audio(text, u["reference"])
            with tempfile.NamedTemporaryFile(suffix=".mp3") as f:
                f.write(audio_bytes); f.flush()
                with open(f.name, "rb") as audio_file:
                    response = requests.post(f"{API}/sendAudio",
                        data={"chat_id":chat_id,"title":"NOVA Voice Clone"},
                        files={"audio":("nova_voice_clone.mp3",audio_file,"audio/mpeg")}, timeout=180)
                response.raise_for_status()
                result = response.json()
                if not result.get("ok"):
                    raise RuntimeError("Telegram sendAudio failed: " + str(result))
        except Exception as exc:
            log.exception("Generation failed")
            send(chat_id, "تعذر إنشاء الصوت على المشغّل المجاني. جرّب نصاً أقصر أو عينة أوضح. " + str(exc)[:160])

def handle_callback(callback, state):
    user_id = callback["from"]["id"]
    chat_id = callback["message"]["chat"]["id"]
    u = user_state(state, user_id)
    choice = callback.get("data", "")
    api("answerCallbackQuery", {"callback_query_id":callback["id"]})
    if choice == "voice:new":
        if not u.get("pending"):
            send(chat_id, "العينة المؤقتة غير موجودة. أرسلها مرة ثانية.")
        else:
            u["reference"] = u.pop("pending")
            send(chat_id, "✅ اعتمدت العينة الجديدة. أرسل النص.")
    elif choice == "voice:old":
        u.pop("pending", None)
        send(chat_id, "✅ أبقيت العينة السابقة. أرسل النص." if u.get("reference") else "لا توجد عينة سابقة. أرسل عينة جديدة.")

def main():
    state = load_state()
    api("deleteWebhook", {"drop_pending_updates":False})
    deadline = time.time() + 35
    while time.time() < deadline:
        updates = api("getUpdates", {"offset":state["offset"],"timeout":10,
                    "allowed_updates":["message","callback_query"]}, timeout=20)
        if not updates: break
        for update in updates:
            state["offset"] = update["update_id"] + 1
            try:
                if "message" in update: handle_message(update["message"], state)
                elif "callback_query" in update: handle_callback(update["callback_query"], state)
            except Exception as exc:
                log.exception("Update handling failed")
                msg = update.get("message") or (update.get("callback_query") or {}).get("message")
                if msg:
                    try: send(msg["chat"]["id"], "حدث خطأ: " + str(exc)[:160])
                    except Exception: pass
            save_state(state)
        save_state(state)
    save_state(state)

if __name__ == "__main__":
    main()
