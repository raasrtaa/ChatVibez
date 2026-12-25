"""Revisi pesan berbasis aturan. Gratis, tanpa API, bisa di-deploy."""
import re

# (pola, pengganti). Urutan penting: pola yang panjang ditaruh di atas.
FRASA = [
    # menagih balasan atau pekerjaan
    (r"kenapa (?:chat saya |pesan saya )?(?:belum|gak|ga|nggak|tidak) (?:di ?balas|dijawab)(?: juga)?", "apakah pesan saya sudah sempat dibaca"),
    (r"kenapa (?:tugas(?: saya)? )?belum (?:di ?periksa|dicek|dinilai)(?: juga)?", "apakah tugas saya sudah sempat diperiksa"),
    (r"kenapa lama (?:sekali|banget)", "apakah ada kendala"),
    (r"(?:buruan|cepetan)(?: dong| lah)?|cepat (?:dong|lah)", "mohon bisa dipercepat"),
    (r"jangan lama[- ]lama", "mohon informasinya jika sudah siap"),
    (r"\bsekarang juga\b", "secepatnya"),
    # menyalahkan atau merendahkan
    (r"jangan banyak alasan[,.]?", "mohon jelaskan kendalanya."),
    (r"kerja (?:yang|yg) (?:bener|benar)(?: dong)?", "mohon diperiksa kembali pekerjaannya"),
    (r"(?:dasar )?(?:tidak|gak|ga) becus", "masih perlu diperbaiki"),
    (r"berantakan (?:banget|sekali)", "masih perlu dirapikan"),
    (r"(?:gak|ga|nggak|tidak) jelas(?: banget)?", "belum saya pahami"),
    (r"(?:sudah|udah) (?:saya |aku )?(?:bilang|ku bilang) (?:berkali[- ]kali|dari kemarin)", "seperti yang sudah disampaikan sebelumnya"),
    (r"pokoknya (?:harus )?", "saya berharap "),
    (r"(?:saya |aku )?(?:tidak|gak|ga) mau tahu", "mohon diusahakan"),
    # sindiran
    (r"terserah (?:anda|kamu|kau|lu)(?: aja| saja)?(?: deh)?", "saya ikut keputusannya, mohon dikabari"),
    (r"kalau (?:anda |kamu )?sempat (?:membaca|baca)(?:nya)?", "mohon dibaca kembali"),
    # cemas
    (r"maaf (?:banget|sekali)[, ]+maaf (?:ganggu|mengganggu)", "maaf mengganggu"),
    (r"maaf kalau pertanyaan saya bodoh[,.]?", "izin bertanya."),
    # permintaan
    (r"\b(?:saya |aku )?mau (?:ber)?tanya\b", "saya izin bertanya"),
    (r"(^|[,.!] *)(?:tolong )?kirim(?:kan|in)?\b(?= )", r"\1mohon kirimkan"),
]
BAKU = {"gue": "saya", "gua": "saya", "aku": "saya", "lu": "Anda", "lo": "Anda",
        "kau": "Anda", "kamu": "Anda", "gak": "tidak", "ga": "tidak",
        "nggak": "tidak", "udah": "sudah", "gimana": "bagaimana", "yg": "yang",
        "tdk": "tidak", "blm": "belum", "bgt": "sekali", "banget": "sekali",
        "makasih": "terima kasih", "otw": "dalam perjalanan", "sy": "saya"}
FORMAL = ("dosen", "atasan", "klien")
KELUARGA = r"(ma|mah|mama|pa|pah|papa|ayah|bunda|ibu)\b[, ]+(adek|adik|aku|kakak|abang)"


# Pembakuan untuk semua konteks kecuali teman
PEMBAKUAN = [
    (r"(cepat|lambat|lama|panas|mahal|susah) kali", r"terlalu \1"),
    (r"(dihidup|dimati|dinyala|dipasti|digunai)in", r"\1kan"),
    (r"(hidup|mati|nyala)in", r"\1kan"),
    (r"(dihidupkan|dinyalakan|dicoba|dibuka) lagi", r"\1 kembali"),
    (r"emang", "memang"), (r"(?:nggak|enggak|gak|ga|tdk)", "tidak"),
    (r"mastiin", "memastikan"), (r"buat (?=mema?stikan)", "untuk "),
    (r"udah|udh", "sudah"), (r"blm", "belum"), (r"gimana", "bagaimana"),
    (r"makasih", "terima kasih"), (r"yg", "yang"), (r"aja", "saja"),
    (r"gitu", "begitu"), (r"gini", "begini"), (r"cuman", "cuma"),
]


