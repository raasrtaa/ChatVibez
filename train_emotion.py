
import os
import joblib
import pandas as pd

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    classification_report,
    confusion_matrix
)

# ==========================================
# 1. KONFIGURASI
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(BASE_DIR, "dataset")

TRAIN_PATH = os.path.join(DATASET_DIR, "emotion_train.csv")
VALID_PATH = os.path.join(DATASET_DIR, "emotion_valid.csv")
TEST_PATH = os.path.join(DATASET_DIR, "emotion_test.csv")

MODEL_PATH = os.path.join(BASE_DIR, "emotion_model.joblib")

LABELS = [
    "netral",
    "marah",
    "cemas",
    "senang",
    "sayang",
    "sedih"
]


# ==========================================
# 2. LOAD DATASET
# ==========================================

train_df = pd.read_csv(TRAIN_PATH)
valid_df = pd.read_csv(VALID_PATH)
test_df = pd.read_csv(TEST_PATH)

print("Jumlah data:")
print("Train:", len(train_df))
print("Validation:", len(valid_df))
print("Test:", len(test_df))


# ==========================================
# 3. VALIDASI DATASET
# ==========================================

required_columns = {"teks", "label"}

for name, df in [
    ("Train", train_df),
    ("Validation", valid_df),
    ("Test", test_df)
]:
    if not required_columns.issubset(df.columns):
        raise ValueError(
            f"{name} harus memiliki kolom: teks dan label."
        )

    df["teks"] = df["teks"].fillna("").astype(str).str.strip()
    df["label"] = df["label"].fillna("").astype(str).str.strip().str.lower()

    df.drop(
        df[(df["teks"] == "") | (df["label"] == "")].index,
        inplace=True
    )

    unknown_labels = set(df["label"]) - set(LABELS)

    if unknown_labels:
        raise ValueError(
            f"Label tidak dikenal pada {name}: {unknown_labels}"
        )

print("\nDistribusi label training:")
print(train_df["label"].value_counts())

missing_labels = set(LABELS) - set(train_df["label"].unique())

if missing_labels:
    raise ValueError(
        f"Dataset training belum memiliki kelas: {missing_labels}. "
        "Tambahkan contoh data terlebih dahulu."
    )

print("\nDistribusi label validation:")
print(valid_df["label"].value_counts())

print("\nDistribusi label test:")
print(test_df["label"].value_counts())


# ==========================================
# 4. PISAHKAN FITUR DAN LABEL
# ==========================================

X_train = train_df["teks"]
y_train = train_df["label"]

X_valid = valid_df["teks"]
y_valid = valid_df["label"]

X_test = test_df["teks"]
y_test = test_df["label"]


# ==========================================
# 5. MODEL TF-IDF + LOGISTIC REGRESSION
# ==========================================

model = Pipeline([
    ("fitur", FeatureUnion([
        ("word", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=30000,
            sublinear_tf=True
        )),
        ("char", TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 5),
            max_features=30000,
            sublinear_tf=True
        ))
    ])),
    ("clf", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42
    ))
])


# ==========================================
# 6. TRAINING
# ==========================================

print("\nMemulai training model emotion...")

model.fit(X_train, y_train)

print("Training selesai!")


# ==========================================
# 7. EVALUASI VALIDATION
# ==========================================

valid_pred = model.predict(X_valid)

print("\n========== VALIDATION RESULT ==========")

print(
    "Accuracy:",
    round(accuracy_score(y_valid, valid_pred), 4)
)

print(
    "Macro F1:",
    round(f1_score(
        y_valid,
        valid_pred,
        labels=LABELS,
        average="macro",
        zero_division=0
    ), 4)
)

print("\nClassification Report:")
print(classification_report(
    y_valid,
    valid_pred,
    labels=LABELS,
    zero_division=0
))


# ==========================================
# 8. EVALUASI TEST
# ==========================================

test_pred = model.predict(X_test)

print("\n========== TEST RESULT ==========")

print(
    "Accuracy:",
    round(accuracy_score(y_test, test_pred), 4)
)

print(
    "Macro F1:",
    round(f1_score(
        y_test,
        test_pred,
        labels=LABELS,
        average="macro",
        zero_division=0
    ), 4)
)

print("\nClassification Report:")
print(classification_report(
    y_test,
    test_pred,
    labels=LABELS,
    zero_division=0
))

print("\nConfusion Matrix:")
print(confusion_matrix(
    y_test,
    test_pred,
    labels=LABELS
))

print("\nUrutan kelas confusion matrix:")
print(LABELS)


# ==========================================
# 9. SIMPAN MODEL
# ==========================================

joblib.dump(model, MODEL_PATH)

print("\nModel berhasil disimpan!")
print("Lokasi:", MODEL_PATH)
print("Kelas model:", list(model.classes_))
