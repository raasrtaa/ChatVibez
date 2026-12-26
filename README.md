# ChatVibez

> Say it with the right vibe.

Website untuk mengecek nada dan emosi pesan berbahasa **Indonesia** dan **Inggris**, baik draf sendiri sebelum dikirim maupun pesan dari orang lain.

ChatVibez masih berupa prototipe. Hasilnya adalah indikasi dari pola bahasa, bukan penilaian pasti atas niat pengirim.

## Website Preview

![ChatVibez Preview](assets/chatvibez-preview.png)

## Fitur

- Deteksi bahasa otomatis.
- Deteksi nada komunikasi dan emosi.
- Penanda frasa yang berpotensi menyinggung.
- Saran revisi sesuai konteks: umum, dosen, atasan, klien, atau teman.
- Antarmuka ID/EN serta mode terang dan gelap.

## Teknologi

| Bagian | Teknologi |
| --- | --- |
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Model | TF-IDF + Logistic Regression (scikit-learn 1.6.1) |
| Tambahan | Aturan kata kunci dan pola kalimat, `langdetect` |

## Menjalankan di Komputer Sendiri

```bash
git clone https://github.com/raasrtaa/ChatVibez.git
cd ChatVibez
pip install -r requirements.txt
python -m uvicorn app:app --reload
```

Pastikan `API` di `index.html` bernilai `http://127.0.0.1:8000/analyze`, lalu buka `index.html` di browser.

Dokumentasi API tersedia di `http://127.0.0.1:8000/docs`.

## Contoh API

`POST /analyze`

```json
{
  "teks": "kapan saya bisa jumpai ibu?",
  "konteks": "dosen"
}
```

## Struktur Proyek

| File | Isi |
| --- | --- |
| `app.py` | API dan deteksi bahasa |
| `nada.py` | Aturan nada dan emosi |
| `revisi.py`, `revisi_en.py` | Saran revisi Indonesia dan Inggris |
| `index.html`, `assets/` | Tampilan website |
| `*.joblib` | Model terlatih |
| `train_*.py`, `*.csv` | Skrip dan data pelatihan |

## Keterbatasan

- Data latih nada masih sedikit dan sebagian besar sintetis, sehingga prediksi bisa keliru.
- Banyak hasil ditentukan oleh aturan, sehingga sindiran halus dan sangkalan bisa salah terbaca.
- Saran revisi hanya mengubah pola yang sudah terdaftar.
- Jangan masukkan data pribadi atau rahasia.

## Kontak

Connect with me: [@raasrtaa](https://github.com/raasrtaa)