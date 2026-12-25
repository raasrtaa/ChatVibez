"""Lapisan aturan di atas model: kata kunci jelas diutamakan, kalimat biasa = netral."""
import re

NADA = {
    "id": [
        ("agresif", r"tidak becus|gak becus|bodoh sekali|goblok|bego|kerja yang bener|banyak alasan|bikin kesal|sampah|woy|jawab dong|balas dong|buruan"),
        ("pasif-agresif", r"terserah|seperti biasa|siapa tahu kali ini|mungkin .{0,25}terlalu sibuk|hebat ya|rajin banget ya|makasih lho|kalau (?:anda |kamu )?sempat"),
        ("cemas", r"takut|khawatir|cemas|panik|bingung|deg-?degan|maaf (?:banget|sekali|ganggu|mengganggu)"),
        ("sopan", r"terima kasih|makasih|mohon|izin|permisi|selamat (?:pagi|siang|sore|malam)|assalamu"),
        ("profesional", r"terlampir|berikut|lampirkan|dijadwalkan|konfirmasi|revisi"),
    ],
    "en": [
        ("aggressive", r"useless|stupid|idiot|shut up|garbage|ridiculous|excuses|wasting my time"),
        ("passive_aggressive", r"as i (?:already )?(?:said|mentioned)|must be nice|whatever|for finally|i guess .{0,30}too much"),
        ("anxious", r"worried|nervous|scared|afraid|anxious|panicking|so sorry"),
        ("polite", r"please|thank you|thanks|could you|would you|may i|good (?:morning|afternoon|evening)"),
        ("professional", r"attached|scheduled|confirm|regarding|deadline|report"),
        ("too_direct", r"^(?:send|give|call|fix|reply|change|do)\b"),
    ],
}
EMOSI = {
    "id": [
        ("marah", r"marah|kesal|jengkel|benci|muak|sebal|emosi|tidak becus|gak becus|goblok|bego"),
        ("cemas", r"takut|khawatir|cemas|panik|gugup|deg-?degan|bingung"),
        ("sedih", r"sedih|kecewa|nangis|menangis|galau|kehilangan|sakit hati"),
        ("sayang", r"sayang|cinta|kangen|rindu|❤|🥰"),
        ("senang", r"senang|bahagia|gembira|seru|asyik|hore|yeay|mantap|keren|😊|😄"),
    ],
    "en": [
        ("marah", r"angry|mad|furious|hate|annoyed|ridiculous|useless"),
        ("cemas", r"worried|nervous|scared|afraid|anxious|panicking"),
        ("sedih", r"sad|disappointed|upset|crying|miss out|heartbroken"),
        ("sayang", r"love you|miss you|dear|❤|🥰"),
        ("senang", r"happy|glad|excited|great|awesome|amazing|yay|😊|😄"),
    ],
}
LABEL_EN = {"marah": "anger", "cemas": "anxiety", "sedih": "sadness",
            "sayang": "love", "senang": "happy"}
NETRAL = {"id": "netral", "en": "neutral"}
SALAM = r"^(selamat|assalam|halo|permisi|hai|hello|hi\b|dear|good (morning|afternoon|evening))"


# Pola kalimat: perasaan yang tersirat tanpa menyebut nama emosinya
NEG = r"(?:ga|gak|nggak|tidak|tak|enggak)"
POLA_EMOSI = {
    "id": [
        ("sedih", rf"(?:kenapa|mengapa).{{0,30}}(?:semua|selalu).{{0,40}}{NEG}|{NEG} (?:pernah )?(?:berjalan|berhasil|sesuai)|capek|cape|lelah|sia-?sia|nyerah|menyerah|gagal|sendirian|hancur|{NEG} ada yang peduli"),
        ("senang", r"lulus|berhasil|menang|diterima|akhirnya bisa"),
        ("cemas", r"gimana (?:kalau|kalo) .{0,40}|bagaimana (?:kalau|jika) .{0,30}(?:gagal|salah)"),
    ],
    "en": [
        ("sedih", r"why (?:can'?t|doesn'?t|won'?t|does nothing|is it never).{0,50}(?:work|go|happen|right)|nothing (?:ever )?(?:works|goes|matters)|i give up|so tired|exhausted|wish (?:things|it|i)\b|lonely|all alone|i failed|failing|not good enough|hurts|miss out"),
        ("senang", r"i passed|i won|got accepted|i did it|finally made it"),
        ("cemas", r"what if .{0,40}"),
    ],
}


def _cari(aturan, teks):
    for label, pola in aturan:
        for m in re.finditer(rf"(?<!\w)(?:{pola})(?!\w)", teks.lower()):
            sebelum = teks.lower()[:m.start()]
            if not re.search(r"\b(?:tidak|tak|ga|gak|nggak|enggak|not|never|don'?t)\s+$", sebelum):
                return label
    return None


def _hasil_aturan(label):
    return {"label": label, "scores": {}, "confidence": None, "source": "rule"}


def nada(teks, bahasa, prediksi):
    label = _cari(NADA[bahasa], teks)
    if label:
        return _hasil_aturan(label)
    if prediksi and prediksi["confidence"] >= 0.45:
        return prediksi
    return _hasil_aturan(NETRAL[bahasa])


def emosi(teks, bahasa, prediksi):
    label = _cari(POLA_EMOSI[bahasa], teks) or _cari(EMOSI[bahasa], teks)
    if label:
        return _hasil_aturan(LABEL_EN[label] if bahasa == "en" else label)
    ambang = 0.5 if bahasa == "en" else 0.35
    if prediksi and prediksi["confidence"] >= ambang:
        return prediksi
    return _hasil_aturan(NETRAL[bahasa])


def saran_konteks(teks, konteks, bahasa, saran):
    if konteks in ("dosen", "atasan", "klien") and not re.match(SALAM, teks.strip().lower()):
        tambahan = {"id": f"Untuk pesan ke {konteks}, awali dengan salam dan akhiri dengan terima kasih.",
                    "en": "For a formal recipient, start with a greeting and end with a thank-you."}[bahasa]
        return tambahan if not saran else f"{tambahan} {saran}"
    return saran