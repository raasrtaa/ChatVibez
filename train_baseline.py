"""Training baseline TF-IDF + Logistic Regression untuk satu tugas klasifikasi.

Contoh:
python train_baseline.py --task tone --data dataset.csv tambahan.csv
python train_baseline.py --task emotion --data emotion_dataset.csv
"""
import argparse
import os
import joblib
import pandas as pd

from sklearn.pipeline import Pipeline, FeatureUnion
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, f1_score

parser = argparse.ArgumentParser()
parser.add_argument("--task", choices=["tone", "emotion"], required=True)
parser.add_argument("--data", nargs="+", required=True)
parser.add_argument("--output", default=None)
args = parser.parse_args()

frames = [pd.read_csv(path) for path in args.data]
df = pd.concat(frames, ignore_index=True)

required = {"teks", "label"}
if not required.issubset(df.columns):
    raise ValueError("CSV wajib memiliki kolom: teks,label")

df = df.dropna(subset=["teks", "label"]).copy()
df["teks"] = df["teks"].astype(str).str.strip()
df["label"] = df["label"].astype(str).str.strip().str.lower()
df = df[df["teks"] != ""].drop_duplicates(subset=["teks"]).reset_index(drop=True)

print(f"Jumlah data {args.task}: {len(df)}")
print("\nDistribusi label:")
print(df["label"].value_counts())

min_count = int(df["label"].value_counts().min())
if min_count < 2:
    raise ValueError("Setiap kelas harus memiliki minimal dua contoh.")
folds = min(5, min_count)
if folds < 3:
    print("Peringatan: data terlalu sedikit untuk evaluasi silang yang stabil.")

X, y = df["teks"], df["label"]

features = FeatureUnion([
    ("kata", TfidfVectorizer(
        lowercase=False, ngram_range=(1, 2),
        token_pattern=r"(?u)\b\w+\b|[^\w\s]",
        min_df=1, sublinear_tf=True,
    )),
    ("karakter", TfidfVectorizer(
        lowercase=False, analyzer="char_wb",
        ngram_range=(3, 5), min_df=1, sublinear_tf=True,
    )),
])

model = Pipeline([
    ("fitur", features),
    ("clf", LogisticRegression(
        C=2.0, max_iter=3000, class_weight="balanced",
        solver="lbfgs",
    )),
])

cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)
pred = cross_val_predict(model, X, y, cv=cv)

print("\n=== Evaluasi Cross-Validation ===")
print("Accuracy:", round(accuracy_score(y, pred), 4))
print("Macro F1:", round(f1_score(y, pred, average="macro"), 4))
print(classification_report(y, pred, zero_division=0))
labels = sorted(y.unique())
print("Confusion matrix (baris=aktual, kolom=prediksi):")
print(pd.DataFrame(confusion_matrix(y, pred, labels=labels), index=labels, columns=labels))

model.fit(X, y)
output = args.output or f"{args.task}_model.joblib"
joblib.dump(model, output)
print(f"\nModel tersimpan: {output}")
