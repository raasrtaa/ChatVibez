
import os
import csv
import urllib.request
import joblib

from collections import Counter

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)


# =====================================================
# 1. PATH
# =====================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(
    BASE_DIR, "dataset", "goemotions"
)

os.makedirs(DATA_DIR, exist_ok=True)

OUTPUT_MODEL = os.path.join(
    BASE_DIR, "emotion_model_en.joblib"
)

TEMP_MODEL = OUTPUT_MODEL + ".tmp"


# =====================================================
# 2. DOWNLOAD DATASET
# =====================================================

FILES = {
    "train.tsv": (
        "https://raw.githubusercontent.com/google-research/"
        "google-research/master/goemotions/data/train.tsv"
    ),
    "dev.tsv": (
        "https://raw.githubusercontent.com/google-research/"
        "google-research/master/goemotions/data/dev.tsv"
    ),
    "test.tsv": (
        "https://raw.githubusercontent.com/google-research/"
        "google-research/master/goemotions/data/test.tsv"
    ),
    "emotions.txt": (
        "https://raw.githubusercontent.com/google-research/"
        "google-research/master/goemotions/data/emotions.txt"
    )
}


def download_dataset():

    for filename, url in FILES.items():

        destination = os.path.join(
            DATA_DIR, filename
        )

        if os.path.exists(destination):
            print(f"[READY] {filename} sudah tersedia.")
            continue

        print(f"[DOWNLOAD] Mengunduh {filename}...")

        try:
            urllib.request.urlretrieve(
                url, destination
            )

            print(f"[OK] {filename} berhasil diunduh.")

        except Exception as error:
            raise RuntimeError(
                f"Gagal mengunduh {filename}: {error}"
            )


# =====================================================
# 3. LABEL MAPPING
# =====================================================

LABEL_MAPPING = {

    # Anger
    "anger": "anger",
    "annoyance": "anger",
    "disapproval": "anger",
    "disgust": "anger",

    # Anxiety
    "fear": "anxiety",
    "nervousness": "anxiety",

    # Happiness
    "joy": "happy",
    "amusement": "happy",
    "excitement": "happy",
    "optimism": "happy",
    "pride": "happy",
    "relief": "happy",
    "gratitude": "happy",
    "admiration": "happy",
    "approval": "happy",

    # Love / affection
    "love": "love",
    "caring": "love",
    "desire": "love",

    # Sadness
    "sadness": "sadness",
    "grief": "sadness",
    "disappointment": "sadness",
    "remorse": "sadness",
    "embarrassment": "sadness",

    # Neutral
    "neutral": "neutral"
}


TARGET_CLASSES = [
    "neutral",
    "anger",
    "anxiety",
    "happy",
    "love",
    "sadness"
]


# =====================================================
# 4. LOAD EMOTION LABELS
# =====================================================

def load_emotion_names():

    path = os.path.join(
        DATA_DIR, "emotions.txt"
    )

    with open(
        path, "r", encoding="utf-8"
    ) as file:

        labels = [
            line.strip()
            for line in file
            if line.strip()
        ]

    print("\n[INFO] Label asli GoEmotions:")
    print(labels)

    return labels


# =====================================================
# 5. LOAD TSV DATASET
# =====================================================

def load_split(filename, emotion_names):

    path = os.path.join(
        DATA_DIR, filename
    )

    texts = []
    labels = []

    with open(
        path,
        "r",
        encoding="utf-8"
    ) as file:

        reader = csv.reader(
            file,
            delimiter="\t"
        )

        for row in reader:

            if len(row) < 2:
                continue

            text = row[0].strip()
            emotion_ids = row[1].strip()

            if not text or not emotion_ids:
                continue

            try:
                ids = [
                    int(value)
                    for value in emotion_ids.split(",")
                    if value.strip()
                ]
            except ValueError:
                continue

            # Hanya menggunakan contoh dengan
            # tepat satu label emosi.
            if len(ids) != 1:
                continue

            emotion_id = ids[0]

            if emotion_id < 0 or emotion_id >= len(emotion_names):
                continue

            original_label = emotion_names[emotion_id]

            mapped_label = LABEL_MAPPING.get(
                original_label
            )

            # Abaikan label yang tidak dipetakan.
            if mapped_label is None:
                continue

            texts.append(text)
            labels.append(mapped_label)

    print(
        f"\n[INFO] {filename}: "
        f"{len(texts)} contoh setelah filtering."
    )

    print(
        "[INFO] Distribusi label:",
        dict(Counter(labels))
    )

    return texts, labels


