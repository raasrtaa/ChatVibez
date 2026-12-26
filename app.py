import os
import re
import joblib

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from langdetect import detect, DetectorFactory, LangDetectException

from revisi import revisi
from revisi_en import revisi_en
from nada import saran_konteks


# =========================================================
# 1. KONFIGURASI
# =========================================================

DetectorFactory.seed = 0

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# =========================================================
# 2. LOAD MODEL
# =========================================================

def load_model(filename, legacy_name=None):
    """Memuat model dari folder project."""

    paths = [filename]

    if legacy_name:
        paths.append(legacy_name)

    for name in paths:
        path = os.path.join(BASE_DIR, name)

        if os.path.exists(path):
            try:
                model = joblib.load(path)
                print(f"[INFO] Model berhasil dimuat: {name}")
                return model
            except Exception as error:
                print(f"[ERROR] Gagal memuat {name}: {error}")

    print(f"[WARNING] Model tidak ditemukan: {filename}")
    return None


# Model Bahasa Indonesia
tone_model_id = load_model("tone_model.joblib", "model.joblib")
emotion_model_id = load_model("emotion_model.joblib")

# Model Bahasa Inggris (opsional, jika sudah dilatih)
tone_model_en = load_model("tone_model_en.joblib")
emotion_model_en = load_model("emotion_model_en.joblib")


# =========================================================
# 3. FASTAPI
# =========================================================

