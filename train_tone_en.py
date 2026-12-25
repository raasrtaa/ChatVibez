
import os
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, classification_report

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "dataset", "tone_en.csv")
MODEL_PATH = os.path.join(BASE_DIR, "tone_model_en.joblib")

LABELS = [
    "aggressive",
    "passive_aggressive",
    "anxious",
    "polite",
    "professional",
    "neutral",
    "too_direct"
]

# 1. Load dataset
df = pd.read_csv(DATA_PATH)

required_columns = {"text", "label"}
if not required_columns.issubset(df.columns):
    raise ValueError("Dataset harus memiliki kolom text dan label.")

df = df.dropna(subset=["text", "label"])
df["text"] = df["text"].astype(str).str.strip()
df["label"] = df["label"].astype(str).str.strip().str.lower()

df = df[(df["text"] != "") & (df["label"] != "")]
df = df.drop_duplicates(subset=["text"])

invalid_labels = set(df["label"]) - set(LABELS)
if invalid_labels:
    raise ValueError(f"Label tidak valid: {invalid_labels}")

counts = df["label"].value_counts()

print("\nDistribusi dataset:")
print(counts)
print("\nTotal data:", len(df))

missing = set(LABELS) - set(counts.index)
if missing:
    raise ValueError(f"Kategori belum tersedia: {missing}")

if (counts < 10).any():
    raise ValueError("Setiap kategori minimal harus memiliki 10 data.")

X = df["text"]
y = df["label"]

# 2. Split dataset
X_train, X_temp, y_train, y_temp = train_test_split(
    X, y,
    test_size=0.30,
    random_state=42,
    stratify=y
)

X_val, X_test, y_val, y_test = train_test_split(
    X_temp, y_temp,
    test_size=0.50,
    random_state=42,
    stratify=y_temp
)

print("\nJumlah data:")
print("Training:", len(X_train))
print("Validation:", len(X_val))
print("Testing:", len(X_test))

# 3. Build model
model = Pipeline([
    ("features", FeatureUnion([
        ("word", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=30000,
            sublinear_tf=True
        )),
        ("char", TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 5),
            max_features=20000,
            sublinear_tf=True
        ))
    ])),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        C=1.0
    ))
])

# 4. Training
print("\nMemulai training...")
model.fit(X_train, y_train)

# 5. Validation
val_pred = model.predict(X_val)

print("\n=== VALIDATION ===")
print("Accuracy:", round(accuracy_score(y_val, val_pred), 4))
print("Macro F1:", round(f1_score(y_val, val_pred, average="macro"), 4))

# 6. Testing
test_pred = model.predict(X_test)

print("\n=== TESTING ===")
print("Accuracy:", round(accuracy_score(y_test, test_pred), 4))
print("Macro F1:", round(f1_score(y_test, test_pred, average="macro"), 4))

print("\nClassification Report:")
print(classification_report(
    y_test,
    test_pred,
    labels=LABELS,
    zero_division=0
))

# 7. Save model only after successful training
temp_path = MODEL_PATH + ".tmp"
joblib.dump(model, temp_path)
os.replace(temp_path, MODEL_PATH)

print("\nModel berhasil disimpan:")
print(MODEL_PATH)