# =====================================================
# 6. LOAD SEMUA SPLIT
# =====================================================

def prepare_dataset():

    download_dataset()

    emotion_names = load_emotion_names()

    X_train, y_train = load_split(
        "train.tsv", emotion_names
    )

    X_valid, y_valid = load_split(
        "dev.tsv", emotion_names
    )

    X_test, y_test = load_split(
        "test.tsv", emotion_names
    )

    # Pastikan semua kelas tersedia pada training.
    missing_classes = (
        set(TARGET_CLASSES) - set(y_train)
    )

    if missing_classes:
        raise ValueError(
            "Kelas berikut tidak tersedia dalam "
            f"data training: {missing_classes}"
        )

    return (
        X_train, y_train,
        X_valid, y_valid,
        X_test, y_test
    )


# =====================================================
# 7. MODEL
# =====================================================

def build_model():

    features = FeatureUnion([

        (
            "word_tfidf",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                ngram_range=(1, 2),
                max_features=50000,
                sublinear_tf=True
            )
        ),

        (
            "char_tfidf",
            TfidfVectorizer(
                analyzer="char",
                lowercase=True,
                ngram_range=(2, 5),
                max_features=30000,
                sublinear_tf=True
            )
        )

    ])

    model = Pipeline([

        ("features", features),

        (
            "classifier",
            LogisticRegression(
                max_iter=2000,
                class_weight="balanced",
                C=1.0,
                solver="lbfgs"
            )
        )

    ])

    return model


# =====================================================
# 8. EVALUATION
# =====================================================

def evaluate_model(model, X, y, split_name):

    predictions = model.predict(X)

    accuracy = accuracy_score(
        y, predictions
    )

    macro_f1 = f1_score(
        y,
        predictions,
        average="macro",
        zero_division=0
    )

    print(f"\n{'=' * 55}")
    print(f"EVALUASI {split_name.upper()}")
    print(f"{'=' * 55}")

    print(f"Accuracy : {accuracy:.4f}")
    print(f"Macro F1 : {macro_f1:.4f}")

    print("\nClassification Report:")

    print(
        classification_report(
            y,
            predictions,
            labels=TARGET_CLASSES,
            zero_division=0
        )
    )

    print("Confusion Matrix:")

    print(
        confusion_matrix(
            y,
            predictions,
            labels=TARGET_CLASSES
        )
    )

    return accuracy, macro_f1


# =====================================================
# 9. TRAINING
# =====================================================

def train():

    print("\n" + "=" * 55)
    print("CHATVIBEZ - ENGLISH EMOTION MODEL")
    print("=" * 55)

    (
        X_train, y_train,
        X_valid, y_valid,
        X_test, y_test
    ) = prepare_dataset()

    print("\n[INFO] Jumlah data:")
    print("Training  :", len(X_train))
    print("Validation:", len(X_valid))
    print("Testing   :", len(X_test))

    print("\n[INFO] Distribusi training:")
    print(Counter(y_train))

    print("\n[INFO] Membuat model...")

    model = build_model()

    print("[INFO] Memulai training...")

    model.fit(
        X_train,
        y_train
    )

    print("\n[INFO] Training selesai.")

    # Evaluasi validation
    evaluate_model(
        model,
        X_valid,
        y_valid,
        "Validation"
    )

    # Evaluasi test
    evaluate_model(
        model,
        X_test,
        y_test,
        "Test"
    )

    # Simpan ke file sementara terlebih dahulu.
    # Model lama hanya diganti setelah training sukses.
    print("\n[INFO] Menyimpan model...")

    try:
        joblib.dump(
            model,
            TEMP_MODEL,
            compress=3
        )

        os.replace(
            TEMP_MODEL,
            OUTPUT_MODEL
        )

    except Exception:
        if os.path.exists(TEMP_MODEL):
            os.remove(TEMP_MODEL)
        raise

    print("\n" + "=" * 55)
    print("[SUCCESS] MODEL BERHASIL DISIMPAN")
    print("=" * 55)

    print("Lokasi:", OUTPUT_MODEL)
    print("Kelas :", list(model.classes_))

    print("\nModel Indonesia tidak diubah.")


# =====================================================
# 10. MAIN
# =====================================================

if __name__ == "__main__":

    try:
        train()

    except Exception as error:

        print("\n[ERROR] Training gagal:")
        print(error)

        raise