# Bahasa gaul dan singkatan, dipakai untuk penerima formal
GAUL = {'dateng': 'datang', 'dibales': 'dibalas', 'bales': 'balas', 'dapet': 'dapat', 'temen': 'teman', 'bener': 'benar', 'gabisa': 'tidak bisa', 'gbs': 'tidak bisa', 'gada': 'tidak ada', 'gaada': 'tidak ada', 'gausah': 'tidak perlu', 'gapapa': 'tidak apa-apa', 'gpp': 'tidak apa-apa', 'gatau': 'tidak tahu', 'gtw': 'tidak tahu', 'knp': 'kenapa', 'gmn': 'bagaimana', 'kalo': 'kalau', 'klo': 'kalau', 'dah': 'sudah', 'sdh': 'sudah', 'blom': 'belum', 'bsk': 'besok', 'ntar': 'nanti', 'bentar': 'sebentar', 'skrg': 'sekarang', 'sm': 'sama', 'dgn': 'dengan', 'utk': 'untuk', 'krn': 'karena', 'jd': 'jadi', 'tp': 'tapi', 'trs': 'lalu', 'lg': 'lagi', 'jg': 'juga', 'bs': 'bisa', 'dr': 'dari', 'hrs': 'harus', 'msh': 'masih', 'pengen': 'ingin', 'pengin': 'ingin', 'pgn': 'ingin', 'nanya': 'bertanya', 'ngerjain': 'mengerjakan', 'ngumpulin': 'mengumpulkan', 'ngirim': 'mengirim', 'kirimin': 'kirimkan', 'liat': 'lihat', 'ketemu': 'bertemu', 'jumpai': 'temui', 'bales': 'balas', 'pake': 'pakai', 'bikin': 'membuat', 'kayak': 'seperti', 'doang': 'saja', 'cuman': 'hanya', 'ok': 'baik', 'oke': 'baik', 'sorry': 'maaf', 'thx': 'terima kasih'}


def _rapikan(t):
    t = re.sub(r"!+", ".", t)
    t = re.sub(r"\?{2,}", "?", t)
    t = re.sub(r"\s+([,.?])", r"\1", re.sub(r" {2,}", " ", t))
    t = re.sub(r"\.+([,?])", r"\1", t).strip(" ,")
    return re.sub(r"(^|[.?] )(\w)", lambda m: m[1] + m[2].upper(), t)


def revisi(teks, konteks="umum"):
    hasil = teks.strip()
    if hasil.isupper():
        hasil = hasil.lower()

    # permintaan ke keluarga: "ma, adek mau X" -> "Ma, adek boleh minta X?"
    m = re.fullmatch(KELUARGA + r" (?:mau|pengen|minta) (.+?)[.!]*", hasil, re.IGNORECASE)
    if m and konteks not in FORMAL:
        return _rapikan(f"{m[1]}, {m[2]} boleh minta {m[3]}?")

    for pola, ganti in FRASA:
        hasil = re.sub(pola, ganti, hasil, flags=re.IGNORECASE)

    if konteks != "teman":
        for pola, ganti in PEMBAKUAN:
            hasil = re.sub(rf"\b(?:{pola})\b", ganti, hasil, flags=re.IGNORECASE)

    if konteks in FORMAL:
        hasil = re.sub(r"\b(dong|sih|deh|nih|woy|lah|wkwk\w*)\b", "", hasil, flags=re.IGNORECASE)
        hasil = re.sub(r"[A-Za-z]+", lambda m: GAUL.get(m[0].lower(), m[0]), hasil)
        hasil = re.sub(r"\blagi (?=sakit|ada|di |sibuk|mengerjakan)", "sedang ", hasil, flags=re.IGNORECASE)
        for kata, baku in BAKU.items():
            hasil = re.sub(rf"\b{kata}\b", baku, hasil, flags=re.IGNORECASE)
        hasil = re.sub(r"\bAnda\b", "Bapak/Ibu", hasil)

    if konteks in FORMAL:
        hasil = re.sub(r"\bjumpai\b", "menemui", hasil, flags=re.IGNORECASE)
    hasil = _rapikan(hasil)
    if konteks in FORMAL and hasil:
        if not re.match(r"(selamat|assalam|halo|permisi)", hasil, re.IGNORECASE):
            s = re.match(r"(pak|bu)\b[, ]*(.*)", hasil, re.IGNORECASE)
            sapa, isi = (s[1].capitalize(), s[2]) if s else ("Ibu" if re.search(r"\bibu\b", hasil, re.I) else "Bapak" if re.search(r"\bbapak\b", hasil, re.I) else "Bapak/Ibu", hasil)
            hasil = f"Permisi, {sapa}. " + isi[:1].upper() + isi[1:]
        if "terima kasih" not in hasil.lower():
            hasil += ("" if hasil[-1] in ".?" else ".") + " Terima kasih."
    return hasil