app = FastAPI(
    title="ChatVibez API",
    description="API analisis tone, emosi, dan revisi pesan.",
    version="2.2"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Batasi domain saat deployment.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# 4. REQUEST MODEL
# =========================================================

class Pesan(BaseModel):
    teks: str = Field(min_length=1, max_length=2000)
    konteks: str = Field(default="umum", max_length=30)


# =========================================================
# 5. RED FLAGS BAHASA INDONESIA
# =========================================================

RED_FLAGS_ID = [
    (
        r"jangan banyak alasan",
        "Berpotensi merendahkan atau menutup ruang penjelasan"
    ),
    (
        r"pokoknya harus",
        "Berpotensi terdengar memaksa"
    ),
    (
        r"kerja yang bener",
        "Berpotensi menyerang kemampuan penerima"
    ),
    (
        r"tidak becus",
        "Mengandung penilaian personal yang keras"
    ),
    (
        r"kenapa lama sekali",
        "Berpotensi menyalahkan penerima"
    ),
    (
        r"terserah anda saja|terserah kamu saja",
        "Dapat terbaca sebagai sindiran, bergantung konteks"
    ),
    (
        r"sudah saya bilang berkali-kali",
        "Berpotensi menyudutkan penerima"
    ),
]


# =========================================================
# 6. RED FLAGS BAHASA INGGRIS
# =========================================================

RED_FLAGS_EN = [
    (
        r"don't make excuses",
        "May sound dismissive and leave little room for explanation"
    ),
    (
        r"you must",
        "May sound overly demanding depending on context"
    ),
    (
        r"you're useless|you are useless",
        "Contains harsh personal judgment"
    ),
    (
        r"why are you so slow",
        "May sound blaming or accusatory"
    ),
    (
        r"whatever you want",
        "May be interpreted as sarcasm depending on context"
    ),
    (
        r"i've told you a hundred times|i have told you a hundred times",
        "May sound blaming or condescending"
    ),
]


# =========================================================
# 7. SARAN BERDASARKAN TONE
# =========================================================

SUGGESTIONS_ID = {
    "agresif": (
        "Ubah tuntutan menjadi permintaan yang spesifik "
        "dan tetap menghargai penerima."
    ),
    "pasif-agresif": (
        "Sampaikan keberatan atau kebutuhan secara langsung "
        "tanpa sindiran."
    ),
    "cemas": (
        "Sampaikan kekhawatiran secara ringkas. "
        "Permintaan maaf tidak perlu diulang-ulang."
    ),
    "sopan": (
        "Pesan sudah menggunakan ungkapan yang sopan. "
        "Pastikan tujuan pesannya jelas."
    ),
    "profesional": (
        "Pesan sudah cukup lugas. Tambahkan salam atau konteks "
        "bila diperlukan."
    ),
    "netral": (
        "Pesan cenderung netral. Sesuaikan sapaan dan penutup "
        "dengan penerima."
    ),
    "terlalu_langsung": (
        "Tambahkan sapaan dan ubah perintah menjadi permintaan "
        "yang lebih santun."
    ),
}

SUGGESTIONS_EN = {
    "aggressive": (
        "Turn demands into specific requests while respecting "
        "the recipient."
    ),
    "passive_aggressive": (
        "Express your concerns directly without using sarcasm."
    ),
    "anxious": (
        "Express your concerns briefly and avoid unnecessary "
        "repeated apologies."
    ),
    "polite": (
        "Your message sounds polite. Make sure your main point "
        "is clear."
    ),
    "professional": (
        "Your message sounds professional. Add a greeting or "
        "context if necessary."
    ),
    "neutral": (
        "Your message sounds neutral. Adjust the greeting and "
        "closing to suit the recipient."
    ),
    "too_direct": (
        "Add a greeting and turn direct commands into more "
        "polite requests."
    ),
}


# =========================================================
# 8. DETEKSI BAHASA
# =========================================================


def detect_language(text):
    cleaned = text.strip().lower()

    if not cleaned:
        return {
            "language": "unknown",
            "language_name": "Bahasa tidak terdeteksi",
            "fallback": True
        }

    words = set(re.findall(r"[a-z']+", cleaned))

    # Kata atau ungkapan khas Bahasa Indonesia
    indonesia_words = {
        "saya", "aku", "kamu", "anda", "dia", "kami", "kita",
        "mereka", "yang", "dan", "atau", "tapi", "karena",
        "sudah", "belum", "sedang", "akan", "tidak", "enggak",
        "nggak", "ga", "gak", "aja", "saja", "gitu", "begitu",
        "banget", "masa", "bilang", "ngerti", "mengerti",
        "kenapa", "gimana", "bagaimana", "tolong", "mohon",
        "jangan", "terima", "kasih", "maaf", "bisa", "boleh",
        "mau", "ingin", "buat", "untuk", "dengan", "dari",
        "kalau", "kalo", "udah", "kayak", "seperti", "apa",
        "ini", "itu", "kok", "sih", "dong", "nih", "masih",
        "harus", "pernah", "lebih", "selamat", "semangat",
        "mantap", "keren", "terima kasih",
        "lagi", "ngapain", "dimana", "mana", "kapan", "siapa", "berapa",
        "kau", "lu", "lo", "gue", "gua", "ayo", "yuk", "udh", "blm",
        "gk", "tdk", "yg", "jam", "nanti", "besok", "makan", "pak", "bu"
    }

    # Kata atau ungkapan khas Bahasa Inggris
    english_words = {
        "i", "you", "we", "they", "he", "she", "it",
        "what", "why", "when", "where", "who", "how",
        "are", "is", "am", "was", "were", "do", "does",
        "did", "doing", "have", "has", "had", "the",
        "a", "an", "and", "or", "but", "this", "that",
        "these", "those", "my", "your", "our", "their",
        "me", "him", "them", "us", "not", "please",
        "sorry", "thanks", "thank", "because", "with",
        "for", "from", "about", "can", "could", "would",
        "should", "will", "want", "need", "like", "love",
        "know", "think", "going", "go", "come", "get",
        "got", "make", "made", "help", "tell", "said",
        "say", "congratulations", "congrats", "hello",
        "hi", "hey", "goodbye", "welcome", "amazing",
        "awesome", "wonderful", "fantastic", "beautiful",
        "great", "happy", "birthday", "sorry", "please",
        "yes", "no", "okay", "ok", "wow"
    }

    id_score = len(words.intersection(indonesia_words))
    en_score = len(words.intersection(english_words))

    # Jika ditemukan kata khas yang kuat, prioritaskan.
    if en_score > id_score and en_score > 0:
        return {
            "language": "en",
            "language_name": "English",
            "fallback": True
        }

    if id_score > en_score and id_score > 0:
        return {
            "language": "id",
            "language_name": "Bahasa Indonesia",
            "fallback": True
        }

    # Jika belum jelas, anggap Indonesia kecuali sangat yakin Inggris.
    try:
        from langdetect import detect_langs

        best = detect_langs(cleaned)[0]
        if best.lang == "en" and best.prob >= 0.90:
            return {"language": "en", "language_name": "English", "fallback": False}
    except LangDetectException:
        pass

    return {"language": "id", "language_name": "Bahasa Indonesia", "fallback": True}


# =========================================================
# 9. MEMILIH MODEL BERDASARKAN BAHASA
# =========================================================

def get_models(language):
    if language == "en":
        return tone_model_en, emotion_model_en

    if language == "id":
        return tone_model_id, emotion_model_id

    return None, None


# =========================================================
# 10. PREDIKSI MODEL
# =========================================================

def predict(model, text):
    if model is None:
        return None

    if not hasattr(model, "predict_proba"):
        return None

    try:
        probabilities = model.predict_proba([text])[0]
        classes = model.classes_

        scores = {
            str(label): round(float(score), 4)
            for label, score in zip(classes, probabilities)
        }

        predicted_index = int(probabilities.argmax())
        predicted_label = classes[predicted_index]

        return {
            "label": str(predicted_label),
            "scores": scores,
            "confidence": round(
                float(probabilities[predicted_index]), 4
            )
        }

    except Exception as error:
        print(f"[ERROR] Prediksi gagal: {error}")
        return None


# =========================================================
# 11. DETEKSI RED FLAGS
# =========================================================

def find_red_flags(text, language):
    patterns = (
        RED_FLAGS_EN if language == "en" else RED_FLAGS_ID
    )

    results = []

    for pattern, reason in patterns:
        for match in re.finditer(
            pattern,
            text,
            flags=re.IGNORECASE
        ):
            results.append({
                "phrase": match.group(0),
                "start": match.start(),
                "end": match.end(),
                "reason": reason
            })

    return results


# =========================================================
# 12. SARAN TONE
# =========================================================

def get_suggestion(tone, language):
    if not tone:
        return None

    if language == "en":
        suggestions = SUGGESTIONS_EN
    else:
        suggestions = SUGGESTIONS_ID

    label = tone["label"].lower()

    return suggestions.get(
        label,
        (
            "Review your word choices and message clarity."
            if language == "en"
            else "Periksa kembali pilihan kata dan kejelasan maksud pesan."
        )
    )


# =========================================================
# 13. REVISI PESAN
# =========================================================



def normalize_context(context):
    """Normalize frontend communication context."""

    aliases = {
        "general communication": "umum",
        "message to lecturer": "dosen",
        "message to supervisor": "atasan",
        "message to client": "klien",
        "message to friend": "teman",

        "umum": "umum",
        "dosen": "dosen",
        "atasan": "atasan",
        "klien": "klien",
        "teman": "teman"
    }

    key = (context or "umum").strip().lower()
    return aliases.get(key, "umum")


def rewrite_message(text, context, language):
    """Rewrite message according to language and communication context."""

    try:
        normalized_context = normalize_context(context)

        if language == "en":
            revised_text = revisi_en(text, normalized_context)

        elif language == "id":
            revised_text = revisi(text, normalized_context)

        else:
            return {
                "revised_text": text,
                "rewrite_status": "not_supported"
            }

        if not isinstance(revised_text, str) or not revised_text.strip():
            revised_text = text

        status = (
            "no_change"
            if revised_text.strip() == text.strip()
            else "revised"
        )

        return {
            "revised_text": revised_text,
            "rewrite_status": status
        }

    except Exception as error:
        print(f"[ERROR] Revisi pesan gagal: {error}")

        return {
            "revised_text": text,
            "rewrite_status": "error"
        }

# =========================================================
# 14. HEALTH CHECK
# =========================================================

@app.get("/health")
def health():
    return {
        "status": "ok",

        "models": {
            "indonesian": {
                "tone_model_loaded": tone_model_id is not None,
                "emotion_model_loaded": emotion_model_id is not None
            },
            "english": {
                "tone_model_loaded": tone_model_en is not None,
                "emotion_model_loaded": emotion_model_en is not None
            }
        },

        "supported_languages": ["id", "en"],

        "emotion_classes": {
            "id": (
                [str(c) for c in emotion_model_id.classes_]
                if emotion_model_id is not None else []
            ),
            "en": (
                [str(c) for c in emotion_model_en.classes_]
                if emotion_model_en is not None else []
            )
        }
    }


# =========================================================
# 15. ANALYZE MESSAGE
# =========================================================

@app.post("/analyze")
def analyze(pesan: Pesan):

    text = pesan.teks.strip()

    if not text:
        raise HTTPException(
            status_code=422,
            detail="Teks tidak boleh kosong."
        )

    # Deteksi bahasa
    language_info = detect_language(text)
    language = language_info["language"]

    # Pilih model sesuai bahasa
    tone_model, emotion_model = get_models(language)

    # Prediksi tone dan emotion
    tone = predict(tone_model, text)
    emotion = predict(emotion_model, text)

    # Deteksi red flags
    red_flags = find_red_flags(text, language)

    # Saran berdasarkan tone
    suggestion = get_suggestion(tone, language)

    if language in ("id", "en"):
        suggestion = saran_konteks(text, pesan.konteks, language, suggestion)

    # Revisi pesan
    rewrite_result = rewrite_message(
        text,
        pesan.konteks,
        language
    )

    # Keterangan model
    if language == "unknown":
        notice = (
            "Bahasa pesan belum didukung. "
            "Analisis tone dan emosi tidak dilakukan."
        )

    elif language == "en" and (
        tone_model is None or emotion_model is None
    ):
        notice = (
            "Model Bahasa Inggris belum tersedia. "
            "Analisis tone dan emosi Bahasa Inggris belum dapat dilakukan."
        )

    else:
        notice = (
            "This is an indication based on language patterns, not proof of the sender's intent."
            if language == "en" else
            "Prediksi model merupakan indikasi pola bahasa, "
            "bukan penilaian pasti atas niat pengirim."
        )
        

    return {
        "language": language_info,

        "tone": tone,

        "emotion": emotion,

        "analysis_method": {
            "tone": "Machine Learning" if tone is not None else "Model unavailable",
            "emotion": "Machine Learning" if emotion is not None else "Model unavailable"
        },

        "red_flags": red_flags,

        "suggestion": suggestion,

        "revised_text": rewrite_result["revised_text"],

        "rewrite_status": rewrite_result["rewrite_status"],

        "context": pesan.konteks,

        "notice": notice

        
    }